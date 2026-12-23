"""Risikoregler 1–10 je Anwender.

Auf jeder Stufe gilt dasselbe Ziel: möglichst wenig Verlust bei möglichst hoher Rendite.
Der Regler verschiebt nur, wie viel Schwankung zugelassen wird:
  1  = sehr defensiv: nur ruhige Titel, kleine Positionen, enge Stops
  5  = Standard (bisheriges Verhalten)
  10 = sehr spekulativ: auch hochvolatile Titel, große Positionen, weite Stops

WARNUNG: Je höher die Stufe, desto wahrscheinlicher sind große Verluste bis hin zum Totalverlust
des eingesetzten Geldes. Vergangene Ergebnisse im Backtest oder Paper-Trading sagen nichts über die Zukunft.
"""

from __future__ import annotations

from dataclasses import dataclass

DISCLAIMER = ("Risikohinweis: Je höher die Risikostufe, desto wahrscheinlicher sind große Verluste bis hin zum "
              "Totalverlust. Backtests und Paper-Trading garantieren keine künftigen Gewinne.")

# Zusätzliche, stark schwankende Titel ab Stufe 8
HIGH_VOL_WATCHLIST = ["TSLA", "PLTR", "COIN", "AMD", "SMCI"]
_VOL_CAP = {1: 0.20, 2: 0.25, 3: 0.30, 4: 0.35, 5: 0.45, 6: 0.55, 7: 0.70}


@dataclass(frozen=True)
class RiskProfile:
    level: int
    max_position_pct: float   # Anteil des Depots je Aktie
    stop_pct: float           # weitester erlaubter Stop-Loss, sonst kein Kauf
    target_pct: float         # Abstand Kursziel
    max_volatility: float | None  # höchste zulässige Jahresschwankung eines Titels (None = keine Grenze)
    max_daily_loss_pct: float
    cash_reserve_pct: float   # bleibt auf jeder Stufe als Liquidität (hoch auch für Nachkäufe bei Panik)
    allow_short: bool         # Leerverkauf (Margin): vorerst aus, technisch vorbereitet
    dip_buy: bool             # Nachkauf bei Panikverkäufen erst ab Stufe 6


def profile(level: int = 5) -> RiskProfile:
    if not 1 <= int(level) <= 10:
        raise ValueError("Risikostufe muss zwischen 1 und 10 liegen")
    level = int(level)
    return RiskProfile(
        level=level,
        max_position_pct=2.0 * level,
        stop_pct=(3 + level) / 100,
        target_pct=(10 + 4 * level) / 100,
        max_volatility=_VOL_CAP.get(level),
        max_daily_loss_pct=1.0 + 0.4 * level,
        cash_reserve_pct=10.0 + 3.0 * abs(level - 5),
        allow_short=False,  # Entscheidung 2026-12-20: nur Spot-Konten, Margin/Leerverkauf später
        dip_buy=level >= 6,
    )


HORIZONS = {"tage": 7, "wochen": 30, "monate": 120, "jahr": 365, "unbefristet": 0}


def strategy_speed(family: str, params) -> str:
    """Grobe Haltedauer einer Strategie: kurzfristig (Tage) oder langfristig (Wochen bis Monate)."""
    p = list(params)
    if family == "sma_cross" and p[1] >= 100:
        return "langfristig"
    if family == "trend_rsi" and p[3] >= 200:
        return "langfristig"
    if family == "breakout" and p[0] >= 55:
        return "langfristig"
    return "kurzfristig"


def allowed_for_horizon(family: str, params, days_left: int | None) -> bool:
    """Bei kurzem Restzeitraum (< 60 Tage) nur Strategien mit kurzer Haltedauer."""
    return days_left is None or days_left >= 60 or strategy_speed(family, params) == "kurzfristig"


# Auf fallende Kurse setzen ohne Margin: inverse ETFs (steigen, wenn der Index fällt). Im Paper-Betrieb
# US-ETFs wegen guter Kursdaten; für echten Handel aus der EU braucht es UCITS-Varianten (PRIIPs/KID).
INVERSE_ETFS = ["SH", "PSQ"]


def watchlist_for(base: list[str], level: int) -> list[str]:
    out = [s for s in base if level >= 4 or s not in INVERSE_ETFS]
    if level >= 8:
        out += [s for s in HIGH_VOL_WATCHLIST if s not in out]
    return out


def annual_volatility(closes: list[float], days: int = 60) -> float:
    import math
    from statistics import pstdev
    window = closes[-days - 1:]
    if len(window) < 3:
        return 0.0
    return pstdev([math.log(window[i] / window[i - 1]) for i in range(1, len(window))]) * math.sqrt(252)
