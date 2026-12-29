"""Selbsttest: Auf Zufallskursen kein Vorsprung vor Kosten, eine eingebaute Erholung muss gefunden werden. Dazu ein Trade von Hand."""

import numpy as np

from ruecksetzer import COST, market, measure, trades

import test_auswahl

if __name__ == "__main__":
    c = np.array([100.0] * 150 + [100, 98, 94, 95, 96, 97, 98, 99, 100, 100])
    hand = (np.array(["2015-01-01"] * len(c)), c, c, c, c, np.ones(len(c), bool), np.arange(len(c)))
    (buy, sell, net), = trades(hand, False)
    assert (buy, sell) == (153, 158) and abs(net - (100 / 95 - 1 - COST)) < 1e-12
    for stop in (False, True):
        for rebound, ok in ((0.0, lambda t: abs(t) < 3), (0.006, lambda t: t > 4)):
            data = [test_auswahl.prices(seed, rebound) for seed in range(80)]
            rows = [r for s in data for r in trades(s, stop)]
            level = market(data, 3000)
            _, edge, t, n = measure(rows, level, np.arange(3000) // 63)
            gross = [r[2] + COST - (level[r[1]] / level[r[0]] - 1) for r in rows]
            from auswahl import monthly_t
            mean, t, n = monthly_t([r[0] // 63 for r in rows], gross)
            print(f"Stop {stop}, Erholung {rebound:.1%} je Tag: {mean:+.2%} vor Kosten, t {t:.1f}, {n} Trades")
            assert ok(t)
