"""python -m pytest forschung/trader"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import intraday as it  # noqa: E402


def kerzen(tage=700, trend=0.0, seed=0):
    """Zufällige 30-Minuten-Kerzen. trend: Anteil der bisherigen Bewegung des Tages, der sich je Kerze fortsetzt."""
    rng, zeilen, kurs = np.random.default_rng(seed), [], 100.0
    for tag in pd.bdate_range("2022-01-03", periods=tage):
        kurs *= np.exp(rng.normal(0, 0.004))
        auf = kurs
        for k in range(it.KERZEN if rng.random() > 0.02 else 7):  # gelegentlich ein halber Handelstag
            o = kurs
            kurs = o * np.exp(trend * np.log(o / auf) + rng.normal(0, 0.0025))
            h, t = max(o, kurs) * (1 + abs(rng.normal(0, 0.001))), min(o, kurs) * (1 - abs(rng.normal(0, 0.001)))
            zeilen.append((tag + pd.Timedelta(minutes=570 + 30 * k), o, h, t, kurs, rng.integers(1e5, 1e6)))
    return pd.DataFrame(zeilen, columns=["datetime", "open", "high", "low", "close", "volume"]).set_index("datetime")


class Intraday(unittest.TestCase):
    def test_zufall_bringt_nichts_und_trend_wird_gefunden(self):
        zufall = [it.rechnen({"X": kerzen(seed=s)}, None, None, 0.0)[0]["t"] for s in range(12)]
        self.assertLess(abs(np.mean(zufall)), 0.9)
        self.assertLess(max(map(abs, zufall)), 3.5)
        self.assertGreater(it.rechnen({"X": kerzen(trend=0.12, seed=1)}, None, None, 0.0)[0]["t"], 4)

    def test_kein_blick_in_die_zukunft(self):
        d = kerzen(tage=60)
        s = it.signale(it.tafel(d))
        anders = d.copy()
        ab = d.index[(d.index.normalize() == d.index[-1].normalize())][5]
        anders.loc[ab:, ["open", "high", "low", "close"]] *= 1.2
        s2 = it.signale(it.tafel(anders))
        self.assertTrue((s[:-1] == s2[:-1]).all() and (s[-1, :5] == s2[-1, :5]).all())
        self.assertTrue((s[:10] == 0).all())

    def test_rechnung_von_hand(self):
        tag = pd.DatetimeIndex(["2024-07-01"])
        o, c = np.full(it.KERZEN, 100.0), np.full(it.KERZEN, 100.0)
        o[2:], c[1:] = 102.0, 102.0
        o[1], c[-1] = 101.0, 103.0
        t = {"open": pd.DataFrame([o], tag), "close": pd.DataFrame([c], tag)}
        s = np.zeros((1, it.KERZEN), int)
        s[0, 0:12] = 1
        r, orders = it.tagesrendite(t, s, 0.001)
        self.assertAlmostEqual(r.iloc[0], 0.999 * 103 / 101 * 0.999 - 1)
        self.assertEqual(orders, 2)
        s[0, 5:] = -1  # dreht zur Eröffnung der nächsten Kerze: zwei Orders
        r, orders = it.tagesrendite(t, s, 0.0)
        self.assertAlmostEqual(r.iloc[0], 102 / 101 * (1 - (103 / 102 - 1)) - 1)
        self.assertEqual(orders, 4)

    def test_nachhandel_volumen_und_fehlkurse(self):
        d = kerzen(tage=30, seed=3)
        d["volume"] = 1000.0
        d = d[d.index.normalize() >= "2022-01-03"]
        d.index += pd.Timestamp("2024-11-15") - d.index[0].normalize()
        with tempfile.TemporaryDirectory() as x:
            d.rename_axis("datetime").reset_index().to_csv(Path(x) / "SPY_1.csv", index=False)
            halb = it.lies(Path(x), "SPY").loc["2024-11-29"]
        self.assertEqual(halb.index[-1].strftime("%H:%M"), "12:30")
        d.iloc[-3, d.columns.get_loc("volume")] = 90_000
        g = it.volumen_deckeln(d)["volume"]
        self.assertEqual((g.iloc[-3], g.drop(g.index[-3]).max()), (5000, 1000))
        k = d.index[40]
        d.loc[k, "high"] *= 1.05
        ruhig = d.assign(high=d[["open", "close"]].max(axis=1))
        sauber = it.ohne_fehlkurse(d, [ruhig])
        self.assertLess(sauber.loc[k, "high"], d.loc[k, "high"] / 1.03)
        self.assertGreaterEqual(sauber.loc[k, "high"], max(d.loc[k, "open"], d.loc[k, "close"]))
        self.assertTrue(it.ohne_fehlkurse(d, [d]).equals(d))  # bewegen sich beide, war es echt

    def test_dateien_und_bericht(self):
        with tempfile.TemporaryDirectory() as x:
            for i, n in enumerate(it.FONDS):
                d = kerzen(tage=900, seed=i).reset_index()
                d.iloc[:6000].iloc[::-1].to_csv(Path(x) / f"{n}_1.csv", index=False, sep=";")
                d.iloc[5000:].to_csv(Path(x) / f"{n}_2.csv", index=False)
            text = it.bericht({n: it.lies(Path(x), n) for n in it.FONDS})
        self.assertEqual(text.count("| SPY |"), 5)
        self.assertNotIn("nan", text)


if __name__ == "__main__":
    unittest.main()
