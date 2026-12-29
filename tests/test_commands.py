"""Befehle ohne Oberfläche (für andere Programme und KIs) und der Weg einer Idee vom Gespräch ins Labor."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_assistant import Script, home_in
from test_lab import synthetic

from trbstfa import cli, ideas, settings
from trbstfa.assistant import anbieter, commands, forschung, present
from trbstfa.assistant.session import Text, ToolCall
from trbstfa.assistant.tools import load_pending
from trbstfa.paper_runner import run_lab


class CommandTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = home_in(folder.name)

    def call(self, *args, typed=None):
        """Ruft trbstfa auf. `typed` sind Eingaben eines Menschen am Terminal, ohne sie gibt es kein Terminal."""
        out, err, stdin = io.StringIO(), io.StringIO(), io.StringIO()
        stdin.isatty = lambda: typed is not None
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), mock.patch("sys.stdin", stdin), \
                mock.patch("builtins.input", side_effect=list(typed or [])):
            code = cli.main([args[0], "--config", str(self.home.config), "--state", str(self.home.state), *args[1:]])
        return code, out.getvalue(), err.getvalue()

    def test_tools_are_listed_and_callable(self):
        code, out, _ = self.call("tool")
        names = {t["name"] for t in json.loads(out)}
        self.assertEqual(code, 0)
        self.assertLessEqual({"depot", "einstellungen_vorschlagen", "notizen_lesen", "strategie_testen"}, names)
        self.assertEqual(self.call("tool", "merken", '{"text": "Kurze Berichte sind lieber gesehen"}')[0], 0)
        for bad in (("gibtsnicht",), ("depot", "kein json"), ("merken", "[1]")):
            code, out, err = self.call("tool", *bad)
            self.assertEqual((code, out), (1, ""), bad)
            self.assertTrue(err)

    def test_only_a_human_at_the_terminal_confirms(self):
        self.assertEqual(self.call("tool", "einstellungen_vorschlagen", '{"risikostufe": 8, "begruendung": "Test"}')[0], 0)
        level = lambda: settings.read(self.home.config).risk_level
        self.assertEqual((self.call("confirm")[0], level()), (1, 5))
        self.assertEqual((self.call("confirm", typed=["j", "ja klar"])[0], level()), (0, 5))
        self.assertIsNotNone(load_pending(self.home))
        self.assertEqual((self.call("confirm", typed=["j", "verstanden"])[0], level()), (0, 8))
        self.assertIsNone(load_pending(self.home))

    def test_ask_as_json_saves_the_proposal_for_later(self):
        turns = Script([Text("Ich schlage Stufe 3 vor."), ToolCall("1", "einstellungen_vorschlagen", {"risikostufe": 3, "begruendung": "ruhiger"})],
                       [Text("Liegt bereit.")])
        with mock.patch.object(present, "local_models", lambda: ["qwen"]), mock.patch.object(anbieter, "create", lambda cfg, home: turns):
            code, out, _ = self.call("ask", "--json", "Mach es ruhiger")
        answer = json.loads(out)
        self.assertEqual((code, answer["antwort"], answer["wartet_auf_bestaetigung"]), (0, "Ich schlage Stufe 3 vor.\n\nLiegt bereit.", True))
        self.assertEqual(load_pending(self.home).new.risk_level, 3)
        self.assertEqual(settings.read(self.home.config).risk_level, 5)

    def test_missing_model_and_terminal_are_explained(self):
        with mock.patch.object(present, "local_models", lambda: []):
            code, _, err = self.call("ask", "Hallo")
        self.assertEqual(code, 1)
        self.assertIn("keine KI bereit", err)
        self.assertEqual(self.call("chat")[0], 1)
        self.assertEqual(set(commands.NAMES) - {n[1:] for n in dir(commands)}, set())

    def test_idea_from_the_talk_is_tested_and_reported_once(self):
        data = {"AAA": synthetic(1300, 5)}
        with mock.patch.object(forschung, "fetch_long", lambda s: data["AAA"]), mock.patch.object(forschung, "STUDY_UNIVERSE", ["AAA"]):
            self.assertEqual(self.call("tool", "strategie_vormerken", json.dumps({
                "baustein": "rsi_reversion", "parameter": [3, 12, 65], "warum": "kurze Panik", "widerlegt_nach_verlusten": 4, "trotzdem": True}))[0], 0)
        path = Path(self.home.ideas)
        self.assertIsNone(ideas.chat_ideas(path)[0]["result"])
        for _ in range(2):
            run_lab(self.home.state, list(data), fetch=lambda s: data[s])
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        self.assertEqual([r["type"] for r in rows], ["idee", "geprueft"])
        self.assertEqual(rows[1]["getestete_aktien"], 1)


if __name__ == "__main__":
    unittest.main()
