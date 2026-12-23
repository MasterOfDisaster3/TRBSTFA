"""Selbsttest mit künstlichen Kursen. Aufruf: python test_versuche.py"""

import tempfile
import unittest
from pathlib import Path

import numpy as np

import kanal
import kurse_laden
import versuche as v


def candles(steps, seed=0, noise=0.0008, start="2019-01-07", seconds=3600, per_day=7):
    """Kerzen aus logarithmierten Schlusskursen, Montag bis Freitag, 14:30 bis 20:30 UTC."""
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(steps)
    o = np.concatenate(([c[0]], c[:-1]))
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, noise, len(c))))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, noise, len(c))))
    day = np.arange(len(c)) // per_day
    ts = v.stamp(start) + (day // 5 * 7 + day % 5) * 86400 + 14 * 3600 + 1800 + np.arange(len(c)) % per_day * seconds
    return {"ts": ts, "o": o, "h": h, "l": l, "c": c}


def walk(n=9000, seed=0, drift=0.0):
    return np.cumsum(np.random.default_rng(seed).normal(drift, 0.004, n))


def respected(n=9000, seed=0):
    """Kurse, die in steigenden Kanälen zwischen zwei Linien pendeln: Hier muss der Kauf am Boden verdienen."""
    rng = np.random.default_rng(seed)
    x, place, up = np.empty(n), 0.5, 1
    for i in range(n):
        place += up * 0.035 + rng.normal(0, 0.02)
        up = 1 if place < 0.02 else -1 if place > 0.98 else up
        x[i] = 0.0003 * i + 0.08 * place
    return x


def ready(b, size="mittel", tol=0.5):
    b = dict(b)
    b["atr"] = np.array(kanal.atr_series(b["h"].tolist(), b["l"].tolist(), b["c"].tolist()))
    b["lines"] = {(s, tol): v.lines(b, s, tol) for s in {size, "klein"}}
    b["rsi"] = v.rsi(b["c"])
    b["use"] = np.ones(len(b["c"]), bool)
    b["trend"] = b["markt"] = b["use"]
    b["quarter"] = b["ts"].astype("datetime64[s]").astype("datetime64[M]").astype(int) // 3
    return b


def flat(o, h, l, c):
    return {"o": np.array(o, float), "h": np.array(h, float), "l": np.array(l, float), "c": np.array(c, float), "rsi": np.full(len(o), 10.0)}


class Kanal(unittest.TestCase):
    def test_kennt_keine_zukunft(self):
        b = candles(walk(1500, 3))
        h, l, c = (b[k].tolist() for k in "hlc")
        whole = v.lines(ready(b), "klein", 0.5)
        for cut in range(200, 1500, 97):
            part = {k: b[k][:cut] for k in b}
            got = v.lines(ready(part), "klein", 0.5)
            for k in whole:
                np.testing.assert_array_equal(whole[k][:cut], got[k])

    def test_aufwaertskanal_und_bruch(self):
        up = [100 + 0.5 * i + 6 * np.sin(i / 5) for i in range(120)]
        c = up + [up[-1] - 4 * i for i in range(1, 15)]
        ch = kanal.channels([x + 0.5 for x in c], [x - 0.5 for x in c], c, {"klein": 2.5})["klein"]
        running = next(x for x in ch if x.known <= 115 and (x.end is None or x.end > 115))
        self.assertEqual(running.direction, 1)
        self.assertAlmostEqual(running.slope, 0.5, delta=0.05)
        self.assertEqual(running.why, "unten")
        self.assertLess(running.end, 128)
        self.assertTrue(all(x.start >= 110 for x in ch if x.known > running.end))  # ein neuer beginnt frühestens am Hoch

    def test_gespiegelt(self):
        b = candles(walk(3000, 5))
        h, l, c = (b[k] for k in "hlc")
        a = kanal.channels(h.tolist(), l.tolist(), c.tolist())["klein"]
        m = kanal.channels((-l).tolist(), (-h).tolist(), (-c).tolist())["klein"]
        self.assertGreater(len(a), 20)
        self.assertEqual([(x.start, x.known, x.end, x.direction) for x in a], [(x.start, x.known, x.end, -x.direction) for x in m])

    def test_kontakt(self):
        big = kanal.Channel(1, 0, 0, 100, 120, 1.0)
        small = kanal.Channel(-1, 0, 0, 130, 140, -1.0)
        hit = kanal.contact(small, big, 5)
        self.assertAlmostEqual(hit["kerze"], 15)
        self.assertAlmostEqual(hit["kurs"], 115)


class Verkauf(unittest.TestCase):
    def test_stop_vor_ziel(self):
        b = flat([10, 10, 10], [10, 13, 10], [10, 8, 10], [10, 10, 10])
        self.assertEqual(v.sell(b, v.Variante("1h", kauf="dreh"), 0, 10, 9, 12, 0), (1, 9.0, "stop"))

    def test_eroeffnung_unter_stop(self):
        b = flat([10, 8.5, 9], [10, 9, 9], [10, 8, 9], [10, 9, 9])
        self.assertEqual(v.sell(b, v.Variante("1h", kauf="dreh"), 0, 10, 9, 12, 0), (1, 8.5, "stop"))

    def test_limitkauf_ohne_ziel_in_derselben_kerze(self):
        b = flat([11, 10], [13, 10.5], [9.8, 10], [10, 10.2])
        self.assertEqual(v.sell(b, v.Variante("1h", kauf="boden"), 0, 10, 9, 12, 0)[2], "zeit")
        self.assertEqual(v.sell(b, v.Variante("1h", kauf="dreh"), 0, 10, 9, 12, 0)[2], "ziel")

    def test_laufen_sichert_nach_dem_zielwert(self):
        b = flat([10, 12, 13, 13], [10, 12.5, 14, 13], [10, 11.5, 12.9, 11], [10, 12.4, 13, 11])
        x, price, why = v.sell(b, v.Variante("1h", kauf="dreh", verkauf="laufen"), 0, 10, 9, 12, 0)
        self.assertEqual((x, price, why), (3, 13.0, "stop"))

    def test_kanal_stop_steigt_mit(self):
        b = flat([10] * 5, [10.2] * 5, [9.9, 9.9, 9.9, 9.45, 9.9], [10] * 5)
        x, price, why = v.sell(b, v.Variante("1h", kauf="dreh", verkauf="kanal"), 0, 10, 9, 12, 0.2)
        self.assertEqual((x, why), (3, "stop"))
        self.assertAlmostEqual(price, 9.6)


class Kerzen(unittest.TestCase):
    def test_stunden_beginnen_zur_boersenoeffnung(self):
        half = v.stamp("2024-03-04") + 14 * 3600 + 1800 + np.arange(13) * 1800
        x = np.arange(13.0)
        b = v.resample({"ts": half, "o": x, "h": x + 1, "l": x - 1, "c": x}, 3600)
        self.assertEqual(len(b["ts"]), 7)
        self.assertEqual(b["ts"][0], half[0])
        self.assertEqual((b["o"][1], b["h"][1], b["l"][1], b["c"][1]), (2, 4, 1, 3))

    def test_nur_boersenzeiten(self):
        winter, summer = v.stamp("2024-01-10"), v.stamp("2024-07-10")
        ts = np.array([winter + 14.4 * 3600, winter + 14.5 * 3600, winter + 20.9 * 3600, winter + 21 * 3600,
                       summer + 13.4 * 3600, summer + 13.5 * 3600, summer + 20 * 3600])
        self.assertEqual(kurse_laden.market_hours(ts).tolist(), [False, True, True, False, False, True, False])


class Rechnung(unittest.TestCase):
    def test_verhaeltnis_nach_kosten(self):
        t = v.run_stock(ready(candles(walk(9000, 1, 0.0002))), v.Variante("1h", "klein", "dreh", "ziel"))
        wins = t[(t[:, 6] == 1)]
        self.assertGreater(len(wins), 5)
        self.assertTrue((wins[:, 4] > 1.98).all())

    def test_trades_kennen_keine_zukunft(self):
        b = candles(walk(6000, 7, 0.0002))
        for buy in ("boden", "dreh", "ausbruch", "spaet"):
            w = v.Variante("1h", "mittel", buy, "laufen")
            whole = v.run_stock(ready(b), w)
            part = v.run_stock(ready({k: x[:4000] for k, x in b.items()}), w)
            done = whole[whole[:, 1] < b["ts"][3990]]
            np.testing.assert_allclose(done[:, :5], part[:len(done), :5])

    def test_findet_echten_vorteil_und_nur_den(self):
        real, none = [], []
        for seed in range(12):
            w = v.Variante("1h", "mittel", "boden", "oberkante")
            real.append(v.run_stock(ready(candles(respected(seed=seed))), w, seed))
            none.append(v.run_stock(ready(candles(walk(seed=seed))), w, seed))
        good, bad = v.summary(np.concatenate(real)), v.summary(np.concatenate(none))
        self.assertGreater(good["t"], 5)
        self.assertGreater(good["t_zufall"], 5)
        self.assertLess(abs(bad["t_zufall"]), 2.5)

    def test_ganzer_ablauf(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "quelle.txt").write_text("yahoo")
            for sub in ("stunde", "minute"):
                (folder / sub).mkdir()
            for s in range(6):
                b = candles(respected(5000, s), s, start="2023-12-04", )
                np.savez(folder / "stunde" / f"A{s}.npz", **b)
                np.savez(folder / "minute" / f"A{s}.npz", **b)
            tests = [v.Variante("1h", verkauf="oberkante"), v.Variante("1h", kauf="bot", verkauf="frueh"), v.Variante("1h", gruppe="liquide")]
            v.MIN_TRADES = 5
            v.run(folder, "runde1", tests, "entwicklung")
            self.assertEqual(len(v.read_log(folder, "entwicklung")), 3)
            self.assertEqual(v.best(folder), [tests[0]])
            v.run(folder, "beste", v.best(folder), "auswahl", with_depot=True)
            self.assertIn("Depot", (folder / "beste-auswahl.md").read_text())


if __name__ == "__main__":
    unittest.main()
