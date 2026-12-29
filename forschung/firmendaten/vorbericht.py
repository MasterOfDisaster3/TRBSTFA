"""Teil 5: Lohnt sich der Kauf kurz vor dem erwarteten Bericht? Bestätigung an neuen Aktien (Prüfplan: README.md).

Aufruf: python vorbericht.py ORDNER laden|pruefen      Kurse neuer Aktien laden, danach ansehen (ohne Ergebnis)
        python vorbericht.py ORDNER                    ORDNER/vorbericht.md
"""

from __future__ import annotations

import csv
import gzip
import json
import random
import re
import sys
import time
import urllib.error
import urllib.parse
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import berichte_kopie as bk  # noqa: E402
import berichtssperre as bs  # noqa: E402
import ereignisse as ev  # noqa: E402
import laden  # noqa: E402
import modell as md  # noqa: E402
from modell import num, pct  # noqa: E402

DRAW, SEED, MIN_REPORTS = 1000, 29, 40
TURNOVER = 10_000_000   # Dollar am Tag, Median über 60 Tage
RESULTS = """
SELECT cik, max_by(ticker, filed_date) FILTER (WHERE ticker_confidence = 'as_of' AND filed_date >= DATE '2026-01-01')
FROM read_parquet(?) WHERE item = '2.02' AND filed_date >= DATE '2005-01-01' GROUP BY cik HAVING count(DISTINCT filed_date) >= ?
"""


def draw(folder: Path) -> dict[str, int]:
    """Zufällige Firmen, deren Aktien in keinem früheren Test vorkamen: Kürzel -> Firmennummer."""
    import duckdb
    files = sorted(str(p) for p in (folder / "meldungen").rglob("*.parquet"))
    with gzip.open(folder / "berichte.json.gz", "rt") as fh:
        known = {c for s, v in json.load(fh).items() for c in bk.with_old(s, v["cik"])}
    used = {s for _, names in json.loads((folder / "mitglieder.json").read_text()) for s in names}
    used |= {urllib.parse.unquote(p.name[:-7]) for p in (folder / "kurse").glob("*.csv.gz")}
    rows = duckdb.connect().execute(RESULTS, [files, MIN_REPORTS]).fetchall()
    found = {bk.ticker(t): int(c) for c, t in sorted(rows) if t and int(c) not in known}
    free = {s: c for s, c in found.items() if s not in used and re.fullmatch(r"[A-Z]{1,5}(-[A-Z])?", s)}
    names = random.Random(SEED).sample(sorted(free), min(DRAW, len(free)))
    print(f"{len(free)} neue Firmen kommen infrage, {len(names)} gezogen", flush=True)
    return {s: free[s] for s in names}


def fetch_all(folder: Path) -> None:
    path = folder / "neu.json"
    if not path.exists():
        path.write_text(json.dumps(draw(folder)))
    names, target, missing = json.loads(path.read_text()), folder / "kurse-neu", {}
    target.mkdir(exist_ok=True)
    for n, s in enumerate(names, 1):
        file = target / f"{s}.csv.gz"
        if not file.exists():
            try:
                rows = laden.fetch(s)
                if len(rows) < 300:
                    raise ValueError("zu wenig Kurse")
                with gzip.open(file, "wt", newline="") as fh:
                    csv.writer(fh).writerows([["date", "open", "high", "low", "close", "adj", "volume"], *rows])
            except (urllib.error.HTTPError, ValueError, KeyError, TypeError, IndexError) as exc:
                missing[s] = str(exc)[:80]
            time.sleep(laden.PAUSE)
        if n % 100 == 0:
            print(f"{n}/{len(names)}, ohne Kurse: {len(missing)}", flush=True)
    print(f"Fertig: {len(list(target.glob('*.csv.gz')))} Dateien, ohne Kurse: {len(missing)}")


def new_panel(folder: Path) -> tuple[SimpleNamespace, dict[int, int]]:
    """Kurse der neuen Aktien im Aufbau, den berichtssperre.collect braucht, dazu Firmennummer -> Spalte."""
    names = json.loads((folder / "neu.json").read_text())
    read = lambda p: (d := pd.read_csv(p, index_col="date", parse_dates=["date"]))[~d.index.duplicated(keep="last")]
    days = read(folder / "kurse" / "SPY.csv.gz").index
    frames = {s: read(p) for s in sorted(names) if (p := folder / "kurse-neu" / f"{s}.csv.gz").exists()}
    ratio = {s: d["adj"] / d["close"] for s, d in frames.items()}
    wide = {k: pd.DataFrame({s: d[k] * ratio[s] for s, d in frames.items()}).reindex(days).ffill(limit=3) for k in ("open", "high", "low", "close")}
    money = pd.DataFrame({s: d["close"] * d["volume"] for s, d in frames.items()}).reindex(days)
    print(f"{len(frames)} Aktien, {md.clean(wide)} Datenfehler entfernt")
    member = (money.rolling(60, min_periods=50).median() >= TURNOVER) & wide["close"].notna()
    return SimpleNamespace(days=days, member=member, **wide), {names[s]: j for j, s in enumerate(frames)}


def reports_of(folder: Path, panel, by_cik: dict[int, int], by_ticker: dict[str, int]) -> dict[int, list[pd.Timestamp]]:
    rows = ev.read_filings(folder, ev.Market(panel), by_cik, by_ticker)
    rows = rows[(rows["art"] == "2.02") & (rows["p"] < len(panel.days))]
    return {j: [panel.days[p] for p in sorted(set(g["p"]))] for j, g in rows.groupby("aktie")}


def against_holding(t: pd.DataFrame, panel) -> dict:
    """Netto je Trade minus Durchschnitt aller zugelassenen Aktien vom Kauf bis zum Verkaufstag, je Kauftag gleich gewichtet."""
    grown = np.cumprod(1 + ev.Market(panel).mean)
    t = t[t["bis_bericht"] <= bs.NEAR]
    held = grown[t["verkauf"].to_numpy()] / grown[t["kauf"].to_numpy()] - 1
    g = (t["netto"] - held).groupby(t["kauf"]).agg(["mean", "size"])
    g = g[g["size"] >= bs.LEAST]["mean"]
    late = panel.days[g.index].year >= bs.SPLIT
    return {"tage": len(g), "unterschied": float(g.mean()), "t": md.nw_t(g.to_numpy(), bs.LAG), "haelften": [float(g[~late].mean()), float(g[late].mean())],
            "halten": float(np.mean(held)), "dauer": float((t["verkauf"] - t["kauf"]).mean())}


def judge(t: pd.DataFrame, panel) -> dict:
    a, b = bs.compare(t, "netto", panel.days), against_holding(t, panel)
    low, steady = min(a["t"], b["t"]), min(*a["haelften"], *b["haelften"]) > 0
    word = "belegt" if steady and low >= ev.PROVEN else "Kandidat" if steady and low >= ev.CANDIDATE else "nein"
    return {"andere_kaeufe": a, "halten": b, "urteil": word}


def report(new: dict, old: dict) -> str:
    out = ["# Kauf kurz vor dem erwarteten Bericht", ""]
    for title, r in (("Neue Aktien (entscheidet)", new), ("S&P 500 (nur zum Vergleich)", old)):
        a, b = r["andere_kaeufe"], r["halten"]
        out += [f"## {title}", "", "| Vergleich | Unterschied je Trade | t | Hälften |", "| --- | --- | --- | --- |"]
        out += [f"| {k} | {pct(x['unterschied'], 2)} | {num(x['t'])} | {pct(x['haelften'][0], 2)} und {pct(x['haelften'][1], 2)} |"
                for k, x in (("andere Käufe desselben Tages", a), ("alle Aktien halten, dieselben Tage", b))]
        out += ["", f"{a['faelle']} Käufe an {a['tage']} Tagen, netto {pct(a['nah'], 2)} je Trade, andere Käufe {pct(a['fern'], 2)}, "
                    f"im Mittel {num(b['dauer'], 0)} Handelstage gehalten.", ""]
    return "\n".join(out + [f"Urteil: {new['urteil']}"]) + "\n"


def look(folder: Path) -> None:
    panel, by_cik = new_panel(folder)
    reports = reports_of(folder, panel, by_cik, {})
    print(f"Berichtstage für {len(reports)} Aktien, im Mittel {np.mean([len(v) for v in reports.values()]):.0f}")
    count = panel.member.sum(axis=1).groupby(panel.days.year).mean()
    print("Zugelassene Aktien im Mittel je Jahr:", ", ".join(f"{y}: {n:.0f}" for y, n in count.items()))
    r = panel.close.pct_change(fill_method=None).where(panel.member).stack()
    big = r[(r > 1) | (r < -0.7)]
    print(f"Tage mit mehr als +100 % oder -70 %: {len(big)}", *(f"{s} {d:%d.%m.%Y} {pct(x, 0)}" for (d, s), x in big.items()), sep="\n")


def main(folder: Path) -> None:
    panel, by_cik = new_panel(folder)
    new = judge(bs.collect(panel, reports_of(folder, panel, by_cik, {})), panel)
    old_panel, _ = md.load_panel(folder)
    old = judge(bs.collect(old_panel, reports_of(folder, old_panel, *ev.owners(folder, list(old_panel.close.columns)))), old_panel)
    text = report(new, old)
    (folder / "vorbericht.md").write_text(text)
    (folder / "vorbericht.json").write_text(json.dumps({"neu": new, "sp500": old}, indent=1))
    print(text)


if __name__ == "__main__":
    {"laden": fetch_all, "pruefen": look}.get(sys.argv[2] if len(sys.argv) > 2 else "", main)(Path(sys.argv[1]).expanduser())
