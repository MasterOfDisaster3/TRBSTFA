"""Erkennung der Marktlage je Kerze, nur mit Daten bis zur jeweiligen Kerze.

- aufwaerts:  Kurs über dem 200-Tage-Schnitt und dieser steigt
- abwaerts:   Kurs unter dem 200-Tage-Schnitt und dieser fällt
- seitwaerts: alles andere
- volatil:    20-Tage-Schwankung über dem 1,5-fachen ihres Jahresmittels (hat Vorrang)
"""

from __future__ import annotations

import math

REGIMES = ("aufwaerts", "abwaerts", "seitwaerts", "volatil")


def classify(closes: list[float], trend: int = 200, slope_lag: int = 20) -> list[str | None]:
    n = len(closes)
    out: list[str | None] = [None] * n
    rets = [0.0] + [math.log(closes[i] / closes[i - 1]) for i in range(1, n)]
    vol20 = [None] * n
    for i in range(20, n):
        window = rets[i - 19:i + 1]
        m = sum(window) / 20
        vol20[i] = math.sqrt(sum((r - m) ** 2 for r in window) / 19)

    sma = [None] * n
    total = 0.0
    for i, c in enumerate(closes):
        total += c
        if i >= trend:
            total -= closes[i - trend]
        if i >= trend - 1:
            sma[i] = total / trend

    for i in range(trend + slope_lag, n):
        past_vols = [v for v in vol20[i - 251:i + 1] if v is not None] if i >= 271 else []
        if past_vols and vol20[i] > 1.5 * (sum(past_vols) / len(past_vols)):
            out[i] = "volatil"
            continue
        rising = sma[i] > sma[i - slope_lag]
        if closes[i] > sma[i] and rising:
            out[i] = "aufwaerts"
        elif closes[i] < sma[i] and not rising:
            out[i] = "abwaerts"
        else:
            out[i] = "seitwaerts"
    return out
