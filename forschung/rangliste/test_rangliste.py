import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

import berater as br
import merkmale as mk
import modell as md
import stops as st
from laden import SECTOR_ETFS

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))


def world(n_stocks=120, years=(2008, 2014), edge=0.0, seed=0):
    """Künstliche Kurse. edge > 0: Aktien mit hoher Schwankung laufen vorhersagbar schlechter."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(f"{years[0]}-01-01", f"{years[1]}-12-31")
    market = rng.normal(0.0003, 0.01, len(days))
    vol = rng.uniform(0.008, 0.03, n_stocks)
    drift = -edge * (vol - vol.mean()) / vol.std()
    r = market[:, None] + drift + rng.normal(0, 1, (len(days), n_stocks)) * vol
    names = [f"S{i:03d}" for i in range(n_stocks)]
    c = pd.DataFrame(50 * np.exp(np.cumsum(r, axis=0)), days, names)
    spread = np.abs(rng.normal(0, 0.005, c.shape))
    wide = {"open": c.shift(1).fillna(c), "high": c * (1 + spread), "low": c * (1 - spread), "close": c,
            "volume": pd.DataFrame(rng.uniform(1e5, 1e6, c.shape), days, names)}
    adj = pd.DataFrame({s: 100 * np.exp(np.cumsum(market + rng.normal(0, 0.004, len(days)))) for s in ["SPY", "RSP", *SECTOR_ETFS]}, days)
    adj["^VIX"] = 20 + rng.normal(0, 2, len(days))
    return wide, adj, pd.DataFrame(True, days, names)


class Merkmale(unittest.TestCase):
    def test_kein_blick_in_die_zukunft(self):
        wide, adj, member = world(40, (2010, 2012))
        args = lambda w, a: (w["open"], w["high"], w["low"], w["close"], w["volume"], member, a["SPY"].pct_change(), a["^VIX"], a[SECTOR_ETFS])
        f1, m1, g1, e1 = mk.build(*args(wide, adj))
        cut = 500
        w2 = {k: v.copy() for k, v in wide.items()}
        for v in w2.values():
            v.iloc[cut + 1:] *= np.random.default_rng(3).uniform(0.3, 3, v.iloc[cut + 1:].shape)
        a2 = adj.copy()
        a2.iloc[cut + 1:] *= 1.7
        f2, m2, g2, e2 = mk.build(*args(w2, a2))
        for k in f1:
            np.testing.assert_allclose(f1[k].iloc[:cut + 1], f2[k].iloc[:cut + 1], rtol=1e-6, atol=1e-9, err_msg=k)
        np.testing.assert_allclose(m1.iloc[:cut + 1], m2.iloc[:cut + 1], rtol=1e-6, atol=1e-9)
        self.assertTrue((g1.iloc[:cut + 1] == g2.iloc[:cut + 1]).all().all())
        self.assertTrue(np.isfinite(f1["schwung_letzter"].iloc[-1]).all())

    def test_rsi_wie_im_bot(self):
        from trbstfa.strategies import _rsi
        close = world(3, (2010, 2011))[0]["close"]
        for n in (2, 14):
            self.assertAlmostEqual(mk.rsi(close, n).iloc[-1, 0], _rsi(list(close.iloc[:, 0]), n)[-1], places=4)

    def test_rang(self):
        r = mk.rank_row(np.array([[1.0, 3.0, np.nan, 2.0]]), np.array([[True, True, True, True]]))
        np.testing.assert_allclose(r, [[-2 / 3, 2 / 3, 0, 0]], atol=1e-6)


class Auswertung(unittest.TestCase):
    def test_mitglieder_je_tag(self):
        days = pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-03"])
        t, n = md.member_table([["2019-12-01", ["A", "X"]], ["2020-01-02", ["B"]]], days, ["A", "B"])
        self.assertEqual(t.to_numpy().tolist(), [[True, False], [False, True], [False, True]])
        self.assertEqual(n.tolist(), [2, 1, 1])

    def test_falsche_firmen_und_luecken_fallen_weg(self):
        days = pd.bdate_range("2019-01-01", "2021-12-31")
        member = pd.DataFrame(True, days, ["A", "IR", "CPWR", "NEU"])
        close = pd.DataFrame(1.0, days, member.columns)
        close.loc[:"2019-12-31", "NEU"] = np.nan  # Kurse beginnen erst nach der Aufnahme in den Index
        good = md.trusted(member, close)
        self.assertTrue(good["A"].all())
        self.assertFalse(good[["CPWR", "NEU"]].any().any())
        self.assertEqual(good.index[good["IR"]][0], pd.Timestamp("2020-03-02"))

    def test_depot_rechnet_kosten_und_spaetere_ausfuehrung(self):
        wide, adj, member = world(60, (2008, 2010))
        p = md.Panel(wide, adj, member, 2009)
        future = np.where(p.member.to_numpy()[p.weeks], p.fwd, np.nan)
        gratis, teuer = md.portfolio(p, future, cost=0), md.portfolio(p, future)
        self.assertGreater(md.stats(gratis)["rendite"], 1.0)  # kennt die Zukunft, muss riesig gewinnen
        self.assertLess(md.stats(teuer)["rendite"], md.stats(gratis)["rendite"])
        alle = md.portfolio(p, np.where(np.isfinite(future), 0.0, np.nan), top=None, cost=0)
        mean = p.close.pct_change().reindex(alle.index).mean(axis=1)
        self.assertLess(abs(alle.mean() - mean.mean()) * 252, 0.03)

    def test_findet_echten_zusammenhang_und_sonst_nichts(self):
        saved = md.FIRST_TEST, dict(md.PARAMETER)
        md.FIRST_TEST = 2012
        md.PARAMETER.update(trees=60, min_rows=200)
        try:
            ic = {}
            for name, edge in (("echt", 0.0012), ("nichts", 0.0)):
                p = md.Panel(*world(120, (2006, 2013), edge)[:2], world(120, (2006, 2013))[2], 2007)
                ic[name] = md.ic_series(p.walk_forward(seeds=1), p.fwd)
                if name == "echt":
                    mixed = md.ic_series(p.walk_forward(seeds=1, shuffle=7), p.fwd)
            self.assertGreater(np.nanmean(ic["echt"]), 0.08)
            self.assertLess(abs(np.nanmean(ic["nichts"])), 0.05)
            self.assertLess(abs(np.nanmean(mixed)), 0.05)
        finally:
            md.FIRST_TEST = saved[0]
            md.PARAMETER.update(saved[1])


class Berater(unittest.TestCase):
    def test_einstellungen_haben_grenzen(self):
        self.assertEqual(br.settings(None), br.DEFAULT)
        self.assertEqual(br.settings({"gewichte": {"trend": 2}})["gewichte"]["trend"], 2)
        self.assertEqual(br.DEFAULT["gewichte"]["trend"], 1)
        for bad in ({"gewichte": {"trend": 9}}, {"gewichte": {"mond": 1}}, {"faelle": 5}, {"hebel": 3}, {"gewichte": dict.fromkeys(br.GROUPS, 0)}):
            with self.assertRaises(ValueError):
                br.settings(bad)

    def test_aehnlichste_zuerst(self):
        past = np.array([[0.0, 0], [1, 1], [0.1, 0], [3, 3]], np.float32)
        idx, dist = br.nearest(past, np.array([[0.02, 0], [3, 2.9]], np.float32), 2)
        self.assertEqual(idx.tolist(), [[0, 2], [3, 1]])
        self.assertAlmostEqual(float(dist[1, 0]), 0.1, places=3)

    def test_auffaelliger_tag_und_unruhe_danach(self):
        wide, adj, member = world(60, (2008, 2013))
        rng = np.random.default_rng(5)
        for j in range(60):  # je Aktie drei Sprünge mit viel Volumen, danach doppelte Schwankung
            for d in rng.integers(1100, 1500, 3):
                f = np.ones(len(member))
                s = float(np.log(wide["close"].iloc[:, j]).diff().std())
                f[d:] *= np.exp(8 * s * (1 if d % 2 else -1))
                f[d + 1:d + 9] *= np.exp(np.cumsum(rng.normal(0, 3 * s, 8)))
                for k in ("open", "high", "low", "close"):
                    wide[k].iloc[:, j] *= f
                wide["volume"].iloc[d, j] = 1e8
        r = br.check_unusual(md.Panel(wide, adj, member, 2009))
        self.assertGreater(r["faelle"], 120)
        self.assertTrue(r["geprueft"])
        self.assertLess(abs(r["sprung_nach_oben"]["tage_20"]["gegen_durchschnitt"]), 0.05)

    def test_schwankung_wird_genauer(self):
        p = md.Panel(*world(80, (2008, 2013)), 2009)
        r = br.Volatility(p).check()
        self.assertGreater(r["erklaert"], 0.5)  # künstliche Aktien haben feste, verschiedene Schwankungen
        self.assertTrue(r["geprueft"])


class Stops(unittest.TestCase):
    def test_trailing_stop(self):
        c = np.array([[100.0, 100, 100], [110, 101, 100], [104, 102, 80], [120, 103, 80]])
        h = c + 1
        l = c - 1
        o = np.array([[100.0, 100, 100], [100, 100, 100], [109, 101, 85], [104, 102, 80]])
        r, out, days = st.trail(o, h, l, c, 0, 3, np.array([0.05, 0.05, 0.10]))
        self.assertEqual(out.tolist(), [True, False, True])
        self.assertEqual(days.tolist(), [2, 3, 2])
        self.assertAlmostEqual(r[0], 111 * 0.95 / 100 - 1)  # Höchstkurs 111 vom Vortag, Verkauf am Stop
        self.assertAlmostEqual(r[1], 0.03)
        self.assertAlmostEqual(r[2], -0.15)  # Eröffnung unter dem Stop: Verkauf zur Eröffnung
        r, out, _ = st.trail(o, h, l, c, 0, 3, np.full(3, np.inf))
        self.assertFalse(out.any())
        np.testing.assert_allclose(r, [0.2, 0.03, -0.2])

    def test_auswertung_auf_kuenstlichen_kursen(self):
        saved = st.years.__globals__["FIRST_TEST"], st.SPLIT_YEAR
        st.years.__globals__["FIRST_TEST"], st.SPLIT_YEAR = 2011, 2012
        try:
            p = md.Panel(*world(80, (2007, 2013)), 2008)
            vol, factor = st.forecasts(p)
            a = st.regular_trades(p, vol, factor)
            calm, wild = a[a["schwankung"] < a["schwankung"].quantile(0.3)], a[a["schwankung"] > a["schwankung"].quantile(0.7)]
            self.assertGreater(wild["fest_aus"].mean() - calm["fest_aus"].mean(), 0.15)  # 8 % sind für unruhige Aktien eng
            self.assertLess(abs(wild["schwankung_stop_aus"].mean() - calm["schwankung_stop_aus"].mean()), 0.15)
            text, _ = st.evaluate(p)
            self.assertIn("unruhigstes Drittel", text)
        finally:
            st.years.__globals__["FIRST_TEST"], st.SPLIT_YEAR = saved


if __name__ == "__main__":
    unittest.main()
