"""Was kostet das freie Geld des Bots? Zweite Frage aus README.md.

    python grundbestand.py ORDNER     Ordner mit mitglieder.json und kurse/ (Tageskurse der Indexaktien und SPY)
"""
from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "forschung" / "lernen"), str(ROOT / "forschung" / "gewinnziel")]
import auswahl as a  # noqa: E402

ORDER, JE_AKTIE, RESERVE = 0.0017, 0.10, 0.10
AKTIEN, ZIEHUNGEN = 13, 20
ERSTES, LETZTES, MITTE = 2010, 2025, 2018


def depot(trades: dict, prices: dict, fund: np.ndarray, grundbestand: bool) -> tuple[np.ndarray, np.ndarray, int]:
    """Wert je Tag, Anteil in Aktien je Tag, Zahl der Käufe. trades: Kauftag -> [(Aktie, Verkaufstag, Verkaufs- durch Kaufkurs)]."""
    cash, shares, held, value, invested, buys = 1.0, 0.0, {}, np.empty(len(fund)), np.empty(len(fund)), 0
    if grundbestand:
        shares, cash = (1 - RESERVE) * (1 - ORDER) / fund[0], RESERVE

    for d in range(len(fund)):
        for s in [s for s, p in held.items() if p[1] <= d]:
            amount, _, ratio, _ = held.pop(s)
            got = amount * ratio * (1 - ORDER)
            if grundbestand:
                shares += got * (1 - ORDER) / fund[d]
            else:
                cash += got
        stocks = sum(p[0] * prices[s][d] / p[3] for s, p in held.items())
        total = cash + stocks + shares * fund[d]
        for s, sold, ratio in trades.get(d, ()):
            free = shares * fund[d] * (1 - ORDER) if grundbestand else cash - RESERVE * total
            amount = min(JE_AKTIE * total, free)
            if s in held or amount < JE_AKTIE * total / 2:
                continue
            if grundbestand:
                shares -= amount / (1 - ORDER) / fund[d]
            else:
                cash -= amount
            held[s] = (amount * (1 - ORDER), sold, ratio, prices[s][d])
            buys += 1
        stocks = sum(p[0] * prices[s][d] / p[3] for s, p in held.items())
        value[d] = cash + stocks + shares * fund[d]
        invested[d] = stocks / value[d]
    return value, invested, buys


def kennzahlen(value: np.ndarray) -> tuple[float, float]:
    """Rendite pro Jahr und größter Rückgang."""
    years = (len(value) - 1) / 252
    return float((value[-1] / value[0]) ** (1 / years) - 1), float(1 - (value / np.maximum.accumulate(value)).min())


def trades_je_jahr(calendar: list, stocks: list, workers: int) -> dict:
    """{Jahr: {Aktie: [(Kauftag, Verkaufstag, Verkaufs- durch Kaufkurs)]}} für alle 60 Aktien des Jahres, auch ohne Trades."""
    arrays, names = {s[0]: s[1:] for s in stocks}, [s[0] for s in stocks]
    rng, out, jobs = random.Random(a.SEED), {}, {}
    with ProcessPoolExecutor(workers) as pool:
        for y in range(ERSTES, LETZTES + 1):
            start = next(i for i, d in enumerate(calendar) if d[:4] == str(y))
            usable = [s for s in names if (p := np.searchsorted(arrays[s][6], start)) >= 700 and p < len(arrays[s][6]) and arrays[s][5][p]]
            sample = sorted(rng.sample(usable, min(a.SAMPLE, len(usable))))
            series = {s: tuple(x[max(0, (p := np.searchsorted(arrays[s][6], start)) - a.WINDOW):p].tolist() for x in arrays[s][1:5]) for s in sample}
            jobs[y] = (sample, pool.submit(a.lab_choice, series))
        for y, (sample, job) in jobs.items():
            chosen = defaultdict(dict)
            for (s, regime), spec in job.result().items():
                chosen[s][regime] = spec
            rows = pool.map(a.own_trades, [(arrays[s], chosen[s], y) for s in sample])
            out[y] = {s: [(d, x, net + 1 + a.COST) for d, x, net in r] for s, r in zip(sample, rows)}
            print(f"{y}: {sum(len(r) for r in out[y].values())} Trades auf {len(sample)} Aktien", flush=True)
    return out


def main(folder: Path, workers: int = 8) -> None:
    from gewinnziel import load, read
    calendar, stocks = load(folder)
    prices = {}
    for s, _, _, _, _, c, _, pos in stocks:
        full = np.full(len(calendar), np.nan)
        full[pos] = c
        for i in np.flatnonzero(np.isnan(full[pos[0]:pos[-1] + 1])) + pos[0]:
            full[i] = full[i - 1]
        prices[s] = full
    fund = np.array([float(r["adj"]) for r in read(folder / "kurse" / "SPY.csv.gz")])
    years = trades_je_jahr(calendar, stocks, workers)
    begin = next(i for i, d in enumerate(calendar) if d[:4] == str(ERSTES))
    mid = next(i for i, d in enumerate(calendar) if d[:4] == str(MITTE))
    end = next((i for i, d in enumerate(calendar) if d[:4] == str(LETZTES + 1)), len(calendar))
    spans = {"gesamt": (begin, end), "bis 2017": (begin, mid), "ab 2018": (mid, end)}
    out = defaultdict(list)
    for draw in range(ZIEHUNGEN):
        rng, plan = random.Random(draw), defaultdict(list)
        for y, by_stock in years.items():
            for s in rng.sample(sorted(by_stock), min(AKTIEN, len(by_stock))):
                for d, x, ratio in by_stock[s]:
                    plan[d].append((s, x, ratio))
        for name, (i, j) in spans.items():
            part = {d - i: [(s, x - i, r) for s, x, r in t] for d, t in plan.items() if i <= d < j}
            local = {s: p[i:j] for s, p in prices.items()}
            idle, invested, buys = depot(part, local, fund[i:j], False)
            base, _, _ = depot(part, local, fund[i:j], True)
            only, _, _ = depot({}, local, fund[i:j], True)
            out[name].append({"anteil": float(invested.mean()), "kaeufe": buys / ((j - i) / 252), "heute": kennzahlen(idle),
                              "mit": kennzahlen(base), "nur": kennzahlen(only), "spy": kennzahlen(fund[i:j])})
    print(json.dumps(out))
    for name, rows in out.items():
        pick = lambda key, k: np.array([r[key][k] for r in rows])
        share, buys = np.array([r["anteil"] for r in rows]), np.array([r["kaeufe"] for r in rows])
        print(f"\n{name}: in Aktien {share.mean():.1%} ({share.min():.1%} bis {share.max():.1%}), Käufe je Jahr {buys.mean():.1f}")
        for key, label in (("heute", "heute"), ("mit", "mit Grundbestand"), ("nur", "nur Grundbestand"), ("spy", "100 % SPY")):
            g, dd = pick(key, 0), pick(key, 1)
            print(f"  {label:17} {g.mean():+.1%} pro Jahr ({g.min():+.1%} bis {g.max():+.1%}), größter Rückgang {dd.mean():.1%} (bis {dd.max():.1%})")
        print(f"  mit besser als heute: {(pick('mit', 0) > pick('heute', 0)).sum()}/{len(rows)}, "
              f"Trades besser als nur Grundbestand: {(pick('mit', 0) > pick('nur', 0)).sum()}/{len(rows)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
