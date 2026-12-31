"""python -m pytest forschung/trader"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fondsdepots as fd  # noqa: E402


def kurse(seed=0, start="2003-06-02", ende="2026-12-28", trend=0.0):
    rng, tage = np.random.default_rng(seed), pd.bdate_range(start, ende)
    n = len(fd.NAMEN)
    drift = np.repeat(rng.choice([-trend, trend], (len(tage) // 250 + 1, n)), 250, axis=0)[:len(tage)]
    x = rng.normal(0.0002, 0.006, (len(tage), 1)) + rng.normal(0, 0.007, (len(tage), n)) + drift
    return pd.DataFrame(50 * np.cumprod(1 + x, axis=0), tage, fd.NAMEN)


def monate(**zuletzt):
    """13 Monate zu 100, dann heute die angegebenen Kurse."""
    m = pd.DataFrame(100.0, pd.date_range("2020-01-31", periods=14, freq="ME"), fd.NAMEN)
    for k, v in zuletzt.items():
        m.loc[m.index[-1], k] = v
    return m


class Fondsdepots(unittest.TestCase):
    def test_regeln_von_hand(self):
        self.assertEqual(fd.gtaa5(monate(SPY=110, EFA=90, IEF=101)), {"SPY": 0.2, "IEF": 0.2})
        self.assertEqual(fd.faber_sektoren(monate(SPY=90, XLK=120)), {})
        self.assertEqual(set(fd.faber_sektoren(monate(SPY=110, XLK=120, XLE=115, XLF=110, XLB=105))), {"XLK", "XLE", "XLF"})
        self.assertEqual(fd.gem(monate(SPY=110, VEU=120, BIL=101)), {"VEU": 1.0})
        self.assertEqual(fd.gem(monate(SPY=100.5, VEU=120, BIL=101)), {"AGG": 1.0})
        self.assertEqual(fd.vaa(monate(SPY=110, EFA=105, EEM=104, AGG=101)), {"SPY": 1.0})
        self.assertEqual(fd.vaa(monate(SPY=110, EFA=99, EEM=104, AGG=101, IEF=102)), {"IEF": 1.0})
        self.assertEqual(fd.adm(monate(SPY=99, SCZ=98)), {"TLT": 1.0})
        self.assertEqual(fd.adm(monate(SPY=99, SCZ=101)), {"SCZ": 1.0})
        gut = {n: 110 + i for i, n in enumerate(["SPY", "IWM", "QQQ", "VGK", "EWJ", "VNQ"])}
        self.assertEqual(set(fd.daa(monate(**gut, VWO=101, BND=101))), set(gut))
        halb = fd.daa(monate(**gut, VWO=99, BND=101, LQD=102))
        self.assertEqual({k: round(v, 6) for k, v in halb.items()}, {"VNQ": 0.166667, "EWJ": 0.166667, "VGK": 0.166667, "LQD": 0.5})
        self.assertEqual(fd.daa(monate(**gut, VWO=99, BND=99, SHY=101)), {"SHY": 1.0})
        self.assertEqual(fd.baa_g4(monate(QQQ=120, VEA=101, VWO=101, SPY=101, BND=101)), {"QQQ": 1.0})
        schutz = fd.baa_g4(monate(QQQ=120, VEA=99, TIP=103, IEF=102, BIL=101, DBC=90, TLT=90, LQD=90, BND=90))
        self.assertEqual({k: round(v, 6) for k, v in schutz.items()}, {"TIP": 0.333333, "IEF": 0.333333, "BIL": 0.333333})
        self.assertEqual(fd.haa(monate(TIP=99, IEF=101, SPY=120)), {"IEF": 1.0})
        self.assertEqual(fd.haa(monate(TIP=101, SPY=120, IWM=110, BIL=100.5, VWO=99, VEA=98, VNQ=97, DBC=96, IEF=95, TLT=94)), {"SPY": 0.25, "IWM": 0.25, "BIL": 0.5})

    def test_zufall_bringt_nichts(self):
        werte = []
        for seed in range(6):
            c = kurse(seed)
            werte.append([e["gegen_spy"][1] for e in fd.rechnen(c, np.zeros(len(c)), 0.0)[0]])
        self.assertLess(abs(np.mean(werte)), 1.2)
        text = fd.bericht(c, np.full(len(c), 0.00005))
        self.assertNotIn("nan", text)

    def test_nichts_vor_dem_erscheinen_und_kein_blick_in_die_zukunft(self):
        c = kurse(3, trend=0.001)
        anders, t = c.copy(), 5000
        anders.iloc[t + 1:] *= np.random.default_rng(1).uniform(0.5, 1.5, anders.iloc[t + 1:].shape)
        for name, _, regel, ab, alle in fd.REGELN:
            a, b = ((fd.plan(regel, x, ab, alle) if regel else fd.plan_schnitt(x, ab)) for x in (c, anders))
            self.assertGreaterEqual(c.index[min(a)], pd.Timestamp(ab), name)
            self.assertLessEqual((c.index[min(a)] - pd.Timestamp(ab)).days, 5, name)
            self.assertTrue(all((a[k] == b[k]).all() for k in a if k <= t + 1), name)
            self.assertTrue(all(w.sum() <= 1 + 1e-9 for w in a.values()), name)


if __name__ == "__main__":
    unittest.main()
