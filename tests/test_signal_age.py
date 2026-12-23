import unittest
from datetime import datetime, timedelta, timezone

from trbstfa.models import MarketSnapshot
from trbstfa.models import Bar, Mode, Side
from trbstfa.paper_runner import RepertoireBrain
from trbstfa.strategies import signal_age

UP = [100 * 1.002 ** i * (1.004 if i % 2 else 1.0) for i in range(320)]


def propose(closes, held=0.0):
    start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    bars = [Bar(start + timedelta(days=i), c, c, c * 0.985, c, 1.0) for i, c in enumerate(closes)]
    entry = {"family": "rsi_reversion", "params": [5, 20, 70]}
    brain = RepertoireBrain({"AAA": {r: entry for r in ("aufwaerts", "seitwaerts", "abwaerts", "volatil")}}, {"AAA": held})
    return brain.propose(MarketSnapshot("AAA", "USD", closes[-1], {"1d": bars}, time=bars[-1].time), Mode.SINGLE_STOCK), brain


class SignalAgeTests(unittest.TestCase):
    def test_age_counts_bars_in_same_regime(self):
        a = "auf"
        self.assertEqual(signal_age([0, 1], [a, a]), 0)
        self.assertEqual(signal_age([0, 1, 1, 1], [a] * 4), 2)
        self.assertEqual(signal_age([1, 1, 1], ["volatil", a, a]), 1)

    def test_buys_new_signal_but_not_a_missed_one(self):
        """Fall AAPL: Signal am 14.12., gekauft zum Kurs vom 18.12."""
        dip = UP + [UP[-1] * f for f in (0.99, 0.98, 0.965, 0.95)]
        first = next(n for n in range(321, 325) if propose(dip[:n])[0])
        self.assertEqual(propose(dip[:first])[0].side, Side.BUY)
        flat = dip[:first] + [dip[first - 1] * (1 + 0.0002 * i) for i in range(1, 5)]
        self.assertIsNotNone(propose(flat[:first + 1])[0])
        late, brain = propose(flat)
        self.assertEqual((late, brain.last_signal["AAA"], brain.last_why["AAA"]), (None, 1, "signal_zu_alt"))
        self.assertIsNone(propose(flat, held=5)[0])  # gehaltene Aktie bleibt, solange das Signal steht


if __name__ == "__main__":
    unittest.main()
