"""Gemeinsame Schnittstelle für jeden Broker. Engine, Runner und Risikoprüfung kennen nur diese Klasse.

Jeder Broker führt dasselbe Buch: Geld und Aktien, die der Bot verwaltet. Was der Anwender sonst noch im selben Konto hat, steht
nicht darin und wird nie angefasst. Unterschiedlich ist nur, woher die Ausführungen kommen: Der Paper-Broker rechnet sie aus,
ein echter Broker meldet sie.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from datetime import datetime

from ..fees import FeeModel
from ..models import Fill, Order, Side


class BrokerError(ValueError):
    """Der Broker führt die Order nicht aus. Der Text ist für den Anwender und enthält nie Kontonummern."""


class BrokerOffline(BrokerError):
    """Keine Verbindung zum Broker. Stop und Ziel liegen weiter dort, neue Entscheidungen warten."""


class PackageMissing(BrokerError):
    """Das Zusatzpaket des Brokers fehlt. Die App bietet dann an, es zu installieren."""


@dataclass
class Position:
    quantity: float
    avg_price: float
    stop_loss: float | None = None
    take_profit: float | None = None
    trail_pct: float | None = None  # Trailing-Stop: Stop folgt dem Höchstkurs mit diesem Abstand
    high_water: float | None = None


class Broker(ABC):
    id: str = ""
    spielgeld: bool = False  # nur dann darf der Testbetrieb kaufen (testbetrieb.py)
    cash: float  # davon darf der Bot kaufen, in `currency`
    fees: FeeModel
    currency: str
    fx_rate_to_eur: float
    positions: dict[str, Position]
    last_prices: dict[str, float]
    clock: datetime | None
    trail_pct: float | None  # Abstand für den Trailing-Stop beim nächsten Kauf, None = fester Stop
    allow_short: bool

    @abstractmethod
    def update_price(self, symbol: str, price: float, time: datetime | None = None, high: float | None = None,
                     low: float | None = None, open_: float | None = None) -> list[Fill]:
        """Neuer Kurs. Gibt alle Ausführungen dieser Aktie zurück, die noch nicht gemeldet wurden, etwa durch Stop oder Ziel."""

    @abstractmethod
    def place_order(self, order: Order) -> Fill:
        """Führt die Order aus und wartet auf das Ergebnis. Nicht oder nicht mehr ausführbar: BrokerError."""

    def refusal(self, symbol: str) -> str | None:
        """Warum es diese Aktie bei diesem Broker nicht zu kaufen gibt. None = handelbar."""
        return None

    def close(self) -> None:
        """Verbindung trennen. Aufträge beim Broker bleiben stehen."""

    def equity(self) -> float:
        return self.cash + sum(p.quantity * self.last_prices.get(s, p.avg_price) for s, p in self.positions.items())

    def open_positions(self) -> dict[str, float]:
        return {s: p.quantity for s, p in self.positions.items()}

    def to_state(self) -> dict:
        """Das Buch für broker.json. Alle Ansichten lesen dieses Format."""
        return {"cash": self.cash, "positions": {s: asdict(p) for s, p in self.positions.items()}, "last_prices": self.last_prices}

    def load_state(self, data: dict) -> None:
        self.cash = data.get("cash", self.cash)
        self.positions = {s: Position(**p) for s, p in data.get("positions", {}).items()}
        self.last_prices = data.get("last_prices", {})

    def _book(self, order: Order, quantity: float, price: float, commission: float, time: datetime) -> Fill:
        """Trägt eine Ausführung ins Buch ein. Der einzige Ort, der Geld und Bestand ändert."""
        pos = self.positions.get(order.symbol)
        if order.side is Side.BUY and pos and pos.quantity < 0:  # Short eindecken
            quantity = min(quantity, -pos.quantity)
            self.cash -= quantity * price + commission
            pos.quantity += quantity
        elif order.side is Side.SELL and (not pos or pos.quantity <= 0):  # Leerverkauf eröffnen
            self.cash += quantity * price - commission
            if pos:
                total = -pos.quantity + quantity
                pos.avg_price = (pos.avg_price * -pos.quantity + price * quantity) / total
                pos.quantity = -total
            else:
                self._open(order, -quantity, price)
        elif order.side is Side.BUY:
            self.cash -= quantity * price + commission
            if pos:
                total = pos.quantity + quantity
                pos.avg_price = (pos.avg_price * pos.quantity + price * quantity) / total
                pos.quantity, pos.stop_loss, pos.take_profit = total, order.stop_loss, order.take_profit
            else:
                self._open(order, quantity, price)
        else:
            self.cash += quantity * price - commission
            pos.quantity -= quantity
        if order.symbol in self.positions and self.positions[order.symbol].quantity == 0:
            del self.positions[order.symbol]
        return Fill(time, order.symbol, order.side, quantity, price, self.currency, commission, self.fx_rate_to_eur, order.reason)

    def _open(self, order: Order, quantity: float, price: float) -> None:
        self.positions[order.symbol] = Position(quantity, price, order.stop_loss, order.take_profit, self.trail_pct,
                                                price if self.trail_pct else None)
