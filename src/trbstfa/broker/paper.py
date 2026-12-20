"""Paper-Broker: simuliert Ausführung mit Gebühren, ohne echtes Geld.

Ein IBKR-Adapter folgt mit derselben Schnittstelle (place_order, positions, equity).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from ..fees import FeeModel
from ..models import Fill, Order, Side


@dataclass
class _Position:
    quantity: float
    avg_price: float
    stop_loss: float | None = None
    take_profit: float | None = None
    trail_pct: float | None = None  # Trailing-Stop: Stop folgt dem Höchstkurs mit diesem Abstand
    high_water: float | None = None


@dataclass
class PaperBroker:
    cash: float
    fees: FeeModel
    currency: str = "USD"
    fx_rate_to_eur: float = 1.0
    positions: dict[str, _Position] = field(default_factory=dict)
    last_prices: dict[str, float] = field(default_factory=dict)

    clock: datetime | None = None  # im Backtest/Paper: Zeit des aktuellen Kurses
    trail_pct: float | None = None  # Standard für neue Positionen (None = fester Stop-Loss)
    allow_short: bool = False       # Leerverkauf (simuliertes Margin-Konto)

    def update_price(self, symbol: str, price: float, time: datetime | None = None,
                     high: float | None = None, low: float | None = None, open_: float | None = None) -> list[Fill]:
        """Neuer Kurs bzw. neues Kursintervall (Eröffnung, Hoch, Tief, Schluss seit der letzten Prüfung).

        Stop-Loss und Take-Profit sind stehende Orders: Sie werden ausgelöst, sobald Hoch oder Tief
        des Intervalls den Orderkurs erreicht, und zum Orderkurs ausgeführt (bei einer Kurslücke zum
        ersten Kurs danach). Berühren beide Orders dasselbe Intervall, zählt vorsichtshalber der Stop."""
        self.last_prices[symbol] = price
        if time is not None:
            self.clock = time
        pos = self.positions.get(symbol)
        if not pos:
            return []
        hi = max(price, high) if high is not None else price
        lo = min(price, low) if low is not None else price
        first = open_ if open_ is not None else price
        if pos.quantity < 0:  # Short-Position: Stop liegt über, Kursziel unter dem Kurs
            if pos.stop_loss is not None and hi >= pos.stop_loss:
                reason = "Trailing-Stop" if pos.trail_pct else "Stop-Loss"
                return [self._execute(Order(symbol, Side.BUY, -pos.quantity, None, None, None, reason),
                                      max(pos.stop_loss, first))]
            if pos.take_profit is not None and lo <= pos.take_profit:
                return [self._execute(Order(symbol, Side.BUY, -pos.quantity, None, None, None, "Take-Profit"),
                                      min(pos.take_profit, first))]
            if pos.trail_pct:
                pos.high_water = min(pos.high_water or pos.avg_price, lo)  # bei Short: Tiefstkurs
                pos.stop_loss = min(pos.stop_loss or float("inf"), pos.high_water * (1 + pos.trail_pct))
            return []
        if pos.stop_loss is not None and lo <= pos.stop_loss:
            fill_at = min(pos.stop_loss, first)
            reason = "Trailing-Stop" if pos.trail_pct else "Stop-Loss"
            return [self._execute(Order(symbol, Side.SELL, pos.quantity, None, None, None, reason), fill_at)]
        if pos.take_profit is not None and hi >= pos.take_profit:
            fill_at = max(pos.take_profit, first)
            return [self._execute(Order(symbol, Side.SELL, pos.quantity, None, None, None, "Take-Profit"), fill_at)]
        if pos.trail_pct:
            pos.high_water = max(pos.high_water or pos.avg_price, hi)
            pos.stop_loss = max(pos.stop_loss or 0.0, pos.high_water * (1 - pos.trail_pct))
        return []

    def place_order(self, order: Order) -> Fill:
        price = self.last_prices.get(order.symbol, order.limit_price)
        if price is None:
            raise ValueError(f"Kein Kurs für {order.symbol}")
        if order.side is Side.BUY and order.limit_price is not None and price > order.limit_price:
            raise ValueError("Limit nicht erreicht")
        return self._execute(order, price)

    def _execute(self, order: Order, price: float) -> Fill:
        slip = price * self.fees.slippage_bps / 10_000
        exec_price = price + slip if order.side is Side.BUY else price - slip
        commission = self.fees.commission(order.quantity, exec_price)

        pos = self.positions.get(order.symbol)
        if order.side is Side.BUY and pos and pos.quantity < 0:  # Short eindecken
            qty = min(order.quantity, -pos.quantity)
            self.cash -= qty * exec_price + commission
            pos.quantity += qty
            if pos.quantity == 0:
                del self.positions[order.symbol]
        elif order.side is Side.SELL and (not pos or pos.quantity <= 0):  # Leerverkauf eröffnen
            if not self.allow_short:
                raise ValueError("Leerverkauf nicht freigegeben (Risikostufe)")
            self.cash += order.quantity * exec_price - commission
            if pos:
                total_qty = -pos.quantity + order.quantity
                pos.avg_price = (pos.avg_price * -pos.quantity + exec_price * order.quantity) / total_qty
                pos.quantity = -total_qty
            else:
                self.positions[order.symbol] = _Position(-order.quantity, exec_price, order.stop_loss, order.take_profit,
                                                         self.trail_pct, exec_price if self.trail_pct else None)
        elif order.side is Side.BUY:
            total = order.quantity * exec_price + commission
            if total > self.cash:
                raise ValueError("Nicht genug Cash")
            self.cash -= total
            pos = self.positions.get(order.symbol)
            if pos:
                new_qty = pos.quantity + order.quantity
                pos.avg_price = (pos.avg_price * pos.quantity + exec_price * order.quantity) / new_qty
                pos.quantity = new_qty
                pos.stop_loss, pos.take_profit = order.stop_loss, order.take_profit
            else:
                self.positions[order.symbol] = _Position(order.quantity, exec_price, order.stop_loss, order.take_profit,
                                                         self.trail_pct, exec_price if self.trail_pct else None)
        else:
            pos = self.positions.get(order.symbol)
            if not pos or pos.quantity < order.quantity:
                raise ValueError("Leerverkauf im Paper-Broker nicht erlaubt")
            self.cash += order.quantity * exec_price - commission
            pos.quantity -= order.quantity
            if pos.quantity == 0:
                del self.positions[order.symbol]

        return Fill(
            time=self.clock or datetime.now(timezone.utc),
            symbol=order.symbol,
            side=order.side,
            quantity=order.quantity,
            price=exec_price,
            currency=self.currency,
            fees=commission,
            fx_rate_to_eur=self.fx_rate_to_eur,
            order_reason=order.reason,
        )

    def equity(self) -> float:
        value = sum(p.quantity * self.last_prices.get(s, p.avg_price) for s, p in self.positions.items())
        return self.cash + value

    def open_positions(self) -> dict[str, float]:
        return {s: p.quantity for s, p in self.positions.items()}
