"""Mathematischer Berater (Ebene 4): rechnet nur, was im Test auf echten Kursen bestanden hat.

Bestanden haben die Schätzung der üblichen Tagesschwankung und der Hinweis auf auffällige Tage. Vorhersagen der Richtung
sind durchgefallen und kommen deshalb hier nicht vor. Die Kurse des Bots sind um Splits, aber nicht um
Dividenden bereinigt, die Schätzung liegt dadurch an Dividendentagen minimal höher. Test und Herkunft der Zahlen: forschung/rangliste/ERGEBNIS.md.
"""

from __future__ import annotations

import math
from statistics import median

from .models import Bar

MOVE, VOLUME, LOOKBACK = 4.0, 3.0, 60


def _swing(returns: list[float]) -> float:
    return math.sqrt(sum(r * r for r in returns) / len(returns))


def usual_day(closes: list[float], vix: float) -> float | None:
    """Übliche Tagesbewegung der nächsten 20 Handelstage als Anteil (0.012 = 1,2 %)."""
    if len(closes) < 121 or vix <= 0:
        return None
    r = [math.log(b / a) for a, b in zip(closes[-121:], closes[-120:])]
    s = {n: _swing(r[-n:]) for n in (5, 20, 60, 120)}
    if min(s.values()) <= 0:
        return None
    return math.exp(-1.63539 + 0.10848 * math.log(s[5]) + 0.10938 * math.log(s[20]) + 0.23631 * math.log(s[60])
                    + 0.28457 * math.log(s[120]) + 0.18367 * math.log(vix))


def unusual_days(bars: list[Bar], last: int = 5) -> list[dict]:
    """Auffällige Tage unter den letzten abgeschlossenen Kerzen: Danach schwankt die Aktie stärker, die Richtung ist offen."""
    out = []
    for i in range(max(LOOKBACK + 1, len(bars) - last), len(bars)):
        before = bars[i - LOOKBACK - 1:i]
        usual = _swing([math.log(b.close / a.close) for a, b in zip(before, before[1:])])
        volume = median(b.volume for b in before[1:])
        move = math.log(bars[i].close / bars[i - 1].close)
        if usual > 0 and volume > 0 and abs(move) >= MOVE * usual and bars[i].volume >= VOLUME * volume:
            out.append({"day": bars[i].time.date().isoformat(), "move_pct": round((math.exp(move) - 1) * 100, 1),
                        "times_usual_move": round(abs(move) / usual, 1), "times_usual_volume": round(bars[i].volume / volume, 1)})
    return out


def advise(bars: list[Bar], vix: float | None, today) -> dict | None:
    """Rat für den Entscheider, nur aus abgeschlossenen Tageskerzen. None, wenn die Kurse nicht reichen."""
    done = [b for b in bars if b.time.date() < today]
    usual = usual_day([b.close for b in done], vix or 0)
    if usual is None:
        return None
    return {"usual_daily_move_pct": round(usual * 100, 2), "usual_20_day_move_pct": round(usual * math.sqrt(20) * 100, 1),
            "unusual_days": unusual_days(done), "note": "Size of moves only. Direction is unknown."}
