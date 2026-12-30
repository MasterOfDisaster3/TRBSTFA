"""Glücksgrenze: Gehandelt wird nur, was bei höchstens einem Viertel auch bloß Glück gewesen sein kann (Vorgabe des Anwenders).

Gerechnet wird mit dem Maßstab der Werkstatt: alle Trades der Strategie in ihrer Marktlage vor 2024, nach Kosten, gegen den Markt in denselben
Tagen und gegen den üblichen Lauf der Aktie. Die Zahl gilt für eine einzelne Strategie. Wer Hunderte durchprobiert, findet auch durch Glück einige
unter der Grenze. Sie sortiert deshalb nur aus, was schon früher nichts taugte, und beweist nichts. „Bewährt“ bleibt Sache von lernen.py.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import testbetrieb
from .paths import data_dir
from .strategies import StrategySpec
from .study import STUDY_UNIVERSE
from .werkstatt import GRENZE, MAX_GLUECK, MIN_TRADES, Werkstatt, laden

KEINE_AKTIEN = {"SPY", "QQQ", "IWM", "GLD", "TLT"}
AKTIEN = tuple(s for s in dict.fromkeys([*STUDY_UNIVERSE, *testbetrieb.AKTIEN]) if s not in KEINE_AKTIEN)  # fest, damit dieselbe Strategie dieselbe Zahl behält


class Glueck:
    """p(Strategie, Marktlage). Die Kurse vor 2024 ändern sich nicht, darum merkt sich data/glueck.json jede Zahl."""

    def __init__(self, state: Path | str, holen, max_stop: float):
        self.ordner, self.holen, self.max_stop = data_dir(state), holen, max_stop
        self.datei, self._werkstatt, self._neu = self.ordner / "glueck.json", None, False
        self.art = [GRENZE.year, max_stop, *AKTIEN]
        try:
            alt = json.loads(self.datei.read_text(encoding="utf-8"))
            self.zahlen = alt["zahlen"] if alt["art"] == self.art else {}
        except (OSError, ValueError, KeyError, TypeError):
            self.zahlen = {}

    def bereit(self) -> bool:
        """Ohne die alten Kurse lässt sich nichts sagen. Dann kommt nichts Neues dazu, und morgen gibt es den nächsten Versuch."""
        if self._werkstatt is None:
            kurse, _ = laden(self.ordner / "werkstatt", AKTIEN, self.holen)
            w = Werkstatt(kurse, self.max_stop) if len(kurse) >= len(AKTIEN) * 0.8 else None
            try:
                self._werkstatt = w if w and w.abschnitte() else False
            except ValueError:
                self._werkstatt = False
        return bool(self._werkstatt)

    def p(self, spec: StrategySpec, lage: str) -> float | None:
        """None: zu wenige Trades für ein Urteil, oder die Kurse fehlen (bereit)."""
        key = testbetrieb.key_of(spec.label(), lage)
        if key not in self.zahlen:
            if not self.bereit():
                return None
            e = self._werkstatt.bewerten(spec, lage)
            self.zahlen[key], self._neu = round(e.p, 3) if e.p is not None and len(e.trades) >= MIN_TRADES else None, True
        return self.zahlen[key]

    def grund(self, spec: StrategySpec, lage: str) -> str | None:
        """Warum die Strategie nicht gehandelt wird, sonst None. Auch None, wenn sich mangels Kursen nichts sagen lässt."""
        p = self.p(spec, lage)
        if testbetrieb.key_of(spec.label(), lage) not in self.zahlen:
            return None
        return None if erlaubt(p) else text(p)

    def sichern(self) -> None:
        if self._neu:
            self.ordner.mkdir(parents=True, exist_ok=True)
            neu = self.datei.with_suffix(".tmp")
            neu.write_text(json.dumps({"art": self.art, "zahlen": self.zahlen}, ensure_ascii=False), encoding="utf-8")
            neu.replace(self.datei)
            self._neu = False


def erlaubt(p: float | None) -> bool:
    return p is not None and p <= MAX_GLUECK


def text(p: float | None) -> str:
    if p is None:
        return "Früher zu selten gekauft, um Können von Glück zu unterscheiden"
    return f"Früheres Ergebnis zu {p * 100:.0f} % auch durch Glück möglich, erlaubt sind höchstens {MAX_GLUECK * 100:.0f} %"
