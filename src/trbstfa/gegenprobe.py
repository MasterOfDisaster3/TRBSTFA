"""Gegenprobe: Trägt, was auf den Aktien der Werkstatt auffiel, auch auf Aktien, die beim Entwickeln niemand angesehen hat?

Mit 35 Aktien und wenigen Jahren findet jeder Suchende irgendwann etwas, das nur dort stimmt. Hier zählen andere Aktien und mehr Jahre,
gerechnet mit demselben Maßstab. Auch hier bleiben die Jahre ab GRENZE verdeckt.

Die Kurse liegen privat in data/gegenprobe, je Aktie eine CSV wie in der Werkstatt. ab.json nennt je Aktie den ersten Tag, der zählt, etwa seit
sie im Index ist. Alles davor ist nur Vorlauf, sonst steckten im Maßstab die späteren Gewinner. Fehlt der Ordner, entfällt die Gegenprobe.
Anlegen: forschung/gegenprobe/bauen.py.
"""

from __future__ import annotations

import json
from bisect import bisect_left
from collections.abc import Iterable
from pathlib import Path

from .data import load_csv
from .fees import FeeModel
from .lab import WARMUP
from .models import Bar
from .werkstatt import GRENZE, MIN_TAGE, MIN_TRADES, SIGNIFIKANT, Abschnitt, Ergebnis, Markt, Werkstatt, _quartal, beleg

ORDNER, AB = "gegenprobe", "ab.json"
MIN_AKTIEN = 50


class Gegenprobe(Werkstatt):
    def __init__(self, kurse: dict[str, list[Bar]], ab: dict[str, str] | None = None, max_stop: float | None = None, fees: FeeModel | None = None):
        kurse = {s: [b for b in bars if b.time < GRENZE] for s, bars in kurse.items()}
        self.start = {s: max(WARMUP, bisect_left(bars, (ab or {}).get(s, ""), key=lambda b: b.time.date().isoformat())) for s, bars in kurse.items()}
        kurse = {s: bars for s, bars in kurse.items() if len(bars) >= self.start[s] + MIN_TAGE}
        super().__init__(kurse, max_stop, fees, umfeld={s: bars[self.start[s]:] for s, bars in kurse.items()})

    def __len__(self) -> int:
        return len(self.kurse)

    def _abschnitt(self, symbol: str, pruefen: bool) -> Abschnitt | None:
        if pruefen:
            raise ValueError("Die Gegenprobe kennt nur die Jahre vor der Schlussprüfung")
        if (symbol, False) not in self._abschnitte:
            bars = self.kurse[symbol]
            self._abschnitte[symbol, False] = Abschnitt(symbol, bars, self.start[symbol], self.max_stop, self.fees,
                                                        self.markt.verlauf(bars, self.umfeld[symbol]))
        return self._abschnitte[symbol, False]

    def schadet(self, e: Ergebnis) -> bool:
        """Verliert die Strategie deutlich mehr als die Kosten? Dann ist sie schlechter als ein Kauf an einem beliebigen Tag."""
        if len(e.trades) < MIN_TRADES:
            return False
        vorher, p = beleg([(_quartal(t.tag), t.vorsprung + self.kosten()) for t in e.trades], e.vergleich)
        return p is not None and vorher < 0 and p > 0.99


def laden(ordner: Path, ausser: Iterable[str], max_stop: float | None = None) -> Gegenprobe | None:
    """None, wenn zu wenige Kurse da sind. ausser: Aktien, auf denen entwickelt wird."""
    if not ordner.is_dir():
        return None
    ausser, kurse = set(ausser), {}
    for datei in sorted(ordner.glob("*.csv")):
        if datei.stem not in ausser:
            kurse[datei.stem] = load_csv(datei)
    ab = json.loads((ordner / AB).read_text(encoding="utf-8")) if (ordner / AB).exists() else {}
    g = Gegenprobe(kurse, ab, max_stop)
    return g if len(g) >= MIN_AKTIEN else None


def urteil(hier: str, vorsprung: float, p: float | None, neu: float, neu_p: float | None, aktien: int, versuche: int, mindestens: float = 0.0) -> str:
    """Das Urteil der Werkstatt, ergänzt um das der neuen Aktien. mindestens: So viel Vorsprung braucht es, etwa die Kosten."""
    if neu_p is None:
        return hier
    if vorsprung > mindestens and p is not None and p <= SIGNIFIKANT:
        return f"hält auch auf {aktien} neuen Aktien" if neu > mindestens and neu_p <= SIGNIFIKANT else f"auf {aktien} neuen Aktien nicht bestätigt"
    if neu > mindestens and neu_p <= SIGNIFIKANT / max(versuche, 1):
        return f"{hier}, auf {aktien} neuen Aktien aber deutlich besser als der Markt"
    return hier
