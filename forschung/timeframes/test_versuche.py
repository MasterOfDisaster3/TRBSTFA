"""Selbsttest mit künstlichen Kursen. Aufruf: python test_versuche.py"""

import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

import numpy as np

import kanal
import kurse_laden
import kurse_twelve
import tageskurse
import versuche as v


def candles(path, start="2019-01-07", seconds=3600, per_day=7, fine=12):
    """Kerzen aus einem feinen Kursweg (Logarithmus, `fine` Schritte je Kerze), Montag bis Freitag, ab 14:30 UTC.

    Hoch und Tief stammen aus dem Weg selbst. Frei erfundene Dochte würden Limit-Käufen einen Vorteil schenken."""
    p = 100 * np.exp(np.concatenate(([path[0]], path)))
    n = len(path) // fine
    parts = p[np.arange(n)[:, None] * fine + np.arange(fine + 1)]  # der letzte Punkt einer Kerze ist die Eröffnung der nächsten
    day = np.arange(n) // per_day
    ts = v.stamp(start) + (day // 5 * 7 + day % 5) * 86400 + 14 * 3600 + 1800 + np.arange(n) % per_day * seconds
    return {"ts": ts, "o": parts[:, 0], "h": parts.max(axis=1), "l": parts.min(axis=1), "c": parts[:, -1]}


def walk(n=9000, seed=0, drift=0.0, fine=12):
    """Zufallsweg ohne Vorteil: Der erwartete Kurs steigt je Kerze um `drift`."""
    step = 0.004 / fine ** 0.5
    return np.cumsum(np.random.default_rng(seed).normal(drift / fine - step ** 2 / 2, step, n * fine))


def respected(n=9000, seed=0, fine=12):
    """Kurse, die in steigenden Kanälen zwischen zwei Linien pendeln: Hier muss der Kauf am Boden verdienen."""
    rng = np.random.default_rng(seed)
    shake, x, place, up = rng.normal(0, 0.02 / fine ** 0.5, n * fine), np.empty(n * fine), 0.5, 1
    for i in range(n * fine):
        place += up * 0.035 / fine + shake[i]
        up = 1 if place < 0.02 else -1 if place > 0.98 else up
        x[i] = 0.0003 * i / fine + 0.08 * place
    return x


def ready(b, size="mittel", tol=0.5):
    b = dict(b)
    b["atr"] = np.array(kanal.atr_series(b["h"].tolist(), b["l"].tolist(), b["c"].tolist()))
    b["lines"] = {(s, tol): v.lines(b, s, tol) for s in {size, "klein"}}
    b["rsi"] = v.rsi(b["c"])
    b["use"] = np.ones(len(b["c"]), bool)
    b["trend"] = b["markt"] = b["use"]
    return b | v.setups(b, v.resample(b, 86400), int(np.median(np.diff(b["ts"]))))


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


    def test_einlesen_von_twelve_data(self):
        text = json.dumps({"result": "datetime;open;high;low;close;volume\n2024-07-10 10:30:00;2;3;1;2;5\n2024-07-10 09:30:00;1;2;1;2;5\n2024-01-10 09:00:00;1;2;1;2;5\n"})
        got = kurse_twelve.regular(kurse_twelve.parse(text), 3600)
        self.assertEqual(got["ts"].tolist(), [v.stamp("2024-07-10") + 13 * 3600 + 1800, v.stamp("2024-07-10") + 14 * 3600 + 1800])
        self.assertEqual(got["c"].tolist(), [2, 2])


    def test_laden_bucht_beim_bot_und_ruht_zur_boersenzeit(self):
        ny = kurse_twelve.NEW_YORK
        self.assertFalse(kurse_twelve.quiet(datetime(2026, 12, 23, 10, 0, tzinfo=ny)))
        self.assertTrue(kurse_twelve.quiet(datetime(2026, 12, 23, 17, 30, tzinfo=ny)))
        self.assertTrue(kurse_twelve.quiet(datetime(2026, 12, 26, 12, 0, tzinfo=ny)))
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
        from trbstfa import twelve
        asked, row = [], {"name": "BRK-B_1h_2020-07-01", "symbol": "BRK.B", "interval": "1h", "start_date": "2020-07-01", "end_date": "2020-07-02", "outputsize": 5000}
        bar = {"datetime": "2020-07-01 09:30:00", "open": "1", "high": "2", "low": "1", "close": "2"}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(twelve, "key", lambda: "x"), mock.patch.object(kurse_twelve, "quiet", lambda now: True), \
                mock.patch.object(twelve, "_spend", lambda urgent: asked.append(urgent)), mock.patch.object(twelve, "_ask", lambda path, **p: {"values": [bar]}):
            folder = Path(d)
            (folder / "roh").mkdir()
            (folder / "abrufe.json").write_text(json.dumps({"abrufe": [row]}))
            kurse_twelve.fetch(folder, 5)
            kurse_twelve.fetch(folder, 5)
            got = kurse_twelve.parse((folder / "roh" / f"{row['name']}.json").read_text())
        self.assertEqual((asked, got["c"].tolist()), ([False], [2.0]))

    def test_vergessener_split_wird_ausgeglichen(self):
        b = v.resample(candles(walk(700, 5)), 3600)
        day = v.resample(b, 86400)
        d = {"ts": day["ts"], "roh": day["c"], "faktor": np.full(len(day["ts"]), 0.9)}
        half = b["ts"] < b["ts"][350]
        got, off, wrong = tageskurse.adjust({**b, **{k: np.where(half, b[k] * 2, b[k]) for k in "ohlc"}}, d)
        self.assertLess(max(off, wrong), 1e-9)
        np.testing.assert_allclose(got["c"], b["c"] * 0.9)

    def test_signale_aus_der_literatur(self):
        n = 260 * 7
        b = candles(np.zeros(n * 12))
        c = b["c"].copy()
        c[n - 10] = 101  # neues Hoch
        c[n - 4:] = 95  # fällt innerhalb einer Stunde um 5 %
        b = {**b, "c": c, "o": np.concatenate(([100], c[:-1])), "h": np.maximum(c, 100.5), "l": np.minimum(c, 99.5)}
        got = v.setups(b, v.resample(b, 86400), 3600)
        self.assertEqual(np.flatnonzero(got["hoch"]).tolist(), [n - 10])
        self.assertEqual(np.flatnonzero(got["sturz"]).tolist(), [n - 4])


class Rechnung(unittest.TestCase):
    def test_verhaeltnis_nach_kosten(self):
        t = v.run_stock(ready(candles(walk(9000, 1, 0.0002))), v.Variante("1h", "klein", "dreh", "ziel"))
        wins = t[(t[:, 6] == 1)]
        self.assertGreater(len(wins), 5)
        self.assertTrue((wins[:, 4] > 1.98).all())

    def test_trades_kennen_keine_zukunft(self):
        b = candles(walk(6000, 7, 0.0002))
        for buy in ("boden", "dreh", "ausbruch", "spaet", *v.FREE):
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

    def test_t_wert_bei_ueberlappenden_trades(self):
        """Käufe ohne Bezug zu den Kursen, aber mit gemeinsamer Marktbewegung: Die t-Werte müssen um 1 streuen, nicht um 3 oder 6."""
        got = []
        for seed in range(120):
            rng = np.random.default_rng(seed)
            market, rows = rng.normal(0, 0.01, 800), []
            for _ in range(40):
                own = np.concatenate(([0], np.cumsum(market + rng.normal(0, 0.015, 800))))
                rows += [(own[d + 20] - own[d], d) for d in np.sort(rng.integers(0, 780, 12))]
            x, day = np.array(rows).T
            begin = (day // 5 * 7 + day % 5) * 86400
            got.append(v.tested(x, begin, begin + 28 * 86400)[1])
        self.assertLess(np.std(got), 1.35)
        self.assertGreater(np.std(got), 0.8)

    def test_limitkauf_unter_dem_stop_kostet_nur_gebuehren(self):
        b = flat([8.5, 10], [10, 11], [8, 9.5], [9.5, 10])
        self.assertEqual(v.sell(b, v.Variante("1h", kauf="boden"), 0, 8.5, 9, 12, 0), (0, 8.5, "stop"))

    def test_verkauf_beim_bruch_des_kanals(self):
        b = flat([10] * 5, [10.2] * 5, [9.8] * 5, [10] * 5)
        b["atr"] = np.full(5, 0.5)
        k = {"low": np.array([9.5, 9.5, 9.5, np.nan, np.nan]), "high": np.array([12, 12, 12, np.nan, np.nan]),
             "start": np.array([3, 3, 3, 0, 0]), "dir": np.array([1, 1, 1, 0, 0])}
        self.assertEqual(v.sell(b, v.Variante("1h", kauf="dreh", verkauf="kanal"), 1, 10, 9, 12, 0.1, k)[::2], (4, "bruch"))

    def test_ganzer_ablauf(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "quelle.txt").write_text("twelve")
            for sub in ("stunde", "minute"):
                (folder / sub).mkdir()
            for s in range(6):
                b = candles(respected(5000, s), start="2022-10-03")
                np.savez(folder / "stunde" / f"A{s}.npz", **b)
                np.savez(folder / "minute" / f"A{s}.npz", **b)
            tests = [v.Variante("1h", verkauf="oberkante"), v.Variante("1h", kauf="bot", verkauf="frueh"), v.Variante("1h", gruppe="liquide")]
            v.MIN_TRADES = 5
            v.run(folder, "runde1", tests, "entwicklung")
            self.assertEqual(len(v.read_log(folder, "entwicklung")), 3)
            self.assertEqual(v.best(folder), [tests[0]])
            v.run(folder, "beste", v.best(folder), "schluss", with_depot=True)
            self.assertIn("Depot", (folder / "beste-schluss.md").read_text())


if __name__ == "__main__":
    unittest.main()
