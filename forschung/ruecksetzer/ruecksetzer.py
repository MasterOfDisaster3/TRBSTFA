"""Erholt sich eine Aktie nach einem schnellen Fall stärker als der Markt? Prüfplan in README.md."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "forschung" / "gewinnziel"), str(ROOT / "forschung" / "lernen")]
from auswahl import COST, MAX_STOP, market, monthly_t  # noqa: E402
from trbstfa.levels import LOOKBACK, LOW_DAYS, plan_trade  # noqa: E402
from trbstfa.paper_runner import DEFAULT_WATCHLIST  # noqa: E402
from trbstfa.study import STUDY_UNIVERSE  # noqa: E402

FALL, DAYS, HOLD, END = -0.05, 3, 5, "2023-12-31"


def trades(stock, stop: bool) -> list[tuple[int, int, float]]:
    """(Kauftag, Verkaufstag, Ergebnis nach Kosten)"""
    dates, o, h, l, c, member, pos = stock
    change = np.full(len(c), np.nan)
    change[DAYS:] = c[DAYS:] / c[:-DAYS] - 1
    out, free = [], 0
    for t in np.flatnonzero((change[1:] < FALL) & (change[:-1] >= FALL)) + 1:
        buy, sell = t + 1, t + 1 + HOLD
        if t < free or sell >= len(c) or dates[sell] > END or not (member[t] and member[buy]):
            continue
        price = c[sell]
        if stop:
            plan = plan_trade(h[max(0, t - LOOKBACK + 1):t + 1].tolist(), l[max(0, t - LOW_DAYS + 1):t + 1].tolist(), c[buy], MAX_STOP)
            if plan is None or plan.refusal:
                continue
            hit = next((d for d in range(buy + 1, sell + 1) if l[d] <= plan.stop), None)
            if hit:
                sell, price = hit, min(plan.stop, o[hit])
        out.append((int(pos[buy]), int(pos[sell]), price / c[buy] - 1 - COST))
        free = sell
    return out


def measure(rows, level, quarter) -> tuple[float, float, float, int]:
    day, sold, net = (np.array(x) for x in zip(*rows))
    edge = net - (level[sold] / level[day] - 1)
    mean, t, n = monthly_t(quarter[day], edge)
    return float(net.mean()), mean, t, n


def main(folder: Path) -> None:
    from gewinnziel import load
    calendar, stocks = load(folder)
    level = market([s[1:] for s in stocks], len(calendar))
    known = {*DEFAULT_WATCHLIST, *STUDY_UNIVERSE}
    fresh = [s[1:] for s in stocks if s[0] not in known]
    days = np.array(calendar)
    quarter = np.array([int(d[:4]) * 4 + (int(d[5:7]) - 1) // 3 for d in calendar])
    print(f"{len(fresh)} Aktien, {calendar[0]} bis {END}")
    print("| Regel | Zeit | Trades | netto | Vorsprung | t |\n| --- | --- | ---: | ---: | ---: | ---: |")
    for name in ("ohne_stop", "mit_stop"):
        rows = [r for s in fresh for r in trades(s, name == "mit_stop")]
        parts, result = {"alle": ("0", "9"), "bis 2013": ("0", "2014"), "ab 2014": ("2014", "9"), "vor 11/2017": ("0", "2017-11")}, {}
        for label, (a, b) in parts.items():
            mine = [r for r in rows if a <= days[r[0]] < b]
            net, edge, t, n = result[label] = measure(mine, level, quarter)
            print(f"| {name} | {label} | {n} | {net:+.2%} | {edge:+.2%} | {t:.1f} |")
        ok = result["alle"][1] > 0 and result["alle"][2] >= 3 and result["bis 2013"][1] > 0 and result["ab 2014"][1] > 0
        print(f"| {name} | Urteil | {'bestätigt' if ok else 'nicht bestätigt'} | | | |")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
