"""Prüfung nach README.md: python pruefen.py QUELLE [ERGEBNIS.json]. QUELLE wie in forschung/frueher/bauen.py."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "frueher")]
import bauen  # noqa: E402

from trbstfa import gegenprobe, rules, werkstatt  # noqa: E402

TAGE, KOSTEN = 20, 0.34
ZEITEN = {"1946 bis 2002, zum Abgleich": (bauen.VON, bauen.BIS), "2003 bis 2023": ("2002-01-01", "2024-01-01")}


def halbjahr(vor: int, von: float | None, bis: float | None) -> list[dict]:
    """Abstand zum Markt über ein halbes Jahr, das vor so vielen Handelstagen endete. None: keine Grenze."""
    wert = {"groesse": "gegen_markt_pct", "n": 126, "vor": vor}
    return ([{"links": wert, "vergleich": ">" if bis is None else ">=", "rechts": von}] if von is not None else []) + (
        [{"links": wert, "vergleich": "<=", "rechts": bis}] if bis is not None else [])


REGEL = {"alle": [*halbjahr(126, 15, None), *halbjahr(0, -5, 5)]}
KONTROLLEN = {"Pause ohne starken Lauf": {"alle": [*halbjahr(126, -5, 5), *halbjahr(0, -5, 5)]},
              "starker Lauf erst jetzt": {"alle": [*halbjahr(0, 15, None), *halbjahr(126, -5, 5)]}}


def rechnen(quelle: Path, von: str, bis: str) -> dict:
    with tempfile.TemporaryDirectory() as ordner:
        bauen.bauen(quelle, Path(ordner), von, bis)
        g = gegenprobe.laden(Path(ordner), (), mindestens=gegenprobe.MIN_BRANCHEN)
    regel, out = rules.bedingung(REGEL), {}
    faelle = g._faelle(regel, None)[0][TAGE]
    for name, kontrolle in KONTROLLEN.items():
        v = g.vermutung(regel, None, rules.bedingung(kontrolle))
        out |= {"zeitraum": v["zeitraum"], "danach": v["danach"], f"Abstand: {name}": v["gegen_kontrolle"]}
    return {**out, "erstes_quartal": min(q for q, *_ in faelle), "letztes_quartal": max(q for q, *_ in faelle)}


def urteil(e: dict) -> dict:
    bei = lambda teil: next(z for z in e[teil] if z["tage"] == TAGE)
    haupt = bei("danach")
    bestaetigt = (haupt["vorsprung_pct"] > 0 and haupt["zufall_p"] is not None and haupt["zufall_p"] <= werkstatt.SIGNIFIKANT
                  and all(bei(f"Abstand: {name}")["abstand_je_jahr_pct"] > 0 for name in KONTROLLEN))
    return {"bestätigt": bestaetigt, "einen Handelstest wert": bestaetigt and haupt["vorsprung_pct"] > KOSTEN}


def main() -> None:
    quelle, *ziel = (Path(x).expanduser() for x in sys.argv[1:])
    ergebnis = {name: rechnen(quelle, *zeit) for name, zeit in ZEITEN.items()}
    neu = ergebnis["2003 bis 2023"]
    assert neu["erstes_quartal"] >= (2003, 0) and neu["letztes_quartal"] <= (2023, 3), "Fälle außerhalb der geplanten Jahre"
    text = json.dumps({**ergebnis, "Urteil": urteil(neu)}, ensure_ascii=False, indent=1)
    if ziel:
        ziel[0].write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
