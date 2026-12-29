"""python -m pytest forschung/trader"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tagehandel as th  # noqa: E402


def kerzen(tage=400, je_tag=78, minuten=5, trend=0.0, seed=0):
    """trend: So stark folgt der Rest des Tages der Richtung der ersten Kerze. Hoch und Tief nach der Verteilung einer Zufallsbewegung."""
    rng, teile, kurs, sigma = np.random.default_rng(seed), [], 100.0, 0.01 / je_tag ** 0.5
    for tag in pd.bdate_range("2024-01-02", periods=tage):
        x = rng.normal(0, sigma, je_tag)
        x[1:] += trend * np.sign(x[0]) * sigma
        c = np.log(kurs) + rng.normal(0, 0.004) + np.cumsum(x)
        o = c - x
        weg = lambda: np.sqrt(x ** 2 - 2 * sigma ** 2 * np.log(rng.random(je_tag)))  # noqa: E731
        zeit = tag + pd.Timedelta(minutes=570) + pd.to_timedelta(np.arange(je_tag) * minuten, unit="min")
        teile.append(pd.DataFrame({"open": np.exp(o), "high": np.exp((o + c + weg()) / 2), "low": np.exp((o + c - weg()) / 2), "close": np.exp(c),
                                   "volume": rng.integers(1000, 9000, je_tag).astype(float)}, zeit))
        kurs = float(np.exp(c[-1]))
    return pd.concat(teile)


def tag(o, h, t, c):
    zeit = pd.date_range("2024-01-02 09:30", periods=len(o), freq="5min")
    return pd.DataFrame({"open": o, "high": h, "low": t, "close": c, "volume": 1.0}, zeit).astype(float)


class Tagehandel(unittest.TestCase):
    def test_zufall_bringt_nichts_und_trend_wird_gefunden(self):
        for regel in (th.ausbruch, th.durchschnittskurs):
            zufall = [th.zeile("", regel(kerzen(seed=s), None), 0.0)["t"] for s in range(10)]
            self.assertLess(abs(np.mean(zufall)), 1.0, regel.__name__)
            self.assertLess(max(map(abs, zufall)), 3.5, regel.__name__)
            self.assertGreater(th.zeile("", regel(kerzen(trend=0.15, seed=1), None), 0.0)["t"], 3.5, regel.__name__)

    def test_ausbruch_von_hand(self):
        o, h, t, c = [100] + [101] * 11, [101] + [102] * 11, [99] + [100.5] * 11, [101] * 11 + [101.5]
        x = th.ausbruch(tag(o, h, t, c), None).iloc[0]                # Kauf 101, Stop 99, Risiko rund 2 %: halbes Depot
        w = 0.01 * 101 / 2
        self.assertAlmostEqual(x["brutto"], w * (101.5 / 101 - 1))
        self.assertAlmostEqual(x["umsatz"], 2 * w)
        t2 = t.copy()
        t2[5] = 98.0
        self.assertAlmostEqual(th.ausbruch(tag(o, h, t2, c), None).iloc[0]["r"], -1)
        o2 = o.copy()
        o2[5] = 98.5                                                   # eröffnet unter dem Stop
        self.assertAlmostEqual(th.ausbruch(tag(o2, h, t2, c), None).iloc[0]["r"], -1.25)
        h2 = h.copy()
        h2[7] = 125
        self.assertAlmostEqual(th.ausbruch(tag(o, h2, t, c), None).iloc[0]["r"], 10)
        fallend = th.ausbruch(tag([101] + [100] * 11, [101] * 12, [99] * 12, [100] * 11 + [99.5]), None, True).iloc[0]
        self.assertEqual((fallend["brutto"], fallend["umsatz"]), (0, 0))

    def test_durchschnittskurs_von_hand(self):
        c = [101.0] * 6 + [90.0] * 6                                   # erst darüber, dann darunter: kaufen, drehen, zum Schluss alles zu
        o = [100.0] + [101.0] * 6 + [90.0] * 5
        x = th.durchschnittskurs(tag(o, np.maximum(o, c), np.minimum(o, c), c), None).iloc[0]
        self.assertAlmostEqual(x["umsatz"], 4)
        self.assertAlmostEqual(x["brutto"], 90 / 101 - 1)

    def test_bericht(self):
        a = kerzen(tage=60)
        text = th.bericht(a, a, kerzen(tage=60, je_tag=390, minuten=1))
        self.assertNotIn("nan", text)
        self.assertEqual(text.count("| Ausbruch, SPY |"), 3)


if __name__ == "__main__":
    unittest.main()
