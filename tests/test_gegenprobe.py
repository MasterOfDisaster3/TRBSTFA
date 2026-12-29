"""Gegenprobe auf neuen Aktien: Zufall fällt durch, ein echter Vorteil besteht. Dazu die Wahl, welche KI forscht."""

import json
import random
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_assistant import Script, home_in
from test_werkstatt import GEFALLEN, markt, regel

from trbstfa import gegenprobe, ideas, strategien, testbetrieb, view, werkstatt
from trbstfa.assistant import forscher, forschung, thinker, versuchsbuch
from trbstfa.assistant.session import Text, ToolCall
from trbstfa.assistant.tools import Toolbox
from trbstfa.data import save_csv
from trbstfa.models import Bar

GESTIEGEN = {"name": "Drei starke Tage", "einstieg": {"links": {"groesse": "veraenderung_pct", "n": 3}, "vergleich": ">", "rechts": 4},
             "ausstieg": {"links": {"groesse": "veraenderung_pct", "n": 3}, "vergleich": "<", "rechts": 0}}


def gespiegelt(kurse):
    """Aus „steigt nach drei schwachen Tagen“ wird „fällt nach drei starken Tagen“."""
    return {s: [Bar(b.time, 1e4 / b.open, 1e4 / b.low, 1e4 / b.high, 1e4 / b.close, b.volume) for b in bars] for s, bars in kurse.items()}


class CrossCheckTest(unittest.TestCase):
    def test_a_stock_counts_only_from_its_first_day_in_the_index(self):
        """Wer in den Index kommt, ist vorher gestiegen. Steckte dieser Anstieg im Maßstab, sähe jeder Kauf danach schlecht aus."""
        kurse = markt(1, aktien=4)
        tag = kurse["S0"][900].time.date().isoformat()
        g = gegenprobe.Gegenprobe(kurse, {"S0": tag})
        self.assertEqual({a.symbol: a.start for a in g.abschnitte()}, {"S0": 900, "S1": 220, "S2": 220, "S3": 220})
        self.assertEqual((g.markt.zahl[kurse["S0"][899].time.date()], g.markt.zahl[kurse["S0"][901].time.date()]), (3, 4))
        self.assertTrue(all(t.tag >= kurse["S0"][900].time for t in g.bewerten(ideas.choose("rsi_reversion", [2, 30, 60])).trades if t.symbol == "S0"))

    def test_the_sealed_years_stay_closed(self):
        g = gegenprobe.Gegenprobe(markt(1, aktien=2))
        self.assertTrue(all(b.time < werkstatt.GRENZE for a in g.abschnitte() for b in a.bars))
        with self.assertRaises(ValueError):
            g.abschnitte(pruefen=True)

    def test_folder_without_enough_stocks_is_no_cross_check(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            self.assertIsNone(gegenprobe.laden(folder / "fehlt", []))
            for s, bars in markt(1, aktien=3, tage=1200).items():
                save_csv(bars, folder / f"{s}.csv")
            self.assertIsNone(gegenprobe.laden(folder, []))
            with mock.patch.object(gegenprobe, "MIN_AKTIEN", 2):
                self.assertEqual(sorted(gegenprobe.laden(folder, ["S1"]).kurse), ["S0", "S2"])

    def test_verdict(self):
        u = lambda v, p, neu, neu_p: gegenprobe.urteil("hier", v, p, neu, neu_p, 200, 10)
        self.assertEqual(u(0.5, 0.01, 0.4, 0.01), "hält auch auf 200 neuen Aktien")
        self.assertEqual(u(0.5, 0.01, 0.1, 0.4), "auf 200 neuen Aktien nicht bestätigt")
        self.assertEqual(u(0.1, 0.4, -0.2, 0.9), "hier")
        self.assertIn("deutlich besser", u(0.1, 0.4, 0.4, 0.001))
        self.assertEqual(u(0.5, 0.01, 0.4, None), "hier")
        self.assertEqual(gegenprobe.urteil("zu wenige Fälle", 0, None, 0.4, 0.2, 200, 1), "hier zu wenige Fälle, auf 200 neuen Aktien kein belegter Vorsprung")

    def test_costs_do_not_explode_for_old_split_prices(self):
        """Nach vielen Splits steht ein Kurs von 2005 bei Centbeträgen. Die Gebühr je Stück darf das nicht zu Prozenten machen."""
        kurse = markt(1, aktien=2)
        winzig = {s: [Bar(b.time, b.open / 500, b.high / 500, b.low / 500, b.close / 500, b.volume) for b in bars] for s, bars in kurse.items()}
        spec = ideas.choose("rsi_reversion", [2, 30, 60])
        a, b = (werkstatt.Werkstatt(k, 0.08).bewerten(spec) for k in (kurse, winzig))
        self.assertAlmostEqual(a.netto, b.netto, places=6)


def ohne_grenze():
    """Für Tests, denen es um etwas anderes geht als die 25 %."""
    return mock.patch.object(forschung.Forschung, "_hoechstens_ein_viertel", return_value=0.1)


class ToolTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = home_in(folder.name)
        self.enterContext(mock.patch.object(gegenprobe, "MIN_AKTIEN", 5))

    def box(self, kurse, neue):
        for s, bars in neue.items():
            save_csv(bars, self.home.data / gegenprobe.ORDNER / f"N{s}.csv")
        self.enterContext(mock.patch.object(forschung, "STUDY_UNIVERSE", list(kurse)))
        box = Toolbox(self.home, view.Bars(self.home.state, lambda s: kurse[s]))
        box.forschung.ki = "codex"
        return box

    def call(self, box, name, **args):
        text, ok = box.call(name, args)
        return (json.loads(text) if ok and text.startswith("{") else text), ok

    def test_a_find_that_only_holds_here_is_unmasked(self):
        box = self.box(markt(2, vorteil=0.008, gleichlauf=0.003), markt(10, aktien=8))
        got, ok = self.call(box, "bedingung_pruefen", bedingung=GEFALLEN, vermutung="Notverkäufe")
        self.assertTrue(ok, got)
        self.assertEqual(got["urteil"], "auf 8 neuen Aktien nicht bestätigt")
        got, ok = self.call(box, "strategie_testen", regel=regel(), vermutung="Notverkäufe")
        self.assertEqual((got["urteil"], got["gegenprobe"]["aktien"]), ("auf 8 neuen Aktien nicht bestätigt", 8))
        text, ok = self.call(box, "strategie_vormerken", regel=regel(), warum="Notverkäufe")
        self.assertEqual((ok, "neuen Aktien" in text), (False, True))
        self.assertEqual(versuchsbuch.pruefungen(self.home.versuche), [])  # die verdeckten Jahre blieben zu
        zahlen = strategien.experiments(self.home.versuche)["gruppen"][0]["zeilen"][0]["zahlen"]
        self.assertIn("Auf 8 neuen Aktien", [name for name, *_ in zahlen])
        self.assertEqual({v["ki"] for v in versuchsbuch.alle(self.home.versuche)}, {"codex"})

    def test_a_real_edge_holds_on_new_stocks(self):
        box = self.box(markt(2, vorteil=0.008, gleichlauf=0.003), markt(9, vorteil=0.008, gleichlauf=0.003))
        for name, args in (("bedingung_pruefen", {"bedingung": GEFALLEN}), ("strategie_testen", {"regel": regel()})):
            got, ok = self.call(box, name, vermutung="Notverkäufe", **args)
            self.assertEqual(got["urteil"], "hält auch auf 12 neuen Aktien")
        self.assertTrue(self.call(box, "strategie_vormerken", regel=regel(), warum="Notverkäufe")[1])

    def test_an_old_pass_does_not_skip_the_new_stocks(self):
        """Bestanden, bevor es die Gegenprobe gab: Sie zählt trotzdem, und die Prüfjahre bleiben danach zu."""
        kurse = markt(2, vorteil=0.008, gleichlauf=0.003)
        with mock.patch.object(gegenprobe, "MIN_AKTIEN", 99):
            self.assertTrue(self.call(self.box(kurse, {}), "strategie_vormerken", regel=regel(), warum="Notverkäufe")[1])
        self.home.ideas.unlink()
        text, ok = self.call(self.box(kurse, markt(10, aktien=8)), "strategie_vormerken", regel=regel(), warum="Notverkäufe")
        self.assertEqual((ok, "trägt sie nicht" in text), (False, True), text)
        self.assertEqual(len(versuchsbuch.pruefungen(self.home.versuche)), 1)

    def test_the_control_is_part_of_the_verdict(self):
        box = self.box(markt(2, vorteil=0.008, gleichlauf=0.003), markt(9, vorteil=0.008, gleichlauf=0.003))
        got, ok = self.call(box, "bedingung_pruefen", bedingung=GEFALLEN, kontrolle={"nicht": GEFALLEN}, vermutung="Notverkäufe")
        self.assertTrue(ok, got)
        self.assertTrue(got["urteil"].endswith("Abstand zur Kontrolle größer als Zufall"), got["urteil"])
        self.assertEqual(got["gegenprobe"]["gegen_kontrolle"][0]["tage"], 5)
        eintrag = versuchsbuch.alle(self.home.versuche)[0]
        self.assertGreater(eintrag["zahlen"]["kontrolle"]["abstand_je_jahr_pct"], 1)
        self.assertEqual(versuchsbuch.anzahl(self.home.versuche), 1)  # die Kontrolle ist keine eigene Vermutung
        self.assertIn("Liegt es am vermuteten Grund?", [name for name, *_ in strategien.experiments(self.home.versuche)["gruppen"][0]["zeilen"][0]["zahlen"]])
        got, _ = self.call(box, "bedingung_pruefen", bedingung={"alle": [GEFALLEN, {"links": {"groesse": "kurs"}, "vergleich": ">", "rechts": 0}]},
                           kontrolle=GEFALLEN, vermutung="Notverkäufe bei Kursen über null")
        self.assertTrue(got["urteil"].endswith("nicht belegt besser als die Kontrolle"), got["urteil"])

    def test_other_years_are_part_of_the_verdict(self):
        frueher = markt(5, vorteil=0.008, gleichlauf=0.003)
        for name, kurse, satz in (("mit Vorteil", frueher, "Tagen zu sehen"), ("ohne", markt(6, gleichlauf=0.003), "Tagen nicht zu sehen")):
            with self.subTest(name), mock.patch.object(gegenprobe, "MIN_BRANCHEN", 5):
                for s, bars in kurse.items():
                    save_csv([Bar(b.time, b.close, b.close, b.close, b.close, 0) for b in bars], self.home.data / gegenprobe.FRUEHER / f"{s}.csv")
                box = self.box(markt(2, vorteil=0.008, gleichlauf=0.003), markt(9, vorteil=0.008, gleichlauf=0.003))
                got, ok = self.call(box, "bedingung_pruefen", bedingung=GEFALLEN, kontrolle={"nicht": GEFALLEN}, vermutung="Notverkäufe")
                self.assertTrue(ok, got)
                self.assertTrue(got["urteil"].endswith(satz), got["urteil"])
                self.assertIn("in Branchen vor 2003 nach", got["urteil"])
                self.assertEqual((got["fruehere_jahre"]["branchen"], len(got["fruehere_jahre"]["gegen_kontrolle"])), (12, 4))
        eintrag = versuchsbuch.alle(self.home.versuche)[0]
        self.assertIn("vorsprung_pct", eintrag["zahlen"]["frueher"])
        self.assertIn("Vor 2003, ganze Branchen", [name for name, *_ in strategien.experiments(self.home.versuche)["gruppen"][0]["zeilen"][0]["zahlen"]])

    def test_a_rare_case_is_measured_where_there_are_enough(self):
        """Hier nur drei Aktien und kaum Fälle: Früher brach die Rechnung dann ab, ohne die vielen neuen Aktien zu fragen."""
        box = self.box(markt(2, aktien=3, tage=700), markt(9, vorteil=0.008, gleichlauf=0.003))
        selten = {"links": {"groesse": "veraenderung_pct", "n": 3}, "vergleich": "<", "rechts": -7}
        got, ok = self.call(box, "bedingung_pruefen", bedingung=selten, vermutung="Notverkäufe")
        self.assertTrue(ok, got)
        self.assertTrue(all(z["faelle"] < werkstatt.MIN_TRADES for z in got["danach"]), got["danach"])
        self.assertIn("auf 12 neuen Aktien", got["urteil"])
        eintrag = versuchsbuch.alle(self.home.versuche)[0]
        self.assertEqual(eintrag["zahlen"]["gegenprobe"]["aktien"], 12)
        self.assertIn("Auf 12 neuen Aktien", [name for name, *_ in strategien.experiments(self.home.versuche)["gruppen"][0]["zeilen"][0]["zahlen"]])

    def test_only_what_closing_prices_can_answer_is_asked_of_other_years(self):
        with mock.patch.object(gegenprobe, "MIN_BRANCHEN", 5):
            for s, bars in markt(5).items():
                save_csv(bars, self.home.data / gegenprobe.FRUEHER / f"{s}.csv")
            box = self.box(markt(2), markt(9))
            umsatz = {"links": {"groesse": "volumen_verhaeltnis"}, "vergleich": ">=", "rechts": 1}
            got, ok = self.call(box, "bedingung_pruefen", bedingung={"alle": [GEFALLEN, umsatz]}, vermutung="Notverkäufe mit Umsatz")
            self.assertTrue(ok, got)
            self.assertEqual(got["fruehere_jahre"], forschung.NICHT_MESSBAR)
            self.assertNotIn("Branchen", got["urteil"])
            got, _ = self.call(box, "bedingung_pruefen", bedingung=GEFALLEN, kontrolle={"alle": [GEFALLEN, umsatz]}, vermutung="Notverkäufe")
            self.assertEqual(got["fruehere_jahre"], forschung.NICHT_MESSBAR)

    def test_a_known_loser_is_no_experiment(self):
        box = self.box(markt(2), gespiegelt(markt(9, vorteil=0.008, gleichlauf=0.003)))
        text, ok = self.call(box, "experiment_starten", regel=GESTIEGEN, vermutung="Schwung")
        self.assertEqual((ok, "belegt hinter dem Markt" in text), (False, True))
        self.assertIn("auch mit trotzdem", self.call(box, "experiment_starten", regel=GESTIEGEN, vermutung="Schwung", trotzdem=True)[0])
        with ohne_grenze():
            self.assertTrue(self.call(box, "experiment_starten", regel=GESTIEGEN, vermutung="Schwung", trotzdem=True)[1])
        idee = ideas.chat_ideas(self.home.ideas)[0]
        self.assertEqual((idee["ki"], idee["gegenprobe"]["aktien"]), ("codex", 12))
        self.assertEqual(len(versuchsbuch.alle(self.home.versuche)), 1)  # gerechnet wird vor jedem Start, aber nur einmal

    def test_a_repeated_question_is_answered_from_the_book(self):
        box = self.box(markt(2), markt(9))
        got, _ = self.call(box, "bedingung_pruefen", bedingung=GEFALLEN, vermutung="Notverkäufe")
        self.call(box, "lehre_festhalten", lehren=[{"versuch": got["versuch"], "lehre": "Nichts zu holen", "einfach": "Danach steigt nichts."}])
        noch, _ = self.call(box, "bedingung_pruefen", bedingung=GEFALLEN, vermutung="anders begründet")
        self.assertEqual((noch["versuch"], "Nichts zu holen" in noch["schon_gerechnet"]), (got["versuch"], True))
        self.assertEqual(len(versuchsbuch.alle(self.home.versuche)), 1)
        self.assertEqual(len(self.call(box, "versuchsbuch", suche="holen notverkäufe")[0]["eintraege"]), 1)
        self.assertNotIn("schon_gerechnet", self.call(box, "strategie_testen", regel=regel(), vermutung="x")[0])
        self.assertIn("schon_gerechnet", self.call(box, "strategie_testen", regel=regel(), vermutung="x")[0])

    def test_no_round_ends_without_a_plain_lesson(self):
        """Vergisst die KI die Lehre, wird sie im selben Gespräch noch einmal gefragt. Der Bericht bleibt der erste."""
        kurse = markt(2)
        self.box(kurse, markt(9))
        messen = ToolCall("1", "bedingung_pruefen", {"bedingung": GEFALLEN, "vermutung": "Notverkäufe"})
        provider = Script([messen], [Text("Fertig.")], [Text("Nichts vergessen.")])
        report = thinker.run(self.home, provider, bars=view.Bars(self.home.state, lambda s: kurse[s]), auftrag="forschen")
        versuch, = versuchsbuch.ohne_lehre(self.home.versuche)
        fragen = [text for role, text in provider.history if role == "user"]
        self.assertEqual((report["bericht"], len(fragen), versuch["id"] in fragen[1]), ("Fertig.", 2, True))

    def test_older_trials_get_their_plain_lesson_later(self):
        ids = [versuchsbuch.eintragen(self.home.versuche, "bedingung", f"Vermutung {i}", "x", [str(i)], "nicht besser als Zufall", {})["id"] for i in range(3)]
        versuchsbuch.lehre(self.home.versuche, ids[0], "genau und mit RSI")
        satz = lambda i, **mehr: {"versuch": i, "einfach": "Danach steigen Aktien nicht stärker als sonst.", **mehr}
        halten = lambda *lehren: [ToolCall("1", "lehre_festhalten", {"lehren": list(lehren)})]
        provider = Script(halten(satz(ids[2], lehre="neu"), satz(ids[1])), [Text("Gut.")], halten(satz(ids[0]), satz(ids[1], lehre="auch neu")), [Text("Gut.")])
        with mock.patch.object(thinker, "PAKET", 2):
            report = thinker.lehren(self.home, provider)
        self.assertNotIn("fehler", report)
        self.assertEqual([v["lehre"] for v in versuchsbuch.alle(self.home.versuche)], ["genau und mit RSI", "auch neu", "neu"])  # die genaue Lehre bleibt der KI
        self.assertEqual(versuchsbuch.ohne_lehre(self.home.versuche), [])
        self.assertIn("Zu 3 Versuchen", report["bericht"])
        versuchsbuch.eintragen(self.home.versuche, "bedingung", "noch eine", "x", ["z"], "zu wenige Fälle", {})
        self.assertIn("nichts festgehalten", thinker.lehren(self.home, Script([Text("Keine Lust.")]))["fehler"])  # und hört auf

    def test_a_later_failure_stays_with_the_trial(self):
        """Was nach festem Plan durchfiel, sieht die KI im Versuchsbuch, und ausprobieren lässt es sich nicht mehr."""
        gut = {"vorteil": 0.008, "gleichlauf": 0.003}
        box = self.box(markt(2, **gut), markt(9, **gut))
        got, _ = self.call(box, "strategie_testen", regel=regel(), vermutung="Notverkäufe")
        self.assertIsNone(versuchsbuch.alle(self.home.versuche)[0]["nachpruefung"])
        with self.assertRaises(ValueError):
            versuchsbuch.nachpruefen(self.home.versuche, got["versuch"], False, "Auf 532 Firmen p 0,40.")
        versuchsbuch.nachpruefen(self.home.versuche, got["versuch"], False, "Bei 532 anderen Firmen war nichts davon übrig.")
        text, ok = self.call(box, "experiment_starten", regel=regel(), vermutung="Notverkäufe")
        self.assertEqual((ok, "nichts davon übrig" in text), (False, True), text)
        self.assertIn("durchgefallen", self.call(box, "versuchsbuch")[0]["eintraege"][0])
        self.assertFalse(self.call(box, "versuchsbuch", suche=got["versuch"])[0]["eintraege"][0]["nachpruefung"]["bestanden"])

    def test_the_plain_lesson_has_no_jargon(self):
        v = versuchsbuch.eintragen(self.home.versuche, "bedingung", "x", "x", ["x"], "nicht besser als Zufall", {})["id"]
        for satz in ("Mit RSI unter 10 passiert nichts.", "Kein Beleg, p 0,41.", "Die Kontrolle war besser.", "", "lang " * 50):
            with self.subTest(satz):
                self.assertFalse(self.call(self.box({}, {}), "lehre_festhalten", lehren=[{"versuch": v, "lehre": "y", "einfach": satz}])[1])

    def test_mostly_chance_is_no_experiment(self):
        """Der Anwender will höchstens 25 % Zufall, auf den eigenen und auf den neuen Aktien."""
        gut = dict(vorteil=0.008, gleichlauf=0.003)
        for hier, neu, erlaubt in ((markt(6), markt(6), False), (markt(2, **gut), markt(6), False), (markt(6), markt(9, **gut), False),
                                   (markt(2, **gut), markt(9, **gut), True)):
            box = self.box(hier, neu)
            got, ok = self.call(box, "experiment_starten", regel=regel(), vermutung="Notverkäufe")
            self.assertEqual(ok, erlaubt, got)
            if not ok:
                self.assertRegex(got, "höchstens 25 %|belegt hinter dem Markt")
            for datei in (self.home.versuche, self.home.ideas):
                if ok:
                    self.assertLessEqual(ideas.chat_ideas(self.home.ideas)[0]["zufall_p"], 0.25)
                datei.unlink(missing_ok=True)
            shutil.rmtree(self.home.data / "werkstatt")  # sonst gälten im nächsten Durchgang die alten Kurse

    def test_a_rare_strategy_is_no_experiment(self):
        """Ein Versuch, der in seiner Frist kaum kauft, belegt nur einen Platz."""
        box = self.box(markt(2), markt(9))
        selten = regel(-7)
        got, ok = self.call(box, "strategie_testen", regel=selten, vermutung="Absturz")
        self.assertTrue(0 < got["erwartete_trades_in_60_tagen"] < 5, got)
        text, ok = self.call(box, "experiment_starten", regel=selten, vermutung="Absturz")
        self.assertEqual((ok, "kauft zu selten" in text), (False, True), text)
        with ohne_grenze():
            self.assertTrue(self.call(box, "experiment_starten", regel=selten, vermutung="Absturz", trotzdem=True)[1])

    def test_an_idea_can_be_withdrawn_until_it_starts(self):
        self.enterContext(ohne_grenze())
        box = self.box({}, {})
        got, _ = self.call(box, "experiment_starten", regel=regel(), vermutung="Notverkäufe", trotzdem=True)
        self.assertEqual(self.call(box, "versuchsbuch")[0]["warten_auf_den_start"][0].split()[0], got["kennung"])
        self.assertEqual(len(self.call(box, "versuchsbuch", suche="schwache notverkäufe")[0]["warten_auf_den_start"]), 1)
        self.assertTrue(self.call(box, "idee_zurueckziehen", kennung=got["kennung"], grund="widerlegt")[1])
        self.assertEqual(ideas.chat_ideas(self.home.ideas), [])  # das Labor sieht sie nicht mehr
        self.assertFalse(self.call(box, "idee_zurueckziehen", kennung=got["kennung"], grund="noch einmal")[1])
        got, ok = self.call(box, "experiment_starten", regel=regel(), vermutung="doch", trotzdem=True)
        self.assertTrue(ok, got)
        ideas.finish_idea(self.home.ideas, got["kennung"], [], 1)
        text, ok = self.call(box, "idee_zurueckziehen", kennung=got["kennung"], grund="läuft schlecht")
        self.assertEqual((ok, "läuft schon" in text), (False, True))

    def test_every_way_of_asking_finds_the_numbers(self):
        """Name, Kennung und Marktlage einer Idee führen zu ihrer Rechnung, auch nachdem sie zurückgezogen wurde."""
        self.enterContext(ohne_grenze())
        box = self.box(markt(2), markt(9))
        idee, ok = self.call(box, "experiment_starten", regel=regel(), marktlage="aufwaerts", vermutung="Notverkäufe", trotzdem=True)
        self.assertTrue(ok, idee)
        suche = lambda text: self.call(box, "versuchsbuch", suche=text)[0]
        for text in (idee["kennung"], "Aufwärts", "aufwaerts", regel()["name"], "NOTVERKÄUFE"):
            got = suche(text)
            self.assertEqual([e["versuch"] for e in got["eintraege"]], [idee["versuch"]], text)
            self.assertIn("Kauf: ", got["warten_auf_den_start"][0])
        self.call(box, "idee_zurueckziehen", kennung=idee["kennung"], grund="trägt nicht")
        got = suche(idee["kennung"])
        self.assertEqual((got["warten_auf_den_start"], len(got["eintraege"])), ([], 1))
        self.assertIn("Zurückgezogen: trägt nicht", got["zurueckgezogen"][0])
        self.assertIn("364 Tage", suche("364 Tage")["aus_der_forschung"][0])
        self.assertEqual(suche("36 Tage")["aus_der_forschung"], [])  # Zahlen nur ganz

    def test_a_side_variant_does_not_borrow_the_verdict_of_the_best(self):
        box = self.box(markt(2), markt(9))
        args = {"baustein": "rsi_reversion", "vermutung": "x"}
        got, _ = self.call(box, "strategie_testen", parameter=["$n", 30, 60], varianten={"n": [2, 5]}, **args)
        beste = versuchsbuch.alle(self.home.versuche)[0]["zahlen"]["strategie"]
        for n in (2, 5):
            hinweis = self.call(box, "strategie_testen", parameter=[n, 30, 60], **args)[0]["schon_gerechnet"]
            self.assertEqual("nur als Variante" in hinweis, ideas.choose("rsi_reversion", [n, 30, 60]).label() != beste, hinweis)

    def test_the_overview_always_fits(self):
        """Sonst schneidet der Rahmen mitten heraus, und die KI sucht zweimal am selben Ort."""
        from trbstfa.assistant.tools import MAX_RESULT
        box = self.box({}, {})
        zahlen = {"trades": 842, "vorsprung_je_trade_pct": -0.69, "zufall_p": 0.984, "strategie": "regel(" + "x" * 400 + ")"}
        for i in range(60):
            v = versuchsbuch.eintragen(self.home.versuche, versuchsbuch.STRATEGIE, "Warum " * 60, f"Regel {i} " + "wenn dann " * 40, [str(i)], "nicht belegt",
                                       {**zahlen, "gegenprobe": {**zahlen, "aktien": 200}}, "seitwaerts", ki="codex")
            versuchsbuch.lehre(self.home.versuche, v["id"], f"Lehre {i} " + "viel Text " * 30)
            if i < 12:
                ideas.queue_idea(self.home.ideas, ideas.choose("rsi_reversion", [2 + i, 10, 60]), "Warum " * 80, experiment=True)
        book: dict = {}
        testbetrieb.add_ideas(book, [(ideas.choose("rsi_reversion", [p, 10, 60]), None) for p in range(2, 12)], "denker", "2026-12-29")
        book["beobachtet"] = {k: {"trades": 12, "laufend": 1, "netto_pct": 0.1, "vorsprung_pct": 0.1, "t": 1.0, "quartale": 1} for k in book["versuche"]}
        self.home.state.mkdir(parents=True, exist_ok=True)
        (self.home.state / "lernbuch.json").write_text(json.dumps(book), encoding="utf-8")
        for args in ({}, {"suche": "Regel"}, {"suche": "rsi"}, {"suche": "e"}):
            text, ok = box.call("versuchsbuch", args)
            self.assertTrue(ok and len(text) <= MAX_RESULT, len(text))
            json.loads(text)
        got, _ = self.call(box, "versuchsbuch")
        self.assertGreaterEqual(len(got["eintraege"]), 5)
        self.assertTrue(got["eintraege"][0].split()[2] == "59" and got["experimente"]["von_mir"] and got["aeltere_lehren"])
        self.assertEqual(len(got["warten_auf_den_start"]), 12)  # alle, sonst kann die KI sie nicht zurückziehen
        self.assertIn("ältere Versuche", got["nicht_gezeigt"])
        for i in ideas.chat_ideas(self.home.ideas)[:8]:
            ideas.withdraw_idea(self.home.ideas, i["id"], "Grund " * 80)
        text, ok = box.call("versuchsbuch", {"suche": "e"})
        self.assertTrue(ok and len(text) <= MAX_RESULT and json.loads(text)["eintraege"], len(text))

    def test_old_entries_are_marked(self):
        self.home.versuche.parent.mkdir(parents=True, exist_ok=True)
        self.home.versuche.write_text(json.dumps({"time": "2026-12-29T10:00:00+00:00", "id": "a", "art": "bedingung", "vermutung": "v", "was": "w",
                                                  "kennungen": ["k"], "urteil": "gut", "zahlen": {}}) + "\n", encoding="utf-8")
        got, _ = self.call(self.box({}, {}), "versuchsbuch")
        self.assertIn("Alter Maßstab", got["eintraege"][0])
        offen = strategien.experiments(self.home.versuche)["gruppen"][0]  # ein ungültiger Test widerlegt nichts
        self.assertEqual((offen["stand"], offen["zeilen"][0]["fazit"].partition(".")[0]), (strategien.OPEN, "Muss neu geprüft werden"))


class ResearcherTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = home_in(folder.name)

    def runde(self, ki: str, werte: list[float]):
        from trbstfa.assistant import memory
        memory.append(self.home.thinker_log, {"auftrag": "forschen", "bericht": "x", "ki": ki})
        for i, x in enumerate(werte):
            versuchsbuch.eintragen(self.home.versuche, versuchsbuch.STRATEGIE, "v", "w", [f"{ki}{i}{x}"], "u",
                                   {"strategie": f"{ki}{i}{x}", "gegenprobe": {"trades": 500, "vorsprung_je_trade_pct": x}}, ki=ki)

    def test_first_everyone_gets_the_same_number_of_rounds(self):
        folge = []
        for _ in range(2 * forscher.MIN_RUNDEN):
            folge.append(forscher.waehlen(self.home, ["claude", "codex"]))
            self.runde(folge[-1], [])
        self.assertEqual(folge, ["claude", "codex"] * forscher.MIN_RUNDEN)
        self.assertEqual(forscher.waehlen(self.home, ["codex"]), "codex")
        self.assertEqual(forscher.waehlen(self.home, []), "")

    def test_a_strategy_counts_for_whoever_had_it_first(self):
        for ki in ("claude", "codex"):
            versuchsbuch.eintragen(self.home.versuche, versuchsbuch.STRATEGIE, "v", "w", ["k"], "u",
                                   {"strategie": "gleich", "gegenprobe": {"trades": 500, "vorsprung_je_trade_pct": -0.7}}, ki=ki)
        self.assertEqual(forscher.ergebnisse(self.home), {"claude": [(-0.7, 500)]})

    def test_a_rare_rule_does_not_decide(self):
        """Ein Glückstreffer aus wenigen Trades wiegt weniger als eine gründlich gemessene Strategie."""
        viele, selten = [(0.0, 2000)] * 3, (1.7, 40)
        self.assertAlmostEqual(forscher.schaetzen(viele, anfang=False)[0], 0)
        self.assertLess(forscher.schaetzen([*viele, selten], anfang=False)[0], 0.1)  # einfach gemittelt wären es 0,43
        self.assertGreater(forscher.schaetzen([])[1], forscher.schaetzen(viele)[1])
        self.assertEqual(forscher.schaetzen([])[0], forscher.ANFANG)

    def test_then_mostly_the_better_one_but_not_only(self):
        for a, b in ((-0.3, 0.1), (-0.2, -0.1), (-0.5, 0.2)):
            self.runde("claude", [a])
            self.runde("codex", [b])
        zufall = random.Random(1)
        wahl = [forscher.waehlen(self.home, ["claude", "codex"], zufall) for _ in range(300)]
        self.assertTrue(0.7 < wahl.count("codex") / 300 < 1, wahl.count("codex"))
        zeilen = {z["ki"]: z for z in forscher.vergleich(self.home)}
        self.assertEqual(zeilen["Codex"]["runden"], forscher.MIN_RUNDEN)
        self.assertGreater(zeilen["Codex"]["vorsprung_je_trade_pct"], zeilen["Claude Code"]["vorsprung_je_trade_pct"])

    def test_the_round_records_who_did_it(self):
        provider = Script([ToolCall("1", "experiment_starten", {"regel": regel(), "vermutung": "x", "trotzdem": True})], [Text("Fertig.")])
        provider.ki = "claude"
        with mock.patch.object(forschung, "STUDY_UNIVERSE", []), ohne_grenze():
            report = thinker.run(self.home, provider, bars=view.Bars(self.home.state, mock.Mock(side_effect=OSError)), auftrag="forschen")
        self.assertEqual((report["ki"], ideas.chat_ideas(self.home.ideas)[0]["ki"]), ("claude", "claude"))

    def test_research_may_use_either_plan_and_the_daily_round_never_claude(self):
        with mock.patch.object(thinker, "Anbieter") as alle:
            alle.return_value.bereit.return_value = [("claude", None), ("codex", None), ("chatgpt", None), ("lokal", None)]
            self.assertEqual(forscher.kandidaten(alle.return_value), ["claude", "codex"])
            thinker._verbinden(self.home, True, "rundgang", "")
            alle.return_value.verbinden.assert_called_with(True, "")
            thinker._verbinden(self.home, True, "forschen", "")
            alle.return_value.verbinden.assert_called_with(zuerst="claude")
            thinker._verbinden(self.home, False, "forschen", "codex")
            alle.return_value.verbinden.assert_called_with(zuerst="codex")


if __name__ == "__main__":
    unittest.main()
