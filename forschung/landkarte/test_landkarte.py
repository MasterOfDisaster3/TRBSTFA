"""Selbsttests mit erfundenen Renditen: python test_landkarte.py"""

import contextlib
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import landkarte as lk  # noqa: E402

MONTHS = pd.date_range("1990-01-31", "2026-06-30", freq="ME")
NAMES = [f"wert_{i}" for i in range(30)] + [f"ret_12_1_{i}" for i in range(10)]
OLD = dict.fromkeys(NAMES, 1999)
THEMES = {n: "Wert" if n.startswith("wert") else "Kursanstieg" for n in NAMES}


def world(edge: dict[str, float], seed=0, until="2100"):
    """edge: Vorteil pro Jahr je Signal, in allen Ländern gleich."""
    rng, market, sides = np.random.default_rng(seed), {}, {}
    for c in sum(lk.REGIONS.values(), []):
        m = rng.normal(0.006, 0.045, len(MONTHS))
        noise = rng.normal(0, 0.012, (len(MONTHS), len(NAMES)))
        gain = np.array([edge.get(n, 0) / 12 for n in NAMES]) * (MONTHS < until)[:, None]
        sides[c], market[c] = pd.DataFrame(m[:, None] * 1.1 + noise + gain, MONTHS, NAMES), m
    return sides, pd.DataFrame(market, MONTHS)


class Landkarte(unittest.TestCase):
    def test_ohne_vorteil_ist_nichts_belegt(self):
        sides, market = world({})
        r = lk.signals(sides, market, THEMES, OLD)
        words = [v["urteil"] for part in (r["alle"], r["auswahl"], *r["themen"].values()) for v in part.values()]
        self.assertEqual(set(words), {"nein"})
        self.assertLess(r["vor_kosten"]["Europa"]["alpha"], 0.01)
        self.assertAlmostEqual(r["alle"]["USA"]["beta"], 1.1, delta=0.02)

    def test_findet_ein_gutes_thema_und_die_guten_signale(self):
        good = [f"ret_12_1_{i}" for i in range(10)]
        sides, market = world({n: 0.05 for n in good})
        r = lk.signals(sides, market, THEMES, OLD)
        for name in lk.REGIONS:
            self.assertEqual(r["themen"][name]["Kursanstieg"]["urteil"], "belegt", name)
            self.assertEqual(r["themen"][name]["Wert"]["urteil"], "nein")
            self.assertEqual(r["auswahl"][name]["urteil"], "belegt")
            cost = 2.0 * 2 * lk.COST[name]
            self.assertAlmostEqual(r["themen"][name]["Kursanstieg"]["alpha"], 0.05 - cost, delta=0.015)
        self.assertIn("Kursanstieg", lk.report(r, {}))

    def test_auswahl_kennt_die_zukunft_nicht(self):
        sides, market = world({n: 0.06 for n in NAMES[:10]}, seed=2)
        net, m = lk.region(sides, market, ["usa"])
        later = net.copy()
        later.loc["2016":] += np.random.default_rng(1).normal(0, 0.05, later.loc["2016":].shape)
        a, b = lk.chosen(net, m, OLD), lk.chosen(later, m, OLD)
        pd.testing.assert_series_equal(a[:"2015"], b[:"2015"])

    def test_vorteil_der_verschwindet_faellt_durch(self):
        sides, market = world({n: 0.06 for n in NAMES}, until="2014")
        r = lk.signals(sides, market, THEMES, OLD)
        self.assertEqual({v["urteil"] for v in r["alle"].values()}, {"nein"})

    def test_fehlendes_land_verschiebt_nichts(self):
        sides, market = world({})
        sides["gbr"].loc[:"2009"] = np.nan
        full, m = lk.region(world({})[0], market, lk.REGIONS["Europa"])
        part, _ = lk.region(sides, market, lk.REGIONS["Europa"])
        self.assertLess(abs((part - full).mean().mean()), 5e-4)

    def test_groesse(self):
        rng = np.random.default_rng(3)
        cols = pd.MultiIndex.from_product([range(1, 6), range(1, 6)])
        groups = {}
        for area in ("USA", "Europa"):
            m = rng.normal(0.006, 0.05, len(MONTHS))
            for signal in ("Bewertung", "Investitionen", "Kursanstieg"):
                g = pd.DataFrame(m[:, None] + rng.normal(0, 0.01, (len(MONTHS), 25)), MONTHS, cols)
                if signal == "Investitionen":
                    g[(2, 1)] += 0.06 / 12
                groups[area, signal] = g
        r = lk.by_size(groups)
        for area in ("USA", "Europa"):
            self.assertEqual(r[area, "Investitionen", "klein"]["urteil"], "belegt")
            self.assertEqual(r[area, "Investitionen", "groß"]["urteil"], "nein")
            self.assertEqual(r[area, "Investitionen", "winzig"]["urteil"], "nur gezeigt")
            self.assertEqual(r[area, "Bewertung", "klein"]["urteil"], "nein")

    def test_signal_zaehlt_erst_nach_der_veroeffentlichung(self):
        sides, market = world({n: 0.08 for n in NAMES}, until="2012")
        r = lk.signals(sides, market, THEMES, dict.fromkeys(NAMES, 2012))
        self.assertEqual(r["alle"]["USA"]["von"], "01.2013")
        self.assertLess(r["alle"]["USA"]["alpha"], 0.01)
        self.assertEqual(r["auswahl"]["USA"]["von"], "01.2013")

    def test_ganzer_lauf_mit_dateien(self):
        sides, market = world({"wert_0": 0.03})
        pack = lambda path, name, text: zipfile.ZipFile(path, "w").writestr(name, text)
        with tempfile.TemporaryDirectory() as tmp:
            jkp, fr = Path(tmp) / "jkp", Path(tmp) / "french"
            jkp.mkdir(), fr.mkdir()
            sign = {n: 1 if i % 2 else -1 for i, n in enumerate(NAMES)}
            for land, d in sides.items():
                long = d.stack().rename("ret").reset_index().set_axis(["date", "name", "ret"], axis=1)
                good = long.assign(pf=[3 if sign[n] > 0 else 1 for n in long["name"]], n=50)
                bad = good.assign(pf=4 - good["pf"], ret=-0.5)
                pack(jkp / f"portfolios_{land}.zip", "a.csv", pd.concat([good, bad]).to_csv(index=False))
                pack(jkp / f"faktoren_{land}.zip", "a.csv", pd.DataFrame({"name": NAMES, "direction": [sign[n] for n in NAMES]}).to_csv(index=False))
                pack(jkp / f"markt_{land}.zip", "a.csv", pd.DataFrame({"date": MONTHS, "ret": market[land].to_numpy()}).to_csv(index=False))
            pd.DataFrame({"name": NAMES, "jahr": [1999] * 39 + [None], "daten_bis": 1994, "thema": [THEMES[n] for n in NAMES]}).to_csv(jkp / "signale.csv", index=False)
            rng = np.random.default_rng(0)
            for stem in ("25_Portfolios_5x5", "25_Portfolios_ME_OP_5x5", "25_Portfolios_ME_INV_5x5", "25_Portfolios_ME_Prior_12_2"):
                body = "\n".join(f"{m:%Y%m}," + ",".join(f"{x:8.4f}" for x in rng.normal(1, 5, 25)) for m in MONTHS)
                text = f"Kopf\n\n  Average Value Weighted Returns -- Monthly\n,{','.join(['x'] * 25)}\n{body}\n\n  Average Equal Weighted\n,x\n{body}\n"
                (fr / f"{stem}.csv").write_text(text)
                pack(fr / f"Europe_{stem}.zip", "b.csv", text.replace("199001,", "199001, -99.99,", 1).replace("199001, -99.99,", "199001,", 1))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                lk.main(Path(tmp), only_coverage=True)
            self.assertIn("40 Signale", out.getvalue())
            self.assertFalse((Path(tmp) / "landkarte.md").exists())
            with contextlib.redirect_stdout(out):
                lk.main(Path(tmp))
            got = lk.load_signals(jkp)
            pd.testing.assert_frame_equal(got[0]["usa"][NAMES], sides["usa"], check_names=False, check_freq=False)
            self.assertEqual(got[3][NAMES[-1]], 1999)
            self.assertIn("Kursanstieg, klein", (Path(tmp) / "landkarte.md").read_text())

    def test_tempo(self):
        self.assertEqual([lk.speed(n) for n in ("ret_1_0", "seas_1_1an", "rvol_21d", "ret_12_1", "niq_su", "prc_highprc_252d", "be_me", "ret_60_12", "gp_at")],
                         ["schnell"] * 3 + ["mittel"] * 3 + ["langsam"] * 3)


if __name__ == "__main__":
    unittest.main()
