"""Strategie-Bausteine. Jede Strategie liefert je Kerze eine Zielposition:
1 = investiert (long), 0 = Cash, -1 = Leerverkauf (short, setzt auf fallende Kurse).

Alle Signale verwenden nur Daten bis einschließlich der aktuellen Kerze (kein Blick in die Zukunft).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import accumulate, product
from typing import Callable

from .models import Bar

RULE = "regel"  # frei zusammengesetzte Regel aus rules.py, ihr einziger Parameter ist das JSON
Signal = Callable[[list[float]], list[int]]


def _sma(values: list[float], n: int) -> list[float | None]:
    """Gleitender Durchschnitt, auf die letzte Stelle richtig gerundet.

    Eine laufende Summe aus Kommazahlen sammelt Rundungsreste, dann liegt bei gleichbleibendem Kurs der kurze
    Durchschnitt über dem langen. Deshalb wird mit ganzen Zahlen summiert: Jeder Kurs ist ein Vielfaches derselben
    Zweierpotenz, und erst die Division am Ende rundet."""
    out: list[float | None] = [None] * len(values)
    if len(values) < n:
        return out
    smallest = min(map(abs, filter(None, values)), default=1.0)
    scale = 1 << max(0, 53 - math.frexp(smallest)[1])
    sums = list(accumulate(map(int, map(float(scale).__mul__, values)), initial=0))
    unit = n * scale
    out[n - 1:] = [(end - start) / unit for start, end in zip(sums, sums[n:])]
    return out


def _rsi(values: list[float], n: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    gain = loss = 0.0
    for i in range(1, len(values)):
        change = values[i] - values[i - 1]
        g, l = max(change, 0.0), max(-change, 0.0)
        if i <= n:
            gain += g / n
            loss += l / n
            if i < n:
                continue
        else:
            gain = (gain * (n - 1) + g) / n
            loss = (loss * (n - 1) + l) / n
        out[i] = 100.0 if loss == 0 else 100 - 100 / (1 + gain / loss)
    return out


def sma_cross(fast: int, slow: int) -> Signal:
    def signal(closes: list[float]) -> list[int]:
        f, s = _sma(closes, fast), _sma(closes, slow)
        return [1 if a is not None and b is not None and a > b else 0 for a, b in zip(f, s)]
    return signal


def rsi_reversion(period: int, buy_below: float, sell_above: float) -> Signal:
    def signal(closes: list[float]) -> list[int]:
        rsi, pos, out = _rsi(closes, period), 0, []
        for r in rsi:
            if r is not None:
                if pos == 0 and r < buy_below:
                    pos = 1
                elif pos == 1 and r > sell_above:
                    pos = 0
            out.append(pos)
        return out
    return signal


def breakout(entry: int, exit_: int) -> Signal:
    def signal(closes: list[float]) -> list[int]:
        pos, out = 0, []
        for i, c in enumerate(closes):
            if i >= entry and pos == 0 and c > max(closes[i - entry:i]):
                pos = 1
            elif i >= exit_ and pos == 1 and c < min(closes[i - exit_:i]):
                pos = 0
            out.append(pos)
        return out
    return signal


def trend_filtered_rsi(period: int, buy_below: float, sell_above: float, trend: int) -> Signal:
    """RSI-Rücksetzer kaufen, aber nur über dem langfristigen Durchschnitt."""
    base = rsi_reversion(period, buy_below, sell_above)

    def signal(closes: list[float]) -> list[int]:
        sma = _sma(closes, trend)
        return [p if s is not None and c > s else 0 for p, c, s in zip(base(closes), closes, sma)]
    return signal


def short_sma_cross(fast: int, slow: int) -> Signal:
    """Short im Abwärtstrend: schneller Durchschnitt unter dem langsamen."""
    def signal(closes: list[float]) -> list[int]:
        f, s = _sma(closes, fast), _sma(closes, slow)
        return [-1 if a is not None and b is not None and a < b else 0 for a, b in zip(f, s)]
    return signal


def short_rsi(period: int, short_above: float, cover_below: float, trend: int) -> Signal:
    """Short auf Erholungen im Abwärtstrend: RSI überkauft und Kurs unter dem Trend-Durchschnitt."""
    def signal(closes: list[float]) -> list[int]:
        rsi, sma, pos, out = _rsi(closes, period), _sma(closes, trend), 0, []
        for r, c, m in zip(rsi, closes, sma):
            if r is not None and m is not None:
                if pos == 0 and r > short_above and c < m:
                    pos = -1
                elif pos == -1 and (r < cover_below or c > m):
                    pos = 0
            out.append(pos)
        return out
    return signal


MAX_SIGNAL_AGE = 1  # Kerzen seit dem Einstiegssignal, bis zu denen noch gekauft wird


def signal_age(signal: list[int], regimes: list[str | None]) -> int:
    """Wie viele Kerzen steht das heutige Signal schon ununterbrochen in der heutigen Marktlage? 0 = neu mit dieser Kerze.

    Der Backtest kauft eine Kerze nach dem Signal und lässt eine Strategie nur in ihrer Marktlage handeln. Ein Einstieg
    mitten in einem alten Signal (Neustart, neue Strategie aus dem Labor, nach Stop-Loss oder Kaufpause) ist also ungetestet."""
    age = 0
    while age + 1 < len(signal) and signal[-age - 2] == signal[-1] and regimes[-age - 2] == regimes[-1]:
        age += 1
    return age


SHORT_FAMILIES = {"short_sma_cross", "short_rsi"}


@dataclass(frozen=True)
class StrategySpec:
    family: str
    params: tuple

    @staticmethod
    def of(entry: dict) -> "StrategySpec":
        """Aus einem Eintrag im Repertoire oder einer vorgemerkten Idee."""
        return StrategySpec(entry["family"], tuple(entry["params"]))

    def _rule(self):
        from .rules import from_compact
        return from_compact(self.params[0])

    def known(self) -> bool:
        return self.family in FAMILIES or self.family == RULE

    def build(self) -> Signal:
        if self.family == RULE:
            raise ValueError("Eigene Regeln rechnen mit ganzen Kerzen, nicht nur mit Schlusskursen")
        return FAMILIES[self.family](*self.params)

    def on(self, bars: list[Bar], reihen=None) -> list[int]:
        """Signal je Kerze. So rechnen Labor, Bot und Werkzeuge, auch mit eigenen Regeln.
        reihen: gemeinsamer Zwischenspeicher (rules.Reihen), wenn viele eigene Regeln dieselben Kerzen lesen."""
        if self.family == RULE:
            from .rules import signal
            return signal(self._rule(), bars, reihen)
        return self.build()([b.close for b in bars])

    def label(self) -> str:
        """Eindeutige Kennung, auch in Trades und Repertoire. parse() macht daraus wieder die Strategie."""
        return f"{RULE}({self.params[0]})" if self.family == RULE else f"{self.family}{self.params}"

    def title(self) -> str:
        """Dasselbe zum Lesen. Eigene Regeln sind als Kennung zu lang."""
        if self.family != RULE:
            return self.label()
        from .rules import title
        return title(self._rule())

    @staticmethod
    def parse(label: str | None) -> "StrategySpec | None":
        """Umkehrung von label(). None bei allem, was keine bekannte Strategie ist (z. B. "IPO-Regeln")."""
        family, _, params = (label or "").partition("(")
        if family == RULE:
            spec = StrategySpec(RULE, (params.removesuffix(")"),))
            try:
                spec._rule()
            except ValueError:  # auch unlesbares JSON
                return None
            return spec
        try:
            numbers = tuple(float(p) if "." in p else int(p) for p in params.rstrip(")").split(",") if p.strip())
        except ValueError:
            return None
        return StrategySpec(family, numbers) if family in FAMILIES and numbers else None


def readable(label: str | None) -> str | None:
    """Kennung zum Lesen: Nur eigene Regeln bekommen einen kurzen Namen, alles andere bleibt."""
    spec = StrategySpec.parse(label) if label and label.startswith(f"{RULE}(") else None
    return spec.title() if spec else label


FAMILIES: dict[str, Callable[..., Signal]] = {
    "sma_cross": sma_cross,
    "rsi_reversion": rsi_reversion,
    "breakout": breakout,
    "trend_rsi": trend_filtered_rsi,
    "short_sma_cross": short_sma_cross,
    "short_rsi": short_rsi,
}


def candidate_grid() -> list[StrategySpec]:
    specs = [StrategySpec("sma_cross", (f, s)) for f, s in product((5, 10, 20, 50), (30, 50, 100, 200)) if f < s]
    specs += [StrategySpec("rsi_reversion", p) for p in product((2, 5, 14), (10, 20, 30), (50, 70))]
    specs += [StrategySpec("breakout", p) for p in product((20, 55, 100), (10, 20, 50)) if p[1] < p[0]]
    specs += [StrategySpec("trend_rsi", p) for p in product((2, 5), (10, 20, 30), (50, 70), (100, 200))]
    return specs


def short_grid() -> list[StrategySpec]:
    """Leerverkaufs-Kandidaten. Vorerst nicht im Labor (Entscheidung: nur Spot-Konten, kein Margin)."""
    specs = [StrategySpec("short_sma_cross", (f, s)) for f, s in product((5, 10, 20), (50, 100)) if f < s]
    specs += [StrategySpec("short_rsi", p) for p in product((2, 5), (70, 80), (30, 50), (50, 200))]
    return specs
