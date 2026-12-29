"""Teil 7: Laufen Aktien besser, deren Berichte sich kaum ändern? (Prüfplan: README.md)

Aufruf: python textwandel.py ORDNER     (braucht duckdb, liest ORDNER/texte, merkt sich die Ähnlichkeiten in ORDNER/textwandel.csv.gz)
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import ereignisse as ev  # noqa: E402
import koerbe as kb  # noqa: E402
import modell as md  # noqa: E402
from modell import num, pct  # noqa: E402

FORMS, GAP = ("10-K", "10-Q"), (330, 400)
SHORT = 5000             # kürzere Texte sind Verweise oder Bruchstücke
FIRST, SPLIT, PROVEN, STALE = 2006, 2016, 3.1, 200
WORKERS = 6
WORD = re.compile(r"[a-z]{3,}")


def similarity(a: Counter, b: Counter) -> float:
    return sum(n * b[w] for w, n in a.items() if w in b) / (sum(n * n for n in a.values()) * sum(n * n for n in b.values())) ** 0.5


def compare_firm(rows: list[tuple]) -> list[tuple]:
    """rows: (Nummer, Form, Stichtag, Meldetag, Text) einer Firma. Je Bericht die Ähnlichkeit mit dem Bericht der gleichen Art ein Jahr davor."""
    out, seen = [], {f: [] for f in FORMS}
    for cik, form, period, filed, text in sorted(rows, key=lambda r: (r[3], r[2])):
        words = Counter(WORD.findall(text.lower()))
        old = [w for p, w in seen[form] if GAP[0] <= (period - p).days <= GAP[1]]
        if old:
            out.append((cik, form, f"{filed:%Y-%m-%d}", similarity(words, old[-1])))
        seen[form] = [*seen[form][-5:], (period, words)]
    return out


def similarities(folder: Path, ciks: list[int]) -> pd.DataFrame:
    path = folder / "textwandel.csv.gz"
    if not path.exists():
        import duckdb
        files = sorted(str(p) for p in (folder / "texte").rglob("*.parquet"))
        db, found = duckdb.connect(), []
        query = ("SELECT DISTINCT ON (accession) CAST(cik AS BIGINT), form, CAST(period_of_report AS DATE), CAST(file_date AS DATE), text "
                 "FROM read_parquet(?, union_by_name = true) WHERE CAST(cik AS BIGINT) IN (SELECT unnest(?)) AND form IN ('10-K', '10-Q') AND length(text) >= ? AND period_of_report IS NOT NULL")
        with ProcessPoolExecutor(WORKERS) as pool:
            for k in range(0, len(ciks), 60):  # höchstens 60 Firmen zugleich im Speicher
                firms: dict[int, list] = {}
                for row in db.execute(query, [files, ciks[k:k + 60], SHORT]).fetchall():
                    firms.setdefault(row[0], []).append(row)
                found += [r for part in pool.map(compare_firm, firms.values()) for r in part]
                md.say(f"{min(k + 60, len(ciks))} von {len(ciks)} Firmennummern, {len(found)} Vergleiche")
        pd.DataFrame(found, columns=["cik", "form", "tag", "aehnlich"]).to_csv(path, index=False)
    return pd.read_csv(path, parse_dates=["tag"])


def ranks(d: pd.DataFrame) -> pd.DataFrame:
    """Rang von 0 (stark geändert) bis 1 (kaum geändert) unter den Berichten derselben Art aus den zwölf Monaten davor."""
    out = []
    for _, g in d.sort_values("tag").groupby("form"):
        day, value = g["tag"].to_numpy(), g["aehnlich"].to_numpy()
        since = np.searchsorted(day, day - np.timedelta64(365, "D"))
        until = np.searchsorted(day, day)  # Berichte desselben Tages kennen einander nicht
        rank = [np.mean(value[a:b] < v) if b - a >= 100 else np.nan for a, b, v in zip(since, until, value)]
        out.append(g.assign(rang=rank))
    return pd.concat(out).dropna(subset=["rang"])


def weekly(panel, d: pd.DataFrame) -> np.ndarray:
    """Letzter Rang je Woche und Aktie. d: aktie, tag, rang."""
    today, out = panel.days[panel.weeks], np.full((len(panel.weeks), len(panel.close.columns)), np.nan)
    for j, g in d.sort_values("tag").groupby("aktie"):
        k = np.searchsorted(g["tag"].to_numpy(), today.to_numpy(), side="left") - 1  # eingereicht vor heute
        ok = k >= 0
        ok[ok] &= (today[ok] - pd.DatetimeIndex(g["tag"].to_numpy()[k[ok]])).days <= STALE
        out[ok, j] = g["rang"].to_numpy()[k[ok]]
    out[panel.days[panel.weeks].year < FIRST] = np.nan
    return np.where(panel.member.to_numpy()[panel.weeks], out, np.nan)


def judge(panel, d: pd.DataFrame) -> dict:
    saved, (kb.SPLIT, kb.PROVEN) = (kb.SPLIT, kb.PROVEN), (SPLIT, PROVEN)
    try:
        buy = kb.judge(panel, weekly(panel, d), panel.adj["SPY"].pct_change(fill_method=None))
    finally:
        kb.SPLIT, kb.PROVEN = saved
    m, low = ev.Market(panel), d[d["rang"] < 0.2]
    found = ev.cases(m, low["aktie"].to_numpy(), m.at(low["tag"]))
    avoid = {k: ev.measure(m, found, 0.0, a, b) for k, a, b in (("alles", FIRST, 2100), ("bis 2015", FIRST, SPLIT - 1), ("ab 2016", SPLIT, 2100))}
    steady = max(avoid["bis 2015"]["alpha"], avoid["ab 2016"]["alpha"]) < 0
    t = -avoid["alles"]["t"] if steady else 0
    avoid["urteil"] = "belegt" if t >= PROVEN else "Kandidat" if t >= ev.CANDIDATE else "nein"
    return {"kaufen": buy, "meiden": avoid}


def report(r: dict, count: int) -> str:
    b, a = r["kaufen"], r["meiden"]
    word = "belegt" if b["belegt"] else "Kandidat" if b["kandidat"] else "nein"
    text = kb.report({"Kaum geändert": b}, f"{count} Vergleiche von Berichten.").replace("# Körbe aus Firmenzahlen", "# Änderungen am Text der Berichte", 1)
    lines = [ev.line(f"meiden, {k}", a[k]) for k in ("alles", "bis 2015", "ab 2016")]
    return text + "\n".join(["", *ev.HEAD, *lines, "", f"Urteil: kaufen {word}, meiden {a['urteil']} (Hürde {num(PROVEN, 1)}). "
                                                        f"Rangkorrelation {num(b['ic'], 3)}, größter Rückgang {pct(-b['korb']['rueckgang'])}."]) + "\n"


def main(folder: Path) -> None:
    md.HORIZON = kb.HOLD
    panel, _ = md.load_panel(folder)
    by_cik, _ = ev.owners(folder, list(panel.close.columns))
    d = ranks(similarities(folder, sorted(by_cik)))
    d["aktie"] = [by_cik[c] for c in d["cik"]]
    r = judge(panel, d)
    text = report(r, len(d))
    (folder / "textwandel.md").write_text(text)
    (folder / "textwandel.json").write_text(json.dumps(r, indent=1))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
