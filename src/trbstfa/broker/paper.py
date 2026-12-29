"""Paper-Broker: simuliert Ausführung mit Gebühren, ohne echtes Geld und ohne Konto."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from ..fees import FeeModel
from ..models import Fill, Order, Side
from .base import Broker, BrokerError, Position


@dataclass
class PaperBroker(Broker):
    cash: float
    fees: FeeModel
    currency: str = "USD"
    fx_rate_to_eur: float = 1.0
    positions: dict[str, Position] = field(default_factory=dict)
    last_prices: dict[str, float] = field(default_factory=dict)

    clock: datetime | None = None  # im Backtest/Paper: Zeit des aktuellen Kurses
    trail_pct: float | None = None  # Standard für neue Positionen (None = fester Stop-Loss)
    allow_short: bool = False       # Leerverkauf (simuliertes Margin-Konto)
    id: str = "paper"
    spielgeld: bool = True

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

    def split(self, symbol: str, factor: float) -> None:
        """Aktiensplit: factor neue Stücke je alter Aktie. Der Wert bleibt gleich. Echte Broker rechnen das selbst um."""
        pos = self.positions[symbol]
        pos.quantity *= factor
        for name in ("avg_price", "stop_loss", "take_profit", "high_water"):
            if value := getattr(pos, name):
                setattr(pos, name, value / factor)
        self.last_prices[symbol] /= factor

    def place_order(self, order: Order) -> Fill:
        price = self.last_prices.get(order.symbol, order.limit_price)
        if price is None:
            raise BrokerError(f"Kein Kurs für {order.symbol}")
        if order.side is Side.BUY and order.limit_price is not None and price > order.limit_price:
            raise BrokerError("Limit nicht erreicht")
        return self._execute(order, price)

    def _execute(self, order: Order, price: float) -> Fill:
        slip = price * self.fees.slippage_bps / 10_000
        exec_price = price + slip if order.side is Side.BUY else price - slip
        commission = self.fees.commission(order.quantity, exec_price)

        pos = self.positions.get(order.symbol)
        covering = order.side is Side.BUY and pos is not None and pos.quantity < 0
        shorting = order.side is Side.SELL and (pos is None or pos.quantity <= 0)
        if shorting and not self.allow_short:
            raise BrokerError("Leerverkauf nicht freigegeben (Risikostufe)")
        if order.side is Side.BUY and not covering and order.quantity * exec_price + commission > self.cash:
            raise BrokerError("Nicht genug Cash")
        if order.side is Side.SELL and not shorting and pos.quantity < order.quantity:
            raise BrokerError("Leerverkauf im Paper-Broker nicht erlaubt")
        return self._book(order, order.quantity, exec_price, commission, self.clock or datetime.now(timezone.utc))
