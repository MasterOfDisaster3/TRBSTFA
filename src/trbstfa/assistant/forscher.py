"""Welche KI forscht? Das entscheidet nicht der Eindruck ihrer Berichte, sondern was ihre Strategien auf Aktien taugen, die keine von ihnen
kannte (gegenprobe.py).

Zuerst bekommt jede gleich viele Runden. Danach forscht meist die bessere. Je unsicherer der Abstand, desto öfter kommt auch die andere
dran, sonst bliebe ein Glückstreffer am Anfang für immer vorn (Thompson-Sampling).

Eine Strategie zählt umso mehr, je mehr Trades sie hat. Sonst läge vorn, wer die seltensten Regeln baut: Die streuen am stärksten.
"""

from __future__ import annotations

import random
from collections import Counter
from math import sqrt
from pathlib import Path

from ..ideas import chat_ideas
from ..strategies import StrategySpec
from ..werkstatt import MIN_TRADES
from . import memory
from . import versuchsbuch as buch
from .anbieter import KINDS, Anbieter
from .home import Home

MIN_RUNDEN = 3
# Bevor etwas gemessen ist: so gut wie Zufall (minus Kosten), auf diese Prozentpunkte genau.
ANFANG, ANFANG_FEHLER = -0.2, 0.3
JE_TRADE, ECHT = 8.0, 0.3  # so weit streuen einzelne Trades bei Stop und Ziel des Bots, und so weit Strategien untereinander, auch ohne Zufall


def kandidaten(anbieter: Anbieter) -> list[str]:
    """Alle bereiten Abos, je Abo eines. Bezahlte und lokale Modelle nur, wenn es kein Abo gibt: Die einen kosten je Runde, die anderen
    sind für diese Aufgabe zu klein."""
    bereit = [i for i, _ in anbieter.bereit()]
    abos = [i for i in bereit if i in ("claude", "codex", "chatgpt") and not (i == "chatgpt" and "codex" in bereit)]
    return abos or bereit[:1]


def ergebnisse(home: Home) -> dict[str, list[tuple[float, int]]]:
    """Je KI (Vorsprung, Trades) ihrer Strategien auf den neuen Aktien. Jede Strategie zählt einmal, und zwar für die, die sie zuerst hatte:
    Wer eine fremde Idee nachrechnet, soll weder ihren Ruhm noch ihren Verlust bekommen."""
    werte: dict[str, dict[str, tuple[float, int]]] = {}
    zuerst: dict[str, str] = {}

    def dazu(ki: str | None, kennung: str, neu: dict | None) -> None:
        ki = ki or ""  # ohne Angabe: vom Anwender im Gespräch oder aus der Zeit vor dem Vergleich
        if zuerst.setdefault(kennung, ki) == ki and ki and neu and neu.get("trades", 0) >= MIN_TRADES:
            werte.setdefault(ki, {})[kennung] = neu["vorsprung_je_trade_pct"], neu["trades"]
    for v in buch.alle(home.versuche):
        if v["art"] == buch.STRATEGIE:
            dazu(v.get("ki"), buch.kennung(v["zahlen"].get("strategie"), v.get("marktlage")), v["zahlen"].get("gegenprobe"))
    for i in chat_ideas(home.ideas, zurueckgezogene=True):
        dazu(i.get("ki"), buch.kennung(StrategySpec.of(i).label(), i.get("marktlage")), i.get("gegenprobe"))
    return {ki: list(w.values()) for ki, w in werte.items()}


def schaetzen(werte: list[tuple[float, int]], anfang: bool = True) -> tuple[float, float]:
    """(mittlerer Vorsprung, Standardfehler), jede Strategie nach ihrer Genauigkeit gewichtet. anfang: samt der Annahme vor der ersten Messung."""
    gewichtet = [(x, 1 / (ECHT ** 2 + JE_TRADE ** 2 / trades)) for x, trades in werte] + ([(ANFANG, ANFANG_FEHLER ** -2)] if anfang else [])
    summe = sum(g for _, g in gewichtet)
    return sum(x * g for x, g in gewichtet) / summe, 1 / sqrt(summe)


def runden(log: Path) -> Counter:
    return Counter(r["ki"] for r in memory.reports(log) if r.get("auftrag") == "forschen" and r.get("ki") and not r.get("fehler"))


def waehlen(home: Home, unter: list[str], zufall: random.Random | None = None) -> str:
    if len(unter) < 2:
        return unter[0] if unter else ""
    bisher, werte, zufall = runden(home.thinker_log), ergebnisse(home), zufall or random.Random()
    wenigste = min(unter, key=lambda i: bisher[i])
    if bisher[wenigste] < MIN_RUNDEN:
        return wenigste

    return max(unter, key=lambda i: zufall.gauss(*schaetzen(werte.get(i, []))))


def vergleich(home: Home) -> list[dict]:
    """Zum Anzeigen, die mit den meisten Runden zuerst. Vermutungen stehen nur dabei, gewählt wird nach den Strategien: Wer nach einer
    schwachen Messung aufhört, hat gut gearbeitet, aber noch nichts zu handeln."""
    bisher, werte = runden(home.thinker_log), ergebnisse(home)
    gemessen = Counter(v["ki"] for v in buch.alle(home.versuche) if v["art"] == buch.BEDINGUNG and v.get("ki"))
    return [{"ki": KINDS[i].name if i in KINDS else i, "runden": bisher[i], "vermutungen": gemessen[i], "strategien": len(werte.get(i, [])),
             **dict(zip(("vorsprung_je_trade_pct", "unsicher_pct"),
                        (round(x, 2) for x in schaetzen(werte[i], anfang=False)) if werte.get(i) else (None, None)))}
            for i in sorted({*bisher, *werte, *gemessen}, key=lambda i: -bisher[i])]
