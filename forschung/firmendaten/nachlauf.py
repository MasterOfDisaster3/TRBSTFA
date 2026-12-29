"""Teil 6: Laufen Aktien nach starken Quartalszahlen weiter? (Prüfplan: README.md)

Aufruf: python nachlauf.py ORDNER     (vorher vorbericht.py ORDNER laden)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import ereignisse as ev  # noqa: E402
import modell as md  # noqa: E402
import quartal as qu  # noqa: E402
import vorbericht as vb  # noqa: E402
from modell import COST, num, pct  # noqa: E402

STRONG, PROVEN, SPLIT = 2.0, 3.1, 2016
STEPS = [(-np.inf, -4), (-4, -2), (-2, 0), (0, 2), (2, 4), (4, np.inf)]
RELEASES = """
SELECT DISTINCT cik, CASE WHEN ticker_confidence = 'as_of' THEN ticker END,
       CAST(knowledge_date AT TIME ZONE 'America/New_York' + INTERVAL 8 HOUR AS DATE)
FROM read_parquet(?) WHERE item = '2.02' AND NOT knowledge_estimated AND filed_date >= DATE '2005-01-01'
"""


def releases(folder: Path, m: ev.Market, by_cik: dict[int, int], by_ticker: dict[str, int]) -> pd.DataFrame:
    """Aktie und erster Handelstag, an dem der Bericht wirken konnte. Acht Stunden Vorlauf: Nach 16 Uhr zählt der nächste Tag."""
    import duckdb
    files = sorted(str(p) for p in (folder / "meldungen").rglob("*.parquet"))
    d = pd.DataFrame(duckdb.connect().execute(RELEASES, [files]).fetchall(), columns=["cik", "kuerzel", "tag"])
    d["aktie"] = ev.columns_of(d["cik"], d["kuerzel"], by_cik, by_ticker)
    d = d[d["aktie"] >= 0]
    return pd.DataFrame({"aktie": d["aktie"], "p": m.at(d["tag"])}).drop_duplicates()


def reaction(panel, m: ev.Market, rows: pd.DataFrame) -> pd.DataFrame:
    """Bewegung der zwei Tage bis p gegen den Durchschnitt, in üblichen Zwei-Tage-Bewegungen bis zum Tag davor."""
    rows = rows[(rows["p"] >= 62) & (rows["p"] < len(m.days))]
    j, p, c = rows["aktie"].to_numpy(), rows["p"].to_numpy(), panel.close.to_numpy()
    move = c[p, j] / c[p - 2, j] - 1 - m.mean[p] - m.mean[p - 1]
    return rows.assign(z=move / qu.usual_move(panel)[p - 2, j]).dropna()


def judge(panel, rows: pd.DataFrame) -> dict:
    m = ev.Market(panel)
    d, out = reaction(panel, m, rows), {}
    for name, part, cost, sign in (("kaufen", d[d["z"] >= STRONG], COST, 1), ("meiden", d[d["z"] <= -STRONG], 0.0, -1)):
        found = ev.cases(m, part["aktie"].to_numpy(), part["p"].to_numpy())
        r = {k: ev.measure(m, found, cost, a, b) for k, a, b in (("alles", 2005, 2100), ("bis 2015", 2005, SPLIT - 1), ("ab 2016", SPLIT, 2100))}
        steady = min(sign * r["bis 2015"]["alpha"], sign * r["ab 2016"]["alpha"]) > 0
        r["urteil"] = "belegt" if steady and sign * r["alles"]["t"] >= PROVEN else "Kandidat" if steady and sign * r["alles"]["t"] >= ev.CANDIDATE else "nein"
        out[name] = r
    out["stufen"] = {}
    for lo, hi in STEPS:
        g = d[(d["z"] > lo) & (d["z"] <= hi)]
        found = ev.cases(m, g["aktie"].to_numpy(), g["p"].to_numpy())
        out["stufen"][f"{lo:g} bis {hi:g}"] = {"faelle": len(found), "je_fall": float(ev.excess(m, found, 0.0)[1].mean()) if found else 0.0}
    return out


def report(new: dict, old: dict) -> str:
    out = ["# Nachlauf nach dem Bericht", ""]
    for title, r in (("Neue Aktien (entscheidet)", new), ("S&P 500 (nur zum Vergleich)", old)):
        out += [f"## {title}", "", *ev.HEAD]
        out += [ev.line(f"{k}, {part}", r[k][part]) for k in ("kaufen", "meiden") for part in ("alles", "bis 2015", "ab 2016")]
        out += ["", "| Reaktion in üblichen Bewegungen | Fälle | Vorsprung in den 60 Tagen danach, vor Kosten |", "| --- | --- | --- |"]
        out += [f"| {k.replace('-inf', 'unter').replace('inf', 'darüber')} | {s['faelle']} | {pct(s['je_fall'], 2)} |" for k, s in r["stufen"].items()] + [""]
    return "\n".join(out + [f"Urteil: kaufen {new['kaufen']['urteil']}, meiden {new['meiden']['urteil']} (Hürde {num(PROVEN, 1)})"]) + "\n"


def main(folder: Path) -> None:
    panel, by_cik = vb.new_panel(folder)
    new = judge(panel, releases(folder, ev.Market(panel), by_cik, {}))
    old_panel, _ = md.load_panel(folder)
    old = judge(old_panel, releases(folder, ev.Market(old_panel), *ev.owners(folder, list(old_panel.close.columns))))
    text = report(new, old)
    (folder / "nachlauf.md").write_text(text)
    (folder / "nachlauf.json").write_text(json.dumps({"neu": new, "sp500": old}, indent=1))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
