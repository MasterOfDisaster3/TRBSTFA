"""Wie wahrscheinlich ist ein Ziel? Ehrliche Modellrechnung für den Chat.

Aus Risikostufe, Startkapital, Zielbetrag, Frist und Verlustgrenze wird berechnet, wie oft das Depot in diesem Modell
zuerst das Ziel erreicht, zuerst die Verlustgrenze reißt oder am Ende dazwischen liegt.

Annahmen (bewusst nüchtern):
- Das Depot schwankt so stark, wie es die Risikostufe höchstens zulässt (voll investiert bis zur Cash-Reserve).
- Erwartete Rendite: 7 % im Jahr auf den investierten Teil, also langfristige Aktienrendite. Ein Vorsprung durch die
  Strategien ist nicht eingerechnet, weil die eigene Studie keinen verlässlichen gezeigt hat (docs/ERKENNTNISSE.md).
- Kursänderungen sind normalverteilt. Echte Märkte springen stärker, große Verluste sind also häufiger als hier.
- Vor Gebühren und Steuern.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

from .risk_profile import profile

MARKET_RETURN = 0.07
CORRELATION = 0.35        # typischer Gleichlauf großer Aktien
TYPICAL_OF_CAP = 0.75     # ein Titel schwankt im Mittel mit 75 % der zulässigen Obergrenze
UNCAPPED_VOL = 1.0        # Stufe 8 bis 10 hat keine Obergrenze
MAX_POSITIONS = 10


@dataclass(frozen=True)
class Odds:
    target_pct: float      # Chance, das Ziel innerhalb der Frist zu erreichen, in %
    loss_pct: float        # Chance, vorher die Verlustgrenze zu reißen, in % (0 ohne Grenze)
    between_pct: float     # weder noch
    low: float             # in 1 von 10 Fällen liegt das Depot am Ende unter diesem Betrag (ohne Ziel und Grenze gerechnet)
    mid: float
    high: float            # in 1 von 10 Fällen darüber


@dataclass(frozen=True)
class LevelRisk:
    level: int
    invested_pct: float
    volatility_pct: float   # Schwankung des Depots pro Jahr
    stop_pct: float
    target_pct: float

    @property
    def reward_ratio(self) -> float:
        """Gewinn je Einheit Verlust eines Trades, 3 bedeutet 1:3."""
        return self.target_pct / self.stop_pct

    @property
    def breakeven_hit_rate_pct(self) -> float:
        """So viele Trades müssen gewinnen, damit unter dem Strich null herauskommt (vor Gebühren)."""
        return 100 / (1 + self.reward_ratio)


def level_risk(level: int) -> LevelRisk:
    p = profile(level)
    slots = min(MAX_POSITIONS, (100 - p.cash_reserve_pct) / p.max_position_pct)
    invested = min(slots * p.max_position_pct, 100 - p.cash_reserve_pct) / 100
    title = TYPICAL_OF_CAP * (p.max_volatility or UNCAPPED_VOL)
    vol = invested * title * math.sqrt(CORRELATION + (1 - CORRELATION) / max(slots, 1))
    return LevelRisk(level, invested * 100, vol * 100, p.stop_pct * 100, p.target_pct * 100)


def _cdf(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2))


def _touch_up(b: float, mu: float, sigma: float, t: float) -> float:
    """Wahrscheinlichkeit, dass die Rendite innerhalb von t einmal b erreicht (ohne Verlustgrenze)."""
    s = sigma * math.sqrt(t)
    return min(1.0, _cdf((mu * t - b) / s) + math.exp(min(700.0, 2 * mu * b / sigma ** 2)) * _cdf((-b - mu * t) / s))


def _first_hit(up: float, down: float, mu: float, sigma: float, t: float, hit_up: bool) -> float:
    """Wahrscheinlichkeit, zuerst die obere (oder untere) Grenze zu treffen. Implizites Differenzenverfahren."""
    n, steps = 240, 240
    dx, dt = (up + down) / n, t / steps
    a = 0.5 * sigma ** 2 / dx ** 2
    # Aufwind-Schema für die Drift, damit nichts schwingt
    lo, hi = a + max(-mu, 0) / dx, a + max(mu, 0) / dx
    top, bottom = (1.0, 0.0) if hit_up else (0.0, 1.0)
    u = [0.0] * (n + 1)
    u[0], u[n] = bottom, top
    diag = 1 + dt * (lo + hi)
    c = [0.0] * (n + 1)
    for i in range(1, n):  # Vorwärtselimination ist in jedem Zeitschritt gleich
        c[i] = -dt * hi / (diag + dt * lo * c[i - 1])
    for _ in range(steps):
        d = [0.0] * (n + 1)
        d[0] = bottom
        for i in range(1, n):
            d[i] = (u[i] + dt * lo * d[i - 1]) / (diag + dt * lo * c[i - 1])
        u[n] = top
        for i in range(n - 1, 0, -1):
            u[i] = d[i] - c[i] * u[i + 1]
    pos = down / dx
    i = min(int(pos), n - 1)
    return u[i] + (u[i + 1] - u[i]) * (pos - i)


@lru_cache(maxsize=512)
def odds(level: int, capital: float, target: float, days: int, max_loss_pct: float = 0.0) -> Odds:
    if capital <= 0 or target <= 0:
        raise ValueError("Startkapital und Ziel müssen größer als 0 sein")
    if days < 1:
        raise ValueError("Für eine Berechnung braucht es eine Frist von mindestens einem Tag")
    risk = level_risk(level)
    sigma, t = risk.volatility_pct / 100, days / 365
    mu = MARKET_RETURN * risk.invested_pct / 100 - sigma ** 2 / 2
    s = sigma * math.sqrt(t)
    low, mid, high = (capital * math.exp(mu * t + z * s) for z in (-1.2816, 0.0, 1.2816))
    b = math.log(target / capital)
    if b <= 0:
        return Odds(100.0, 0.0, 0.0, low, mid, high)
    if not max_loss_pct or max_loss_pct >= 100:
        up = _touch_up(b, mu, sigma, t)
        return Odds(up * 100, 0.0, (1 - up) * 100, low, mid, high)
    wall = -math.log(1 - max_loss_pct / 100)
    # Weit entfernte Grenzen werden ohnehin nicht erreicht; das Netz bleibt dadurch fein genug
    reach = abs(mu) * t + 8 * s
    up = _first_hit(min(b, reach), min(wall, reach), mu, sigma, t, True) if b <= reach else 0.0
    down = _first_hit(min(b, reach), min(wall, reach), mu, sigma, t, False) if wall <= reach else 0.0
    return Odds(up * 100, down * 100, max(0.0, 1 - up - down) * 100, low, mid, high)


def required_yearly_pct(capital: float, target: float, days: int) -> float:
    """Rendite pro Jahr, die das Ziel verlangt. Zum Vergleich: Aktienmarkt langfristig etwa 7 %."""
    try:
        return ((target / capital) ** (365 / days) - 1) * 100
    except OverflowError:
        return math.inf


def chance_text(pct: float) -> str:
    if pct < 0.1:
        return "praktisch ausgeschlossen (unter 0,1 %)"
    if pct < 1:
        return "unter 1 %"
    if pct > 99:
        return "über 99 %"
    return f"etwa {pct:.0f} %"
