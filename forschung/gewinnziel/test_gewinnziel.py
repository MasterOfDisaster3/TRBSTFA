import csv
import gzip
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import numpy as np

import gewinnziel as g

A = lambda *v: np.array(v, float)


class ExitTests(unittest.TestCase):
    def test_stop_before_target_on_same_day(self):
        x = g.exit_trade(A(100, 100), A(100, 120), A(100, 90), A(100, 100), 0, 92, 116, None)
        self.assertEqual(x, (1, 92.0, "stop"))

    def test_target_and_gap(self):
        self.assertEqual(g.exit_trade(A(100, 100, 100), A(100, 105, 117), A(100, 99, 99), A(100, 104, 110), 0, 92, 116, None), (2, 116.0, "ziel"))
        self.assertEqual(g.exit_trade(A(100, 80), A(100, 85), A(100, 79), A(100, 84), 0, 92, 116, None), (1, 80.0, "stop"))

    def test_trailing_stop_uses_only_past_highs(self):
        o, h, l, c = A(100, 100, 118), A(100, 120, 119), A(100, 95, 110), A(100, 119, 111)
        self.assertEqual(g.exit_trade(o, h, l, c, 0, 92, None, 0.08), (2, 120 * 0.92, "stop"))

    def test_signal_exit_next_close(self):
        c = A(100, 101, 102, 103)
        self.assertEqual(g.exit_trade(c, c, c, c, 0, 92, None, None, np.array([1, 0, 0, 0])), (2, 102.0, "signal"))

    def test_open_trade_ends_with_data(self):
        c = A(100, 101, 102)
        self.assertEqual(g.exit_trade(c, c, c, c, 0, 92, 200, None), (2, 102.0, "ende"))
        self.assertIsNone(g.exit_trade(c, c, c, c, 2, 92, 200, None))

    def test_channel_matches_polyfit_and_ignores_future(self):
        c = np.exp(np.cumsum(np.random.default_rng(1).normal(0.001, 0.02, 200)))
        slope, mid, sd = g.channel(c)
        y = np.log(c[90:150])
        b, a = np.polyfit(range(60), y, 1)
        self.assertAlmostEqual(slope[149], b)
        self.assertAlmostEqual(mid[149], a + 59 * b)
        self.assertAlmostEqual(sd[149], (y - a - b * np.arange(60)).std())
        self.assertEqual(g.channel_entries(c)[0][:150].tolist(), g.channel_entries(c[:150])[0].tolist())

    def test_chart_levels_use_next_swing_high_and_no_future(self):
        h = np.full(60, 100.0)
        h[20], h[35] = 130.0, 115.0
        l, c = h - 2, h - 1
        c[50:52] = 104.0
        stop, target = g.chart_levels(h, l, c, 50, 51)
        self.assertAlmostEqual(stop, 98 * 0.995)
        self.assertEqual(target, 115.0)
        h[52:] = 105.0  # Zukunft ändert nichts
        self.assertEqual(g.chart_levels(h, l, c, 50, 51), (stop, target))
        h[[20, 35]] = 100.0  # kein Widerstand: doppeltes Risiko
        self.assertAlmostEqual(g.chart_levels(h, l, c, 50, 51)[1], 104 + 2 * (104 - stop))

    def test_depot_costs_and_slots(self):
        v = g.depot({0: [("A", 2, 1.1)]}, {"A": A(100, 105, 110)}, 3, 0)
        self.assertAlmostEqual(v[-1], 0.9 + 0.1 * 1.1 * (1 - g.COST) ** 2)

    def test_random_walk_shows_no_edge(self):
        """Ganzer Ablauf auf zufälligen Kursen ohne Muster: Keine Variante darf deutlich gewinnen."""
        self.addCleanup(setattr, g, "COST", g.COST)
        g.COST = 0.0  # mit Kosten gewinnt auf Zufallskursen, wer seltener handelt
        rng, start = np.random.default_rng(5), date(2005, 1, 3)
        days = [d for d in (start + timedelta(days=i) for i in range(6000)) if d.weekday() < 5]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "kurse").mkdir()
            names = ["SPY"] + [f"S{i}" for i in range(24)]
            (folder / "mitglieder.json").write_text(json.dumps([["2004-01-01", names[1:]]]))
            for n in names:
                c = 100 * np.exp(np.cumsum(rng.normal(0, 0.015, len(days))))
                o = c * np.exp(rng.normal(0, 0.003, len(days)))
                hi, lo = np.maximum(o, c) * 1.004, np.minimum(o, c) * 0.996
                with gzip.open(folder / "kurse" / f"{n}.csv.gz", "wt", newline="") as fh:
                    w = csv.writer(fh)
                    w.writerow(["date", "open", "high", "low", "close", "adj", "volume"])
                    w.writerows([d.isoformat(), a, b, x, y, y, 1] for d, a, b, x, y in zip(days, o, hi, lo, c))
            g.main(folder)
            text = (folder / "gewinnziel.md").read_text()
        self.assertLessEqual(text.count("| hilft |") + text.count("| schadet |"), 3)  # 28 Vergleiche, gut einer trifft zufällig
        self.assertEqual(text.count("Verhältnis allein"), 4)


if __name__ == "__main__":
    unittest.main()
