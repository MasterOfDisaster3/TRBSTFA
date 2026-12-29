import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

import berater as br
import berichte_kopie as bk
import berichte_laden as bl
import merkmale as mk
import modell as md
import quartal as qu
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


def company_facts(profit: dict[tuple[int, int], float], assets=1000.0, shares=100.0, unit=1.0) -> dict:
    """Künstliche SEC-Zahlen: profit[(Jahr, Quartal)]. 10-Q melden das laufende Jahr und den Vorjahreszeitraum, 10-K das ganze Jahr."""
    ends = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}
    tags = {t: [] for t in ("NetIncomeLoss", "Revenues", "NetCashProvidedByUsedInOperatingActivities", "Assets", "StockholdersEquity",
                            "WeightedAverageNumberOfDilutedSharesOutstanding")}
    for (y, q) in sorted(profit):
        end = f"{y}-{ends[q]}"
        filed = (pd.Timestamp(end) + pd.Timedelta(days=35)).strftime("%Y-%m-%d")
        meta = {"accn": f"{y}-{q}", "form": "10-K" if q == 4 else "10-Q", "filed": filed}
        for back in (y - 1, y):
            if all((back, i) in profit for i in range(1, q + 1)):
                total = sum(profit[back, i] for i in range(1, q + 1)) * unit
                span = {"start": f"{back}-01-01", "end": f"{back}-{ends[q]}", **meta}
                for tag, factor in (("NetIncomeLoss", 1), ("Revenues", 10), ("NetCashProvidedByUsedInOperatingActivities", 0.8)):
                    tags[tag].append({**span, "val": total * factor})
        tags["Assets"].append({"end": end, **meta, "val": assets * unit})
        tags["StockholdersEquity"].append({"end": end, **meta, "val": assets * unit / 2})
        start = f"{y}-{ {1: '01', 2: '04', 3: '07', 4: '10'}[q] }-01"
        tags["WeightedAverageNumberOfDilutedSharesOutstanding"].append({"start": start, "end": end, **meta, "val": shares})
    return {"us-gaap": {t: {"units": {"shares" if t.startswith("Weighted") else "USD": v}} for t, v in tags.items()}}


class Quartalszahlen(unittest.TestCase):
    def test_zwoelf_monate_und_ueberraschung(self):
        rng = np.random.default_rng(2)
        profit = {(y, q): 10 + q + rng.normal() for y in range(2010, 2015) for q in range(1, 5)}
        rows = bl.reports(company_facts(profit))
        flat = [profit[k] for k in sorted(profit)]
        for i, r in enumerate(rows):
            if i >= 4:  # ab dem zweiten Jahr
                self.assertAlmostEqual(r["gewinn"]["NetIncomeLoss"], sum(flat[i - 3:i + 1]), places=6)
        k = bl.key_figures(rows)
        change = [flat[i] - flat[i - 4] for i in range(len(flat)) if i >= 4]
        self.assertAlmostEqual(k[-1]["gewinn_ueberraschung"], change[-1] / np.std(change[-9:-1], ddof=1), places=6)
        self.assertAlmostEqual(k[-1]["eigenkapitalrendite"], sum(flat[-4:]) / 500, places=6)
        self.assertEqual(k[-1]["gemeldet"], "2015-02-04")

    def test_wechsel_der_bezeichnung_ist_kein_wachstum(self):
        profit = {(y, q): 10.0 for y in range(2010, 2014) for q in range(1, 5)}
        f = company_facts(profit)
        sales = f["us-gaap"]["Revenues"]["units"]["USD"]
        new = [x for x in sales if x["filed"] >= "2013-01-01"]
        f["us-gaap"]["Revenues"]["units"]["USD"] = [x for x in sales if x["filed"] < "2013-01-01"]
        f["us-gaap"]["RevenueFromContractWithCustomerExcludingAssessedTax"] = {"units": {"USD": [{**x, "val": x["val"] / 2} for x in new]}}
        k = bl.key_figures(bl.reports(f))
        self.assertTrue(all(r["wachstum_umsatz"] in (None, 0.0) for r in k))

    def test_bericht_zaehlt_erst_nach_der_meldung_und_splits_stimmen(self):
        wide, adj, member = world(40, (2009, 2013))
        p = md.Panel(wide, adj, member, 2010)
        rows = bl.key_figures(bl.reports(company_facts({(y, q): 10.0 + y - 2009 for y in range(2009, 2014) for q in range(1, 5)}, shares=1e8, unit=1e8)))
        raw = np.full(p.close.shape, 50.0)
        moves = pd.DataFrame(columns=["aktie", "tag", "p", "bewegung", "z", "mitglied", "ab"])
        f = qu.features(p, {"S000": {"berichte": rows}}, {"S000": [["2012-06-01", 2.0]]}, raw, moves)
        value, today = f["gewinn_zu_kurs"][:, 0], p.days[p.weeks]
        by_filed = {pd.Timestamp(r["gemeldet"]): r for r in rows}
        for w in range(len(today)):
            past = [d for d in by_filed if d < today[w] and (today[w] - d).days <= qu.STALE]
            if past and by_filed[max(past)]["gewinn"]:
                shares = 1e8 * (2 if max(past) < pd.Timestamp("2012-06-01") else 1)
                self.assertAlmostEqual(value[w], by_filed[max(past)]["gewinn"] / (shares * 50), places=9)
            else:
                self.assertTrue(np.isnan(value[w]))
        self.assertTrue(np.isnan(f["gewinn_zu_kurs"][:, 1]).all())

    def test_kopie_ergibt_dieselben_berichte_wie_die_sec_datei(self):
        facts = company_facts({(y, q): 10.0 + q for y in range(2010, 2014) for q in range(1, 5)})
        rows = [("CIK0000000007_X", tag, unit, f.get("start"), f["end"], f["val"], f["accn"], f["form"], f["filed"])
                for tag, t in facts["us-gaap"].items() for unit, items in t["units"].items() for f in items]
        self.assertEqual(bl.reports({"us-gaap": bk.as_facts(rows)[7]}), bl.reports(facts))

    def test_splits_stehen_in_den_berichten(self):
        """Aktienzahl 100, ab Mitte 2012 im Maßstab 1:7, ab Anfang 2014 zusätzlich 10:1 zusammengelegt. Jeder Split darf nur einmal zählen."""
        scale = lambda filed: (7 if filed > "2012-06-15" else 1) * (0.1 if filed > "2014-01-20" else 1)
        items = []
        for y in range(2010, 2016):
            for q, (a, b) in enumerate((("01-01", "03-31"), ("04-01", "06-30"), ("07-01", "09-30"), ("01-01", "12-31")), 1):
                filed = (pd.Timestamp(f"{y}-{b}") + pd.Timedelta(days=35)).strftime("%Y-%m-%d")
                for back in ((y - 2, y - 1, y) if q == 4 else (y - 1, y)):
                    items.append({"start": f"{back}-{a}", "end": f"{back}-{b}", "val": 100e6 * scale(filed) * 1.01 ** (back - 2010), "filed": filed,
                                  "form": "10-K" if q == 4 else "10-Q", "accn": filed})
        gaap = {"WeightedAverageNumberOfDilutedSharesOutstanding": {"units": {"shares": items}}}
        self.assertEqual(bk.splits_from_reports(gaap), [["2012-08-04", 7.0], ["2014-02-04", 0.1]])

    def test_zu_spaet_erkannter_split_erzeugt_keine_gegensplits(self):
        """Ein Bericht nach dem Split nennt noch die alte Aktienzahl, erst der nächste rechnet um. Danach bleibt sie unverändert."""
        spans = {"2019-03-31": 1, "2019-06-30": 1, "2019-12-31": 1}
        filings = [("2019-08-01", 1), ("2020-02-01", 1), ("2020-05-01", 2), ("2020-08-01", 2), ("2021-02-01", 2), ("2021-05-01", 2)]
        items = [{"start": "2019-01-01", "end": e, "val": 1e8 * k, "filed": f, "form": "10-Q", "accn": f} for f, k in filings for e in spans if e < f]
        gaap = {"WeightedAverageNumberOfDilutedSharesOutstanding": {"units": {"shares": items}}}
        self.assertEqual(bk.splits_from_reports(gaap), [["2020-05-01", 2.0]])

    def test_zahlen_ohne_beginn_und_alte_nummern(self):
        row = ("CIK0000000007_X", "NetIncomeLoss", "USD", None, "2012-03-31", 5, "a", "10-Q", "2012-05-01")
        assets = ("CIK0000000007_X", "Assets", "USD", None, "2012-03-31", 9, "a", "10-Q", "2012-05-01")
        facts = bk.as_facts([row, assets, (*row[:3], "2012-01-01", *row[4:])])[7]
        self.assertEqual([f["val"] for f in facts["NetIncomeLoss"]["units"]["USD"]], [5.0])
        both = bk.merged([facts, {"Assets": {"units": {"USD": [{"val": 1}]}}}])
        self.assertEqual([f["val"] for f in both["Assets"]["units"]["USD"]], [9.0, 1])
        self.assertEqual(len(facts["Assets"]["units"]["USD"]), 1)

    def test_volumen_verraet_den_berichtstag_ohne_blick_in_die_zukunft(self):
        wide, adj, member = world(40, (2009, 2013))
        ends = pd.date_range("2010-03-31", "2013-06-30", freq="QE")
        reports, real = {}, {}
        for j, s in enumerate(member.columns):
            days = [e + pd.Timedelta(days=12 + j % 20) for e in ends]
            for d in days:
                wide["volume"].iloc[member.index.searchsorted(d), j] = 5e6
            reports[s] = {"berichte": [{"ende": f"{e:%Y-%m-%d}", "gemeldet": f"{e + pd.Timedelta(days=36):%Y-%m-%d}"} for e in ends],
                          "termine": [f"{d:%Y-%m-%d}" for d in days]}
        p = md.Panel(wide, adj, member, 2010)
        guessed = qu.busiest_days(p, reports)
        self.assertGreater(qu.agreement(p, guessed, reports), 0.95)
        moves = qu.reactions(p, guessed)
        filed = p.days.searchsorted(pd.DatetimeIndex([r["gemeldet"] for r in reports["S000"]["berichte"]]))
        first = moves[moves["aktie"] == 0]
        self.assertTrue(set(first["ab"]) <= set(filed + 1))
        self.assertTrue((first["ab"] > first["p"]).all())

    def test_kuerzel_gehoeren_der_firma_die_damals_berichtet_hat(self):
        quarterly = lambda a, b: [f"{y}-{m}-01" for y in range(a, b) for m in ("02", "05", "08", "11")]
        filed = {1: quarterly(2010, 2027), 2: quarterly(2010, 2016), 3: quarterly(2020, 2027)}
        symbols = {"NEU": ("2012-01-01", "9999-12-31"), "ALT": ("2010-01-01", "2015-06-01"), "FALSCH": ("2012-01-01", "2015-01-01")}
        self.assertEqual(bk.choose(symbols, [{"NEU": 1, "ALT": 3, "FALSCH": 3}, {"ALT": 2, "FALSCH": 1}], filed), {"NEU": 1, "ALT": 2})

    def test_berichtstage_aus_der_liste(self):
        row = {"cik": "0000000007", "ticker": "brk.b", "form": "8-K", "items": "2.02,9.01", "filing_date": "2020-02-03"}
        days, names = bk.result_days([row, {**row, "items": "5.02"}, {**row, "form": "8-K/A", "filing_date": "2020-02-09"}])
        self.assertEqual((days, names), ({7: ["2020-02-03"]}, {"BRK-B": 7}))

    def test_naechster_termin(self):
        past = [pd.Timestamp(d) for d in ("2023-01-31", "2023-05-02", "2023-08-01", "2023-10-31", "2024-01-30")]
        self.assertEqual(qu.next_date(past), pd.Timestamp("2024-04-30"))

    def test_berichtstage_finden_sprung_und_aktien_mit_grossen_spruengen(self):
        saved = md.FIRST_TEST
        md.FIRST_TEST = 2011
        try:
            wide, adj, member = world(120, (2007, 2014))
            rng, reports = np.random.default_rng(4), {}
            for j, s in enumerate(member.columns):
                first = pd.Timestamp("2008-01-15") + pd.Timedelta(days=int(rng.integers(0, 40)))
                dates = [d for i in range(28) if (d := first + pd.Timedelta(days=91 * i)) <= member.index[-10]]
                reports[s] = {"termine": [f"{d:%Y-%m-%d}" for d in dates]}
                sd = float(np.log(wide["close"][s]).diff().std())
                for d in dates:
                    jump = np.exp(rng.normal(0, sd * (6 if j % 2 else 2)))
                    at = member.index.searchsorted(d)
                    for k in ("open", "high", "low", "close"):
                        wide[k].iloc[at:, j] *= jump
            p = md.Panel(wide, adj, member, 2008)
            text, result = qu.check_dates(p, qu.reactions(p, reports))
            self.assertEqual(result, {"termin": True, "unruhe": True, "sprunggroesse": True}, "\n".join(text))
        finally:
            md.FIRST_TEST = saved


if __name__ == "__main__":
    unittest.main()
