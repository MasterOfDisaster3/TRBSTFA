"""Das Gespräch, wie die App es benutzt: Daten statt Bildschirm, mehrere Fäden."""

import json
import tempfile
import threading
import time
import unittest
from unittest import mock

from test_assistant import Script, fake_bars, home_in

from trbstfa import notes, settings
from trbstfa.assistant import present, web
from trbstfa.assistant.session import ProviderError, Text, ToolCall
from trbstfa.assistant.web import Chat


def propose(level, **extra):
    return ToolCall("1", "einstellungen_vorschlagen", {"risikostufe": level, "begruendung": "Wunsch", **extra})


class ChatTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = home_in(folder.name)
        patcher = mock.patch.object(present, "local_models", lambda: ["qwen"])
        patcher.start()
        self.addCleanup(patcher.stop)

    def chat(self, *turns):
        self.script = Script(*turns)
        return Chat(self.home, fake_bars(self.home), provider=lambda: self.script)

    def test_answer_arrives_in_pieces_and_stays_readable_after_a_reload(self):
        chat = self.chat([Text("Ich sehe nach."), ToolCall("7", "depot", {})], [Text("Alles "), Text("gut.")])
        rows = list(chat.send("Wie läuft es?", "Chart von KO, Tageskerzen"))
        self.assertEqual([r["art"] for r in rows], ["text", "schritt", "schritt", "text", "text", "fertig"])
        self.assertEqual([r["ok"] for r in rows if r["art"] == "schritt"], [None, True])
        self.assertIn("Chart von KO", self.script.history[0][1])
        asked, reply = chat.verlauf()
        self.assertEqual((asked["von"], asked["text"], reply["text"]), ("du", "Wie läuft es?", "Ich sehe nach.\n\nAlles gut."))
        self.assertEqual([s["ok"] for s in reply["schritte"]], [True])
        json.dumps([rows, chat.verlauf(), chat.status()])
        chat.neu()
        self.assertEqual(chat.verlauf(), [])

    def test_only_what_was_shown_can_be_confirmed(self):
        chat = self.chat([propose(9, kapital=1000, ziel=2000, horizont_tage=60)], [Text("ok")], [Text("gut")])
        shown = next(r for r in chat.send("mehr") if r["art"] == "vorschlag")
        self.assertEqual(shown["id"], chat.status()["vorschlag"]["id"])
        self.assertEqual([z["name"] for z in shown["chancen"]["zeilen"]], ["Ziel erreicht", "weder noch"])
        self.assertIn(["Risikostufe", "5 von 10", "9 von 10"], shown["aenderungen"])
        level = lambda: settings.read(self.home.config).risk_level
        first = chat.entscheide(True, False, shown["id"])
        self.assertEqual((first["ok"], first["text"], level()), (False, shown["warnung"], 5))
        self.assertFalse(chat.entscheide(True, True, "andere")["ok"])
        self.assertEqual(level(), 5)
        self.assertTrue(chat.entscheide(True, True, shown["id"])["ok"])
        self.assertEqual((level(), chat.status()["vorschlag"]), (9, None))
        self.assertFalse(chat.entscheide(True, True, shown["id"])["ok"])
        list(chat.send("und?"))
        self.assertIn("bestätigt", self.script.history[-2][1])

    def test_one_answer_at_a_time_and_cancel_forgets_it(self):
        go, chat = threading.Event(), None

        class Slow(Script):
            def stream(self):
                yield Text("Moment")
                go.wait(5)
                yield Text(" noch")
        slow = Slow()
        chat = Chat(self.home, fake_bars(self.home), provider=lambda: slow)
        run = chat.send("lang")
        self.assertEqual(next(run)["text"], "Moment")
        self.assertTrue(chat.status()["antwortet"])
        self.assertEqual([r["art"] for r in chat.send("dazwischen")], ["fehler"])
        chat.stop()
        go.set()
        self.assertEqual([r["art"] for r in run], ["fertig"])
        self.assertEqual((slow.history, chat.status()["antwortet"]), ([], False))
        run = chat.send("noch einmal")
        next(run)
        chat.stop()
        threading.Timer(0.1, lambda: list(run)).start()
        self.assertEqual([r["art"] for r in chat.send("doch anders")], ["text", "text", "fertig"])  # wartet kurz statt abzulehnen
        run = chat.send("und noch einmal")
        next(run)
        run.close()  # Fenster geschlossen
        self.assertFalse(chat.status()["antwortet"])

    def test_spoken_answers_stay_short_and_an_interruption_is_remembered(self):
        chat = self.chat([Text("Ich sehe nach."), ToolCall("7", "depot", {})], [Text("Dein Depot "), Text("steht gut.")], [Text("Klar.")], [Text("Gern.")])
        run = chat.send("Wie steht es?", gesprochen=True)
        for row in run:
            if row.get("text") == "Dein Depot ":
                break
        run.close()  # der Anwender redet dazwischen
        self.assertEqual(self.script.history, [])
        self.assertTrue(self.script.spoken)
        list(chat.send("Nein, nur Coca-Cola", gesprochen=True))
        asked = self.script.history[0][1]
        for part in ("Wie steht es?", "Dein Depot", "Schon erledigt: Depot ansehen", "auf dem Bildschirm, nie mit einem gesprochenen Ja"):
            self.assertEqual(asked.count(part), 1, part)
        list(chat.send("Danke"))
        self.assertFalse(self.script.spoken)
        self.assertNotIn("unterbrochen", self.script.history[-2][1])
        self.assertNotIn("vorgelesen", self.script.history[-2][1])

    def test_notes_are_answered_once_even_without_the_tool(self):
        old = notes.add(self.home.notes, "KO", "schon länger offen")
        answers = [[[Text("Weil der RSI tief war.")]], [[ProviderError("Kein Netz", "Später noch einmal")]]]
        scripts = []

        def make():
            scripts.append(Script(*answers.pop(0)))
            return scripts[-1]
        with mock.patch.object(web, "NOTES_EVERY", 0.02):
            chat = Chat(self.home, fake_bars(self.home), provider=make).start()
            self.addCleanup(chat.stop_all)
            time.sleep(0.05)
            new = notes.add(self.home.notes, "JPM", "Warum hier?")
            for _ in range(200):
                if any(n["id"] == new["id"] and n["answers"] for n in notes.all_notes(self.home.notes)):
                    break
                time.sleep(0.02)
            notes.add(self.home.notes, "AAPL", "Und hier?")
            for _ in range(200):
                if chat.verlauf():
                    break
                time.sleep(0.02)
        rows = {n["id"]: n for n in notes.all_notes(self.home.notes)}
        self.assertEqual([a["text"] for a in rows[new["id"]]["answers"]], ["Weil der RSI tief war."])
        self.assertEqual(rows[old["id"]]["answers"], [])
        self.assertIn("AAPL ist noch offen. Kein Netz", chat.verlauf()[0]["text"])
        self.assertFalse(notes.claim(self.home.notes, new["id"]))

    def test_choosing_a_model(self):
        chat = Chat(self.home, fake_bars(self.home))
        with mock.patch.object(present, "local_models", lambda: []):
            self.assertFalse(chat.status()["verbunden"])
            self.assertEqual([r["art"] for r in chat.send("Hallo")], ["fehler"])
        with mock.patch.object(present, "local_models", lambda: ["klein", "qwen"]):
            self.assertIn("lokal:qwen", [a["id"] for a in chat.status()["auswahl"]])
            self.assertEqual(chat.status()["modell"], "klein")
            self.assertTrue(chat.waehle("lokal:qwen")["ok"])
            self.assertEqual(chat.status()["modell"], "qwen")
            for bad in ("lokal:fremd", "gibtsnicht", "entscheider-lokal", ""):
                self.assertFalse(chat.waehle(bad)["ok"], bad)
            self.assertIn("nicht installiert", chat.waehle("claude")["text"])
            self.assertEqual(chat.status()["modell"], "qwen")

    def test_jobs_show_their_name_not_the_whole_order(self):
        chat = self.chat([Text("Fertig.")])
        self.assertIn("rundgang", [b["id"] for b in chat.befehle()])
        list(chat.send("rundgang"))
        self.assertEqual(chat.verlauf()[0]["text"], "Rundgang")
        self.assertIn("ganze System", self.script.history[0][1])


if __name__ == "__main__":
    unittest.main()
