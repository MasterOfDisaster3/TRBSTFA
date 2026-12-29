"""Teil 4: Soll der Bot kurz vor Quartalszahlen nicht kaufen? (Prüfplan: README.md)

Aufruf: python berichtssperre.py ORDNER     (braucht duckdb, liest wie ereignisse.py ORDNER/meldungen)
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "rangliste"), str(HERE.parents[1] / "src")]
import ereignisse as ev  # noqa: E402
import modell as md  # noqa: E402
import quartal as qu  # noqa: E402
from modell import COST, num, pct  # noqa: E402
from trbstfa.levels import LOOKBACK, LOW_DAYS, Planner, plan_trade  # noqa: E402

MAX_STOP, EVERY, NEAR = 0.08, 5, 5   # Stop-Abstand höchstens wie im Bot, Tage zwischen Signalen, Tage bis zum Bericht
FIRST, SPLIT, WORKERS = 2006, 2016, 6
LAG, LEAST = 12, 5                   # Signaltage (60 Handelstage), über die sich Trades überlappen; Käufe kurz davor, ab denen ein Tag zählt
GROUPS = [(1, 5), (6, 10), (11, 20), (21, 40), (41, 70)]


def expected(days: pd.DatetimeIndex, past: list[pd.Timestamp], signals: np.ndarray) -> np.ndarray:
    """Je Signaltag die Stelle des nächsten erwarteten Berichts, nur aus Berichten vor diesem Tag. -1: unbekannt."""
    seen, out = np.searchsorted(pd.DatetimeIndex(past), days[signals], side="left"), np.full(len(signals), -1)
    for k in np.unique(seen[seen >= 4]):
        guess = qu.next_date(past[:k])
        if guess is not None:
            out[seen == k] = days.searchsorted(guess)
    return out


def trades(args) -> list[tuple]:
    """Trades einer Aktie nach den Regeln des Bots: (Aktie, Kauftag, Verkaufstag, Tage bis zum erwarteten Bericht, netto, geplanter Verlust,
    Verlust am Stop)."""
    j, o, h, l, c, signals, due = args
    planner, out = Planner(c, h, l, MAX_STOP, o), []
    for t, report in zip(signals.tolist(), due.tolist()):
        sold = planner._trade(t)
        if sold is None or sold[0] >= len(c):
            continue  # Grundregel verbietet den Kauf, oder der Trade läuft am Ende der Daten noch
        buy, plan = c[t + 1], plan_trade(h[max(0, t - LOOKBACK + 1):t + 1], l[max(0, t - LOW_DAYS + 1):t + 1], c[t + 1], MAX_STOP)
        risk, move = (buy - plan.stop) / buy, sold[1] / buy - 1
        out.append((j, t + 1, sold[0], report - (t + 1), move - 2 * COST, risk, -move / risk if sold[1] <= plan.stop else np.nan))
    return out


def collect(panel: md.Panel, reports: dict[int, list[pd.Timestamp]], workers: int = WORKERS) -> pd.DataFrame:
    jobs, member = [], panel.member.to_numpy()
    frames = [f.to_numpy() for f in (panel.open, panel.high, panel.low, panel.close)]
    start = int(panel.days.searchsorted(pd.Timestamp(f"{FIRST}-01-01")))
    for j in range(member.shape[1]):
        ok = np.flatnonzero(np.isfinite(np.stack([f[:, j] for f in frames])).all(axis=0))
        if len(ok) < 300 or len(reports.get(j, [])) < 4:
            continue
        a, b = ok[0], ok[-1] + 1
        signals = np.array([t for t in range(start + -start % EVERY, b - 2, EVERY) if t - a >= LOOKBACK and member[t, j]], int)
        if len(signals) and len(ok) == b - a:
            due = expected(panel.days, reports[j], signals)
            jobs.append((j, *(f[a:b, j].tolist() for f in frames), signals - a, np.where(due >= 0, due - a, -10 ** 6), a))
    md.say(f"{len(jobs)} Aktien mit lückenlosen Kursen und Berichtstagen")
    with ProcessPoolExecutor(workers) as pool:
        done = pool.map(trades, [job[:-1] for job in jobs], chunksize=4)
        found = [(j, buy + job[-1], sell + job[-1], *rest) for job, rows in zip(jobs, done) for j, buy, sell, *rest in rows]
    t = pd.DataFrame(found, columns=["aktie", "kauf", "verkauf", "bis_bericht", "netto", "risiko", "verlust_am_stop"])
    return t[t["bis_bericht"].between(1, 70)]


def compare(t: pd.DataFrame, value: str, days: pd.DatetimeIndex) -> dict:
    """Unterschied zwischen Käufen kurz vor dem Bericht und den anderen desselben Tages, je Tag gleich gewichtet."""
    t = t.dropna(subset=[value])
    near = t["bis_bericht"] <= NEAR
    g = pd.DataFrame({"nah": t[near].groupby("kauf")[value].mean(), "n": t[near].groupby("kauf").size(), "fern": t[~near].groupby("kauf")[value].mean()}).dropna()
    g = g[g["n"] >= LEAST]
    diff, late = g["nah"] - g["fern"], days[g.index].year >= SPLIT
    return {"tage": len(g), "faelle": int(g["n"].sum()), "nah": float(g["nah"].mean()), "fern": float(g["fern"].mean()), "unterschied": float(diff.mean()),
            "t": md.nw_t(diff.to_numpy(), LAG), "haelften": [float(diff[~late].mean()), float(diff[late].mean())]}


def judge(t: pd.DataFrame, days: pd.DatetimeIndex) -> dict:
    a, b = compare(t, "netto", days), compare(t, "verlust_am_stop", days)
    bad = max(a["haelften"]) < 0
    a["urteil"] = "belegt" if bad and a["t"] <= -ev.PROVEN else "Kandidat" if bad and a["t"] <= -ev.CANDIDATE else "nein"
    b["urteil"] = "belegt" if min(b["haelften"]) > 0 and b["t"] >= ev.PROVEN else "nein"
    groups = {}
    for lo, hi in GROUPS:
        g = t[t["bis_bericht"].between(lo, hi)]
        groups[f"{lo} bis {hi}"] = {"trades": len(g), "netto": float(g["netto"].mean()), "gewinner": float((g["netto"] > 0).mean()),
                                    "verlust_am_stop": float(g["verlust_am_stop"].mean()), "weit_uebersprungen": float((g["verlust_am_stop"].dropna() > 1.25).mean())}
    return {"sperre": a, "stop": b, "gruppen": groups}


def report(r: dict) -> str:
    a, b = r["sperre"], r["stop"]
    out = ["# Kauf kurz vor einem Bericht", "", "| Aussage | kurz davor | andere Käufe am selben Tag | Unterschied | t | Hälften | Urteil |", "| --- | --- | --- | --- | --- | --- | --- |",
           f"| Netto je Trade | {pct(a['nah'], 2)} | {pct(a['fern'], 2)} | {pct(a['unterschied'], 2)} | {num(a['t'])} | "
           f"{pct(a['haelften'][0], 2)} und {pct(a['haelften'][1], 2)} | {a['urteil']} |",
           f"| Verlust am Stop, geplant = 1 | {num(b['nah'])} | {num(b['fern'])} | {num(b['unterschied'])} | {num(b['t'])} | "
           f"{num(b['haelften'][0])} und {num(b['haelften'][1])} | {b['urteil']} |", "",
           f"{a['faelle']} Käufe kurz vor dem Bericht an {a['tage']} Tagen.", "",
           "| Handelstage bis zum erwarteten Bericht | Trades | Netto je Trade | Gewinner | Verlust am Stop | Stop um mehr als ein Viertel übersprungen |", "| --- | --- | --- | --- | --- | --- |"]
    out += [f"| {k} | {g['trades']} | {pct(g['netto'], 2)} | {num(g['gewinner'] * 100, 0)} % | {num(g['verlust_am_stop'])} | {num(g['weit_uebersprungen'] * 100, 0)} % |"
            for k, g in r["gruppen"].items()]
    return "\n".join(out) + "\n"


def main(folder: Path) -> None:
    panel, _ = md.load_panel(folder)
    m = ev.Market(panel)
    rows = ev.read_filings(folder, m, *ev.owners(folder, list(panel.close.columns)))
    rows = rows[(rows["art"] == "2.02") & (rows["p"] < len(panel.days))]
    reports = {j: [panel.days[p] for p in sorted(set(g["p"]))] for j, g in rows.groupby("aktie")}
    md.say(f"Berichtstage für {len(reports)} Aktien")
    r = judge(collect(panel, reports), panel.days)
    text = report(r)
    (folder / "berichtssperre.md").write_text(text)
    (folder / "berichtssperre.json").write_text(json.dumps(r, indent=1))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
