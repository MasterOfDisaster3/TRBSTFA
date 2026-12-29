"""Versuchsbuch des Denkers: jede geprüfte Vermutung und Strategie mit Ergebnis und Lehre, auch die gescheiterten.

Damit probiert er nichts zweimal, und jedes neue Ergebnis wird an der Zahl der Versuche gemessen: Wer hundert Varianten rechnet, findet
zufällig eine gute. Liegt privat neben dem state-Ordner und wird nur angehängt.
"""

from __future__ import annotations

import hashlib
import textwrap
import uuid
from collections.abc import Iterable
from pathlib import Path

from . import memory

BEDINGUNG, STRATEGIE, PRUEFUNG = "bedingung", "strategie", "schlusspruefung"
MAX_LEHRE = 400
LEHREN = 6  # so viele der neuesten stehen am Anfang jedes Gesprächs
MASSSTAB = "markt"  # Vorsprung gegen den Markt in denselben Tagen. Einträge ohne diese Angabe (bis 29.12.2026) verglichen mit der Aktie selbst.
# Stand der eigenen Forschung (docs/ERKENNTNISSE.md und forschung/), damit niemand dieselben Sackgassen noch einmal abläuft.
BEKANNT = (
    "Käufe auf 5-Minuten-, 15-Minuten- und Stundenkerzen: 1.668 Varianten, keine verdient nach Kosten Geld.",
    "Boden und Bruch von Trendkanälen auf Tageskerzen: nicht besser als beliebige Tage.",
    "Ein Ziel vom Doppelten des Stops macht allein keinen Gewinn, die Trefferquote sinkt auf das Niveau von Zufallskäufen.",
    "Ausbrüche auf neue Hochs waren auf Tageskerzen in allen Marktlagen am schwächsten, Trendfolge mit Durchschnitten seitwärts klar negativ.",
    "Rücksetzer mit kurzem RSI (2 bis 5 Tage) schnitten noch am besten ab, vor allem im Aufwärtstrend. Belegt ist der Vorteil nicht.",
    "Keine getestete Regel schlug einfaches Halten aller Indexaktien (rund 12 % im Jahr).",
    "26 bekannte Lagen (RSI, neue Hochs und Tiefs, Kurslücken, Bollinger, MACD, Ichimoku, Fibonacci, Kreuzungen, Volumen, Panik) mit je vier Stops "
    "auf 35 Aktien, 2017 bis 2023: Mit Ziel im doppelten Abstand des Stops ist keine belegt. Weitere Stops machen es schlechter.",
    "Kauf nach Kursverlusten (5 % Minus in drei Tagen, RSI 2 unter 10 in volatiler Lage mit und ohne hohen Umsatz, 20 % unter dem Hoch mit Wende, "
    "Wochenverlust nach starkem Halbjahr): auf 301 bis 585 neuen Aktien nicht belegt, nach Kosten -0,7 bis +0,4 % gegen den Markt. Auch 20 oder 60 Tage zu halten hilft nicht. Was wie "
    "eine Erholung der Aktie aussieht, ist meist die des ganzen Markts, kommt aus den Krisen 2008/09 und 2020 oder von Aktien, die heute noch im Index sind.",
    "Jahreswechsel: Große Aktien über 30 % unter dem Jahreshoch erholen sich in den ersten fünf Handelstagen um Neujahr rund 1 % besser als an anderen "
    "Monatsenden, belegt ab 1927 und auf 301 anderen Aktien. Als Handelsregel (10 oder 20 Tage mit Stop) ab 2024 durchgefallen, diese Jahre sind verbraucht.",
    "Firmendaten bei großen US-Aktien: Ranglisten und Körbe aus Quartalszahlen, Käufe von Vorständen, Pflichtmeldungen (8-K), geänderte Berichtstexte, "
    "Kauf vor dem Quartalsbericht oder nach starken Zahlen: nichts belegt. Trendregeln für Fonds senken den Rückgang, aber auch die Rendite.",
    "Rangliste aller Indexaktien aus 43 Kurskennzahlen (Renditen über 5 Tage bis 12 Monate, Schwankung, Beta, größter Tagesgewinn, Marktbreite, VIX): "
    "kein Vorteil. Nach Sprungtagen mit hohem Umsatz wird es unruhiger, eine Richtung gibt es nicht.",
    "Regeln bekannter Trader mit ihrem eigenen Ausstieg (S&P 500, 2005 bis 2023): Keine schlägt das Halten derselben Aktien. Was nur Tage hält, verliert belegt "
    "(Turtles, Raschke, Connors, Kullamägi). Clenow, Minervinis Trendvorlage, O'Neil, Weinstein und Wilcox lagen bis 2014 leicht vorn, danach nicht mehr.",
    "Nachkaufen, was sechs bekannte Investoren (Buffett, Ackman, Einhorn, Loeb, Mandel, Paulson) in Quartalsberichten melden, 2013 bis 2023: kein Vorteil "
    "gegenüber dem S&P 500, auch nicht bei neuen Käufen oder der jeweils größten Position. Ebenso wenig hilft es, den zuletzt besten von 3.497 Verwaltern zu folgen.",
    "13 bekannte Fondsdepots (All Weather, Permanent Portfolio, Faber, Antonacci, Keller, dreifach gehebelt), jedes erst ab seinem Erscheinen gerechnet: zusammen kein "
    "Vorteil gegenüber dem S&P 500. Rückrechnungen aus dem Internet zählen erst ab dem Tag, an dem sie erschienen.",
    "Belegt ist nur Unruhe: Der nächste Berichtstag liegt meist 364 Tage nach dem vom Vorjahr. Kurz davor ist der Verlust am Stop im Schnitt 14 % größer "
    "als geplant, sonst 7 %.",
    "Kauf und Verkauf zusammen kosten rund 0,3 %. Ein Vorsprung darunter ist keiner.",
)


def kennung(*teile: object) -> str:
    return hashlib.sha256("|".join(str(t) for t in teile).encode()).hexdigest()[:10]


def eintragen(path: Path, art: str, vermutung: str, was: str, kennungen: Iterable[str], urteil: str, zahlen: dict, lage: str | None = None,
              ki: str = "") -> dict:
    return memory.append(path, {"id": uuid.uuid4().hex[:6], "art": art, "vermutung": textwrap.shorten(str(vermutung), 500, placeholder=" …"), "was": was,
                                "massstab": MASSSTAB,
                                "kennungen": sorted(set(kennungen)), "urteil": urteil, "zahlen": zahlen, **({"marktlage": lage} if lage else {}), **({"ki": ki} if ki else {})})


def lehre(path: Path, versuch: str, text: str) -> dict:
    text = " ".join(str(text).split())
    if not text or len(text) > MAX_LEHRE:
        raise ValueError(f"Die Lehre braucht 1 bis {MAX_LEHRE} Zeichen, das sind {len(text)}")
    if not any(v["id"] == versuch for v in alle(path)):
        raise ValueError(f"Den Versuch {versuch} gibt es nicht. Die Kennungen stehen in versuchsbuch")
    return memory.append(path, {"lehre_zu": versuch, "text": text})


def alle(path: Path) -> list[dict]:
    """Alle Versuche, älteste zuerst, je mit der zuletzt festgehaltenen Lehre."""
    versuche: dict[str, dict] = {}
    for row in memory.rows(path):
        if "art" in row and "id" in row:
            versuche[row["id"]] = {**row, "lehre": ""}
        elif row.get("lehre_zu") in versuche:
            versuche[row["lehre_zu"]]["lehre"] = row["text"]
    return list(versuche.values())


def veraltet(versuch: dict) -> bool:
    return versuch.get("massstab") != MASSSTAB


def anzahl(path: Path, neu: Iterable[str] = ()) -> int:
    """Wie viele verschiedene Vermutungen und Varianten schon gerechnet wurden, samt den neuen."""
    return len({k for v in alle(path) if v["art"] != PRUEFUNG for k in v["kennungen"]} | set(neu))


def pruefungen(path: Path) -> list[dict]:
    return [v for v in alle(path) if v["art"] == PRUEFUNG]


def kurz(path: Path, lehren: int = LEHREN) -> str:
    """Für den Anfang jedes Gesprächs und Rundgangs."""
    eintraege = alle(path)
    if not eintraege:
        return ""
    bestanden = sum(bool(v["zahlen"].get("bestanden")) for v in eintraege if v["art"] == PRUEFUNG)
    kopf = (f"Mein Versuchsbuch: {anzahl(path)} Vermutungen und Varianten gerechnet, Schlussprüfung bei {len(pruefungen(path))}, "
            f"bestanden {bestanden} (Einzelheiten: versuchsbuch).")
    letzte = [f"- {v['time'][:10]}: {v['lehre']}" for v in eintraege if v["lehre"]][-lehren:]
    return "\n".join([kopf, *(["Zuletzt gelernt:"] + letzte if letzte else [])])
