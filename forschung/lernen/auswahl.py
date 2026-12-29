"""Welche Regel wählt Strategien aus, die danach wirklich besser sind? Prüfplan in README.md."""

from __future__ import annotations

import random
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "forschung" / "gewinnziel")]
from trbstfa.fees import FeeModel  # noqa: E402
from trbstfa.lab import pooled_ranking, research_symbol  # noqa: E402
from trbstfa.levels import Planner  # noqa: E402
from trbstfa.regime import REGIMES, classify  # noqa: E402
from trbstfa.strategies import candidate_grid  # noqa: E402

COST, MAX_STOP, SAMPLE, SEED, TOP = 0.0034, 0.08, 60, 2026, 5
FIRST, LAST, YEARS, WINDOW = 2010, 2025, 5, 1260


def stock(args):
    """Trades jedes Kandidaten je Marktlage: (Strategie, Marktlage, Kauftag, Verkaufstag, Ergebnis nach Kosten)."""
    dates, o, h, l, c, member, pos = args
    c, h, l, o = c.tolist(), h.tolist(), l.tolist(), o.tolist()
    planner = Planner(c, h, l, MAX_STOP, o)
    regimes = classify(c)
    results = {}
    for t in range(240, len(c) - 1):
        trade = planner._trade(t) if member[t] else None
        if trade and trade[0] < len(c):  # am Ende noch offene Trades zählen nicht
            results[t] = (int(pos[t + 1]), int(pos[trade[0]]), trade[1] / c[t + 1] - 1 - COST)
    rows = []
    for k, spec in enumerate(candidate_grid()):
        signal = planner.signal(spec)
        for r, regime in enumerate(REGIMES):
            free = 0
            for t in range(240, len(c) - 1):
                new = signal[t] == 1 and regimes[t] == regime and not (signal[t - 1] == 1 and regimes[t - 1] == regime)
                if new and t >= free and t in results:
                    rows.append((k, r, *results[t]))
                    free = planner._trade(t)[0]
    return rows


def lab_choice(args):
    """Repertoire des heutigen Labors: {(Aktie, Marktlage): Nummer der Strategie}. Neue Varianten zählen mit ihren eigenen Parametern."""
    series = args
    fees = FeeModel()
    planners = {s: Planner(c, h, l, MAX_STOP, o) for s, (o, h, l, c) in series.items()}
    closes = {s: v[3] for s, v in series.items()}
    ranking = pooled_ranking(closes, fees, planners=planners)
    out = {}
    for s, c in closes.items():
        for o in research_symbol(s, c, fees, ranking=ranking, planner=planners[s]).outcomes:
            if o.evaluation:
                out[s, o.regime] = o.evaluation.spec
    return out


def own_trades(args):
    """Trades einer Aktie im Folgejahr mit den Strategien, die das Labor für sie gewählt hat."""
    (dates, o, h, l, c, member, pos), chosen, year = args
    c, h, l, o = c.tolist(), h.tolist(), l.tolist(), o.tolist()
    planner, regimes, rows = Planner(c, h, l, MAX_STOP, o), classify(c), []
    for regime, spec in chosen.items():
        signal, free = planner.signal(spec), 0
        for t in range(240, len(c) - 1):
            new = signal[t] == 1 and regimes[t] == regime and not (signal[t - 1] == 1 and regimes[t - 1] == regime)
            if dates[t][:4] != str(year) or not new or t < free or not member[t]:
                continue
            trade = planner._trade(t)
            if trade:
                free = trade[0]
                if trade[0] < len(c):
                    rows.append((int(pos[t + 1]), int(pos[trade[0]]), trade[1] / c[t + 1] - 1 - COST))
    return rows


def market(stocks: list, days: int) -> np.ndarray:
    """Wert eines Korbs, der jeden Tag alle Indexaktien gleich gewichtet hält."""
    total, count = np.zeros(days), np.zeros(days)
    for dates, o, h, l, c, member, pos in stocks:
        ok = member[:-1]
        np.add.at(total, pos[1:][ok], (c[1:] / c[:-1] - 1)[ok])
        np.add.at(count, pos[1:][ok], 1)
    return np.cumprod(1 + total / np.maximum(count, 1))


def monthly_t(months, values) -> tuple[float, float, int]:
    """Mittel je Trade und t-Wert aus Monatssummen (geclustert), damit gleichzeitige Trades nicht als unabhängig gelten."""
    values, months = np.asarray(values, float), np.asarray(months)
    if len(values) < 2:
        return (float(values.mean()) if len(values) else 0.0), 0.0, len(values)
    mean = values.mean()
    _, index = np.unique(months, return_inverse=True)
    sums = np.bincount(index, values - mean)
    n = len(sums)
    se = np.sqrt((sums ** 2).sum() * n / max(n - 1, 1)) / len(values)
    return float(mean), float(mean / se) if n >= 12 and se > 0 else 0.0, len(values)


def main(folder: Path) -> None:
    from gewinnziel import load
    calendar, stocks = load(folder)
    month = np.array([int(d[:4]) * 12 + int(d[5:7]) for d in calendar])
    year_start = {y: next(i for i, d in enumerate(calendar) if d[:4] == str(y)) for y in range(FIRST - YEARS, LAST + 1)}
    year_start[LAST + 1] = next((i for i, d in enumerate(calendar) if d[:4] == str(LAST + 1)), len(calendar))
    names = [s[0] for s in stocks]
    arrays = {s[0]: s[1:] for s in stocks}
    print(f"{len(stocks)} Aktien, {calendar[0]} bis {calendar[-1]}", flush=True)
    with ProcessPoolExecutor() as pool:
        done = list(pool.map(stock, [arrays[s] for s in names], chunksize=4))
        level = market([s[1:] for s in stocks], len(calendar))
        rows = np.array([(i, *r) for i, rs in enumerate(done) for r in rs])
        who, spec, regime, day, sold = (rows[:, i].astype(int) for i in range(5))
        net = rows[:, 5]
        edge = net - (level[sold] / level[day] - 1)
        print(f"{len(rows)} Trades aller Kandidaten", flush=True)
        picks = defaultdict(list)
        sample_rows, rng, combos = {}, random.Random(SEED), [(k, r) for k in range(len(candidate_grid())) for r in range(len(REGIMES))]
        groups = {kr: np.flatnonzero((spec == kr[0]) & (regime == kr[1])) for kr in combos}
        jobs = {}
        for y in range(FIRST, LAST + 1):
            a, b = year_start[y], year_start[y + 1]
            usable = [s for s in names if (p := np.searchsorted(arrays[s][6], a)) >= 700 and p < len(arrays[s][6]) and arrays[s][5][p]]
            sample = sorted(rng.sample(usable, min(SAMPLE, len(usable))))
            sample_rows[y] = np.isin(who, [names.index(s) for s in sample])
            series = {}
            for s in sample:
                p = np.searchsorted(arrays[s][6], a)
                series[s] = tuple(x[max(0, p - WINDOW):p].tolist() for x in arrays[s][1:5])
            jobs[y] = (sample, pool.submit(lab_choice, series))
            for label, since in (("gesamt", year_start[max(y - YEARS, FIRST - YEARS)]), ("gesamt_lang", 0)):
                for r in range(len(REGIMES)):
                    scored = []
                    for k in range(len(candidate_grid())):
                        g = groups[k, r]
                        g = g[(day[g] >= since) & (sold[g] < a)]
                        mean, t, n = monthly_t(month[day[g]], edge[g])
                        if n >= 30:
                            scored.append((t, k))
                    scored.sort(reverse=True)
                    sets = {label: [k for t, k in scored[:TOP] if t >= 2]}
                    if label == "gesamt":
                        sets |= {"beste": [k for _, k in scored[:TOP]], "letzte_verlierer": [k for _, k in scored[-TOP:]],
                                 "alle": range(len(candidate_grid()))}
                    for rule, ks in sets.items():
                        for k in ks:
                            g = groups[k, r]
                            picks[rule].append(g[(day[g] >= a) & (day[g] < b)])
        lab = []
        for y, (sample, job) in jobs.items():
            chosen = defaultdict(dict)
            for (s, r), sp in job.result().items():
                chosen[s][r] = sp
            for rs in pool.map(own_trades, [(arrays[s], chosen[s], y) for s in sample if chosen[s]]):
                lab += rs
            print(f"Labor {y}: {len(chosen)} Aktien mit Strategie", flush=True)
    split = year_start[2018]
    in_sample = np.zeros(len(rows), bool)
    for y, mask in sample_rows.items():
        in_sample |= mask & (day >= year_start[y]) & (day < year_start[y + 1])

    def line(name, d, e, n):
        parts = [monthly_t(month[d[m]], e[m]) for m in (np.ones(len(d), bool), d < split, d >= split)]
        print(f"| {name} | {len(d)} | {n.mean() * 100 if len(n) else 0:+.2f} % | {parts[0][0] * 100:+.2f} % | {parts[0][1]:.1f} | "
              f"{parts[1][0] * 100:+.2f} % | {parts[2][0] * 100:+.2f} % |", flush=True)

    print("| Regel | Trades | netto je Trade | Vorsprung | t | bis 2017 | ab 2018 |\n| --- | --- | --- | --- | --- | --- | --- |")
    for title, limit in (("", np.ones(len(rows), bool)), (", 60 Aktien", in_sample)):
        for rule in ("gesamt", "gesamt_lang", "beste", "alle", "letzte_verlierer"):
            g = np.unique(np.concatenate(picks[rule])) if picks[rule] else np.array([], int)
            g = g[limit[g]]
            line(rule + title, day[g], edge[g], net[g])
    d, x, n = np.array([r[0] for r in lab], int), np.array([r[1] for r in lab], int), np.array([r[2] for r in lab], float)
    line("labor, 60 Aktien", d, n - (level[x] / level[d] - 1), n)


def table(folder: Path) -> None:
    """Was seit Beginn der Kursdaten je Strategie und Marktlage geschah, für den Bot (src/trbstfa/wissen.json). Nur Mittelwerte, keine Kurse.
    Der t-Wert rechnet mit Quartalen, weil sich die Haltedauern benachbarter Monate überschneiden."""
    import json

    from gewinnziel import load
    calendar, stocks = load(folder)
    quarter = np.array([int(d[:4]) * 4 + (int(d[5:7]) - 1) // 3 for d in calendar])
    with ProcessPoolExecutor() as pool:
        rows = np.array([r for rs in pool.map(stock, [s[1:] for s in stocks], chunksize=4) for r in rs])
    level = market([s[1:] for s in stocks], len(calendar))
    spec, regime, day, sold = (rows[:, i].astype(int) for i in range(4))
    edge = rows[:, 4] - (level[sold] / level[day] - 1)
    grid = candidate_grid()
    groups = {f"{g.label()}|{r}": (spec == k) & (regime == i) for k, g in enumerate(grid) for i, r in enumerate(REGIMES)}
    for family in dict.fromkeys(g.family for g in grid):
        member = np.isin(spec, [k for k, g in enumerate(grid) if g.family == family])
        groups |= {f"{family}|{r}": member & (regime == i) for i, r in enumerate(REGIMES)}
    out = {}
    for name, m in groups.items():
        mean, t, n = monthly_t(quarter[day[m]], edge[m])
        if n >= 30:
            out[name] = [n, round(rows[m, 4].mean() * 100, 2), round(mean * 100, 2), round(t, 1)]
    print(json.dumps({"von": calendar[0], "bis": calendar[-1], "aktien": len(stocks), "haltetage": round(float((sold - day).mean()), 1),
                      "strategien": out}, ensure_ascii=False))


if __name__ == "__main__":
    (table if sys.argv[2:] == ["tabelle"] else main)(Path(sys.argv[1]))
