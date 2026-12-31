"""python -m pytest forschung/trader"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nachkaufen as nk  # noqa: E402

VERWALTER = [f"{n}-x" for n in nk.AUSWAEHLER] + ["quant-y"]


def welt(koennen=0.0, seed=0, aktien=60, jahre=10):
    """Zufällige Kurse und Meldungen. koennen: Anteil der Auswahl, der die Rendite nach dem Meldetag schon kennt."""
    rng = np.random.default_rng(seed)
    tage = pd.bdate_range("2013-08-01", periods=252 * jahre)
    markt = rng.normal(0.0004, 0.01, len(tage))
    r = markt[:, None] + rng.normal(-0.015 ** 2 / 2, 0.015, (len(tage), aktien))  # im Mittel genau der Markt
    close = pd.DataFrame(50 * np.exp(np.cumsum(r, axis=0)), tage, [f"A{j}" for j in range(aktien)])
    spy = pd.Series(100 * np.exp(np.cumsum(markt)), tage)
    close.insert(0, "SPY", spy)
    zeilen = []
    for q in pd.date_range("2013-06-30", tage[-1] - pd.Timedelta(days=150), freq="QE"):
        filed = q + pd.Timedelta(days=45)
        t = nk.tag_danach(tage, filed)
        kuenftig = close.iloc[min(t + 63, len(tage) - 1), 1:] / close.iloc[t, 1:] - 1
        for name in VERWALTER:
            folge = np.argsort(-(koennen * kuenftig.to_numpy() / kuenftig.std() + rng.normal(0, 1, aktien)))[:15]
            for platz, j in enumerate(folge):
                zeilen.append((name, q, filed, f"{j:09d}", f"Firma {j}", None, "SH", 1000, (20 - platz) * 1e6))
    d = pd.DataFrame(zeilen, columns=["fund_slug", "period", "filed", "cusip", "issuer", "put_call", "share_type", "shares", "value_usd"])
    k = pd.DataFrame({"cusip": [f"{j:09d}" for j in range(aktien)], "kuerzel_empfohlen": [f"A{j}" for j in range(aktien)]})
    return d, k, close, spy


def einlesen(d, k):
    with tempfile.TemporaryDirectory() as x:
        d.to_csv(Path(x) / "h.csv", index=False)
        return nk.lies_meldungen(Path(x) / "h.csv", k)


class Nachkaufen(unittest.TestCase):
    def test_koennen_wird_gefunden_zufall_nicht(self):
        werte = {0.0: [], 1.0: []}
        for koennen in werte:
            for seed in range(4):
                d, k, close, spy = welt(koennen, seed)
                haupt, ansicht = nk.rechnen(einlesen(d, k), close, spy, np.full(len(close), 0.00005))
                werte[koennen].append([e["t"] for e in haupt])
                self.assertEqual(len(ansicht), 3 + len(VERWALTER))
        ohne, mit = np.array(werte[0.0]), np.array(werte[1.0])
        self.assertLess(np.abs(ohne).max(), 4.5)
        self.assertLess(ohne.mean(), 0.5)  # Kosten drücken unter null
        self.assertGreater(mit[:, 0].min(), 3)
        text = nk.tabelle(haupt, True) + nk.tabelle(ansicht, False)
        self.assertNotIn("nan", text)

    def test_kein_blick_in_die_zukunft(self):
        d, k, close, spy = welt(0.5, 3)
        m = einlesen(d, k)
        grenze = close.index[1500]
        frueh = m[m["filed"] < grenze]
        spalte = {s: j for j, s in enumerate(close.columns)}
        a = nk.plaene(nk.berichte(m)["paulson-x"], close.index, spalte, close.notna().to_numpy(), 10)[0]
        b = nk.plaene(nk.berichte(frueh)["paulson-x"], close.index, spalte, close.notna().to_numpy(), 10)[0]
        self.assertTrue(b and all((a[t] == w).all() for t, w in b.items()))
        self.assertTrue(all(close.index[t] > g for t, (g, _, _) in zip(sorted(a), nk.berichte(m)["paulson-x"])))

    def test_optionen_verkauftes_und_spaete_nachmeldung(self):
        z = [("a", "2015-03-31", "2015-05-15", "1", "X", None, "SH", 10, 60.0), ("a", "2015-03-31", "2015-05-15", "2", "Y", "Put", "SH", 10, 40.0),
             ("a", "2015-03-31", "2015-05-15", "3", "Z", None, "SH", 0, 0.0), ("a", "2015-06-30", "2015-12-01", "4", "W", None, "SH", 10, 50.0),
             ("a", "2015-09-30", "2015-11-15", "5", "X neu", None, "SH", 10, 70.0), ("a", "2015-09-30", "2015-11-15", "6", "V", None, "SH", 10, 30.0),
             ("a", "2015-12-31", "2016-02-15", "1", "X", None, "SH", 10, 70.0), ("a", "2015-12-31", "2016-02-15", "7", "V neu", None, "SH", 10, 30.0)]
        d = pd.DataFrame(z, columns=["fund_slug", "period", "filed", "cusip", "issuer", "put_call", "share_type", "shares", "value_usd"])
        m = einlesen(d, pd.DataFrame({"cusip": list("124567"), "kuerzel_empfohlen": ["X", "Y", "W", "X", "V", "V"]}))
        liste = nk.berichte(m)["a"]
        self.assertEqual([str(g.date()) for g, _, _ in liste], ["2015-05-15", "2015-11-15", "2016-02-15"])  # Juni kam erst nach September
        self.assertEqual(list(liste[0][1]["cusip"]), ["1"])
        self.assertAlmostEqual(liste[0][1]["gewicht"].iloc[0], 0.6)
        tage = pd.bdate_range("2015-01-01", "2016-12-31")
        lebt = np.ones((len(tage), 3), bool)
        kaeufe, fehlt = nk.neue_kaeufe(liste, tage, {"X": 0, "V": 1, "W": 2}, lebt)
        # Im November ist März das letzte bekannte Quartal: X war dort schon gemeldet, neu ist nur V
        self.assertEqual((kaeufe, fehlt), ([(nk.tag_danach(tage, pd.Timestamp("2015-11-15")), 1)], 0))

    def test_depot_von_hand(self):
        rend = np.array([[0, 0], [0, 0], [0.1, -0.1], [0.0, 0.2]])
        ueber, anteil = nk.depot({1: np.array([0.5, 0.5])}, rend, np.zeros(4), 0.001)
        self.assertAlmostEqual(ueber[1], -0.001)
        self.assertAlmostEqual(ueber[2], 0.0)
        self.assertAlmostEqual(ueber[3], 0.45 * 0.2)
        self.assertAlmostEqual(anteil[3], 1.0)


if __name__ == "__main__":
    unittest.main()
