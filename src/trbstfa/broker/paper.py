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


@dataclass
class PaperBroker:
    cash: float
    fees: FeeModel
    currency: str = "USD"
    fx_rate_to_eur: float = 1.0
    positions: dict[str, _Position] = field(default_factory=dict)
    last_prices: dict[str, float] = field(default_factory=dict)

    clock: datetime | None = None  # im Backtest/Paper: Zeit des aktuellen Kurses

    def update_price(self, symbol: str, price: float, time: datetime | None = None) -> list[Fill]:
        """Neuer Kurs; löst Stop-Loss oder Take-Profit aus, wie es der Broker tun würde."""
        self.last_prices[symbol] = price
        if time is not None:
            self.clock = time
        pos = self.positions.get(symbol)
        if not pos:
            return []
        if pos.stop_loss is not None and price <= pos.stop_loss:
            return [self._execute(Order(symbol, Side.SELL, pos.quantity, None, None, None, "Stop-Loss"), price)]
        if pos.take_profit is not None and price >= pos.take_profit:
            return [self._execute(Order(symbol, Side.SELL, pos.quantity, None, None, None, "Take-Profit"), price)]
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

        if order.side is Side.BUY:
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
                self.positions[order.symbol] = _Position(order.quantity, exec_price, order.stop_loss, order.take_profit)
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
