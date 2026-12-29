"""python -m pytest forschung/marktanteil"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import marktanteil as m  # noqa: E402


def tage(n: int) -> np.ndarray:
    days = np.datetime64("1996-01-01") + np.arange(2 * n).astype("timedelta64[D]")
    return days[np.is_busday(days)][:n]


def kurse(rng, n: int, unruhe_kostet: float = 0.0) -> np.ndarray:
    """Ruhige und unruhige Phasen. In den unruhigen fällt der Markt um den angegebenen Betrag je Tag."""
    wild, state = np.zeros(n, bool), False
    for i in range(n):
        if rng.random() < (1 / 60 if state else 1 / 300):
            state = not state
        wild[i] = state
    r = rng.normal(0.0004, 0.008, n)
    r[wild] = rng.normal(0.0004 - unruhe_kostet, 0.025, wild.sum())
    return 100 * np.exp(np.cumsum(r))


class Marktanteil(unittest.TestCase):
    def test_kein_blick_in_die_zukunft(self):
        rng, days = np.random.default_rng(1), tage(3000)
        close = kurse(rng, 3000)
        other = close.copy()
        other[2000:] *= np.exp(np.cumsum(rng.normal(0, 0.05, 1000)))
        for regel in m.REGELN:
            for takt in m.TAKTE:
                a, b = m.anteile(days, close, regel, takt)[0], m.anteile(days, other, regel, takt)[0]
                np.testing.assert_array_equal(a[:2001], b[:2001])  # Entscheidung frühestens mit Schluss 2000, wirksam ab 2002

    def test_entscheidung_wirkt_erst_am_uebernaechsten_tag(self):
        days, close = tage(1200), kurse(np.random.default_rng(2), 1200)
        w, moved = m.anteile(days, close, "schwankung", "monat")
        first = [d for d in m.entscheidungstage(days, "monat") if d >= m.VORLAUF][0]
        self.assertTrue(np.isnan(w[first + 1]))
        self.assertAlmostEqual(w[first + 2], m.zielanteile(days, close, "schwankung")[first])
        change = np.flatnonzero(moved)
        self.assertTrue(all(w[i + 1] != w[i] for i in change) and len(change) > 2)
        np.testing.assert_allclose(np.abs(np.diff(w[first + 2:]))[change - first - 2], moved[change])

    def test_trend_haelt_die_letzten_zehn_monatsschluesse(self):
        days = tage(1000)
        close = np.linspace(100, 200, 1000)
        self.assertEqual(m.zielanteile(days, close, "trend")[-1], 1.0)
        self.assertEqual(m.zielanteile(days, close[::-1], "trend")[-1], 0.0)

    def test_sonderausschuettung_zaehlt_nicht_als_verlust(self):
        with tempfile.TemporaryDirectory() as folder:
            roh = Path(folder) / "roh"
            roh.mkdir()
            lines = ["datetime;open;high;low;close;volume", "2015-12-22;30;30;30;30;1", "2015-12-21;30;31;30;30.3;1", "2015-12-18;40;40;40;40;1"]
            (roh / "EWM-neu.json").write_text(json.dumps({"result": "\n".join(lines)}))
            _, close = m.laden(Path(folder), "EWM")
        np.testing.assert_allclose(close, [30, 30.3, 30])

    def test_feste_mischung_gleicht_dem_vergleich(self):
        rng = np.random.default_rng(3)
        fake = {"r": rng.normal(0, 0.01, 1000), "w": np.full(1000, 0.6), "moved": np.zeros(1000)}
        out = m.vergleich(fake)
        self.assertAlmostEqual(out["gewinn"], 0)
        self.assertAlmostEqual(out["verhaeltnis"], 1)
        fake["moved"][500] = 1.0
        self.assertAlmostEqual(m.vergleich(fake)["gewinn"], -0.0017 * 252 / 1000)

    def test_findet_eingebauten_vorteil_und_sonst_nichts(self):
        def reihen(cost, seed):
            rng = np.random.default_rng(seed)
            return {s: (tage(5000), kurse(rng, 5000, cost)) for s in [m.HAUPT, *m.LAENDER]}
        good = m.auswerten(reihen(0.004, 4), "schwankung", "woche", 300)
        self.assertGreater(good["t"], 2.7)
        self.assertLess(good["p_rueckgang"], 0.008)
        self.assertLess(good["laender_verhaeltnis"], 0.85)
        ps = []
        for seed in range(12):  # gleich bleibende Schwankung: der Zeitpunkt kann nichts bringen
            rng = np.random.default_rng(100 + seed)
            noise = {s: m.markt(tage(3000), 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, 3000))), "trend", "monat") for s in m.LAENDER[:6]}
            ps.append(m.zufall(list(noise.values()), 200))
        self.assertGreater(np.mean(ps), 0.25)
        self.assertLess(np.mean(ps), 0.75)


if __name__ == "__main__":
    unittest.main()
