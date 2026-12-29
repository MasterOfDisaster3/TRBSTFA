"""Legt an, wann Firmen etwas gemeldet haben: Quartalszahlen, Pflichtmeldungen, Käufe von Vorständen und Aufsichtsräten.

    python bauen.py ORDNER ZIEL.json [kurse-neu]

ORDNER: wie in forschung/firmendaten, mit kurse/, berichte.json.gz, meldungen/ und vorstand/. ZIEL: data/meldungen.json des Bots, privat.
Mit kurse-neu geht es um die Firmen aus forschung/firmendaten/vorbericht.py. Braucht pandas und duckdb. Namen von Personen stehen nicht darin, jeder Käufer einer Firma bekommt eine laufende Nummer.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import unquote

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "firmendaten")]
import ereignisse as ev  # noqa: E402

from trbstfa.rules import INHALTE  # noqa: E402

INHALT = {punkt: name for name, (_, punkte) in INHALTE.items() for punkt in punkte}
BETRAG = 10_000  # Dollar je Käufer und Tag der Meldung
MELDUNGEN = """
SELECT DISTINCT cik, CASE WHEN ticker_confidence = 'as_of' THEN ticker END, CAST(filed_date AS DATE), item FROM read_parquet(?) WHERE item LIKE '%.%'
"""


def bauen(ordner: Path, kurse: str = "kurse") -> dict[str, dict[str, list]]:
    import duckdb
    symbole = sorted(unquote(p.name.removesuffix(".csv.gz")) for p in (ordner / kurse).glob("*.csv.gz"))
    if kurse == "kurse":
        by_cik, by_ticker = ev.owners(ordner, symbole)
    else:
        nummern = json.loads((ordner / "neu.json").read_text())
        by_cik, by_ticker = {int(nummern[s]): j for j, s in enumerate(symbole) if s in nummern}, {}
    zeilen = duckdb.connect().execute(MELDUNGEN, [sorted(str(p) for p in (ordner / "meldungen").rglob("*.parquet"))]).fetchall()
    out = {}
    fach = lambda j: out.setdefault(symbole[j], {"bericht": set(), "meldung": set(), "vorstand": [], "inhalt": {name: set() for name in INHALTE}})
    for j, (_, _, tag, art) in zip(ev.columns_of([z[0] for z in zeilen], [z[1] for z in zeilen], by_cik, by_ticker), zeilen):
        if j >= 0:
            fach(j)["meldung"].add(tag.isoformat())
            if art == "2.02":
                fach(j)["bericht"].add(tag.isoformat())
            if art in INHALT:
                fach(j)["inhalt"][INHALT[art]].add(tag.isoformat())
    kaeufe = ev.read_buys(ordner, by_cik, by_ticker)
    for j, g in kaeufe.groupby(["aktie", "bekannt", "person"], as_index=False)["betrag"].sum().sort_values("bekannt", kind="stable").groupby("aktie"):
        nummer = {}
        for zeile in g[g["betrag"] >= BETRAG].itertuples():
            fach(j)["vorstand"].append([zeile.bekannt.date().isoformat(), nummer.setdefault(zeile.person, len(nummer))])
    return {s: {**m, "bericht": sorted(m["bericht"]), "meldung": sorted(m["meldung"]), "inhalt": {k: sorted(x) for k, x in m["inhalt"].items()}}
            for s, m in sorted(out.items())}


def main() -> None:
    ordner, ziel = (Path(x).expanduser() for x in sys.argv[1:3])
    m = bauen(ordner, *sys.argv[3:])
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(json.dumps(m, separators=(",", ":")), encoding="utf-8")
    zahl = lambda art: sum(len(x[art]) for x in m.values())
    print(f"{len(m)} Aktien, {zahl('bericht')} Tage mit Quartalszahlen, {zahl('meldung')} mit Pflichtmeldungen, {zahl('vorstand')} Käufe von Vorständen")


if __name__ == "__main__":
    main()
