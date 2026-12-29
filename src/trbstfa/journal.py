"""Transaktionsjournal (SQLite). Jede Ausführung wird mit Gebühren und EUR-Tageskurs gespeichert.

Das Journal ist die Grundlage für Auswertung und Steuerbericht. Es wird nur ergänzt,
nie nachträglich geändert.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from .models import Fill, Side

_SCHEMA = """
CREATE TABLE IF NOT EXISTS fills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    time TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL CHECK (side IN ('buy', 'sell')),
    quantity REAL NOT NULL CHECK (quantity > 0),
    price REAL NOT NULL CHECK (price > 0),
    currency TEXT NOT NULL,
    fees REAL NOT NULL CHECK (fees >= 0),
    fx_rate_to_eur REAL NOT NULL CHECK (fx_rate_to_eur > 0),
    order_reason TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS dividends (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    time TEXT NOT NULL,
    symbol TEXT NOT NULL,
    gross REAL NOT NULL,
    withholding_tax REAL NOT NULL DEFAULT 0,
    currency TEXT NOT NULL,
    fx_rate_to_eur REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS splits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    time TEXT NOT NULL,
    symbol TEXT NOT NULL,
    factor REAL NOT NULL CHECK (factor > 0)
);
"""


class Journal:
    def __init__(self, path: str | Path = ":memory:"):
        self.conn = sqlite3.connect(str(path))
        self.conn.executescript(_SCHEMA)
        self.recorded: list[Fill] = []  # seit dem Öffnen eingetragen

    def record_fill(self, fill: Fill) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO fills (time, symbol, side, quantity, price, currency, fees, fx_rate_to_eur, order_reason)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    fill.time.isoformat(),
                    fill.symbol,
                    fill.side.value,
                    fill.quantity,
                    fill.price,
                    fill.currency,
                    fill.fees,
                    fill.fx_rate_to_eur,
                    fill.order_reason,
                ),
            )
        self.recorded.append(fill)

    def record_dividend(self, time: datetime, symbol: str, gross: float, withholding_tax: float,
                        currency: str, fx_rate_to_eur: float) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO dividends (time, symbol, gross, withholding_tax, currency, fx_rate_to_eur)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (time.isoformat(), symbol, gross, withholding_tax, currency, fx_rate_to_eur),
            )

    def record_split(self, time: datetime, symbol: str, factor: float) -> None:
        """factor: neue Stücke je alter Aktie"""
        with self.conn:
            self.conn.execute("INSERT INTO splits (time, symbol, factor) VALUES (?, ?, ?)", (time.isoformat(), symbol, factor))

    def split_factor(self, symbol: str, after: datetime, until: datetime | None = None) -> float:
        """Neue Stücke je alter Aktie aus allen Splits zwischen zwei Zeitpunkten."""
        out = 1.0
        for time, factor in self.conn.execute("SELECT time, factor FROM splits WHERE symbol = ?", (symbol,)):
            if after < datetime.fromisoformat(time) and (until is None or datetime.fromisoformat(time) <= until):
                out *= factor
        return out

    def fills(self, year: int | None = None) -> list[Fill]:
        query = "SELECT time, symbol, side, quantity, price, currency, fees, fx_rate_to_eur, order_reason FROM fills"
        params: tuple = ()
        if year is not None:
            query += " WHERE time < ?"
            params = (f"{year + 1}-01-01",)
        query += " ORDER BY time, id"
        return [
            Fill(datetime.fromisoformat(r[0]), r[1], Side(r[2]), r[3], r[4], r[5], r[6], r[7], r[8])
            for r in self.conn.execute(query, params)
        ]

    def dividends(self, year: int) -> list[tuple]:
        return list(
            self.conn.execute(
                "SELECT time, symbol, gross, withholding_tax, currency, fx_rate_to_eur FROM dividends"
                " WHERE time >= ? AND time < ? ORDER BY time",
                (f"{year}-01-01", f"{year + 1}-01-01"),
            )
        )
