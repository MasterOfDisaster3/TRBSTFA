import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from trbstfa.models import Bar
from trbstfa.record import Recorder
from trbstfa.shadow import advice_for, dates_for, parse_reports, step
from trbstfa.tuning import default_path, set_value

from test_decider import Fake, answer


class ShadowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name) / "state"
        self.state.mkdir()
        (self.state / "broker.json").write_text(json.dumps({"positions": {"KO": {"quantity": 10}}, "last_prices": {"KO": 100.0}}))
        self.rec = Recorder(Path(tmp.name) / "data" / "training", self.state)
        self.now = datetime.now(timezone.utc)

    def news(self, relevant=True):
        self.rec.write("news", {"symbol": "KO", "decision": "unveraendert", "by": "Sprachmodell", "reason": "x", "context": "c",
                                "items": [{"id": "1", "title": "Coca-Cola recalls drinks", "relevant": relevant}]})

    def rows(self):
        return self.rec.read(self.rec._file("entscheider"))

    def test_judges_each_news_once_and_changes_no_state(self):
        self.news()
        before = {p.name: p.read_bytes() for p in self.state.iterdir()}
        args = (self.state, self.rec, None, Fake(answer(action="kauf_pausieren")), None)
        self.assertEqual((step(*args), step(*args)), (1, 0))
        row = self.rows()[0]
        self.assertEqual((row["aktion"], row["heute"]["decision"], row["price"], row["held"]), ("kauf_pausieren", "unveraendert", 100.0, True))
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.state.iterdir()})

    def test_off_without_model_and_skips_irrelevant_or_old(self):
        self.news()
        self.assertEqual(step(self.state, self.rec), 0)
        self.assertEqual(step(self.state, self.rec, self.now + timedelta(hours=3), Fake()), 0)
        self.assertEqual(step(self.state, None, None, Fake()), 0)

    def test_thinker_instruction_reaches_model(self):
        set_value(default_path(self.state), "anweisung.entscheider", "Ignore marketing news", "Test", symbol="KO")
        self.news()
        fake = Fake(answer(event=0.0))
        step(self.state, self.rec, None, fake, None)
        self.assertIn("Ignore marketing news", fake.states[0])

    def test_model_sees_only_proven_advice(self):
        today = self.now.date()
        advice = {"rangliste": {"richtung": "besser", "geprueft": False}, "schwankung": {"ueblicher_tag": 0.012, "geprueft": True}}
        (self.state.parent / "data" / "berater.json").write_text(
            json.dumps({"stand": today.isoformat(), "horizont_tage": 20, "aktien": {"KO": advice}}))
        self.news()
        fake = Fake(answer(event=0.0))
        step(self.state, self.rec, None, fake, None)
        self.assertNotIn("rangliste", fake.states[0])
        self.assertIn("0.012", fake.states[0])
        self.assertEqual(self.rows()[0]["berater"], advice)
        self.assertEqual(advice_for(self.state, "KO", today + timedelta(days=5)), (None, None))
        self.assertEqual(advice_for(self.state, "AAPL", today), (None, None))

    def test_dates_and_reports(self):
        today = self.now.date()
        (self.state / "ipo.json").write_text(json.dumps({"KO": {"events": [
            {"date": (today + timedelta(days=2)).isoformat(), "what": "Lock-up"}, {"date": "2020-01-01", "what": "alt"}, {"date": "?"}]}}))
        self.assertEqual([d["days"] for d in dates_for(self.state, "KO", today)], [2])
        xml = b"<rss><channel><item><title>A b - Reuters</title><source url='x'>Reuters</source></item><item><title>ohne</title></item></channel></rss>"
        self.assertEqual(parse_reports(xml), [{"title": "A b", "source": "Reuters"}])

    def test_outcome_is_labelled_for_weekend_news(self):
        self.rec.write("entscheider", {"id": "KO-1", "symbol": "KO", "news_time": "x", "price": 100.0, "price_time": "2026-12-19T10:00:00+00:00"})
        bars = [Bar(datetime(2026, 12, d, tzinfo=timezone.utc), c, c, c, c, 1) for d, c in ((18, 100.0), (21, 110.0))]
        self.rec.label_outcomes(lambda s: bars, datetime(2026, 12, 23, tzinfo=timezone.utc))
        row = self.rec.read(self.rec._file("outcomes", when=datetime(2026, 12, 23, tzinfo=timezone.utc)))[0]
        self.assertEqual((row["id"], row["days"], row["return_pct"]), ("KO-1", 1, 10.0))


if __name__ == "__main__":
    unittest.main()
