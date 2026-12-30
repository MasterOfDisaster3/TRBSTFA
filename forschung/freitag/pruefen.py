"""Prüfung nach PRUEFPLAN.md: python pruefen.py ORDNER [ERGEBNIS.json]. ORDNER wie in ../gegenprobe/bauen.py, gerechnet wird auf kurse-neu.

Laden, Umsatzgrenze und Markt kommen aus ../meldungen/pruefen.py. Braucht pandas, duckdb und numpy."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from trbstfa import werkstatt
from trbstfa.ideas import choose

spec = importlib.util.spec_from_file_location("pruefen_meldungen", Path(__file__).resolve().parents[1] / "meldungen" / "pruefen.py")
basis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(basis)

NAME, HALTEDAUER, BELEGT = "Verlust am Freitag", 10, 0.05  # eine Prüfung, daher 5 %
VERLUST = basis.v("veraenderung_pct", "<", -3, n=1)
FREITAG, FRUEHER = basis.v("wochentag", ">=", 5), basis.v("wochentag", "<", 5)
LAGEN = {NAME: (HALTEDAUER, {"alle": [FREITAG, VERLUST]}, {"alle": [FRUEHER, VERLUST]})}
REGEL = {"name": NAME, "einstieg": {"alle": [FREITAG, VERLUST]}, "ausstieg": FRUEHER}


def handelsregel(g: basis.Neu) -> dict:
    """Die Strategie der KI (783326) mit Stop, Ziel und Kosten wie beim Bot."""
    e = g.bewerten(choose(rule=REGEL), basis.OFFEN)
    return {**e.zeile(), **({"vorsprung_je_zeitfenster_pct": g.je_zeitfenster(e, g.abschnitte())} if e.trades else {})}


def rechnen(g: basis.Neu) -> dict:
    return {**basis.rechnen(g, LAGEN), "Handelsregel": handelsregel(g)}


def urteil(e: dict) -> dict:
    bei = lambda teil: next(z for z in e[NAME][teil] if z["tage"] == HALTEDAUER)
    markt, gegen, regel = bei("danach"), bei("gegen_kontrolle"), e["Handelsregel"]
    belegt = lambda wert, p: wert > 0 and p is not None and p <= BELEGT
    bestaetigt = belegt(gegen["abstand_je_jahr_pct"], gegen["zufall_p"]) and belegt(markt["vorsprung_pct"], markt["zufall_p"])
    taugt = regel.get("zufall_p") is not None and regel["vorsprung_je_trade_pct"] > 0 and regel["zufall_p"] <= werkstatt.MAX_GLUECK
    return {"bestätigt": bestaetigt, "ein Versuch mit Spielgeld": bestaetigt and taugt}


def main() -> None:
    ordner, *ziel = (Path(x).expanduser() for x in sys.argv[1:])
    e = rechnen(basis.laden(ordner))
    assert e[NAME]["letztes_jahr"] <= 2023, "Fälle außerhalb der geplanten Jahre"
    text = json.dumps({**e, "Urteil": urteil(e)}, ensure_ascii=False, indent=1)
    if ziel:
        ziel[0].write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
