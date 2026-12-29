"""Selbsttest: Auf Zufallskursen darf sich nichts fortsetzen, bei eingebauter Erholung nach Kursstürzen muss die Auswahl sie finden."""

import random
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import numpy as np

from versuche import Table, answers, market, one_stock, pool_of_rules, report, study

import test_auswahl

DAYS, YEARS, STOCKS = 252 * 12, 12, 51


def run(rebound: float, specs, parents: int, seed: int) -> dict:
    rng, stocks = np.random.default_rng(1), []
    for i in range(STOCKS):
        _, o, h, l, c, member, pos = test_auswahl.prices(seed + i, rebound, DAYS)
        stocks.append((np.array(["2010-01-04"] * DAYS), o, h, l, c, rng.lognormal(10, 0.4, DAYS), member, pos))
    level = market([(s[0], *s[1:5], *s[6:]) for s in stocks], DAYS)
    quarter = np.arange(DAYS) // 63 + 2000 * 4
    table = Table(STOCKS // 17, len(specs), 2000, YEARS * 4)
    with ProcessPoolExecutor() as pool:
        for i, rows in enumerate(pool.map(partial(one_stock, specs=specs, level=level, quarter=quarter), stocks)):
            table.add(i // 17, rows)
    print(f"\nErholung {rebound:.1%} je Tag, {int(table.n.sum())} Trades")
    found = study(table, parents, range(2005, 2000 + YEARS))
    report(found, 2009)
    return {(a, b): (parts, ok) for _, a, b, parts, ok in answers(found, 2009)}


if __name__ == "__main__":
    specs, parents = pool_of_rules(int(sys.argv[1]) if len(sys.argv) > 1 else 60)
    assert len(set(specs)) == len(specs) == 2 * parents
    nothing = run(0.0, specs, parents, 0)
    assert not any(ok for _, ok in nothing.values())
    built_in = run(0.006, specs, parents, 1000)
    assert built_in["vorn", "hinten"][1] and built_in["behalten_600", "verworfen_600"][0][0][0] > 0
    print("\nSelbsttest bestanden")
