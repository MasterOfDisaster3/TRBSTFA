"""Teil 7: Laufen Aktien besser, deren Berichte sich kaum ändern? (Prüfplan: README.md)

Aufruf: python textwandel.py ORDNER [nur-abdeckung]
Braucht duckdb, liest ORDNER/texte, merkt sich die Ähnlichkeiten in ORDNER/textwandel.csv.gz. Mit nur-abdeckung rechnet es keine Renditen.
"""

from __future__ import annotations

import html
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
SHORT = {"lage": 5000, "risiko": 2000}  # kürzere Abschnitte sind Verweise oder Bruchstücke
FEWEST = 100             # Wochen mit weniger bewerteten Aktien zählen nicht (Lücken in den Daten)
FIRST, SPLIT, PROVEN, STALE = 2006, 2016, 3.1, 200
WORKERS = 6
WORD = re.compile(r"[a-z]{3,}")


def heading(number: str, title: str) -> str:
    return rf"^\W{{0,20}}(?:part\s+i+\W+)?item\s*{number}\W+{title}"


LAGE, RISIKO = r"management\W{0,8}s?\s+discussion", r"risk\s+factors"
SECTIONS = {f: {k: tuple(re.compile(x, re.I | re.M) for x in v) for k, v in s.items()} for f, s in {  # Anfang und Ende je Abschnitt
    "10-K": {"lage": (heading("7", LAGE), heading("(?:7a|8)", "(?:quantitative|(?:consolidated )?financial)")),
             "risiko": (heading("1a", RISIKO), heading("(?:1b|1c|2)", "(?:unresolved|cybersecurity|(?:description of )?propert)"))},
    "10-Q": {"lage": (heading("2", LAGE), heading("(?:3|4)", "(?:quantitative|controls)")),
             "risiko": (heading("1a", RISIKO), heading("[2-6]", "(?:unregistered|issuer|changes in|defaults|submission|mine|removed|other|exhibits)"))}}.items()}


def sections(form: str, text: str) -> dict[str, Counter]:
    """Wörter aus Lagebericht und Risikofaktoren. Je Abschnitt zählt das längste Stück von seiner Überschrift bis zur nächsten fremden,
    denn vorn steht oft ein Inhaltsverzeichnis."""
    text, out = html.unescape(text), {}
    for name, (start, stop) in SECTIONS[form].items():
        ends, best = [m.start() for m in stop.finditer(text)], ""
        for m in start.finditer(text):
            end = next((e for e in ends if e > m.start()), None)
            if end and end - m.start() > len(best):
                best = text[m.start():end]
        if len(best) >= SHORT[name]:
            out[name] = Counter(WORD.findall(best.lower()))
    return out


def similarity(a: Counter, b: Counter) -> float:
    return sum(n * b[w] for w, n in a.items() if w in b) / (sum(n * n for n in a.values()) * sum(n * n for n in b.values())) ** 0.5


def compare_firm(rows: list[tuple]) -> list[tuple]:
    """rows: (Nummer, Form, Meldetag, Text) einer Firma. Je Bericht die Ähnlichkeit mit dem Bericht der gleichen Art ein Jahr davor (Mittel der Abschnitte)."""
    out, seen = [], {f: [] for f in FORMS}
    for cik, form, filed, text in sorted(rows, key=lambda r: (r[2], r[1])):
        now = sections(form, text)
        old = [w for d, w in seen[form] if GAP[0] <= (filed - d).days <= GAP[1]]
        if "lage" in now and old and "lage" in old[-1]:
            both = [similarity(now[k], old[-1][k]) for k in now if k in old[-1]]
            out.append((cik, form, f"{filed:%Y-%m-%d}", sum(both) / len(both), len(both)))
        seen[form] = [*seen[form][-5:], (filed, now)]
    return out


def similarities(folder: Path, ciks: list[int]) -> pd.DataFrame:
    path = folder / "textwandel.csv.gz"
    if not path.exists():
        import duckdb
        files = sorted(str(p) for p in (folder / "texte").rglob("*.parquet"))
        db, found = duckdb.connect(), []
        query = ("SELECT DISTINCT ON (accession) CAST(cik AS BIGINT), form, CAST(file_date AS DATE), text FROM read_parquet(?, union_by_name = true) "
                 "WHERE CAST(cik AS BIGINT) IN (SELECT unnest(?)) AND form IN ('10-K', '10-Q')")
        with ProcessPoolExecutor(WORKERS) as pool:
            for k in range(0, len(ciks), 60):  # höchstens 60 Firmen zugleich im Speicher
                firms: dict[int, list] = {}
                for row in db.execute(query, [files, ciks[k:k + 60]]).fetchall():
                    firms.setdefault(row[0], []).append(row)
                found += [r for part in pool.map(compare_firm, firms.values()) for r in part]
                md.say(f"{min(k + 60, len(ciks))} von {len(ciks)} Firmennummern, {len(found)} Vergleiche")
        pd.DataFrame(found, columns=["cik", "form", "tag", "aehnlich", "abschnitte"]).to_csv(path, index=False)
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
    out = np.where(panel.member.to_numpy()[panel.weeks], out, np.nan)
    return np.where(np.isfinite(out).sum(axis=1, keepdims=True) >= FEWEST, out, np.nan)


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


def coverage(d: pd.DataFrame) -> str:
    """Kennt keine Renditen: wie viele Vergleiche es je Jahr gibt und wie ähnlich die Berichte im Mittel sind."""
    g = d.groupby([d["tag"].dt.year.rename("jahr"), "form"])
    t = pd.DataFrame({"vergleiche": g.size(), "firmen": g["cik"].nunique(), "median": g["aehnlich"].median(), "p5": g["aehnlich"].quantile(0.05),
                      "mit_risiko": g["abschnitte"].mean() - 1})
    return t.round(3).to_string()


def main(folder: Path, only_coverage: bool = False) -> None:
    md.HORIZON = kb.HOLD
    panel, _ = md.load_panel(folder)
    by_cik, _ = ev.owners(folder, list(panel.close.columns))
    d = similarities(folder, sorted(by_cik))
    if only_coverage:
        return print(coverage(d))
    d = ranks(d)
    d["aktie"] = [by_cik[c] for c in d["cik"]]
    r = judge(panel, d)
    text = report(r, len(d))
    (folder / "textwandel.md").write_text(text)
    (folder / "textwandel.json").write_text(json.dumps(r, indent=1))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser(), "nur-abdeckung" in sys.argv[2:])
