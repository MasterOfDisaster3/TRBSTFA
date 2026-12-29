"""python -m pytest forschung/fondstrend"""
import gzip
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import fondstrend as ft  # noqa: E402


def kurse(n_fonds=12, jahre=20, trend=0.0, seed=0):
    """Fonds mit langsam wechselnder Richtung. trend = 0: reiner Zufall."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2004-01-01", periods=252 * jahre)
    drift = np.zeros((len(days), n_fonds))
    for j in range(n_fonds):
        sign = 1.0
        for i in range(len(days)):
            if rng.random() < 1 / 400:
                sign = -sign
            drift[i, j] = sign * trend
    r = 0.0002 + drift + rng.normal(0, 0.01, drift.shape) + rng.normal(0, 0.004, (len(days), 1))
    return pd.DataFrame(100 * np.exp(np.cumsum(r, axis=0)), days, [f"F{j}" for j in range(n_fonds)])


class Fondstrend(unittest.TestCase):
    def test_kein_blick_in_die_zukunft(self):
        close = kurse()
        c, ends = close.to_numpy(), ft.monatsenden(close.index)
        other = c.copy()
        other[3000:] *= np.exp(np.cumsum(np.random.default_rng(8).normal(0, 0.05, other[3000:].shape), axis=0))
        for regel in ft.REGELN:
            a, b = ft.ziele(c, ends, regel), ft.ziele(other, ends, regel)
            for d in a:
                if d < 3000:
                    np.testing.assert_array_equal(a[d], b[d])
            z = np.zeros(len(c))
            cut = max(d for d in a if d < 3000)
            np.testing.assert_allclose(ft.depot(c, z, a, 0.0017)[1][:cut - min(a)], ft.depot(other, z, b, 0.0017)[1][:cut - min(a)])

    def test_findet_trends_und_erfindet_keine(self):
        for trend, wanted in ((0.0012, True), (0.0, False)):
            close = kurse(trend=trend)
            for regel in ft.REGELN:
                r = ft.pruefe(close, pd.Series(0.0, close.index), regel)
                self.assertEqual(r["t"] >= 3 and min(r["haelften"]) > 0, wanted, (trend, regel, r["alpha"], r["t"]))

    def test_anteile(self):
        close = kurse(trend=0.0012)
        close.iloc[:2000, 0] = np.nan
        c, ends = close.to_numpy(), ft.monatsenden(close.index)
        a = {k: ft.ziele(c, ends, k) for k in (*ft.REGELN, "alle")}
        first, late = min(a["alle"]), max(a["alle"])
        self.assertEqual(first, ends[12])
        self.assertAlmostEqual(a["alle"][first].sum(), 1)
        self.assertEqual(a["alle"][first][0], 0)
        self.assertAlmostEqual(a["alle"][late][0], 1 / 12)
        for d in a["alle"]:
            self.assertAlmostEqual(a["staerkste"][d].sum(), 1)
            self.assertTrue((a["beides"][d] <= a["staerkste"][d]).all())
            self.assertLessEqual(a["trend"][d].max(), 1 / 11 + 1e-12)
        k = int(np.searchsorted(ends, late))
        self.assertEqual(set(np.flatnonzero(a["staerkste"][late])), set(np.argsort(-c[late] / c[ends[k - 12]])[:4]))

    def test_depot_rechnet_zins_kosten_und_ausfuehrung_am_folgetag(self):
        close = np.array([[100.0, 100], [110, 100], [121, 100], [121, 100], [121, 200]])
        cash = np.full(5, 0.01)
        first, r, share, _ = ft.depot(close, cash, {0: np.array([0.5, 0.0]), 2: np.array([0.0, 1.0])}, 0.001)
        self.assertEqual(first, 1)  # der Sprung von Tag 0 auf 1 gehört nicht dazu
        self.assertAlmostEqual(r[0], -0.0005)
        self.assertAlmostEqual(r[1], 0.5 * 0.1 + 0.5 * 0.01)
        w = 0.55 / 1.055
        kept = w * 0 + (1 - w) * 0.01
        self.assertAlmostEqual(r[2], (1 + kept) * (1 - 0.001 * (w / (1 + kept) + 1)) - 1)
        self.assertAlmostEqual(r[3], 1.0)
        self.assertAlmostEqual(share[0], 0.5)

    def test_dateien_und_bericht(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "fonds").mkdir()
            names = list(dict.fromkeys(x for g in ft.GRUPPEN.values() for x in g))
            close = kurse(len(names), 12)
            close.columns = names
            close[ft.ZINS] = 5.04
            for s in close:
                with gzip.open(ft.pfad(folder, s), "wt") as fh:
                    close[[s]].rename(columns={s: "adj"}).rename_axis("date").to_csv(fh)
            got, zins = ft.daten(folder)
            self.assertAlmostEqual(zins.iloc[-1], 0.0002)
            self.assertEqual(got.shape, (len(close), len(names)))
            ft.pruefen(folder)
            ft.main(folder)
            text = (folder / "fondstrend.md").read_text()
        self.assertIn("- beides: nein", text)
        self.assertNotIn("nan", text)


if __name__ == "__main__":
    unittest.main()
