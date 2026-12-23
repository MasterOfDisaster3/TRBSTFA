import tempfile
import unittest
from pathlib import Path

from trbstfa import tuning
from trbstfa.news import NEWS_PROMPT, model_review
from trbstfa.tuning import BriefedBrain, Knob


class TuningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "data" / "stellschrauben.jsonl"
        tuning.register(Knob("test.schwelle", "Testwert", "number", 0.5, 0, 1), Knob("test.art", "Auswahl", "choice", "a", choices=("a", "b")),
                        Knob("test.tage", "Ganze Tage", "integer", 5, 1, 30))
        self.addCleanup(lambda: [tuning.KNOBS.pop(k) for k in ("test.schwelle", "test.art", "test.tage")])

    def test_symbol_beats_general_beats_default(self):
        self.assertEqual(tuning.value_of(self.path, "test.schwelle"), 0.5)
        tuning.set_value(self.path, "test.schwelle", 0.7, "ruhigerer Markt")
        tuning.set_value(self.path, "test.schwelle", "0,9", "springt stark", symbol="TSLA")
        self.assertEqual(tuning.value_of(self.path, "test.schwelle", "AAPL"), 0.7)
        self.assertEqual(tuning.value_of(self.path, "test.schwelle", "TSLA"), 0.9)
        row = tuning.set_value(self.path, "test.schwelle", None, "zurück", symbol="TSLA")
        self.assertEqual(row["before"], 0.9)
        self.assertEqual(tuning.value_of(self.path, "test.schwelle", "TSLA"), 0.7)
        self.assertEqual(len(tuning.history(self.path)), 3)

    def test_bounds(self):
        for key, value in (("test.schwelle", 1.2), ("test.schwelle", "nan"), ("test.schwelle", "viel"), ("test.art", "c"), ("test.tage", 2.5)):
            with self.assertRaises(ValueError):
                tuning.set_value(self.path, key, value, "x")
        with self.assertRaises(ValueError):
            tuning.set_value(self.path, "test.tage", 3, " ")
        with self.assertRaises(ValueError):
            tuning.set_value(self.path, "max_loss_pct", 50, "mehr Risiko")  # Grenzen des Anwenders sind keine Stellschraube
        self.assertFalse(self.path.exists())

    def test_narrowed_range_ignores_old_value(self):
        tuning.set_value(self.path, "test.schwelle", 0.9, "x")
        tuning.register(Knob("test.schwelle", "Testwert", "number", 0.5, 0, 0.8))
        self.assertEqual(tuning.value_of(self.path, "test.schwelle"), 0.5)

    def test_briefing_reaches_the_small_model(self):
        seen = []

        class Model:
            model = "klein"

            def _complete(self, system, user):
                seen.append((system, user))
                return '{"decision": "unveraendert", "reason": "ok"}'

        brain = BriefedBrain(Model(), self.path)
        items = [{"title": "Shares edge higher", "time": ""}]
        model_review(brain, "AAPL", "x", items)
        self.assertNotIn("Denker", seen[-1][1])
        tuning.set_value(self.path, "anweisung.nachrichten", "Zollthemen ernst nehmen", "Lehre aus Dezember")
        tuning.set_value(self.path, "anweisung.nachrichten", "Lieferzahlen zählen am meisten", "Lehre", symbol="TSLA")
        self.assertEqual(model_review(brain, "AAPL", "x", items)["by"], "Sprachmodell")
        self.assertIn("Zollthemen", seen[-1][1])
        self.assertEqual(seen[-1][0], NEWS_PROMPT)  # fester Systemtext und Antwortformat bleiben
        model_review(brain, "TSLA", "x", items)
        self.assertIn("Lieferzahlen", seen[-1][1])
        self.assertEqual(brain.model, "klein")


if __name__ == "__main__":
    unittest.main()
