"""python -m pytest forschung/trader"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import geldregeln as g  # noqa: E402
from test_trader import markt  # noqa: E402


def langsam(regel, o, h, l, c, k, t0, kosten):  # noqa: E741
    """Dieselbe Regel Tag für Tag, ohne Matrizen. Gibt (Gewinn, Basis, Gebühr) je Tag und das letzte Datum."""
    p, n = c[t0], k["n"][t0]
    aktien, geld, stufe = 1 / p, 1.0, 0
    gipfel, stop = p, -np.inf
    letzter = min(t0 + 252, len(c) - 1)
    marken = {"verbilligen": [0.9 * p, 0.8 * p, 0.7 * p], "aufstocken": [1.1 * p, 1.2 * p, 1.3 * p], "turtle_voll": [p + 0.5 * n, p + n, p + 1.5 * n]}.get(regel, [])
    zeilen = []
    for d in range(t0 + 1, letzter + 1):
        ziel = np.inf
        if regel == "nachziehen":
            gipfel = max(gipfel, c[d - 1])
            stop = max(stop, gipfel - 3 * k["atr10"][d - 1])
        elif regel in ("turtle", "turtle_voll"):
            stop = max(p - 2 * n + 0.5 * n * stufe, k["tief20"][d - 1])
        elif regel == "oneil":
            stop, ziel = 0.92 * p, 1.2 * p
        elif regel == "zwei_zu_eins":
            stop, ziel = 0.92 * p, 1.16 * p
        elif regel == "mitnehmen":
            ziel = 1.1 * p
        gebuehr = kosten if d == t0 + 1 else 0.0
        verkauf = min(o[d], stop) if l[d] <= stop else max(o[d], ziel) if h[d] >= ziel else c[d] if d == letzter else None
        if verkauf is not None:
            zeilen.append((d, aktien * (verkauf - c[d - 1]), aktien * c[d - 1], gebuehr + aktien * verkauf * kosten))
            break
        gewinn, basis, neu = aktien * (c[d] - c[d - 1]), aktien * c[d - 1], 0.0
        while stufe < len(marken) and (l[d] <= marken[stufe] if regel == "verbilligen" else h[d] >= marken[stufe]):
            kurs = min(o[d], marken[stufe]) if regel == "verbilligen" else max(o[d], marken[stufe])
            x = 1 / p if regel == "turtle_voll" else 1 / kurs
            gewinn, neu, stufe = gewinn + x * (c[d] - kurs), neu + x, stufe + 1
            gebuehr += x * kurs * kosten
            geld += x * kurs
        aktien += neu
        zeilen.append((d, gewinn, basis, gebuehr))
    return zeilen, geld, 1 + stufe


class Mechanik(unittest.TestCase):
    def test_wie_tag_fuer_tag(self):
        wide, _ = markt(n_aktien=4, jahre=4, trend=0.002, seed=3)
        for j in range(4):
            o, h, l, c = (wide[x].to_numpy()[:, j] for x in ("open", "high", "low", "close"))  # noqa: E741
            k = g.kennzahlen(o, h, l, c)
            kauf = np.r_[np.arange(30, len(c) - 1, 7), len(c) - 2]
            for regel in g.REGELN:
                e = g.positionen(regel, o, h, l, c, k, kauf, 0.0017)
                for z, t0 in enumerate(kauf):
                    zeilen, geld, einheiten = langsam(regel, o, h, l, c, k, t0, 0.0017)
                    self.assertEqual(e["tage"][z], len(zeilen), (regel, t0))
                    self.assertEqual(e["einheiten"][z], einheiten, (regel, t0))
                    soll = np.array(zeilen)
                    m = e["laeuft"][z]
                    np.testing.assert_array_equal(e["ort"][z][m], soll[:, 0])
                    for s, x in enumerate(("gewinn", "basis", "gebuehr"), 1):
                        np.testing.assert_allclose(e[x][z][m], soll[:, s], atol=1e-12, err_msg=f"{regel} {t0} {x}")
                    self.assertAlmostEqual(e["netto"][z], (soll[:, 1] - soll[:, 3]).sum() / geld)

    def test_kennzahlen_kennen_die_zukunft_nicht(self):
        wide, _ = markt(n_aktien=1, jahre=2, seed=5)
        x = [wide[k].to_numpy()[:, 0] for k in ("open", "high", "low", "close")]
        ganz, kurz = g.kennzahlen(*x), g.kennzahlen(*(y[:300] for y in x))
        for k in ganz:
            np.testing.assert_allclose(ganz[k][:300], kurz[k])

    def test_kauftage(self):
        tage = pd.DatetimeIndex(["2005-01-03", "2005-01-04", "2005-01-07", "2005-01-11", "2005-01-12", "2005-01-18"])
        np.testing.assert_array_equal(g.kauftage(tage, "2005-01-01"), [False, False, False, True, False, True])


def ergebnis(wide, kosten=0.0, **mehr):
    tage = wide["close"].index
    return g.rechnen(wide, np.ones(wide["close"].shape, bool), np.zeros(len(tage)), kosten, 1, mitte=str(tage[len(tage) // 2].date()), **mehr)


class Verhalten(unittest.TestCase):
    def test_zufall_bringt_ohne_kosten_nichts(self):
        t = [e["t"] for seed in (1, 2, 3) for e in ergebnis(markt(n_aktien=40, jahre=8, seed=seed)[0])["vergleiche"].values()]
        self.assertLess(abs(np.mean(t)), 0.8)
        self.assertLess(max(map(abs, t)), 3.5)

    def test_zukaeufe_verfaelschen_die_messung_nicht(self):
        """Zählt der Zukauf schon am selben Tag zum Einsatz, verliert die Turtle-Regel auf Zufallskursen 3 % pro Jahr."""
        e = [ergebnis(markt(n_aktien=40, jahre=8, seed=seed)[0])["vergleiche"] for seed in range(20, 24)]
        for regel in ("turtle_voll", "aufstocken", "verbilligen"):
            self.assertLess(abs(np.mean([v[regel]["alpha"] for v in e])), 0.01, regel)

    def test_kosten_treffen_kurze_haltedauer(self):
        e = ergebnis(markt(n_aktien=30, jahre=8, seed=4)[0], 0.0017)
        v = e["vergleiche"]
        self.assertLess(v["nachziehen"]["alpha"], v["nachziehen"]["brutto"]["alpha"] - 0.01)
        self.assertLess(e["je_kauf"]["nachziehen"]["tage"], 60)

    def test_trends_werden_erkannt(self):
        v = ergebnis(markt(n_aktien=40, jahre=8, trend=0.003, seed=6)[0])["vergleiche"]
        self.assertGreater(v["aufstocken"]["t"], 3)
        self.assertLess(v["verbilligen"]["t"], -3)
        self.assertGreater(v["nachziehen"]["t"], 3)

    def test_mitnehmen_gewinnt_oft_und_wenig(self):
        j = ergebnis(markt(n_aktien=30, jahre=8, seed=7)[0])["je_kauf"]
        self.assertGreater(j["mitnehmen"]["gewinner"], j["halten"]["gewinner"] + 0.1)

    def test_gleicher_rueckgang(self):
        halten, zins = np.random.default_rng(1).normal(0.0004, 0.01, 2000), np.full(2000, 0.0001)
        anteil, rendite = g.gleicher_rueckgang(halten, zins, g.tr.verlauf(0.3 * halten + 0.7 * zins)[1])
        self.assertAlmostEqual(anteil, 0.3, 4)
        self.assertAlmostEqual(rendite, g.tr.verlauf(0.3 * halten + 0.7 * zins)[0], 4)

    def test_bericht(self):
        text = g.bericht(ergebnis(markt(n_aktien=10, jahre=5, seed=8)[0], 0.0017))
        for n in g.REGELN:
            self.assertIn(f"| {n} |", text)


if __name__ == "__main__":
    unittest.main()
