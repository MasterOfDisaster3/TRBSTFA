"""Selbsttests mit erfundenen Positionen und Kursen: python test_leerverkaeufer.py"""

import csv
import gzip
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leerverkaeufer as lv  # noqa: E402

DAY = pd.Timestamp
COLUMNS = ["halter", "isin", "position", "anteil", "von", "bis"]


def world(drift: float, after: float = 0.0, seed=0, n=120):
    """drift: Vorsprung pro Jahr, solange eine Position offen ist. after: in den 60 Tagen danach."""
    rng, days = np.random.default_rng(seed), pd.bdate_range("2012-01-02", "2026-12-18")
    isins, rows, extra = [f"X{i:03d}" for i in range(n)], [], np.zeros((len(days), n))
    for j, s in enumerate(isins):
        p = int(rng.integers(200, 500))
        while p < len(days) - 200:
            stay, share = int(rng.integers(40, 200)), float(rng.uniform(0.6, 5))
            for amount, a, b in ((share, p, p + stay // 2), (share + 0.2, p + stay // 2, p + stay), (0.4, p + stay, p + stay)):
                rows.append(("A", s, days[a - 1], amount, days[a], days[b]))
            extra[p + 1:p + stay + 1, j] += drift / 252
            extra[p + stay + 1:p + stay + 61, j] += after / 252
            p += stay + int(rng.integers(60, 400))
    r = rng.normal(0.0003, 0.009, len(days))[:, None] + rng.normal(0, 0.015, (len(days), n)) + extra
    adj = pd.DataFrame(50 * np.exp(np.cumsum(r, axis=0)), days, isins)
    return pd.DataFrame(rows, columns=COLUMNS), adj, adj * 0 + 1e6


def run(rows, adj, turnover):
    weeks, r, usable = lv.weekly(adj, turnover)
    return lv.judge(weeks, r, lv.groups(*lv.open_positions(rows, weeks, list(adj.columns)), usable))


class Leerverkaeufer(unittest.TestCase):
    def test_position_zaehlt_erst_nach_der_veroeffentlichung(self):
        weeks = pd.DatetimeIndex(["2020-01-03", "2020-01-10", "2020-01-17", "2020-01-24", "2020-01-31"])
        rows = pd.DataFrame([("A", "X", DAY("2020-01-09"), 1.0, DAY("2020-01-10"), pd.NaT), ("A", "X", DAY("2020-01-17"), 2.0, DAY("2020-01-20"), DAY("2020-01-28")),
                             ("B", "X", DAY("2020-01-01"), 0.7, DAY("2020-01-02"), DAY("2020-01-06")), ("C", "X", DAY("2020-01-01"), 0.4, DAY("2020-01-02"), pd.NaT)],
                            columns=COLUMNS)
        total, seen = lv.open_positions(rows, weeks, ["X", "Y"])
        np.testing.assert_allclose(total[:, 0], [0.7, 0, 1, 2, 0])
        self.assertTrue(seen[:, 0].all())
        self.assertFalse(seen[:, 1].any())

    def test_am_selben_tag_gilt_die_juengste_position_und_nachzuegler_zaehlen_nicht(self):
        weeks = pd.DatetimeIndex(["2020-03-06", "2020-03-13", "2020-03-20", "2020-03-27"])
        rows = pd.DataFrame([("A", "X", DAY("2020-03-10"), 1.5, DAY("2020-03-11"), pd.NaT), ("A", "X", DAY("2019-09-10"), 3.0, DAY("2020-03-11"), pd.NaT),
                             ("A", "X", DAY("2019-12-10"), 0.6, DAY("2020-03-17"), pd.NaT)], columns=COLUMNS)
        total, _ = lv.open_positions(rows, weeks, ["X"])
        np.testing.assert_allclose(total[:, 0], [0, 1.5, 1.5, 1.5])

    def test_gruppen_schliessen_einander_aus(self):
        total = np.zeros((40, 1))
        total[5:10] = 1
        g = lv.groups(total, np.ones((40, 1), bool), np.ones((40, 1), bool))
        self.assertEqual([int(g[k].sum()) for k in ("leer", "stark", "beendet", "frei")], [5, 0, 12, 23])

    def test_findet_einen_nachteil_und_erfindet_keinen(self):
        found = lv.verdicts({c: run(*world(-0.12, -0.12, seed)) for c, seed in (("F", 1), ("G", 2))})
        for c in found:
            self.assertEqual(found[c]["leer"]["urteil"], "belegt", found[c])
            self.assertAlmostEqual(found[c]["leer"]["alpha"], -0.12, delta=0.04)
            self.assertIn(found[c]["beendet"]["urteil"], ("belegt", "Spur"))
        none = lv.verdicts({c: run(*world(0.0, 0.0, seed)) for c, seed in (("F", 3), ("G", 4))})
        self.assertEqual({v["urteil"] for p in none.values() for v in p.values()}, {"nein"})
        self.assertIn("| F | mit Leerverkäufern |", lv.report(none, ["Test"]))

    def test_laender_werden_herausgerechnet(self):
        r = np.array([[0.10, 0.12, -0.10, -0.08]] * 3)
        with unittest.mock.patch.object(lv, "MIN_STOCKS", 1):
            out = lv.without_country(r, np.ones((3, 4), bool), np.array(["se", "se", "nl", "nl"]))
        np.testing.assert_allclose(out[0], [0.0, 0.02, 0.0, 0.02], atol=1e-12)

    def test_datenfehler_faellt_heraus(self):
        _, adj, turnover = world(0.0, n=3)
        adj.iloc[1000:1005, 0] *= 10
        _, r, _ = lv.weekly(adj, turnover)
        self.assertLess(np.nanmax(np.abs(r)), 0.5)
        weeks, r, _ = lv.weekly(adj.rename(columns={"X001": "VIV.PA"}), turnover)
        self.assertEqual([f"{w.date()}" for w in weeks[np.isnan(r[:, 1])][:-1]], ["2024-12-06"])

    def test_ganzer_lauf_mit_franzoesischer_datei(self):
        rows, adj, _ = world(-0.12, -0.12, seed=5, n=60)
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "short" / "roh" / "kurse").mkdir(parents=True)
            last = rows.groupby("isin")["bis"].transform("max")  # wie im Original: das Ende der Kette steht bei jeder Zeile
            head = ("Detenteur de la position courte nette;Legal Entity Identifier detenteur;Emetteur / issuer;Ratio;code ISIN;Date de debut position;"
                    "Date de debut de publication position;Date de fin de publication position")
            lines = [f"{h};LEI;Firma;{a:.2f};{i};{q.date()};{v.date()};{e.date()}"
                     for h, i, q, a, v, e in zip(*(rows[k] for k in COLUMNS[:5]), last)]
            lines.append("B;LEI;Firma;89.17;X001;2020-01-02;2020-01-03;")
            (folder / "short" / "frankreich.csv").write_text("\n".join([head, *lines]), encoding="utf-8")
            (folder / "short" / "kuerzel_fr.csv").write_text("isin,kuerzel,art\n" + "\n".join(f"{i},{i}.PA,isin" for i in adj if i != "X000"))
            for i in adj:
                with gzip.open(folder / "short" / "roh" / "kurse" / f"{i}.PA.csv.gz", "wt", newline="") as fh:
                    w = csv.writer(fh)
                    w.writerow(lv.ke.HEAD)
                    w.writerows([t.date().isoformat(), p, p, p, p, 20000] for t, p in adj[i].items())
            found, _, _, notes = lv.load(folder, "Frankreich")
            self.assertIn("1 unsinnige", notes[0])
            self.assertNotIn("X000.PA", set(found["isin"]))
            lv.main(folder, False, "Frankreich")
            text = (folder / "leerverkaeufer.md").read_text()
            self.assertIn("| Frankreich | mit Leerverkäufern |", text)
            line = next(l for l in text.splitlines() if "mit Leerverkäufern" in l)
            self.assertLess(float(line.split("|")[6].replace(",", ".")), -3.3)
            # Wiederholung mit zwei Ländern, deren Märkte verschieden laufen
            code = {i: "se" if k % 2 else "nl" for k, i in enumerate(adj)}
            for c in ("se", "nl"):
                (folder / "short" / f"kuerzel_{c}.csv").write_text("isin,kuerzel\n" + "\n".join(f"{i},{i}.PA" for i in adj if code[i] == c))
            rows.assign(land=rows["isin"].map(code), anteil=rows["anteil"].where(rows["anteil"] >= 0.5, 0)).to_csv(folder / "short" / "nord.csv.gz", index=False)
            lv.main(folder, False)
            text = (folder / "leerverkaeufer.md").read_text()
            self.assertIn("| Schweden und Niederlande | mit Leerverkäufern |", text)
            self.assertRegex(text, r"Beide zusammen.*mit Leerverkäufern -1\d,\d % \(t -\d+,\d+, belegt\)")


if __name__ == "__main__":
    unittest.main()
