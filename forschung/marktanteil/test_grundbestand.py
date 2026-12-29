"""python -m pytest forschung/marktanteil"""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import grundbestand as g  # noqa: E402

C = g.ORDER


class Grundbestand(unittest.TestCase):
    fund = np.array([100.0, 110.0, 110.0, 121.0])
    prices = {"A": np.array([10.0, 10.0, 11.0, 12.0])}

    def test_ohne_trades(self):
        value, invested, buys = g.depot({}, self.prices, self.fund, False)
        np.testing.assert_allclose(value, 1.0)
        self.assertEqual((invested.max(), buys), (0, 0))
        value, _, _ = g.depot({}, self.prices, self.fund, True)
        self.assertAlmostEqual(value[-1], 0.1 + 0.9 * (1 - C) * 1.21)

    def test_ein_trade_ohne_grundbestand(self):
        value, invested, buys = g.depot({1: [("A", 3, 1.2)]}, self.prices, self.fund, False)
        self.assertEqual(buys, 1)
        self.assertAlmostEqual(value[2], 0.9 + 0.1 * (1 - C) * 1.1)
        self.assertAlmostEqual(value[3], 0.9 + 0.1 * (1 - C) * 1.2 * (1 - C))
        self.assertEqual(invested[3], 0)

    def test_ein_trade_mit_grundbestand_kostet_vier_orders(self):
        start = 0.9 * (1 - C) * 1.1
        total = 0.1 + start
        value, _, _ = g.depot({1: [("A", 3, 1.2)]}, self.prices, self.fund, True)
        rest = (start - 0.1 * total / (1 - C)) * 1.1
        self.assertAlmostEqual(value[3], 0.1 + rest + 0.1 * total * (1 - C) * 1.2 * (1 - C) * (1 - C))

    def test_hoechstens_neunzig_prozent_in_aktien(self):
        prices = {str(i): np.full(4, 10.0) for i in range(12)}
        plan = {0: [(s, 9, 1.0) for s in prices]}
        for base in (False, True):
            _, invested, buys = g.depot(plan, prices, np.full(4, 100.0), base)
            self.assertLessEqual(invested.max(), 0.901)
            self.assertIn(buys, (8, 9))

    def test_kennzahlen(self):
        growth, drop = g.kennzahlen(np.r_[1.0, 2.0, 1.0, np.full(250, 1.1)])
        self.assertAlmostEqual(growth, 0.1)
        self.assertAlmostEqual(drop, 0.5)


if __name__ == "__main__":
    unittest.main()
