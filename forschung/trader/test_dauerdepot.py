"""python -m pytest forschung/trader"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dauerdepot as dd  # noqa: E402


def monate(n=600, seed=0):
    rng = np.random.default_rng(seed)
    i = pd.period_range("1977-01", periods=n, freq="M")
    return pd.DataFrame({"aktien": rng.normal(0.008, 0.045, n), "geld": 0.003, "gold": rng.normal(0.003, 0.045, n), "mittel": rng.normal(0.003, 0.02, n), "lang": rng.normal(0.003, 0.035, n)}, i)


class Dauerdepot(unittest.TestCase):
    def test_anleihe(self):
        i = pd.period_range("2000-01", periods=4, freq="M")
        r = dd.anleihe(pd.Series([6.0, 6.0, 7.0, 6.0], i), 30)
        self.assertAlmostEqual(r.iloc[1], 1.03 ** (1 / 6) - 1, places=9)
        self.assertAlmostEqual(r.iloc[2], -0.1195, delta=0.002)  # von Hand: Kurs 87,53 zu 7 %, dazu ein Monat Zins
        self.assertGreater(r.iloc[3], 0.13)

    def test_depot_von_hand(self):
        r = pd.DataFrame({"a": [0.1, 0.0, 0.1], "b": [0.0, 0.0, 0.0]}, pd.period_range("2000-01", periods=3, freq="M"))
        d = dd.depot(r, {"a": 0.5, "b": 0.5}, 12)
        self.assertAlmostEqual(d.iloc[0], 0.05)
        self.assertAlmostEqual(d.iloc[2], 0.1 * 0.55 / 1.05)  # ohne Angleichen ist der Anteil gewachsen
        self.assertAlmostEqual(dd.depot(r, {"a": 0.5, "b": 0.5}, 1).iloc[2], 0.05)
        self.assertAlmostEqual(dd.depot(r, {"a": 0.5, "b": 0.5}, 12, 0.01).iloc[0], 1.05 * 0.99 - 1)

    def test_zufall_wird_selten_bestaetigt(self):
        urteile = [dd.urteil(dd.messen(monate(seed=s), "1978-01", "1994-12")) for s in range(60)]
        self.assertLess(urteile.count("bestätigt"), 8)
        gut = monate()
        gut["gold"] += 0.02
        self.assertEqual(dd.urteil(dd.messen(gut, "1978-01", "1994-12")), "bestätigt")

    def test_dateien_lesen_und_bericht(self):
        with tempfile.TemporaryDirectory() as o:
            o = Path(o)
            (o / "french-taeglich").mkdir()
            (o / "trader" / "dauerdepot").mkdir(parents=True)
            tage = pd.bdate_range("1977-01-03", "2026-11-30")
            rng = np.random.default_rng(1)
            (o / "french-taeglich" / "F-F_Research_Data_3_Factors_daily.csv").write_text(
                "Kopf\n\n,Mkt-RF,SMB,HML,RF\n" + "\n".join(f"{t:%Y%m%d},{rng.normal(0.03, 1):.2f},0,0,0.01" for t in tage) + "\n\nCopyright\n")
            m = pd.period_range("1976-12", "2026-11", freq="M")
            pd.DataFrame({"Date": m.astype(str), "Price": 300 * np.cumprod(1 + rng.normal(0.003, 0.03, len(m)))}).to_csv(o / "trader/dauerdepot/gold.csv", index=False)
            for n in ("TNX", "TYX"):
                pd.DataFrame({"date": tage, "close": 6 + np.cumsum(rng.normal(0, 0.01, len(tage)))}).to_csv(o / f"trader/dauerdepot/{n}.csv.gz", index=False)
            r = dd.lade(o)
            text = dd.bericht([dd.messen(r, *z) for z in dd.ANSICHT])
            self.assertNotIn("nan", text)
            self.assertIn("1988-01 bis 2004-12", text)


if __name__ == "__main__":
    unittest.main()
