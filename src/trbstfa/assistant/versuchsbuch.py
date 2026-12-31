"""Versuchsbuch des Denkers: jede geprüfte Vermutung und Strategie mit Ergebnis und Lehre, auch die gescheiterten.

Damit probiert er nichts zweimal, und jedes neue Ergebnis wird an der Zahl der Versuche gemessen: Wer hundert Varianten rechnet, findet
zufällig eine gute. Liegt privat neben dem state-Ordner und wird nur angehängt.
"""

from __future__ import annotations

import hashlib
import re
import textwrap
import uuid
from collections.abc import Iterable
from pathlib import Path

from . import memory

BEDINGUNG, STRATEGIE, PRUEFUNG = "bedingung", "strategie", "schlusspruefung"
MAX_LEHRE, MAX_EINFACH = 400, 200
# Der einfache Satz ist für den Menschen in der App. Was hier vorkommt, versteht er ohne Vorwissen nicht.
FACHWORT = re.compile(r"\b(zufall_p|p\s*[=<>≤]?\s*0[.,]\d+|gegenprobe|kontroll\w*|rsi|macd|atr|sma|signifikan\w*|volatil\w*)", re.IGNORECASE)
LEHREN = 6  # so viele der neuesten stehen am Anfang jedes Gesprächs
MASSSTAB = "markt"  # Vorsprung gegen den Markt in denselben Tagen. Einträge ohne diese Angabe (bis 29.12.2026) verglichen mit der Aktie selbst.
# Stand der eigenen Forschung (docs/ERKENNTNISSE.md und forschung/), damit niemand dieselben Sackgassen noch einmal abläuft.
BEKANNT = (
    "Käufe auf Kerzen von 5 Minuten bis 1 Stunde und bekannte Strategien (Turtles, O'Neil, Minervini, Buffett, Fondsdepots, Kalender, Stops): bei US-Aktien kein belastbarer Vorteil.",
    "Boden und Bruch von Trendkanälen auf Tageskerzen: nicht besser als beliebige Tage.",
    "Ein Ziel vom Doppelten des Stops macht allein keinen Gewinn, die Trefferquote sinkt auf das Niveau von Zufallskäufen.",
    "Ausbrüche auf neue Hochs waren auf Tageskerzen in allen Marktlagen am schwächsten, Trendfolge mit Durchschnitten seitwärts klar negativ.",
    "Rücksetzer mit kurzem RSI (2 bis 5 Tage) schnitten noch am besten ab, vor allem im Aufwärtstrend. Belegt ist der Vorteil nicht.",
    "Keine getestete Regel schlug einfaches Halten aller Indexaktien (rund 12 % im Jahr).",
    "26 bekannte Lagen (RSI, Hochs und Tiefs, Kurslücken, Bollinger, MACD, Ichimoku, Fibonacci, Kreuzungen, Volumen, Panik) auf 35 Aktien, 2017 bis 2023: "
    "Mit Ziel im doppelten Abstand des Stops ist keine belegt, weitere Stops machen es schlechter.",
    "Kauf nach Kursverlusten (5 % Minus in drei Tagen, RSI 2 unter 10 mit und ohne hohen Umsatz, 20 % unter dem Hoch mit Wende, Wochenverlust nach starkem Halbjahr, "
    "Verlust am Freitag): auf 301 bis 585 neuen Aktien nicht belegt, nach Kosten -0,7 bis +0,4 % gegen den Markt, auch bei 20 oder 60 Tagen Haltedauer. Was wie eine "
    "Erholung aussieht, ist meist die des ganzen Markts oder kommt aus 2008/09 und 2020.",
    "Jahreswechsel: Große Aktien über 30 % unter dem Jahreshoch erholen sich in den ersten fünf Handelstagen um Neujahr rund 1 % besser als an anderen "
    "Monatsenden, belegt ab 1927 und auf 301 anderen Aktien. Als Handelsregel (10 oder 20 Tage mit Stop) ab 2024 durchgefallen, diese Jahre sind verbraucht.",
    "Branchen, die nach einem starken Halbjahr pausieren: von 1946 bis 2002 nach 20 Tagen +0,53 % vor dem Markt, von 2003 bis 2023 nur noch +0,08 % (p 0,40). Was "
    "in den alten Jahren auffällt, ist ein Hinweis und braucht die Jahre ab 2003 als Bestätigung.",
    "Firmendaten bei großen US-Aktien: Ranglisten und Körbe aus Quartalszahlen, Käufe von Vorständen, Pflichtmeldungen (8-K), geänderte Berichtstexte, "
    "Kauf vor dem Quartalsbericht oder nach starken Zahlen: nichts belegt. Trendregeln für Fonds senken den Rückgang, aber auch die Rendite.",
    "153 veröffentlichte Signale in 14 Ländern, starke kleine Firmen in Europa, Aktien mit Leerverkäufern meiden, Führungskräften in Schweden nachkaufen, einen "
    "Monat vor der Dividende kaufen: nach Kosten nichts belegt. Am besten waren kleine Firmen, +3,1 % im Jahr mit 270 Aktien, aber -4,1 % mit den 20 stärksten. "
    "In Australien und Kanada nicht belegt (+0,6 %), diese Kurse sind verbraucht.",
    "Kurssturz ohne Pflichtmeldung und Rücksetzer nach guten Quartalszahlen: auf 200 Aktien auffällig, auf 532 anderen nicht bestätigt. Auch Inhalt der Meldung, "
    "volle Berichtstage und Vergleich mit Wettbewerbern (35 Vermutungen) brachten nichts. Nicht mit anderen Schwellen wiederholen.",
    "Rangliste aller Indexaktien aus 43 Kurskennzahlen (Renditen, Schwankung, Beta, Marktbreite, VIX): kein Vorteil. Nach Sprungtagen mit hohem Umsatz wird es unruhiger, eine Richtung gibt es nicht.",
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


def lehre(path: Path, versuch: str, text: str = "", einfach: str = "") -> dict:
    """text: für die nächste Idee der KI, einfach: derselbe Gedanke für den Menschen. Was fehlt, bleibt, wie es war."""
    schon = next((v for v in alle(path) if v["id"] == versuch), None)
    if not schon:
        raise ValueError(f"Den Versuch {versuch} gibt es nicht. Die Kennungen stehen in versuchsbuch")
    text, einfach = (" ".join(str(neu or alt).split()) for neu, alt in ((text, schon["lehre"]), (einfach, schon["einfach"])))
    if not text or len(text) > MAX_LEHRE:
        raise ValueError(f"Die Lehre zu {versuch} braucht 1 bis {MAX_LEHRE} Zeichen, das sind {len(text)}")
    if len(einfach) > MAX_EINFACH:
        raise ValueError(f"Der einfache Satz zu {versuch} darf höchstens {MAX_EINFACH} Zeichen haben, das sind {len(einfach)}")
    _verstaendlich(versuch, einfach)
    return memory.append(path, {"lehre_zu": versuch, "text": text, "einfach": einfach})


def _verstaendlich(versuch: str, satz: str) -> None:
    if wort := FACHWORT.search(satz):
        raise ValueError(f"Der einfache Satz zu {versuch} soll ohne Vorwissen verständlich sein, also ohne „{wort[0]}“")


def nachpruefen(path: Path, versuch: str, bestanden: bool, text: str) -> dict:
    """Ergebnis einer späteren Prüfung mit festem Plan (forschung/), an Aktien oder Jahren, die der Versuch nicht kannte. text: ein einfacher Satz.
    Absichtlich kein Werkzeug der KI: Wer eine Idee hatte, stellt ihr nicht selbst das Zeugnis aus."""
    if not any(v["id"] == versuch for v in alle(path)):
        raise ValueError(f"Den Versuch {versuch} gibt es nicht")
    _verstaendlich(versuch, text)
    return memory.append(path, {"nachpruefung_zu": versuch, "bestanden": bool(bestanden), "text": " ".join(text.split())})


def ohne_lehre(path: Path) -> list[dict]:
    """Versuche, bei denen der Mensch noch nicht lesen kann, was daraus gelernt wurde, neueste zuerst."""
    return [v for v in reversed(alle(path)) if not v["einfach"]]


def alle(path: Path) -> list[dict]:
    """Alle Versuche, älteste zuerst, je mit der zuletzt festgehaltenen Lehre und Nachprüfung."""
    versuche: dict[str, dict] = {}
    for row in memory.rows(path):
        if "art" in row and "id" in row:
            versuche[row["id"]] = {**row, "lehre": "", "einfach": "", "nachpruefung": None}
        elif row.get("lehre_zu") in versuche:
            versuche[row["lehre_zu"]] |= {"lehre": row["text"], "einfach": row.get("einfach", "")}
        elif row.get("nachpruefung_zu") in versuche:
            versuche[row["nachpruefung_zu"]]["nachpruefung"] = {"bestanden": row["bestanden"], "text": row["text"]}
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
