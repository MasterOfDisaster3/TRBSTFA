"""python -m pytest forschung/firmendaten"""
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import berichtssperre as bs  # noqa: E402
import ereignisse as ev  # noqa: E402
import koerbe as kb  # noqa: E402
import modell as md  # noqa: E402
import nachlauf as nl  # noqa: E402
import textwandel as tw  # noqa: E402
import vorbericht as vb  # noqa: E402
from test_rangliste import world  # noqa: E402


def with_drift(wide, starts, per_day, hold=60):
    """Lässt Aktie j ab dem Schluss von Tag p+1 hold Tage lang zusätzlich steigen."""
    extra = np.zeros(wide["close"].shape)
    for j, p in starts:
        extra[p + 2:p + 2 + hold, j] += per_day
    factor = np.exp(np.cumsum(extra, axis=0))
    return {k: v * factor if k != "volume" else v for k, v in wide.items()}


def random_cases(rng, n_days, n_stocks, every=130):
    return [(j, p) for j in range(n_stocks) for p in range(int(rng.integers(300, 300 + every)), n_days - 70, every)]


class Koerbe(unittest.TestCase):
    def setUp(self):
        self.saved = md.HORIZON, kb.START, kb.SPLIT
        md.HORIZON, kb.START, kb.SPLIT = 60, 2009, 2012

    def tearDown(self):
        md.HORIZON, kb.START, kb.SPLIT = self.saved

    def panel(self, quality_drift=0.0, seed=0):
        wide, adj, member = world(160, (2005, 2015), seed=seed)
        quality = np.random.default_rng(seed + 50).normal(0, 1, 160)
        factor = np.exp(np.outer(np.arange(len(member)), quality * quality_drift))
        wide = {k: v * factor if k != "volume" else v for k, v in wide.items()}
        p = md.Panel(wide, adj, member, 2008)
        new = {n: np.tile(np.random.default_rng(seed + i).normal(0, 0.05, 160), (len(p.weeks), 1))
               for i, n in enumerate(("aktien_veraenderung", "gewinn_ueberraschung", "reaktion"))}
        new["bruttogewinn_zu_vermoegen"] = np.tile(quality, (len(p.weeks), 1))
        return p, new

    def test_findet_echten_vorteil_und_erfindet_keinen(self):
        for drift, wanted in ((0.0004, True), (0.0, False)):
            p, new = self.panel(drift)
            score = kb.baskets(p, new, p.close.to_numpy())["Ertragskraft"]
            r = kb.judge(p, score, p.adj["SPY"].pct_change())
            self.assertEqual(r["belegt"], wanted, r)
            self.assertAlmostEqual(r["aktien"], 160, delta=1)

    def test_dividenden_aus_den_kursen(self):
        p, _ = self.panel()
        paid = np.exp(-0.03 * np.arange(len(p.days))[::-1] / 252)  # bereinigte Kurse liegen in der Vergangenheit tiefer
        raw = p.close.to_numpy() / paid[:, None]
        np.testing.assert_allclose(kb.dividend_yield(p, raw), np.exp(0.03) - 1, atol=1e-6)
        self.assertTrue(np.isnan(kb.dividend_yield(p, p.close.to_numpy() / paid[:, None] ** 10)).all())  # 30 %: Abspaltung

    def test_ruhige_haelfte_geht_vor_und_luecken_bleiben_leer(self):
        p, new = self.panel()
        new["reaktion"][:, :40] = np.nan
        new["bruttogewinn_zu_vermoegen"][:, :40] = np.nan
        new["aktien_veraenderung"][:, 41], new["aktien_veraenderung"][:, 42] = 999.0, -0.999
        b = kb.baskets(p, new, p.close.to_numpy())
        self.assertTrue(np.isnan(b["Auszahlung"][-1, 41:43]).all())  # falsche Einheit
        last = b["Ruhig und zahlend"][-1]
        risk = p.close.pct_change().rolling(756, min_periods=500).std().to_numpy()[-1]
        self.assertTrue(np.nanmax(risk[last > -5]) <= np.nanmin(risk[last < -5]))
        self.assertTrue(np.isnan(b["Alle vier"][-1, :40]).all())  # nur zwei Ränge
        self.assertTrue(np.isfinite(b["Alle vier"][-1, 43:]).all())
        self.assertTrue(np.isnan(b["Auszahlung"][p.days[p.weeks].year < kb.START]).all())

    def test_bericht(self):
        p, new = self.panel()
        spy = p.adj["SPY"].pct_change()
        text = kb.report({k: kb.judge(p, s, spy) for k, s in kb.baskets(p, new, p.close.to_numpy()).items()}, "Notiz.")
        self.assertIn("| Alle vier |", text)
        self.assertNotIn("nan", text)


class Ereignisse(unittest.TestCase):
    def market(self, per_day=0.0, seed=0, years=(2004, 2020)):
        wide, adj, member = world(120, years, seed=seed)
        found = random_cases(np.random.default_rng(seed + 9), len(member), 120)
        p = md.Panel(with_drift(wide, found, per_day), adj, member, 2006)
        return ev.Market(p), found

    def test_vorteil_nach_der_meldung(self):
        for drift in (0.0006, 0.0, -0.0006):
            m, found = self.market(drift)
            stock, p = (np.array(x) for x in zip(*found))
            r = ev.measure(m, ev.cases(m, stock, p), 0.0, 2006, 2100)
            self.assertEqual(int(np.sign(drift)) if abs(r["t"]) >= 3 else 0, int(np.sign(drift)), (drift, r))
            if drift == 0:
                self.assertLess(abs(r["t"]), 3)

    def test_kein_gewinn_vor_dem_kauf(self):
        """Ein Sprung bis einschließlich des Kaufschlusses darf nicht zählen."""
        m, _ = self.market()
        m.r[:], m.mean[:] = 0.0, 0.0
        m.r[:502, 7] = 0.5
        m.r[502, 7], m.r[561, 7], m.r[562, 7] = 0.01, 0.02, 0.4
        e, each = ev.excess(m, [(7, 500)], 0.0)
        self.assertAlmostEqual(each[0], 0.03)
        self.assertAlmostEqual(e.sum(), 0.003)  # ein Fall belegt einen von zehn Plätzen

    def test_kosten_und_laufende_faelle(self):
        m, _ = self.market()
        m.r[:], m.mean[:] = 0.0, 0.0
        found = ev.cases(m, np.array([7, 7, 7, 8]), np.array([500, 520, 561, 510]))
        self.assertEqual(found, [(7, 500), (8, 510), (7, 561)])
        self.assertAlmostEqual(ev.excess(m, found, 0.0017)[0].sum(), -6 * 0.0017 / 10)

    def test_nur_indexaktien(self):
        m, _ = self.market()
        m.member[:600, 3] = False
        self.assertEqual(ev.cases(m, np.array([3, 3, -1]), np.array([500, 700, 700])), [(3, 700)])

    def test_drei_kaeufer_binnen_dreissig_tagen(self):
        day = lambda s: np.datetime64(s)
        row = lambda who, done, known, amount=20_000: (4, who, day(done), day(known), amount)
        frame = lambda *rows: pd.DataFrame(rows, columns=["aktie", "person", "gehandelt", "bekannt", "betrag"])
        days = lambda *rows: [f"{d:%Y-%m-%d}" for d in ev.clusters(frame(*rows))["tag"]]
        a, b = row("A", "2020-03-02", "2020-03-04"), row("B", "2020-03-10", "2020-03-12")
        self.assertEqual(days(a, b, row("C", "2020-03-20", "2020-03-24")), ["2020-03-24"])  # zählt erst mit der dritten Meldung
        self.assertEqual(days(a, b, row("C", "2020-04-20", "2020-04-22")), [])
        self.assertEqual(days(a, b, row("B", "2020-03-20", "2020-03-24")), [])
        self.assertEqual(days(a, b, row("C", "2020-03-20", "2020-03-24", 5_000)), [])
        self.assertEqual(days(a, b, row("C", "2020-03-20", "2020-03-24", 5_000), row("C", "2020-03-23", "2020-03-25", 6_000)), ["2020-03-25"])

    def test_kaeufe_lesen(self):
        import duckdb
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "vorstand"
            (base / "data" / "insider_filings").mkdir(parents=True)
            db = duckdb.connect()
            db.execute("""CREATE TABLE f AS SELECT * FROM (VALUES ('a', '0000000101', true, false, false), ('a', '0000000102', false, true, false),
                ('b', '0000000103', false, false, false), ('c', '0000000104', true, false, true), ('d', '0000000105', false, true, NULL), ('e', '0000000106', true, true, false))
                t(accession, ownerCik, isDirector, isOfficer, aff10b5One)""")
            row = lambda acc, form="4", code="P", kind="nonderiv", price=50.0, shares=100.0, after=900.0, known="2020-03-05 04:59:59", cik="0000000007", t="XX": (
                f"('{acc}', '{cik}', '{t}', NULL, '{form}', '{code}', '{kind}', 'A', TIMESTAMP '{known}', DATE '2020-03-02', {shares}, {price}, {after})")
            rows = [row("a"), row("b"), row("c"), row("d", known="2020-03-10 04:59:59"), row("a", form="4/A"), row("a", code="S"), row("a", kind="deriv"), row("a", price=0.0),
                    row("e", cik="0000000099", t="brk.b", shares=300.0), row("e", cik="0000000098", t="ZZ", shares=300.0)]
            db.execute(f"""CREATE TABLE t AS SELECT * FROM (VALUES {', '.join(rows)}) t(accession, issuerCik, resolvedTicker, issuerTicker, formType, transactionCode, rowKind,
                acquiredDisposed, availableAt, transactionDate, shares, pricePerShare, sharesOwnedFollowing)""")
            db.execute(f"COPY f TO '{base}/data/insider_filings/2020.parquet' (FORMAT parquet)")
            db.execute(f"COPY t TO '{base}/2020.parquet' (FORMAT parquet)")
            got = ev.read_buys(Path(tmp), {7: 3}, {"BRK-B": 5}).sort_values("aktie")
        # Kauf aus a (zwei Personen, zählt als eine), dieselbe Buchung in d zählt nicht noch einmal, b ist nur Großaktionär, c folgt einem Plan
        self.assertEqual(got[["aktie", "person", "betrag"]].values.tolist(), [[3, "0000000101", 5000.0], [5, "0000000106", 15000.0]])
        self.assertEqual(f"{got['bekannt'].iloc[0]:%Y-%m-%d}", "2020-03-04")  # 04:59:59 UTC ist noch der Vortag in New York

    def test_meldungen_lesen(self):
        import duckdb
        m, _ = self.market()
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "meldungen").mkdir()
            duckdb.connect().execute(f"""COPY (SELECT * FROM (VALUES ('0000000007', 'AA', 'as_of', DATE '2012-06-02', '5.02'), ('0000000007', 'AA', 'as_of', DATE '2012-06-02', '5.02'),
                ('0000000009', 'BB', 'as_of', DATE '2012-06-04', '8.01'), ('0000000009', 'CC', 'carried_back', DATE '2012-06-04', '8.01'), ('0000000007', 'AA', 'as_of', DATE '2003-06-04', '5'))
                t(cik, ticker, ticker_confidence, filed_date, item)) TO '{tmp}/meldungen/events.parquet' (FORMAT parquet)""")
            got = ev.read_filings(Path(tmp), m, {7: 3}, {"BB": 5, "CC": 6}).sort_values("aktie")
        monday = m.days.searchsorted(pd.Timestamp("2012-06-04"))
        self.assertEqual(got.values.tolist(), [[3, monday, "5.02"], [5, monday, "8.01"]])  # Samstag zählt am Montag

    def test_quartalszahlen_zaehlen_nicht(self):
        rows = pd.DataFrame([(1, 100, "2.02"), (1, 102, "5.02"), (1, 103, "5.02"), (2, 100, "5.02"), (2, 100, "9.01")], columns=["aktie", "p", "art"])
        self.assertEqual(ev.without_results(rows)[["aktie", "p", "art"]].values.tolist(), [[1, 103, "5.02"], [2, 100, "5.02"]])

    def test_suche_und_bestaetigung(self):
        m, found = self.market(-0.0008)
        rng, last = np.random.default_rng(5), len(m.days) - 70
        noise = pd.DataFrame({"aktie": rng.integers(0, 120, 3000), "p": rng.integers(300, last, 3000), "art": rng.choice(["1.01", "8.01"], 3000)})
        rows = pd.concat([pd.DataFrame(found, columns=["aktie", "p"]).assign(art="4.02"), noise, noise.head(50).assign(art="3.01")])
        r = ev.judge_kinds(m, rows)
        self.assertNotIn("3.01", r["suche"])  # zu wenige Fälle
        self.assertEqual((r["bestaetigung"]["4.02"]["richtung"], r["bestaetigung"]["4.02"]["urteil"]), ("meiden", "belegt"))
        self.assertIn("4.02 alte Zahlen falsch: meiden, belegt", ev.report_kinds(r))
        self.assertTrue(all(v["urteil"] != "belegt" for k, v in r["bestaetigung"].items() if k != "4.02"))


class Berichtssperre(unittest.TestCase):
    def world(self, size, drop, after=0):
        """Berichte alle 91 Tage mit Sprung der angegebenen Größe, im Mittel um drop nach unten."""
        wide, adj, member = world(200, (2004, 2020), seed=2)
        rng, reports = np.random.default_rng(3), {}
        jump = np.zeros(wide["close"].shape)
        for j in range(200):
            days = [pd.Timestamp("2004-02-02") + pd.Timedelta(days=int(j % 45) + 91 * i) for i in range(67)]
            reports[j] = [d for d in days if d < member.index[-5]]
            jump[member.index.searchsorted(pd.DatetimeIndex(reports[j])) + after, j] = rng.normal(-drop, size, len(reports[j]))
        factor = np.exp(np.cumsum(jump, axis=0))
        wide = {k: v * factor if k != "volume" else v for k, v in wide.items()}
        wide["open"] = (wide["close"].shift(1) * np.exp(jump)).fillna(wide["close"])
        wide["high"], wide["low"] = np.maximum(wide["high"], wide["open"]), np.minimum(wide["low"], wide["open"])
        return md.Panel(wide, adj, member, 2006), reports

    def test_erwarteter_termin_kennt_die_zukunft_nicht(self):
        days = pd.bdate_range("2019-01-01", "2021-12-31")
        past = [pd.Timestamp(d) for d in ("2019-01-30", "2019-05-01", "2019-07-31", "2019-10-30", "2020-01-29", "2020-06-17")]
        at = lambda d: int(days.searchsorted(pd.Timestamp(d)))
        due = bs.expected(days, past, np.array([at("2019-10-30"), at("2019-10-31"), at("2020-01-30")]))
        self.assertEqual(due.tolist(), [-1, at("2020-01-29"), at("2020-04-29")])  # der verspätete Bericht im Juni ist noch unbekannt

    def test_schlechte_berichte_werden_erkannt(self):
        p, reports = self.world(0.05, 0.05)
        r = bs.judge(bs.collect(p, reports, 2), p.days)
        self.assertEqual((r["sperre"]["urteil"], r["stop"]["urteil"]), ("belegt", "belegt"), r)
        self.assertIn("| 1 bis 5 |", bs.report(r))

    def test_ohne_spruenge_keine_sperre(self):
        p, reports = self.world(0.0, 0.0)
        r = bs.judge(bs.collect(p, reports, 2), p.days)
        self.assertEqual((r["sperre"]["urteil"], r["stop"]["urteil"]), ("nein", "nein"), r)

    def test_gute_berichte_schlagen_auch_das_halten(self):
        for gain, wanted in ((0.04, "belegt"), (0.0, "nein")):
            p, reports = self.world(0.02, -gain)
            r = vb.judge(bs.collect(p, reports, 2), p)
            self.assertEqual(r["urteil"], wanted, r)
        self.assertIn("Urteil: nein", vb.report(r, r))

    def test_halten_zaehlt_dieselben_tage(self):
        p, _ = self.world(0.0, 0.0)
        mean = ev.Market(p).mean
        t = pd.DataFrame({"kauf": [600] * 5, "verkauf": [610] * 5, "bis_bericht": [3] * 5, "netto": [0.05] * 5})
        r = vb.against_holding(t, p)
        self.assertAlmostEqual(r["halten"], np.prod(1 + mean[601:611]) - 1)
        self.assertAlmostEqual(r["unterschied"], 0.05 - r["halten"])

    def test_neue_aktien_ziehen_und_lesen(self):
        import duckdb
        days = pd.bdate_range("2004-01-01", "2020-12-31")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ("meldungen", "kurse", "kurse-neu"):
                (folder / name).mkdir()
            (folder / "mitglieder.json").write_text(json.dumps([["2010-01-01", ["OLD"]]]))
            with gzip.open(folder / "berichte.json.gz", "wt") as fh:
                json.dump({"XX": {"cik": 2}}, fh)
            rows = [(cik, t, d.date()) for cik, t in ((1, "NEW"), (2, "KNOWN"), (3, "OLD"), (4, "FEW"), (5, "BRK.B"))
                    for d in pd.date_range("2006-01-15", "2026-04-15", periods=10 if cik == 4 else 82)]
            db = duckdb.connect()
            db.execute("CREATE TABLE e (cik VARCHAR, ticker VARCHAR, ticker_confidence VARCHAR, filed_date DATE, item VARCHAR)")
            db.executemany("INSERT INTO e VALUES (?, ?, 'as_of', ?, '2.02')", [(f"{c:010d}", t, d) for c, t, d in rows])
            db.execute(f"COPY e TO '{folder}/meldungen/events.parquet' (FORMAT parquet)")
            names = vb.draw(folder)
            self.assertEqual(names, {"NEW": 1, "BRK-B": 5})
            (folder / "neu.json").write_text(json.dumps(names))
            for path, volume in (("kurse/SPY", 1e6), ("kurse-neu/NEW", 1e6), ("kurse-neu/BRK-B", 1e3)):
                c = 50 * np.exp(np.cumsum(np.random.default_rng(1).normal(0, 0.01, len(days))))
                pd.DataFrame({"open": c, "high": c * 1.01, "low": c * 0.99, "close": c, "adj": c / 2, "volume": volume}, days).rename_axis("date").to_csv(folder / f"{path}.csv.gz")
            p, by_cik = vb.new_panel(folder)
            self.assertEqual(list(p.member.iloc[-1]), [False, True])  # BRK-B hat hier zu wenig Umsatz
            self.assertEqual(p.member["NEW"].iloc[:49].sum(), 0)
            np.testing.assert_allclose(p.close["NEW"].iloc[-1], c[-1] / 2)
            got = vb.reports_of(folder, p, by_cik, {})
            self.assertGreater(len(got[by_cik[1]]), 55)
            vb.look(folder)


class Nachlauf(unittest.TestCase):
    def panel(self, per_unit):
        """Jeder Bericht bewegt die Aktie, danach läuft sie 60 Tage lang je Einheit Reaktion weiter."""
        wide, adj, member = world(120, (2004, 2020), seed=6)
        rng, found = np.random.default_rng(7), random_cases(np.random.default_rng(8), len(member), 120, 63)
        extra = np.zeros(wide["close"].shape)
        for j, p in found:
            size = rng.normal(0, 4) * 0.02
            extra[p, j] += size
            extra[p + 2:p + 62, j] += per_unit * size
        factor = np.exp(np.cumsum(extra, axis=0))
        p = md.Panel({k: v * factor if k != "volume" else v for k, v in wide.items()}, adj, member, 2006)
        return p, pd.DataFrame(found, columns=["aktie", "p"])

    def test_nachlauf_in_beide_richtungen(self):
        for unit, wanted in ((0.008, "belegt"), (0.0, "nein")):
            p, rows = self.panel(unit)
            r = nl.judge(p, rows)
            self.assertEqual((r["kaufen"]["urteil"], r["meiden"]["urteil"]), (wanted, wanted), r)
        self.assertIn("| unter bis -4 |", nl.report(r, r))

    def test_reaktion_endet_vor_dem_kauf(self):
        p, rows = self.panel(0.0)
        a = nl.reaction(p, ev.Market(p), rows.iloc[[5]])
        q = int(rows["p"].iloc[5])
        p.close = p.close.copy()
        p.close.iloc[q + 1:] *= 3
        self.assertAlmostEqual(nl.reaction(p, ev.Market(p), rows.iloc[[5]])["z"].iloc[0], a["z"].iloc[0])

    def test_uhrzeit_entscheidet_ueber_den_tag(self):
        import duckdb
        days = pd.bdate_range("2012-01-02", periods=300)
        m = ev.Market(SimpleNamespace(days=days, member=pd.DataFrame(True, days, ["A"]), close=pd.DataFrame(1.0, days, ["A"])))
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "meldungen").mkdir()
            times = ("2012-06-05 11:00:00+00", "2012-06-12 19:30:00+00", "2012-06-19 20:30:00+00", "2012-06-22 21:00:00+00")
            rows = ", ".join(f"('0000000007', 'A', 'as_of', DATE '2012-06-05', '2.02', TIMESTAMPTZ '{t}', false)" for t in times)
            duckdb.connect().execute(f"""COPY (SELECT * FROM (VALUES {rows}) t(cik, ticker, ticker_confidence, filed_date, item, knowledge_date, knowledge_estimated))
                TO '{tmp}/meldungen/events.parquet' (FORMAT parquet)""")
            got = sorted(nl.releases(Path(tmp), m, {7: 0}, {})["p"])
        # 7:00 und 15:30 Uhr zählen am selben Tag, 16:30 am nächsten, Freitag 17 Uhr am Montag
        self.assertEqual([f"{days[p]:%d.%m.}" for p in got], ["05.06.", "12.06.", "20.06.", "25.06."])


class Textwandel(unittest.TestCase):
    def test_abschnitte_auch_mit_inhaltsverzeichnis_und_kopfzeilen(self):
        lage, risk = "umsatz stieg kräftig " * 400, "wettbewerb und zinsen " * 200
        k = ("Item 1A.\nRisk Factors\n12\nItem 1B. Unresolved Staff Comments\nItem 7. Management\u2019s Discussion\n30\nItem 7A. Quantitative and\nItem 8. Financial Statements\n"
             f"ITEM 1A. RISK FACTORS\n{risk}\nITEM 1B. UNRESOLVED STAFF COMMENTS\nNone, see Item 7. Management's Discussion\nPART II\nItem\u00a07.\n \nMANAGEMENT&#8217;S DISCUSSION AND ANALYSIS\n"
             f"{lage}\nItem 7. Management's Discussion (continued)\n{lage}\nItem 7A. Quantitative and Qualitative Disclosures\nzinsrisiko\nItem 8. Financial Statements\nbilanz")
        got = tw.sections("10-K", k)
        self.assertEqual((got["lage"]["umsatz"], got["risiko"]["wettbewerb"]), (800, 200))
        self.assertNotIn("zinsrisiko", got["lage"])
        q = f"Item 2. Management's Discussion\n{lage}\nItem 3. Quantitative and\nPART II\nItem 1A. Risk Factors\nkeine Änderung\nItem 2. Unregistered Sales\nItem 6. Exhibits"
        self.assertEqual(list(tw.sections("10-Q", q)), ["lage"])
        self.assertEqual(tw.sections("10-K", "Der Lagebericht steht in Anlage 13. " * 500), {})

    def test_vergleich_mit_dem_bericht_ein_jahr_davor(self):
        import duckdb
        rng, words = np.random.default_rng(1), ["wort" + a + b for a in "abcdefghij" for b in "abcdefghij"]
        base = list(rng.choice(words, 2000))
        wrap = {"10-K": "Item 7. Management's Discussion\n{}\nItem 8. Financial Statements\n", "10-Q": "Item 2. Management's Discussion\n{}\nItem 4. Controls\n"}
        rows = []
        for year in (2010, 2011, 2012):
            text = base if year < 2012 else list(rng.choice(words[:20], 2000))
            rows.append((year, "10-K", f"{year + 1}-02-20", wrap["10-K"].format(" ".join(text)) + f"Bilanz{year} " * 900))
            rows.append((year + 50, "10-Q", f"{year}-05-01", wrap["10-Q"].format(" ".join(base) + f" 1.{year}")))
            rows.append((year + 90, "10-Q", f"{year}-08-01", wrap["10-Q"].format("anderes quartal " * 500)))
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "texte").mkdir()
            db = duckdb.connect()
            db.execute("CREATE TABLE t (accession VARCHAR, cik VARCHAR, form VARCHAR, file_date DATE, text VARCHAR)")
            db.executemany("INSERT INTO t VALUES (?, '7', ?, ?, ?)", [*rows, rows[0]])
            db.execute(f"COPY t TO '{tmp}/texte/a.parquet' (FORMAT parquet)")
            d = tw.similarities(Path(tmp), [7])
        got = {(f, f"{t:%Y-%m}"): round(v, 2) for f, t, v in d[["form", "tag", "aehnlich"]].itertuples(index=False)}
        self.assertLess(got.pop(("10-K", "2013-02")), 0.6)
        self.assertEqual(got, {("10-K", "2012-02"): 1.0, **{("10-Q", f"{y}-{m}"): 1.0 for y in (2011, 2012) for m in ("05", "08")}})
        self.assertIn("2012", tw.coverage(d))

    def rows(self, panel, seed=0):
        rng = np.random.default_rng(seed)
        return pd.DataFrame([(j, d + pd.Timedelta(days=int(rng.integers(0, 30))), "10-Q", rng.random()) for j in range(160) for d in pd.date_range("2005-01-10", "2015-10-01", freq="91D")],
                            columns=["aktie", "tag", "form", "aehnlich"])

    def test_rang_kennt_nur_fruehere_berichte(self):
        d = self.rows(None)
        a = tw.ranks(d)
        later = d.copy()
        later.loc[later["tag"] > "2010-01-01", "aehnlich"] = 0.0
        b = tw.ranks(later)
        cut = lambda x: x[x["tag"] <= "2010-01-01"]["rang"].to_numpy()
        np.testing.assert_array_equal(cut(a), cut(b))
        self.assertAlmostEqual(a["rang"].mean(), 0.5, delta=0.02)

    def test_findet_vorteil_und_erfindet_keinen(self):
        saved = md.HORIZON
        md.HORIZON = 60
        try:
            for drift, wanted in ((0.0012, True), (0.0, False)):
                wide, adj, member = world(160, (2004, 2015), seed=3)
                d, extra = tw.ranks(self.rows(None)), np.zeros(wide["close"].shape)
                for j, t, r in d[["aktie", "tag", "rang"]].itertuples(index=False):
                    p = member.index.searchsorted(t)
                    extra[p + 2:p + 62, j] += drift * (r - 0.5) * 2
                factor = np.exp(np.cumsum(extra, axis=0))
                panel = md.Panel({k: v * factor if k != "volume" else v for k, v in wide.items()}, adj, member, 2005)
                tw.SPLIT = 2011
                r = tw.judge(panel, d)
                self.assertEqual((r["kaufen"]["belegt"], r["meiden"]["urteil"] == "belegt"), (wanted, wanted), r)
                self.assertIn("Urteil: kaufen " + ("belegt" if wanted else "nein"), tw.report(r, len(d)))
        finally:
            md.HORIZON, tw.SPLIT = saved, 2016


if __name__ == "__main__":
    unittest.main()
