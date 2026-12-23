"""Gleitender Durchschnitt: keine Signale aus Rundungsresten."""

import math
import random
import unittest

from trbstfa.strategies import _sma, short_rsi, short_sma_cross, sma_cross, trend_filtered_rsi


def naive(values, n):
    return [None if i < n - 1 else math.fsum(values[i - n + 1:i + 1]) / n for i in range(len(values))]


class SmaTest(unittest.TestCase):
    def test_constant_prices_never_give_a_signal(self):
        rng = random.Random(7)
        levels = [round(1 + i * 7.37, 2) for i in range(100)] + [rng.uniform(0.0001, 100_000) for _ in range(100)]
        rules = [sma_cross(5, 30), sma_cross(50, 200), short_sma_cross(5, 50), trend_filtered_rsi(2, 30, 70, 200), short_rsi(2, 70, 30, 50)]
        for price in levels:
            closes = [price] * 400
            for n in (5, 30, 200):
                self.assertEqual(set(_sma(closes, n)[n - 1:]), {price}, (price, n))
            for rule in rules:
                self.assertEqual(set(rule(closes)), {0}, price)

    def test_flat_stretch_after_movement_gives_no_signal(self):
        closes = [100 + math.sin(i) * 30.7 for i in range(300)] + [52.59] * 300
        self.assertEqual(set(sma_cross(5, 30)(closes)[330:]), {0})

    def test_matches_the_simple_calculation_on_random_series(self):
        rng = random.Random(11)
        for _ in range(20):
            price, closes = rng.uniform(0.01, 5000), []
            for _ in range(400):
                price *= math.exp(rng.gauss(0, 0.03))
                closes.append(price if rng.random() < 0.5 else round(price, 2) or 0.01)
            for n in (1, 2, 20, 300):
                for got, want in zip(_sma(closes, n), naive(closes, n), strict=True):
                    if want is None:
                        self.assertIsNone(got)
                    else:
                        self.assertTrue(math.isclose(got, want, rel_tol=1e-9), (got, want, n))

    def test_edges(self):
        self.assertEqual(_sma([], 3), [])
        self.assertEqual(_sma([1.0, 2.0], 3), [None, None])
        self.assertEqual(_sma([1, 2, 3], 3), [None, None, 2.0])  # ganze Zahlen
        self.assertEqual(_sma([0.0, 0.0, -4.0], 2), [None, 0.0, -2.0])
        self.assertEqual(_sma([2.0 ** 60, 2.0 ** 61], 2), [None, 1.5 * 2.0 ** 60])


if __name__ == "__main__":
    unittest.main()
