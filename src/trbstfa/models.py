"""Gemeinsame Datentypen des Bots."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class Mode(str, Enum):
    """Betriebsmodus, den der Anwender wählt."""

    SINGLE_STOCK = "single_stock"  # Einzelaktien-Trading
    PORTFOLIO = "portfolio"  # langfristiger Portfolioaufbau
    FUND = "fund"  # Fondsmodus im Hedgefonds-Stil (eigenes Geld)


class Stage(str, Enum):
    BACKTEST = "backtest"
    PAPER = "paper"
    LIVE = "live"


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"


@dataclass(frozen=True)
class Bar:
    """Eine Kerze (OHLCV) in einem Timeframe."""

    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


@dataclass(frozen=True)
class NewsItem:
    time: datetime
    symbol: str
    headline: str
    source: str = ""
    event_type: str = ""  # z. B. "earnings", "guidance", "analyst_rating"


@dataclass
class MarketSnapshot:
    """Alles, was das KI-Gehirn für eine Entscheidung zu einer Aktie bekommt."""

    symbol: str
    currency: str
    price: float
    bars: dict[str, list[Bar]] = field(default_factory=dict)  # Timeframe -> Kerzen
    news: list[NewsItem] = field(default_factory=list)
    news_history: list[str] = field(default_factory=list)  # Event-Study-Zusammenfassungen
    time: datetime | None = None  # Zeitpunkt des Kurses (Backtest/Paper)


@dataclass(frozen=True)
class Proposal:
    """Vorschlag des KI-Gehirns. Wird nie direkt ausgeführt, sondern erst geprüft."""

    symbol: str
    side: Side
    confidence: float  # 0..1
    entry_price: float
    stop_loss: float | None
    take_profit: float | None
    reasoning: str


@dataclass(frozen=True)
class Order:
    symbol: str
    side: Side
    quantity: float
    limit_price: float | None
    stop_loss: float | None
    take_profit: float | None
    reason: str = ""


@dataclass(frozen=True)
class Fill:
    """Ausgeführter Trade, wie er ins Journal geht."""

    time: datetime
    symbol: str
    side: Side
    quantity: float
    price: float  # in Handelswährung
    currency: str
    fees: float  # in Handelswährung
    fx_rate_to_eur: float  # 1 Einheit Handelswährung = x EUR, Tageskurs
    order_reason: str = ""
