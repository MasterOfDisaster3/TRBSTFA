"""Stop und Ziel aus dem Chart, und die Grundregel: kein Kauf unter 2:1.

- Stop: knapp unter dem Tief der letzten zehn Tage.
- Ziel: nächster Widerstand über dem Kurs (Zwischenhoch der letzten 120 Tage mit fünf niedrigeren Hochs auf jeder Seite).
  Gibt es keinen, gilt das Doppelte des möglichen Verlusts.
- Gekauft wird nur, wenn das Ziel mindestens das Doppelte des möglichen Verlusts bringt.
- Verkauft wird am Stop oder am Ziel, nicht mehr beim ersten Verkaufssignal der Strategie.

Test auf Tageskerzen: forschung/gewinnziel. Bot und Strategielabor rechnen beide mit dieser Datei, damit der Backtest dieselben
Trades prüft, die der Bot später macht.
"""

from __future__ import annotations

from dataclasses import dataclass

MIN_RATIO = 2.0
WING, LOOKBACK, LOW_DAYS = 5, 120, 10


@dataclass(frozen=True)
class Plan:
    stop: float
    target: float
    ratio: float
    refusal: str | None = None  # Grund gegen den Kauf, None = erlaubt


def plan_trade(highs: list[float], lows: list[float], price: float, max_stop_pct: float | None = None) -> Plan | None:
    """highs und lows enden mit der Kerze des Kaufsignals. None: zu wenig Kurse oder Kurs schon unter dem Stop."""
    stop = min(lows[-LOW_DAYS:]) * 0.995
    risk = price - stop
    if len(highs) <= 2 * WING or risk < 0.01 * price:
        return None
    h = highs[-LOOKBACK:]
    tops = [h[i] for i in range(WING, len(h) - WING) if h[i] > price * 1.002 and h[i] == max(h[i - WING:i + WING + 1])]
    target = min(tops) if tops else price + MIN_RATIO * risk
    ratio = (target - price) / risk
    refusal = ("ziel_zu_nah" if ratio < MIN_RATIO - 1e-9 else
               "stop_zu_weit" if max_stop_pct is not None and risk > max_stop_pct * price else None)
    return Plan(stop, target, ratio, refusal)


class Planner:
    """Dieselbe Regel im Backtest: Aus Kaufsignalen werden Trades, die am Stop oder am Ziel enden."""

    def __init__(self, closes: list[float], highs: list[float] | None = None, lows: list[float] | None = None,
                 max_stop_pct: float | None = None, opens: list[float] | None = None):
        self.o = opens
        self.c, self.h, self.l, self.max_stop_pct = closes, highs or closes, lows or closes, max_stop_pct
        self._trades: dict[int, tuple[int, float] | None] = {}
        self.bars, self._signals, self._reihen = None, {}, None

    @classmethod
    def of(cls, bars: list, max_stop_pct: float | None = None) -> "Planner":
        planner = cls([b.close for b in bars], [b.high for b in bars], [b.low for b in bars], max_stop_pct, [b.open for b in bars])
        planner.bars = bars
        return planner

    def signal(self, spec) -> list[int]:
        """Signale einer Strategie, je Strategie nur einmal gerechnet. Eigene Regeln brauchen die ganzen Kerzen (of)."""
        if spec not in self._signals:
            if self.bars and self._reihen is None:
                from .rules import Reihen
                self._reihen = Reihen(self.bars)
            self._signals[spec] = spec.on(self.bars, self._reihen) if self.bars else spec.build()(self.c)
        return self._signals[spec]

    def forget(self, spec) -> None:
        """Für Entwürfe, die nur einmal gerechnet werden: Hunderte Signalreihen je Aktie brauchen sonst viel Speicher."""
        self._signals.pop(spec, None)

    def _trade(self, t: int) -> tuple[int, float] | None:
        """Signal am Tag t, Kauf zum Schluss von t+1. Gibt Verkaufstag und Verkaufskurs zurück."""
        if t not in self._trades:
            plan = plan_trade(self.h[max(0, t - LOOKBACK + 1):t + 1], self.l[max(0, t - LOW_DAYS + 1):t + 1], self.c[t + 1], self.max_stop_pct)
            result = None
            if plan and not plan.refusal:
                result = (len(self.c) + 1, 0.0)  # läuft am Ende der Daten noch
                for d in range(t + 2, len(self.c)):
                    if self.l[d] <= plan.stop:  # beide am selben Tag berührt: der Stop zählt
                        result = (d, min(plan.stop, self.o[d]) if self.o else plan.stop)  # Kurslücke: erster Kurs danach
                        break
                    if self.h[d] >= plan.target:
                        result = (d, max(plan.target, self.o[d]) if self.o else plan.target)
                        break
            self._trades[t] = result
        return self._trades[t]

    def positions(self, signal: list[int]) -> tuple[list[int], dict[int, float]]:
        """Zielpositionen und Verkaufskurse für backtest.run. Nur ein neues Signal zählt, nicht ein altes."""
        out, fills, t = [0] * len(signal), {}, 1
        while t < len(signal) - 1:
            trade = self._trade(t) if signal[t] == 1 and signal[t - 1] != 1 else None
            if trade is None:
                t += 1
                continue
            sold, price = trade
            for i in range(t, min(sold - 1, len(out))):
                out[i] = 1
            if sold < len(out):
                fills[sold] = price
            t = max(sold, t + 1)
        return out, fills
