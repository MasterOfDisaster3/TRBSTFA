"""python -m pytest forschung/trader"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import folgen as f  # noqa: E402


def welt(koennen=0.0, seed=0, verwalter=300, aktien=400, quartale=42):
    """koennen: So stark kennt das beste Zehntel der Verwalter die Rendite des Quartals nach dem nächsten schon."""
    rng = np.random.default_rng(seed)
    zeit = pd.date_range("2013-06-30", periods=quartale, freq="QE")
    markt = rng.normal(0.025, 0.07, quartale)
    r = markt[:, None] + rng.normal(0, 0.15, (quartale, aktien))
    r[:, 0] = markt
    preis = 50 * np.cumprod(1 + np.clip(r, -0.5, 1), axis=0)
    namen = [f.SPY] + [f"{j:09d}" for j in range(1, aktien)]
    p = pd.DataFrame({"cusip": np.tile(namen, quartale), "period": np.repeat(zeit, aktien), "preis": preis.ravel(), "stueck": 1.0, "streuung": 1.0, "gemeinsame": 50})
    zeilen = []
    for q in range(quartale):
        spaeter = r[min(q + 2, quartale - 1)] - markt[min(q + 2, quartale - 1)]
        for m in range(verwalter):
            s = rng.normal(0, 1, aktien) + (koennen * spaeter / 0.15 if m < verwalter // 10 else 0)
            s[0] = -9
            zeilen += [(str(m), zeit[q], namen[j], k + 1, 15) for k, j in enumerate(np.argsort(-s)[:15])]
    return p, pd.DataFrame(zeilen, columns=["cik", "period", "cusip", "rang", "positionen"])


def null(d):
    return pd.Series(0.0, d.quartale)


class Folgen(unittest.TestCase):
    def test_koennen_wird_gefunden_zufall_nicht(self):
        ohne = []
        for seed in range(5):
            d = f.Daten(*welt(0.0, seed), bis=None)
            zeilen, fuenftel = f.rechnen(d, null(d))
            ohne.append([e["auswahl"][1] for e in zeilen])
        self.assertLess(np.abs(ohne).max(), 4.5)
        self.assertLess(np.mean(ohne), 0.6)
        d = f.Daten(*welt(0.7, 9), bis=None)
        zeilen, fuenftel = f.rechnen(d, null(d))
        self.assertGreater(zeilen[0]["auswahl"][1], 4)
        self.assertEqual(f.urteil(zeilen[0]), "belegt")
        self.assertGreater(fuenftel[1].mean(), fuenftel[5].mean())
        text = f.bericht(d, null(d))
        self.assertNotIn("nan", text)

    def test_kein_blick_in_die_zukunft(self):
        """Gewichte, die am Ende von Quartal t gekauft werden, ändern sich nicht, wenn alles nach t anders ist, auch nicht die Meldung für t selbst."""
        p, pos = welt(0.3, 4)
        a = f.Daten(p, pos, bis=None)
        t = 30
        spaet, rng = p["period"] > a.quartale[t], np.random.default_rng(1)
        p2, pos2 = p.copy(), pos.copy()
        p2.loc[spaet & (p2["cusip"] != f.SPY), "preis"] *= rng.uniform(0.5, 1.5, (spaet & (p2["cusip"] != f.SPY)).sum())
        neu = pos2["period"] >= a.quartale[t]
        pos2.loc[neu, "rang"] = 16 - pos2.loc[neu, "rang"]
        b = f.Daten(p2, pos2, bis=None)
        for x, y in ((f.folge_besten(a)[0], f.folge_besten(b)[0]), *((u[0], w[0]) for u, w in zip(f.koerbe(a).values(), f.koerbe(b).values()))):
            self.assertTrue(all(np.allclose(x[k], y[k]) for k in x if k <= t))
            self.assertFalse(all(np.allclose(x[k], y[k]) for k in x if k > t))

    def test_splits_und_luecken(self):
        preis = np.array([[100.0] * 7, [26, 30, 25, np.nan, 80, 50, 1010]])
        stueck = np.array([[1.0] * 7, [3.95, 1.0, np.nan, np.nan, 1.32, 2.0, 0.1]])
        streuung, gemeinsame = np.array([[1.0] * 7, [1.1, 1.1, np.nan, np.nan, 2.5, 3.0, 1.0]]), np.array([[9.0] * 7, [9, 25, 9, 0, 30, 30, 9]])
        r = f.renditen(preis, stueck, streuung, gemeinsame)
        self.assertTrue(np.isnan(r[0]).all())
        self.assertAlmostEqual(r[1, 0], 0.04)   # Split 4:1
        self.assertAlmostEqual(r[1, 1], -0.70)  # echter Absturz, genug gemeinsame Halter
        self.assertTrue(np.isnan(r[1, 2]) and np.isnan(r[1, 3]))
        self.assertAlmostEqual(r[1, 4], -0.20)  # die Halter kauften nur dazu
        self.assertAlmostEqual(r[1, 5], -0.50)
        self.assertAlmostEqual(r[1, 6], 0.01)   # Zusammenlegung 1:10

    def test_neue_nummer_ist_kein_kauf(self):
        p, pos = welt(0.0, 2, quartale=6)
        neu = f"{7:09d}"  # hat erst ab dem vierten Quartal einen Kurs, dann aber viele Halter
        p = p[(p["cusip"] != neu) | (p["period"] >= sorted(p["period"].unique())[3])]
        wer = (pos["rang"] == 15)
        pos.loc[wer & (pos["period"] >= sorted(pos["period"].unique())[3]), "cusip"] = neu
        d = f.Daten(p, pos, bis=None)
        koerbe, j = f.koerbe(d), d.aktien.get_loc(neu)
        self.assertEqual(koerbe["breite"][0][4][j], 0)
        self.assertEqual(koerbe["breite"][1][4][j], 0)
        self.assertGreater(koerbe["breite"][1][5][j], 0)

    def test_verschwundene_aktie_zaehlt_wie_der_markt(self):
        zeit = pd.date_range("2020-03-31", periods=3, freq="QE")
        p = pd.DataFrame({"cusip": [f.SPY] * 3 + ["A"] * 2, "period": [*zeit, *zeit[:2]], "preis": [100, 110, 121, 50, 60], "stueck": 1.0, "streuung": 1.0, "gemeinsame": 9})
        d = f.Daten(p, pd.DataFrame({"cik": ["1"], "period": [zeit[0]], "cusip": ["A"], "rang": [1], "positionen": [12]}), bis=None)
        w = np.zeros(2)
        w[d.aktien.get_loc("A")] = 1.0
        x, _, leer = f.quartalsdepot({0: w, 1: w}, d, 0.0)
        self.assertAlmostEqual(x.iloc[0], 0.2)
        self.assertAlmostEqual(x.iloc[1], 0.1)
        self.assertAlmostEqual(leer, 0.5)


if __name__ == "__main__":
    unittest.main()
