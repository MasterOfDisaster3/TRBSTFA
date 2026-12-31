"""python -m pytest forschung/trader. Ohne duckdb entfällt dieser Test."""
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import duckdb
except ImportError:
    raise unittest.SkipTest("duckdb fehlt")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meldungen_bauen as mb  # noqa: E402


class Bauen(unittest.TestCase):
    def test_meldungen(self):
        """Zwölf Verwalter, 15 Aktien, zwei Quartale: ein Split, ein Fonds, eine Option, Nachmeldungen rechtzeitig und zu spät."""
        filings, holdings = [], []

        def melde(acc, cik, period, tag, zeilen, art=None):
            filings.append((acc, cik, period, tag, "13F-HR/A" if art else "13F-HR", art))
            holdings.extend((acc, *z) for z in zeilen)
        preis = {"2015-03-31": [20.0 + j for j in range(15)], "2015-06-30": [22.0 + j for j in range(15)]}
        preis["2015-06-30"][0] = 5.5  # Split 4:1
        for v in range(12):
            for p, tag in (("2015-03-31", "2015-05-15"), ("2015-06-30", "2015-08-14")):
                stueck = [(1e6 + 1e4 * j + v * 100) * (4 if j == 0 and p > "2015-05" else 1) for j in range(15)]
                nummer = [f"A{j:08d}" if j != 5 else "37833100" if v == 4 else "037833100" for j in range(15)]  # manche melden ohne führende Null
                z = [(nummer[j], f"FIRMA {j}", s * preis[p][j], s, "SH", None) for j, s in enumerate(stueck)]
                z += [(mb.SPY, "SPDR S&P 500 ETF TR", 5000 * 205, 5000, "SH", None), ("A00000003", "FIRMA 3", 9e9, 1e6, "SH", "Put")]
                if p > "2015-05":  # Optionsschein für 25 Cent: Zwei melden tausendfach zu viel und wären als einzige über 100.000 Dollar
                    z.append(("W00000001", "SCHEIN", 40000 * (250.0 if v < 2 else 0.25), 40000, "SH", None))
                melde(f"{v}-{p}", str(v), p, tag, z)
        # Verwalter 0 ersetzt rechtzeitig alles, 1 reicht eine Aktie nach, 2 ersetzt zu spät, 3 steckt vor allem in Fonds
        gross = [(f"A{j:08d}" if j != 5 else "037833100", f"FIRMA {j}", (50 if j == 7 else 1) * 1e6 * preis["2015-06-30"][j], (50 if j == 7 else 1) * 1e6, "SH", None) for j in range(15)]
        melde("0-neu", "0", "2015-06-30", "2015-09-10", gross, "RESTATEMENT")
        melde("1-neu", "1", "2015-06-30", "2015-09-10", [("A00000009", "FIRMA 9", 9e7 * 31, 9e7, "SH", None)], "NEW HOLDINGS")
        melde("2-neu", "2", "2015-06-30", "2015-10-10", gross, "RESTATEMENT")
        holdings.append(("3-2015-06-30", mb.SPY, "SPDR S&P 500 ETF TR", 5e6 * 205, 5e6, "SH", None))
        with tempfile.TemporaryDirectory() as x:
            con = duckdb.connect()
            con.execute("create table f (accession varchar, cik varchar, periodOfReport varchar, filingDate varchar, submissionType varchar, amendmentType varchar)")
            con.execute("create table h (accession varchar, cusip varchar, issuerName varchar, value double, sharesAmount double, sharesType varchar, putCall varchar)")
            con.executemany("insert into f values (?, ?, ?, ?, ?, ?)", filings)
            con.executemany("insert into h values (?, ?, ?, ?, ?, ?, ?)", holdings)
            for n, t in (("filings", "f"), ("holdings", "h")):
                (Path(x) / f"institutional_{n}").mkdir()
                con.execute(f"copy {t} to '{x}/institutional_{n}/1.parquet' (format parquet)")
            reihen = mb.bauen(Path(x), Path(x) / "aus")
            preise = {(c, str(p)): (a, s, g) for c, p, a, s, _, g in con.execute(f"from read_csv('{x}/aus/preise.csv.gz', types = {{'cusip': 'varchar'}})").fetchall()}
            pos = con.execute(f"from read_csv('{x}/aus/positionen.csv.gz', types = {{'cusip': 'varchar', 'cik': 'varchar'}})").fetchall()
        self.assertAlmostEqual(preise["W00000001", "2015-06-30"][0], 0.25)
        self.assertEqual([r[1:4] for r in reihen], [(16, 12, 205.0), (17, 11, 205.0)])  # Verwalter 3 hat zu viel in Fonds
        self.assertAlmostEqual(preise["A00000000", "2015-06-30"][0], 5.5)
        self.assertAlmostEqual(preise["A00000000", "2015-06-30"][1], 4.0)
        self.assertAlmostEqual(preise["037833100", "2015-06-30"][1], 1.0, 3)
        self.assertEqual(preise["037833100", "2015-06-30"][2], 12)
        erste = {(c, str(p)): j for c, p, j, rang, _ in pos if rang == 1}
        self.assertEqual(erste["0".zfill(10), "2015-06-30"], "A00000007")
        self.assertEqual(erste["1".zfill(10), "2015-06-30"], "A00000009")
        self.assertEqual(erste["2".zfill(10), "2015-06-30"], "A00000014")
        self.assertNotIn(mb.SPY, {j for _, _, j, _, _ in pos})
        self.assertEqual({(str(q), n) for _, q, *_, n in pos}, {("2015-03-31", 15), ("2015-06-30", 15), ("2015-06-30", 16)})


if __name__ == "__main__":
    unittest.main()
