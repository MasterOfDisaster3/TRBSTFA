"""python -m pytest forschung/trader

Was bis zu einem Stichtag galt, darf sich nicht ändern, wenn spätere Zeilen dazukommen: weder die Auswahl der Aktien noch Signale oder Trades.
Anlass ist die Prüfung der Trader-Studie, die späteres Wissen in trader.py, ../rangliste/modell.py und nachkaufen.py fand. Die Kurse sind erfunden,
damit genau die Fälle vorkommen, an denen späteres Wissen durchschlagen kann.
"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import intraday as it  # noqa: E402
import modell as md  # noqa: E402
import nachkaufen as nk  # noqa: E402
import regeln as r  # noqa: E402
import trader as tr  # noqa: E402
from test_nachkaufen import einlesen  # noqa: E402
from test_rangliste import world  # noqa: E402
from test_trader import markt  # noqa: E402

SPALTEN = ["fund_slug", "period", "filed", "cusip", "issuer", "put_call", "share_type", "shares", "value_usd"]


class Kurse(unittest.TestCase):
    def lies(self, reihen: dict[str, pd.DataFrame]) -> dict:
        with tempfile.TemporaryDirectory() as x:
            (Path(x) / "kurse").mkdir()
            for name, d in reihen.items():
                d.to_csv(Path(x) / "kurse" / f"{name}.csv.gz", index_label="date")
            return md.read_prices(Path(x))[0]

    def test_einlesen(self):
        """Eine junge Aktie und eine Kurslücke am Stichtag: Später weiß man, dass die eine lange genug und die andere noch nicht am Ende war."""
        tage = pd.bdate_range("2010-01-01", periods=700)
        d = pd.DataFrame({k: np.linspace(50, 80, len(tage)) for k in ("open", "high", "low", "close", "adj", "volume")}, tage)
        reihen = {"SPY": d, "ALT": d, "JUNG": d.iloc[300:], "LUECKE": d.drop(tage[498:511])}
        kurz, lang = self.lies({k: v.loc[:tage[500]] for k, v in reihen.items()}), self.lies(reihen)
        for k, x in kurz.items():
            pd.testing.assert_frame_equal(x, lang[k].loc[:tage[500]], check_freq=False, obj=k)

    def test_indexzeit_mit_spaeterer_luecke(self):
        tage = pd.bdate_range("2010-01-01", periods=700)
        mitglied, close = pd.DataFrame(True, tage, ["A"]), pd.DataFrame(1.0, tage, ["A"])
        close.iloc[520:620] = np.nan
        kurz = md.trusted(mitglied.iloc[:501], close.iloc[:501])
        pd.testing.assert_frame_equal(kurz, md.trusted(mitglied, close).iloc[:501])

    def test_sprung_am_stichtag(self):
        """Ein Kurs um das Zehnfache am Stichtag, der am Tag darauf zurückgeht."""
        tage = pd.bdate_range("2010-01-01", periods=20)
        wide = {k: pd.DataFrame(50.0, tage, ["A"]) for k in ("open", "high", "low", "close")}
        for x in wide.values():
            x.iloc[10] = 500.0
        kurz, lang = {k: v.iloc[:11].copy() for k, v in wide.items()}, {k: v.copy() for k, v in wide.items()}
        md.clean(kurz), md.clean(lang)
        pd.testing.assert_frame_equal(kurz["close"], lang["close"].iloc[:11])
        self.assertEqual(lang["close"]["A"].max(), 50.0)  # der falsche Kurs bleibt draußen


    def test_hoch_vor_der_naechsten_kerze(self):
        """Ein Hoch, das herausragt, und erst die nächste Kerze eröffnet dort."""
        zeit = pd.date_range("2025-03-03 09:30", periods=4, freq="30min")
        ruhig = pd.DataFrame({"open": 100.0, "high": 100.1, "low": 99.9, "close": 100.0}, zeit)
        d = ruhig.copy()
        d.loc[zeit[2], "high"], d.loc[zeit[3], ["open", "high"]] = 101.5, 101.5
        kurz = it.ohne_fehlkurse(d.iloc[:3], [ruhig.iloc[:3]])
        pd.testing.assert_frame_equal(kurz, it.ohne_fehlkurse(d, [ruhig]).iloc[:3])


class Signale(unittest.TestCase):
    """Der ganze Weg der Studie: Kurse je Aktie, Bereinigung, Auswahl, Regeln, Depots."""

    CUT = 1500

    @staticmethod
    def lauf(frames: dict[str, pd.DataFrame], spy: pd.Series):
        tage = spy.index
        wide = tr.breit({s: d.loc[:tage[-1]] for s, d in frames.items()}, tage)
        md.clean(wide)
        dabei = md.trusted(wide["close"].notna().cummax(), wide["close"]).to_numpy()  # im Index ab dem ersten Kurs
        handel = tr.handeln(tr.aktien(wide, dabei, spy.to_numpy(), tage), {**r.AKTIEN, **r.FONDS}, kerne=1)
        depots = [tr.clenow(wide, dabei, tr.marktlage(spy.to_numpy())[0], tage, 0.001, 520)[0], tr.hoch52(wide, dabei, tage, 0.001, 520)[0]]
        return dabei, handel, depots

    def test_angehaengte_zeilen_aendern_nichts(self):
        cut = self.CUT
        wide, spy = markt(seed=1, trend=0.001, jahre=8)
        frames = {s: pd.DataFrame({k: v[s] for k, v in wide.items()}) for s in wide["close"].columns}
        frames["A0"] = frames["A0"].iloc[cut - 250:]                          # am Stichtag noch zu jung für die Regeln
        frames["A1"] = frames["A1"].drop(spy.index[cut - 2:cut + 200])        # am Stichtag beginnt eine lange Lücke
        kurz, lang = self.lauf(frames, spy.iloc[:cut + 1]), self.lauf(frames, spy)

        np.testing.assert_array_equal(kurz[0], lang[0][:cut + 1], err_msg="Auswahl")
        for name in kurz[1]:
            for j in range(kurz[0].shape[1]):
                alt, neu = (x[1][name].get(j, []) for x in (kurz, lang))
                self.assertEqual({t[:2] for t in alt if t[0] < cut}, {t[:2] for t in neu if t[0] < cut}, (name, j, "Käufe"))
                self.assertEqual([t for t in alt if t[2] < cut], [t for t in neu if t[2] < cut], (name, j, "Verkäufe"))
        for a, b in zip(kurz[2], lang[2]):
            np.testing.assert_allclose(a[:cut], b[:cut])

    def test_ranglisten_bleiben_auf_ihren_tagen(self):
        wide, adj, mitglied = world(20, (2008, 2011))
        cut = 802
        lang = md.Panel(wide, adj, mitglied, 2009)
        kurz = md.Panel({k: v.iloc[:cut] for k, v in wide.items()}, adj.iloc[:cut], mitglied.iloc[:cut], 2009)
        # Die letzte Rangliste ist immer die von heute, alle davor gehören zum festen Raster
        self.assertEqual(kurz.weeks[:-1].tolist(), lang.weeks[lang.weeks < cut - 1][:len(kurz.weeks) - 1].tolist())
        self.assertEqual(kurz.weeks[-1], cut - 1)


class Meldungen(unittest.TestCase):
    def test_spaeter_eingereichtes_vorquartal_und_berichtigung(self):
        """Das Juni-Quartal kommt erst nach dem September-Quartal, und der September-Bericht wird Monate später berichtigt."""
        frueh = [("a", "2015-03-31", "2015-05-15", "1", "X", None, "SH", 10, 60.0), ("a", "2015-09-30", "2015-11-15", "1", "X", None, "SH", 10, 50.0),
                 ("a", "2015-09-30", "2015-11-15", "2", "Y", None, "SH", 10, 50.0)]
        spaet = [("a", "2015-06-30", "2015-12-01", "2", "Y", None, "SH", 10, 50.0), ("a", "2015-09-30", "2016-03-01", "3", "Z", None, "SH", 10, 900.0)]
        kuerzel = pd.DataFrame({"cusip": list("123"), "kuerzel_empfohlen": ["X", "Y", "Z"]})
        tage = pd.bdate_range("2015-01-01", "2016-12-31")
        spalte, lebt = {"X": 0, "Y": 1, "Z": 2}, np.ones((len(tage), 3), bool)
        ergebnis = []
        for zeilen in (frueh, frueh + spaet):
            liste = nk.berichte(einlesen(pd.DataFrame(zeilen, columns=SPALTEN), kuerzel))["a"]
            plan = nk.plaene(liste, tage, spalte, lebt, 10)[0]
            ergebnis.append(({t: w.tolist() for t, w in plan.items()}, nk.neue_kaeufe(liste, tage, spalte, lebt)[0]))
        kauf = nk.tag_danach(tage, pd.Timestamp("2015-11-15"))
        self.assertEqual(ergebnis[0][1], [(kauf, 1)])  # gegen März ist Y neu, denn Juni ist noch nicht bekannt
        self.assertEqual(ergebnis[0], ergebnis[1])

    def test_kurse_nach_dem_stichtag_aendern_das_kaufdepot_nicht(self):
        close = np.linspace(50, 90, 400)[:, None]
        close[200:260] = np.nan  # am Stichtag fehlen Kurse, später sind sie wieder da
        cut = 230
        kurz = nk.kaufdepot([(100, 0)], close[:cut], np.zeros(cut))[0]
        lang = nk.kaufdepot([(100, 0)], close, np.zeros(400))[0]
        np.testing.assert_allclose(kurz[:cut - 1], lang[:cut - 1])

    def test_kurse_zusammenlegen(self):
        tage = pd.bdate_range("2015-01-01", periods=60)
        reihen = {"SPY": pd.Series(100.0, tage), "A": pd.Series(50.0, tage).drop(tage[28:40])}
        kurz = nk.zusammenlegen({k: v.loc[:tage[30]] for k, v in reihen.items()}, tage[:31])
        pd.testing.assert_frame_equal(kurz, nk.zusammenlegen(reihen, tage).iloc[:31], check_freq=False)


if __name__ == "__main__":
    unittest.main()
