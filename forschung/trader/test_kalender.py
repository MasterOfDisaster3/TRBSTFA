"""python -m pytest forschung/trader"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kalender as k  # noqa: E402

FREI = USFederalHolidayCalendar().holidays("1926-01-01", "2026-12-31")


def markt(seed=0, ab="1927-01-03"):
    tage = pd.bdate_range(ab, "2026-10-30").difference(FREI)
    return pd.DataFrame({"ueber": np.random.default_rng(seed).normal(0.0003, 0.01, len(tage)), "geld": 0.0001}, tage)


def tage(d, drin, von, bis):
    return [f"{t:%d.%m.}" for t in d.index[np.asarray(drin, bool)] if pd.Timestamp(von) <= t <= pd.Timestamp(bis)]


class Kalender(unittest.TestCase):
    def test_tage_von_hand(self):
        d = markt()
        self.assertEqual(tage(d, k.monatswechsel(d), "2024-02-20", "2024-03-20"), ["29.02.", "01.03.", "04.03.", "05.03."])
        self.assertEqual(tage(d, k.weihnachten(d), "2024-12-01", "2025-01-31"), ["24.12.", "26.12.", "27.12.", "30.12.", "31.12.", "02.01.", "03.01."])
        self.assertEqual(tage(d, k.vor_feiertag(d), "2024-06-25", "2024-09-10"), ["03.07.", "30.08."])
        samstags = d.set_axis(pd.date_range("1950-06-01", periods=len(d)))
        samstags = samstags[(samstags.index.dayofweek < 6) & (samstags.index != "1950-07-04")]
        self.assertEqual(tage(samstags, k.vor_feiertag(samstags), "1950-06-01", "1950-08-01"), ["03.07."])
        self.assertEqual(tage(d, ~k.ohne_montag(d), "2024-03-01", "2024-03-12"), ["04.03.", "11.03."])
        h = pd.Series(k.halloween(d), d.index)
        self.assertTrue(h["2024-04-30"] and h["2024-11-01"] and not h["2024-05-01"] and not h["2024-10-31"])
        v = pd.Series(k.vorwahljahr(d), d.index)
        self.assertTrue(v["2023-06-01"] and v["1975-06-02"] and not v["2024-06-03"])

    def test_januar_schaut_nicht_voraus(self):
        d = markt()
        d.loc["2020-01", "ueber"], d.loc["2021-01", "ueber"] = 0.01, -0.01
        d.loc["2020-02":"2020-12", "ueber"], d.loc["2021-02":"2021-12", "ueber"] = -0.01, 0.01
        j = pd.Series(k.januar(d), d.index)
        self.assertTrue(j["2020"].all() and j["2021-01"].all() and not j["2021-02":"2021-12"].any())

    def test_kosten_und_alpha(self):
        d = markt()
        nie, immer = np.zeros(len(d), bool), np.ones(len(d), bool)
        self.assertAlmostEqual(k.messen(d, immer, 0.0)["alpha"], 0, places=9)
        self.assertAlmostEqual(k.messen(d, immer, 0.0)["jahr"][0], k.messen(d, immer, 0.0)["markt"][0])
        einmal = nie.copy()
        einmal[100:110] = True
        self.assertAlmostEqual(k.messen(d, einmal, 0.0)["kaeufe"] * len(d) / 252, 1)
        self.assertAlmostEqual((k.messen(d, einmal, 0.0)["alpha"] - k.messen(d, einmal, 0.01)["alpha"]) * len(d) / 252, 0.02, delta=0.001)

    def test_zufall_und_eingebauter_vorteil(self):
        werte = [e["t"] for s in range(12) for e in k.rechnen(markt(s), 0.0)]
        self.assertLess(abs(np.mean(werte)), 0.35)
        self.assertLess(np.mean(np.array(werte) > 2), 0.08)
        d = markt(1)
        d.loc[k.monatswechsel(d), "ueber"] += 0.002
        e = {x["name"][:5]: x for x in k.rechnen(d, 0.0005)}["Monat"]
        self.assertEqual(k.urteil(e), "belegt")

    def test_datei_lesen_und_bericht(self):
        with tempfile.TemporaryDirectory() as o:
            (Path(o) / "french-taeglich").mkdir()
            d = markt()
            (Path(o) / "french-taeglich" / "F-F_Research_Data_Factors_daily.csv").write_text(
                "Kopf\n\n,Mkt-RF,SMB,HML,RF\n" + "\n".join(f"{t:%Y%m%d}, {r.ueber * 100:.2f}, 0, 0, 0.01" for t, r in zip(d.index, d.itertuples())) + "\n\nCopyright\n")
            text = k.bericht(k.lies(Path(o) / "french-taeglich"))
            self.assertNotIn("nan", text)
            self.assertIn("Sell in May", text)

    def test_regionen(self):
        usa, anders = markt(), {n: markt(i + 5, "1990-07-02") for i, n in enumerate(k.REGIONEN)}
        f = pd.Series(k.monatsfenster(usa.index, usa.index), usa.index)
        self.assertEqual([f"{t:%d.%m.}" for t in f["2024-12-10":"2025-01-20"].loc[lambda x: x == 12].index], ["24.12.", "26.12.", "27.12.", "30.12.", "31.12.", "02.01.", "03.01."])
        self.assertTrue((f[k.weihnachten(usa)][:"2026-01-31"] == 12).mean() > 0.99)
        self.assertEqual(int((f["2024"] == 6).sum()), 7)
        urteile = []
        for s in range(30):
            urteile.append(k.urteil_regionen(k.regionen(usa.index, {n: markt(100 + 3 * s + i, "1990-07-02") for i, n in enumerate(k.REGIONEN)})))
        self.assertLessEqual(urteile.count("bestätigt"), 4)
        for d in anders.values():
            d.loc[k.weihnachten(d), "ueber"] += 0.003
        z = k.regionen(usa.index, anders)
        self.assertEqual((k.urteil_regionen(z), z[-1]["name"], len(z[-1]["gewonnen"])), ("bestätigt", "alle drei", 36))
        self.assertGreater(z[-1]["mehr_t"], 3)
        self.assertNotIn("nan", k.bericht_regionen(z))

    def test_euro(self):
        d = pd.DataFrame({"ueber": [0.0, 0.02, 0.0], "geld": 0.0}, pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06"]))
        kurs = pd.Series([1.0, 1.02, 1.0], d.index)  # Dollar je Euro: erst fällt der Dollar, dann steigt er
        self.assertEqual([round(x, 6) for x in k.in_euro(d, kurs)["ueber"]], [0.0, 0.02])
        usa = markt(1)
        daten = {n: markt(i + 5, "1990-07-02") for i, n in enumerate(k.REGIONEN)}
        weihnachten = pd.Series(k.weihnachten(usa), usa.index)
        fx = pd.Series(np.cumprod(1 + np.where(weihnachten["1999-01-04":], 0.003, 0.0)), usa.loc["1999-01-04":].index)
        for x in daten.values():  # der ganze scheinbare Vorteil ist der fallende Dollar
            x.loc[k.weihnachten(x), "ueber"] += 0.003
        self.assertEqual(k.urteil_regionen(k.regionen(usa.index, daten)), "bestätigt")
        self.assertNotEqual(k.urteil_regionen(k.regionen(usa.index, {n: k.in_euro(x, fx) for n, x in daten.items()})), "bestätigt")
        text = k.bericht_euro(usa, daten, fx)
        self.assertNotIn("nan", text)
        self.assertIn("Weihnachten -2", text)
        self.assertEqual(text.count("| 27 |"), 4 + 4 + 1 + 1)  # nur volle Fenster, in jeder Tabelle

    def test_halbjahr(self):
        usa = markt()
        fx = pd.Series(1.1, usa.loc["1999-01-04":].index)
        f = pd.Series(k.monatsfenster(usa.index, usa.index, 1, 3) > 0, usa.index)
        np.testing.assert_array_equal(f["2008-04-01":"2026-09-30"], pd.Series(k.monatswechsel(usa), usa.index)["2008-04-01":"2026-09-30"])
        urteile = []
        for s in range(20):
            e = k.halbjahr(usa.index, {n: markt(300 + 3 * s + i, "1990-07-02") for i, n in enumerate(k.REGIONEN)}, fx)
            urteile += [k.urteil_halbjahr(e[:2]), k.urteil_halbjahr(e[2:])]
        self.assertLessEqual(urteile.count("bestätigt"), 4)
        daten = {n: markt(i + 5, "1990-07-02") for i, n in enumerate(k.REGIONEN)}
        for d in daten.values():
            d.loc[k.halloween(d), "ueber"] += 0.0008
        e = k.halbjahr(usa.index, daten, fx)
        self.assertEqual([(x["regel"], x["geld"], f"{x['zeilen'][-1]['von']:%Y-%m}") for x in e],
                         [("Sell in May", "Dollar", "2003-01"), ("Sell in May", "Euro", "2003-01"), ("Monatswechsel", "Dollar", "2008-04"), ("Monatswechsel", "Euro", "2008-04")])
        self.assertEqual(k.urteil_halbjahr(e[:2]), "bestätigt")
        self.assertAlmostEqual(e[0]["zeilen"][-1]["alpha"], e[1]["zeilen"][-1]["alpha"], 9)  # bei festem Wechselkurs dasselbe
        self.assertNotIn("nan", k.bericht_halbjahr(e))


if __name__ == "__main__":
    unittest.main()
