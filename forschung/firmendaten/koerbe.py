"""Teil 1: fünf Körbe aus Firmenzahlen, ohne Training (Prüfplan: README.md).

Aufruf: python koerbe.py ORDNER     (derselbe Ordner wie in ../rangliste, vorher berichte_kopie.py)
"""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rangliste"))
import merkmale as mk  # noqa: E402
import modell as md  # noqa: E402
import quartal as qu  # noqa: E402
from modell import COST, num, pct  # noqa: E402

HOLD, TOP, KEEP = 60, 50, 100
START, SPLIT = 2012, 2019
PROVEN, CANDIDATE = 3.0, 2.0


def rank(a: np.ndarray) -> np.ndarray:
    """Rang je Woche von -1 bis 1, fehlende Werte bleiben leer."""
    ok = np.isfinite(a)
    return np.where(ok, mk.rank_row(a, ok), np.nan)


def dividend_yield(panel: md.Panel, raw: np.ndarray) -> np.ndarray:
    """Ausschüttung der letzten 252 Handelstage zum Kurs, aus dem Unterschied zwischen bereinigtem und unbereinigtem Kurs."""
    adj, w = panel.close.to_numpy(), panel.weeks
    y = (adj[w] / adj[w - 252]) / (raw[w] / raw[w - 252]) - 1
    return np.where((y > -0.005) & (y < 0.15), np.maximum(y, 0), np.nan)


def baskets(panel: md.Panel, new: dict[str, np.ndarray], raw: np.ndarray) -> dict[str, np.ndarray]:
    """Je Korb eine Wertung je Woche und Aktie. Leer heißt: steht nicht zur Wahl."""
    member = panel.member.to_numpy()[panel.weeks]
    pick = lambda a: np.where(member, a, np.nan)
    change = new["aktien_veraenderung"]  # manche Firmen melden die Aktienzahl um den Faktor 1.000 oder 1 Million daneben
    shares = pick(np.where((change > -0.5) & (change < 2), change, np.nan))
    payout = pick(dividend_yield(panel, raw)) - shares
    risk = panel.on_weeks(panel.close.pct_change(fill_method=None).rolling(756, min_periods=500).std())
    trend = panel.on_weeks(panel.raw["rendite_12m_ohne_1m"])
    ready = np.isfinite(risk) & np.isfinite(trend) & np.isfinite(payout)
    only = lambda a: np.where(ready, a, np.nan)
    out = {
        "Ertragskraft": rank(pick(new["bruttogewinn_zu_vermoegen"])) + rank(-shares),
        "Auszahlung": payout,
        "Ruhig und zahlend": rank(only(trend)) + rank(only(payout)) - 10 * (rank(only(risk)) > 0),
        "Gewinndynamik": rank(pick(new["gewinn_ueberraschung"])) + rank(pick(new["reaktion"])),
    }
    four = np.stack([rank(a) for a in out.values()])
    n = np.isfinite(four).sum(axis=0)
    out["Alle vier"] = np.where(n >= 3, np.nansum(four, axis=0) / np.maximum(n, 1), np.nan)
    for a in out.values():
        a[panel.days[panel.weeks].year < START] = np.nan
    return out


def judge(panel: md.Panel, score: np.ndarray, spy: pd.Series) -> dict:
    """Prüft einen Korb nach dem Plan."""
    held, double = (md.portfolio(panel, score, TOP, c, KEEP) for c in (COST, 2 * COST))
    same = md.portfolio(panel, np.where(np.isfinite(score), 0.0, np.nan), top=None)
    a, t, beta = md.alpha(held.to_numpy(), same.to_numpy())
    early = held.index.year < SPLIT
    halves = [md.alpha(held[m].to_numpy(), same[m].to_numpy())[0] for m in (early, ~early)]
    yearly = lambda r: (1 + r).groupby(r.index.year).prod() - 1
    ahead = yearly(held) - yearly(same)
    ic = md.ic_series(score, panel.fwd)
    s = {k: md.stats(v) for k, v in (("korb", held), ("durchschnitt", same), ("spy", spy.reindex(held.index)))}
    r = {"alpha": a, "t": t, "beta": beta, "haelften": halves, "jahre_vorn": int((ahead > 0).sum()), "jahre": len(ahead),
         "alpha_doppelte_kosten": md.alpha(double.to_numpy(), same.to_numpy())[0], "ic": float(np.nanmean(ic)), "ic_t": md.nw_t(ic, HOLD // md.STEP),
         "umschlag": held.attrs["umschlag"] * 252 / HOLD, "aktien": float(np.isfinite(score).sum(axis=1)[np.isfinite(score).any(axis=1)].mean()),
         "abweichung": float((held - beta * same).std() * 252 ** 0.5), "von": f"{held.index[0]:%d.%m.%Y}", "bis": f"{held.index[-1]:%d.%m.%Y}",
         "je_jahr": {int(y): float(v) for y, v in ahead.items()}, **s}
    steady = min(halves) > 0
    r["belegt"] = bool(a > 0 and t >= PROVEN and steady and r["jahre_vorn"] >= 0.6 * r["jahre"] and r["alpha_doppelte_kosten"] > 0
                       and s["korb"]["sharpe"] > s["spy"]["sharpe"])
    r["kandidat"] = bool(r["belegt"] or (r["ic_t"] >= CANDIDATE and steady))
    return r


def report(results: dict[str, dict], note: str) -> str:
    word = lambda r: "belegt" if r["belegt"] else "Kandidat" if r["kandidat"] else "nein"
    first = next(iter(results.values()))
    out = ["# Körbe aus Firmenzahlen", "", f"{first['von']} bis {first['bis']}, {TOP} Aktien, Haltedauer {HOLD} Handelstage, alles nach Kosten. {note}", "",
           "| Korb | Alpha pro Jahr | t | Hälften | Jahre vorn | bei doppelten Kosten | Rangkorrelation (t) | Urteil |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    out += [f"| {k} | {pct(r['alpha'])} | {num(r['t'])} | {pct(r['haelften'][0])} und {pct(r['haelften'][1])} | {r['jahre_vorn']} von {r['jahre']} | "
            f"{pct(r['alpha_doppelte_kosten'])} | {num(r['ic'], 3)} ({num(r['ic_t'])}) | {word(r)} |" for k, r in results.items()]
    out += ["", "| Korb | Rendite pro Jahr | dieselben Aktien | SPY | Sharpe Ratio (Korb, Aktien, SPY) | Größter Rückgang | Umschlag pro Jahr | Aktien zur Wahl |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    out += [f"| {k} | {pct(r['korb']['rendite'])} | {pct(r['durchschnitt']['rendite'])} | {pct(r['spy']['rendite'])} | "
            f"{num(r['korb']['sharpe'])}, {num(r['durchschnitt']['sharpe'])}, {num(r['spy']['sharpe'])} | {pct(-r['korb']['rueckgang'])} | "
            f"{num(r['umschlag'], 1)} | {num(r['aktien'], 0)} |" for k, r in results.items()]
    years = sorted({y for r in results.values() for y in r["je_jahr"]})
    out += ["", "Vorsprung vor dem Durchschnitt derselben Aktien je Jahr:", "", f"| Jahr | {' | '.join(results)} |", f"| --- |{' --- |' * len(results)}"]
    out += [f"| {y} | {' | '.join(pct(r['je_jahr'].get(y, np.nan)) for r in results.values())} |" for y in years]
    return "\n".join(out) + "\n"


def main(folder: Path) -> None:
    md.HORIZON = HOLD
    panel, _ = md.load_panel(folder)
    with gzip.open(folder / "berichte.json.gz", "rt") as fh:
        reports = json.load(fh)
    guessed = qu.busiest_days(panel, reports)
    by_volume = qu.agreement(panel, guessed, reports) >= qu.MATCH
    raw = qu.raw_closes(folder, panel)
    moves = qu.reactions(panel, guessed if by_volume else qu.filing_days(reports))
    new = qu.features(panel, reports, json.loads((folder / "splits.json").read_text()), raw, moves)
    spy = panel.adj["SPY"].pct_change(fill_method=None)
    results = {}
    for name, score in baskets(panel, new, raw).items():
        md.say(name)
        results[name] = judge(panel, score, spy)
    text = report(results, f"Reaktion auf den Bericht: {'Tag mit dem ungewöhnlichsten Volumen' if by_volume else 'Tag der Einreichung'}.")
    (folder / "koerbe.md").write_text(text)
    (folder / "koerbe.json").write_text(json.dumps(results, indent=1))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
