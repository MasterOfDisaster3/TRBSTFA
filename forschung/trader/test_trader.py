"""python -m pytest forschung/trader"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import regeln as r  # noqa: E402
import trader as tr  # noqa: E402


def markt(n_aktien=40, jahre=12, trend=0.0, seed=0, start="2003-01-01"):
    """Zufällige Kurse mit gemeinsamem Markt. trend > 0: jede Aktie hat lange Phasen mit eigener Richtung."""
    rng = np.random.default_rng(seed)
    tage = pd.bdate_range(start, periods=252 * jahre)
    n = len(tage)
    drift = np.zeros((n, n_aktien))
    for j in range(n_aktien):
        d = 0.0
        for i in range(n):
            if rng.random() < 1 / 250:
                d = rng.choice([-trend, trend])
            drift[i, j] = d
    # Kurslücke über Nacht und Bewegung am Tag getrennt. Hoch und Tief folgen der Verteilung einer Zufallsbewegung zwischen Eröffnung und Schluss:
    # Zu kleine Ausschläge ließen Käufe über wartende Orders fälschlich gewinnen, weil Fehlausbrüche fehlten.
    form, sigma = drift.shape, 0.018
    nacht, gemeinsam = rng.normal(0, 0.006, form), rng.normal(0.0004, 0.009, (n, 1))
    tag = gemeinsam + drift + rng.normal(0, (sigma ** 2 - 0.009 ** 2) ** 0.5, form)
    schluss = np.log(50) + np.cumsum(nacht + tag, axis=0)
    auf = schluss - tag
    weg = lambda: np.sqrt(tag ** 2 - 2 * sigma ** 2 * np.log(rng.random(form)))  # noqa: E731
    o, c, h, t = np.exp(auf), np.exp(schluss), np.exp((auf + schluss + weg()) / 2), np.exp((auf + schluss - weg()) / 2)
    v = np.exp(rng.normal(13, 0.6, c.shape))
    namen = [f"A{j}" for j in range(n_aktien)]
    wide = {k: pd.DataFrame(x, tage, namen) for k, x in (("open", o), ("high", h), ("low", t), ("close", c), ("volume", v))}
    return wide, pd.Series(100 * np.exp(np.cumsum(gemeinsam[:, 0])), tage)


def eine(o, h, l, c, v=None):  # noqa: E741
    n, ja = len(c), np.ones(len(c), bool)
    x = [np.asarray(y, float) for y in (o, h, l, c)]
    return r.Aktie(*x, np.ones(n) if v is None else np.asarray(v, float), ja, np.ones(n), np.ones(n), ja, ja, np.ones(n), np.arange(n) % 5 == 4)


ALLE = {**r.AKTIEN, **r.FONDS}


class Regeln(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wide, cls.spy = markt(seed=1, trend=0.001)
        cls.dabei = np.ones(cls.wide["close"].shape, bool)
        cls.papiere = tr.aktien(cls.wide, cls.dabei, cls.spy.to_numpy(), cls.spy.index)
        cls.handel = tr.handeln(cls.papiere, ALLE, kerne=1)

    def test_jede_regel_handelt(self):
        for name in ALLE:
            self.assertGreater(sum(map(len, self.handel[name].values())), 3, name)

    def test_trades_sind_moeglich(self):
        """Gekauft und verkauft wird nur zu Kursen, die es an dem Tag gab, und nie zwei Käufe gleichzeitig über den ganzen Einsatz hinaus."""
        for name, je in self.handel.items():
            for j, trades in je.items():
                i, a = self.papiere[j]
                anteil = np.zeros(len(a.c) + 1)
                for ein, kauf, aus, verkauf, w in trades:
                    self.assertLessEqual(ein, aus, name)
                    for tag, kurs in ((ein, kauf), (aus, verkauf)):
                        self.assertTrue(a.l[tag] * 0.998 <= kurs <= a.h[tag] * 1.0001, (name, j, tag, kurs, a.l[tag], a.h[tag]))
                    anteil[ein:max(aus, ein + 1)] += w
                self.assertLessEqual(anteil.max(), 1 + 1e-9, name)

    def test_kein_blick_in_die_zukunft(self):
        """Andere Kurse ab Tag 2000 ändern keinen Trade, der vorher zu Ende war, und keinen Kauf davor."""
        rng, anders = np.random.default_rng(5), {}
        faktor = np.exp(np.cumsum(rng.normal(0, 0.04, (len(self.spy) - 2000, self.dabei.shape[1])), axis=0))
        for k, x in self.wide.items():
            y = x.to_numpy().copy()
            y[2000:] *= faktor if k != "volume" else rng.uniform(0.2, 5, faktor.shape)
            anders[k] = pd.DataFrame(y, x.index, x.columns)
        spy = self.spy.copy()
        spy.iloc[2000:] *= faktor[:, 0]
        neu = tr.handeln(tr.aktien(anders, self.dabei, spy.to_numpy(), spy.index), ALLE, kerne=1)
        for name in ALLE:
            for j in self.handel[name]:
                alt_, neu_ = (([t for t in x if t[2] < 2000 and t[4] == 1], {t[:2] for t in x if t[0] < 2000}) for x in (self.handel[name][j], neu[name].get(j, [])))
                self.assertEqual(alt_, neu_, (name, j))
        for f in (lambda w, s: tr.clenow(w, self.dabei, tr.marktlage(s.to_numpy())[0], s.index, 0.001, 520)[0][:2000],
                  lambda w, s: tr.hoch52(w, self.dabei, s.index, 0.001, 520)[0][:2000]):
            np.testing.assert_allclose(f(self.wide, self.spy), f(anders, spy))

    def test_turtle_von_hand(self):
        c = np.r_[np.tile([100.0, 101.0], 40), 103, 106, 109, 112, np.linspace(112.1, 114.5, 25), 90]
        o, h, t = np.r_[c[:1], c[:-1]], np.maximum(c, np.r_[c[:1], c[:-1]]) + 0.5, np.minimum(c, np.r_[c[:1], c[:-1]]) - 0.5
        trades = r.turtle_lang(eine(o, h, t, c))
        self.assertEqual([x[0] for x in trades], [80] * 3 + [81])  # Spanne rund 2: Teile bei 101,5, 102,5, 103,5 und 104,5
        self.assertAlmostEqual(trades[0][1], 101.5)
        self.assertEqual({x[2] for x in trades}, {109})
        self.assertAlmostEqual(trades[0][3], t[89:109].min())  # 20-Tage-Tief
        self.assertEqual(sum(x[4] for x in trades), 1)

    def test_darvas_von_hand(self):
        ruhig = np.full(260, 100.0)
        c = np.r_[ruhig, 110, 108, 107, 108, 109, 108, 112, 115, 116, 104, 104]
        h, t = c + 1, c - 1
        (ein, kauf, aus, verkauf, _), *rest = r.darvas(eine(c, h, t, c))
        self.assertEqual((ein, aus), (266, 269))
        self.assertEqual(kauf, 112)       # Deckel 111, Eröffnung 112 darüber
        self.assertEqual(verkauf, 104)    # Boden 106, Eröffnung mit Lücke darunter
        self.assertEqual(rest, [])

    def test_wilcox_steigt_erst_weit_unten_aus(self):
        c = np.r_[np.linspace(50, 100, 300), np.linspace(99, 60, 60)]
        (ein, _, aus, _, _), = r.wilcox(eine(c, c + 0.5, c - 0.5, c))
        self.assertEqual(ein, 251)
        self.assertTrue(100 - 12 * 1.2 < c[aus] < 100 - 10 * 1.0, c[aus])

    def test_oneil_stop_und_ziel(self):
        for danach, erwartet in ((90.0, 0.92), (125.0, 1.2)):
            c = np.r_[np.linspace(60, 100, 260), np.full(50, 95.0), 102, np.full(20, 102.0), danach, danach]
            v = np.ones(len(c))
            v[310] = 3
            o = np.r_[c[:1], c[:-1]]
            a = eine(o, np.maximum(o, c) + 0.01, np.minimum(o, c) - 0.01, c, v)
            (ein, kauf, aus, verkauf, _), = r.oneil(a)
            self.assertEqual((ein, aus), (311, 331))
            self.assertAlmostEqual(verkauf / kauf, erwartet, places=6)


class Rechnung(unittest.TestCase):
    def test_tagesrenditen_ergeben_den_trade(self):
        c = np.array([10, 11, 12, 13, 12.0])
        s, w = tr.tagesrenditen([(1, 10.5, 3, 12.5, 1.0)], c, 0.0)
        self.assertAlmostEqual(np.prod(1 + s), 12.5 / 10.5)
        self.assertEqual(w.tolist(), [0, 1, 1, 1, 0])
        s, _ = tr.tagesrenditen([(2, 11.5, 2, 12, 0.5)], c, 0.001)
        self.assertAlmostEqual(s[2], 0.5 * (12 / 11.5 - 1) - 0.001)

    def test_kleines_depot(self):
        close = np.array([[10.0, 10], [11, 10], [12, 10], [13, 10]])
        stand = tr.kleines_depot({0: [(1, 10.0, 3, 12.0, 1.0)], 1: [(1, 10.0, 2, 10.0, 1.0)]}, close, np.array([[0.9, 0.1]] * 4), np.zeros(4), 0.0, 0, 1)
        np.testing.assert_allclose(stand, [1, 1.1, 1.2, 1.2])  # nur ein Platz: die stärkere Aktie bekommt ihn

    def test_zufall_bringt_nichts(self):
        """Reiner Zufall ohne Kosten: Über mehrere Welten liegt das Alpha jeder Regel um null. So fielen Rechenfehler auf, die Gewinne erfinden."""
        t = {n: [] for n in [*r.AKTIEN, *tr.DEPOTS]}
        for seed in range(6):
            wide, spy = markt(seed=10 + seed, n_aktien=60)
            zeilen, _ = tr.regeln_pruefen(wide, np.ones(wide["close"].shape, bool), spy, np.zeros(len(spy)), list(t), kosten=0.0, kerne=1)
            for e in zeilen:
                t[e["name"]].append(e["t"])
        for name, x in t.items():
            self.assertLess(abs(np.mean(x)), 3.3 / 6 ** 0.5, (name, x))

    def test_echter_trend_wird_gefunden(self):
        wide, spy = markt(seed=3, trend=0.002, n_aktien=80)
        zeilen, _ = tr.regeln_pruefen(wide, np.ones(wide["close"].shape, bool), spy, np.zeros(len(spy)), ["turtle_lang", "wilcox", "minervini_vorlage", *tr.DEPOTS], kerne=1)
        for e in zeilen:
            self.assertGreater(e["t"], 3, e["name"])


if __name__ == "__main__":
    unittest.main()
