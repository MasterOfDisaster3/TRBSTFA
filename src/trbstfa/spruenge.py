"""Ist ein Kurssprung echt? Sonst verkauft ein Stop wegen eines Kurses, den es an der Börse nie gab.

Zwei Fälle täuschen einen Sturz vor:
- Split: Aus einer Aktie werden zehn, der Kurs fällt auf ein Zehntel, der Wert bleibt gleich. Im Papierdepot müssen Stückzahl, Stop und Ziel
  mit. Erkannt wird er daran, dass die Quelle auch alte Tage umgerechnet hat: Der gemerkte Kurs passt nicht mehr zum Tag, von dem er stammt.
- Zu früh eingerechnet: Yahoo verrechnet Kapitalerhöhungen und Abspaltungen seit 2024 teils Tage vor dem Stichtag und lässt die Kurse davor
  stehen. Die Tageskerzen wechseln dann von glatten zu krummen Kursen. Richtig wäre nur der umgekehrte Wechsel.

Im Zweifel handelt der Bot mit der Aktie nicht. Ein echter Absturz auf rund die Hälfte wird dadurch bis zu zwei Tage später verkauft.
"""

from __future__ import annotations

from datetime import date

from .models import Bar

SPLITS = [f for n in (1.5, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 25, 30, 40, 50) for f in (n, 1 / n)]
# Gemessen an 55 US-Aktien seit 2024 (Yahoo): Darunter kommen krumme Schlusskurse auch einfach so vor. Einen zu früh eingerechneten Fall gab es
# dort nicht, bekannt ist er von europäischen Aktien, einmal mit 40 % statt 6 %.
SMALL, BIG = 0.15, 0.25   # ab hier lohnt die Prüfung auf krumme Kurse, ab hier die auf einen Split
WAIT_DAYS = 2             # so lange kann es dauern, bis die Quelle einen Split überall eingerechnet hat


def _smooth(price: float) -> bool:
    """Steht der Kurs auf einem ganzen Cent, also so, wie er gehandelt wurde?"""
    cents = price * 100
    return abs(cents - round(cents)) <= max(2e-7 * cents, 1e-6)


def too_early(bars: list[Bar]) -> bool:
    """Eine der letzten zehn Tageskerzen springt und ist seither krumm, die fünf davor sind glatt."""
    smooth = [sum(map(_smooth, (b.open, b.high, b.low, b.close))) >= 3 for b in bars]
    for t in range(max(len(bars) - 10, 5), len(bars)):
        if sum(smooth[t - 5:t]) >= 4 and smooth[t - 1] and not any(smooth[t:]):
            return abs(bars[t].close / bars[t - 1].close - 1) >= SMALL
    return False


def _split(factor: float, tolerance: float) -> float | None:
    near = min(SPLITS, key=lambda f: abs(factor / f - 1))
    return near if abs(factor / near - 1) <= tolerance else None


def check(bars: list[Bar], price: float, known: float | None, day: str | None, since: str | None, today: str) -> tuple[str, float]:
    """bars: Tageskerzen der Quelle. known und day: letzter geglaubter Kurs und sein Tag. since: seit wann dieser Sprung ungeklärt ist.
    Ergebnis: ("echt", 1), ("split", neue Stücke je alter Aktie) oder ("warten", 1)."""
    before = [b for b in bars if b.time.date().isoformat() < today]
    known = known or (before[-1].close if before else None)
    if not known or abs(price / known - 1) < SMALL:
        return "echt", 1.0
    then = next((b.close for b in reversed(bars) if b.time.date().isoformat() == day), None)
    jump = price / known
    if not 1 - BIG < jump < 1 / (1 - BIG):
        if then and day < today and (factor := _split(known / then, 0.06)) and abs(jump * factor - 1) < BIG:
            return "split", factor
        waited = (date.fromisoformat(today) - date.fromisoformat(since)).days if since else 0
        like = _split(1 / jump, 0.08)
        if like and not 0.6 < like < 1.7 and waited < WAIT_DAYS:  # ein Drittel Verlust ist viel öfter ein echter Absturz als ein Split 3:2
            return "warten", 1.0
    return ("warten" if too_early(bars) else "echt"), 1.0
