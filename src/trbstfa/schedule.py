"""Wann der Bot eine Strategie das nächste Mal neu bewertet.

Alle Strategien im Repertoire rechnen auf Tageskerzen. Eine neue Tageskerze gibt es erst zum
Tagesabschluss (22:15 Uhr Wien, Montag bis Freitag). Vorher kann ein neuer Backtest nichts anderes
ergeben, deshalb werden Neuprüfungen bis dahin nur vorgemerkt.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

VIENNA = ZoneInfo("Europe/Vienna")
DAILY_CLOSE = (22, 15)
STRATEGY_TIMEFRAME = "1d"
TIMEFRAME_TEXT = {"1d": "Tageskerzen"}
WEEKDAYS = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")


def next_evaluation(now: datetime, timeframe: str = STRATEGY_TIMEFRAME) -> datetime:
    """Nächster Tagesabschluss ab jetzt (Wiener Zeit)."""
    local = now.astimezone(VIENNA)
    day = local.replace(hour=DAILY_CLOSE[0], minute=DAILY_CLOSE[1], second=0, microsecond=0)
    if local >= day:
        day += timedelta(days=1)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


def evaluation_text(now: datetime, timeframe: str = STRATEGY_TIMEFRAME) -> str:
    t = next_evaluation(now, timeframe)
    return f"{WEEKDAYS[t.weekday()]} {t:%d.%m.} {t:%H:%M} (Tagesabschluss)"
