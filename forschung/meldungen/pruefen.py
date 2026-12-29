"""Prüfung nach PRUEFPLAN.md: python pruefen.py ORDNER [ERGEBNIS.json]. ORDNER wie in bauen.py, gerechnet wird auf kurse-neu.

Braucht pandas, duckdb und numpy."""

from __future__ import annotations

import csv
import gzip
import importlib.util
import json
import sys
import tempfile
from bisect import bisect_left, insort
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import fmean
from urllib.parse import unquote

from trbstfa import gegenprobe, rules, werkstatt
from trbstfa.models import Bar

UMSATZ, FENSTER = 10_000_000, 60  # Dollar am Tag, Median so vieler Handelstage bis zum Vortag
KOSTEN, BELEGT = 0.34, 0.025      # % für Kauf und Verkauf, p-Grenze bei zwei Prüfungen
KRISEN = (2008, 2009, 2020)
OFFEN, ZU = "genug Umsatz", "zu wenig Umsatz"


def v(groesse: str, vergleich: str, rechts: float, **parameter) -> dict:
    return {"links": {"groesse": groesse, **parameter}, "vergleich": vergleich, "rechts": rechts}


STURZ, NEU = v("gegen_markt_pct", "<=", -5, n=1), v("tage_seit_meldung", "<=", 1)
STILL = [v("tage_seit_meldung", ">", 3), v("tage_seit_bericht", ">", 3)]
RUHIG = [v("markt_veraenderung_pct", ">", -1.5, n=1), v("markt_veraenderung_pct", ">", -5, n=20)]
ZEHN_TAGE, RUECKSETZER = v("tage_seit_bericht", "=", 10), v("gegen_markt_pct", "<=", -3, n=9)
LAGEN = {  # Name: (Haltedauer, Bedingung, Kontrolle)
    "Sturz ohne Meldung": (5, {"alle": [STURZ, *STILL]}, {"alle": [STURZ, NEU]}),
    "Rücksetzer nach guten Zahlen": (20, {"alle": [ZEHN_TAGE, v("gegen_markt_pct", ">=", 4, n=2, vor=9), RUECKSETZER]},
                                     {"alle": [ZEHN_TAGE, v("gegen_markt_pct", "<=", 0, n=2, vor=9), RUECKSETZER]}),
    "Sturz ohne Meldung bei ruhigem Markt (Nebenrechnung)": (5, {"alle": [STURZ, *STILL, *RUHIG]}, {"alle": [STURZ, NEU, *RUHIG]}),
}


class Markt(werkstatt.Markt):
    """Mittel der Firmen mit genug Umsatz am Vortag, je Aktie ohne sie selbst."""

    def __init__(self, kurse: dict[str, list[Bar]], offen: dict[str, set[date]]):
        self.summe, self.zahl = defaultdict(float), defaultdict(int)
        for s, bars in kurse.items():
            for tag, r in self._zaehlt(bars, offen[s]):
                self.summe[tag] += r
                self.zahl[tag] += 1
        self.tage = sorted(self.zahl)
        self.kurse, self._breite, self.meldungen, self.branchen, self.offen = kurse, {}, {}, None, offen

    @staticmethod
    def _zaehlt(bars: list[Bar], offen: set[date]) -> list[tuple[date, float]]:
        return [(tag, r) for tag, r in werkstatt._renditen(bars) if tag in offen]

    def fuer(self, symbol: str) -> list[float]:
        eigen, stand, out, i = dict(self._zaehlt(self.kurse[symbol], self.offen[symbol])), 1.0, [], 0
        for b in self.kurse[symbol]:
            while i < len(self.tage) and self.tage[i] <= b.time.date():
                d = self.tage[i]
                zahl = self.zahl[d] - (d in eigen)
                stand *= 1 + ((self.summe[d] - eigen.get(d, 0.0)) / zahl if zahl else 0.0)
                i += 1
            out.append(stand)
        return out


class Neu(gegenprobe.Gegenprobe):
    """Wie die Gegenprobe, aber Fälle, üblicher Abstand und Markt zählen nur an Tagen mit genug Umsatz."""

    def __init__(self, kurse: dict[str, list[Bar]], offen: dict[str, set[date]], meldungen: dict, max_stop: float | None = None):
        super().__init__(kurse, max_stop=max_stop)
        self.markt = Markt(self.kurse, offen)
        self.markt.meldungen = meldungen

    def _abschnitt(self, symbol: str, pruefen: bool):
        if pruefen:
            raise ValueError("Die Jahre ab 2024 bleiben zu")
        if (symbol, False) not in self._abschnitte:
            bars = self.kurse[symbol]
            a = werkstatt.Abschnitt(symbol, bars, self.start[symbol], self.max_stop, self.fees, self.markt.fuer(symbol), self.markt)
            a.lagen = [OFFEN if b.time.date() in self.markt.offen[symbol] else ZU for b in bars]  # die Marktlage spielt hier keine Rolle
            self._abschnitte[symbol, False] = a
        return self._abschnitte[symbol, False]


def genug_umsatz(tage: list[date], dollar: list[float]) -> set[date]:
    """Tage, vor denen der Median der letzten 60 Tagesumsätze hoch genug war. Der Tag selbst zählt nicht, ein Sturz treibt den Umsatz."""
    out, fenster = set(), []
    for i, tag in enumerate(tage):
        if len(fenster) == FENSTER:
            if (fenster[FENSTER // 2 - 1] + fenster[FENSTER // 2]) / 2 >= UMSATZ:
                out.add(tag)
            del fenster[bisect_left(fenster, dollar[i - FENSTER])]
        insort(fenster, dollar[i])
    return out


def _bauen(ordner: str):
    """Beide Ordner haben ein bauen.py, deshalb nach Pfad geladen."""
    datei = Path(__file__).resolve().parents[1] / ordner / "bauen.py"
    spec = importlib.util.spec_from_file_location(f"bauen_{ordner}", datei)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def laden(ordner: Path, max_stop: float | None = None) -> Neu:
    """max_stop: so weit darf der Stop höchstens entfernt sein (Risikostufe). Nur für Handelsregeln wichtig, ohne Angabe gibt es keine Grenze."""
    b, kurse, offen = _bauen("gegenprobe"), {}, {}
    boersentage = {x.time for x in b.kerzen(ordner / "kurse" / "SPY.csv.gz")}
    for datei in sorted((ordner / "kurse-neu").glob("*.csv.gz")):
        symbol, bars = unquote(datei.name.removesuffix(".csv.gz")), b.kerzen(datei)
        if not b.brauchbar(bars, boersentage):
            continue
        with gzip.open(datei, "rt", newline="") as fh:
            dollar = [float(r["close"]) * float(r["volume"]) for r in csv.DictReader(fh)]
        kurse[symbol], offen[symbol] = bars, genug_umsatz([x.time.date() for x in bars], dollar[:len(bars)])
    kurse = {s: k for s, k in kurse.items() if offen[s]}
    with tempfile.TemporaryDirectory() as tmp:
        datei = Path(tmp) / "meldungen.json"
        datei.write_text(json.dumps(_bauen("meldungen").bauen(ordner, "kurse-neu")))
        return Neu(kurse, offen, werkstatt.meldungen(datei), max_stop)


def rechnen(g: Neu, lagen: dict = LAGEN) -> dict:
    out = {"firmen": len(g), "firmen_mit_genug_umsatz": sum(OFFEN in a.lagen[a.start:] for a in g.abschnitte())}
    for name, (h, bedingung, kontrolle) in lagen.items():
        node, gegen = rules.bedingung(bedingung), rules.bedingung(kontrolle)
        faelle, ohne = (g._faelle(n, OFFEN)[0][h] for n in (node, gegen))
        jahre = {j for (j, _), *_ in faelle}
        teil = lambda ja: {k: round(fmean(x), 2) if (x := [f[2] for f in liste if ja(f[0][0])]) else None
                           for k, liste in (("vorsprung_pct", faelle), ("kontrolle_pct", ohne))}
        out[name] = {"haltedauer": h, **g.vermutung(node, OFFEN, gegen), "erstes_jahr": min(jahre), "letztes_jahr": max(jahre),
                     "bis 2013": teil(lambda j: j <= 2013), "ab 2014": teil(lambda j: j >= 2014), "ohne 2008, 2009, 2020": teil(lambda j: j not in KRISEN)}
    return out


def urteil(e: dict) -> dict:
    bei = lambda teil: next(z for z in e[teil] if z["tage"] == e["haltedauer"])
    markt, gegen = bei("danach"), bei("gegen_kontrolle")
    belegt = lambda wert, p: wert > 0 and p is not None and p <= BELEGT
    bestaetigt = belegt(gegen["abstand_je_jahr_pct"], gegen["zufall_p"]) and belegt(markt["vorsprung_pct"], markt["zufall_p"])
    return {"bestätigt": bestaetigt, "einen Handelstest wert": bestaetigt and min(markt["vorsprung_pct"], e["ab 2014"]["vorsprung_pct"] or 0) > KOSTEN}


def main() -> None:
    ordner, *ziel = (Path(x).expanduser() for x in sys.argv[1:])
    e = rechnen(laden(ordner))
    assert all(e[name]["letztes_jahr"] <= 2023 for name in LAGEN), "Fälle außerhalb der geplanten Jahre"
    text = json.dumps({**e, "Urteil": {name: urteil(e[name]) for name in LAGEN}}, ensure_ascii=False, indent=1)
    if ziel:
        ziel[0].write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
