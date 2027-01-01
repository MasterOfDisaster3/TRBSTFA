import json
import math
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from trbstfa.advisor import unusual_days, usual_day
from trbstfa.decider_report import report
from trbstfa.models import Bar
from trbstfa.record import Recorder
from trbstfa.shadow import advice_for, dates_for, parse_reports, step
from trbstfa.tuning import default_path, set_value

from test_decider import Fake, answer


def make_bars():
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return [Bar(start + timedelta(days=i), *[100.0 * 1.01 ** (i % 2)] * 4, 1000.0) for i in range(200)]


def no_prices(symbol):
    raise OSError("im Test kein Netz")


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
        args = (self.state, self.rec, None, Fake(answer(action="kauf_pausieren")), None, no_prices)
        self.assertEqual((step(*args), step(*args)), (1, 0))
        row = self.rows()[0]
        self.assertEqual((row["aktion"], row["heute"]["decision"], row["price"], row["held"]), ("kauf_pausieren", "unveraendert", 100.0, True))
        self.rec.write("outcomes", {"id": row["id"], "days": 5, "return_pct": 2.0, "spy_return_pct": 1.0})
        self.assertIn("| Entscheider: negativ | noch keine Fälle | 0 von 1 richtig (-1.00 %), noch zu wenig |", report(self.rec))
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
        step(self.state, self.rec, None, fake, None, no_prices)
        self.assertIn("Ignore marketing news", fake.states[0])

    def test_advice_reaches_model_and_failure_does_not_stop_it(self):
        bars = make_bars()
        self.news()
        fake = Fake(answer(event=0.0))
        step(self.state, self.rec, None, fake, None, lambda s: bars)
        self.assertIn("usual_daily_move_pct", fake.states[0])
        self.assertGreater(self.rows()[0]["berater"]["usual_daily_move_pct"], 0)

        def broken(symbol):
            raise OSError("kein Netz")
        self.assertIsNone(advice_for("KO", self.now.date(), broken))

    def test_advisor_formula_and_unusual_day(self):
        closes = [100.0 * 1.01 ** (i % 2) for i in range(200)]  # jede Tagesbewegung ist ln(1.01)
        s = math.log(1.01)
        expected = math.exp(-1.63539 + 0.73874 * math.log(s) + 0.18367 * math.log(17))
        self.assertAlmostEqual(usual_day(closes, 17), expected, places=9)
        self.assertIsNone(usual_day(closes[:100], 17))
        bars = make_bars()
        self.assertEqual(unusual_days(bars), [])
        last = bars[-1]
        jump = Bar(last.time + timedelta(days=1), *[last.close * 0.9] * 4, 4000.0)
        self.assertEqual([d["move_pct"] for d in unusual_days(bars + [jump])], [-10.0])
        quiet = Bar(jump.time, *[last.close * 0.9] * 4, 1000.0)
        self.assertEqual(unusual_days(bars + [quiet]), [])

    def test_dates_and_reports(self):
        today = self.now.date()
        (self.state / "ipo.json").write_text(json.dumps({"KO": {"events": [
            {"date": (today + timedelta(days=2)).isoformat(), "what": "Lock-up"}, {"date": "2020-01-01", "what": "alt"}, {"date": "?"}]}}))
        self.assertEqual([d["days"] for d in dates_for(self.state, "KO", today)], [2])
        xml = b"<rss><channel><item><title>A b - Reuters</title><source url='x'>Reuters</source></item><item><title>ohne</title></item></channel></rss>"
        self.assertEqual(parse_reports(xml), [{"title": "A b", "source": "Reuters"}])

    def test_outcome_is_labelled_for_weekend_news(self):
        """Eine Nachricht vom Wochenende zählt ab dem letzten Handelstag davor. Schreiben und Nachtragen brauchen dieselbe Uhr, sonst liegt
        die Entscheidung in einem Monat, den das Nachtragen nicht liest."""
        wann = datetime(2026, 12, 23, tzinfo=timezone.utc)
        bars = [Bar(datetime(2026, 12, d, tzinfo=timezone.utc), c, c, c, c, 1) for d, c in ((18, 100.0), (21, 110.0))]
        with mock.patch("trbstfa.record.datetime", wraps=datetime) as uhr:
            uhr.now.return_value = wann
            self.rec.write("entscheider", {"id": "KO-1", "symbol": "KO", "news_time": "x", "price": 100.0, "price_time": "2026-12-19T10:00:00+00:00"})
            self.rec.label_outcomes(lambda s: bars, wann)
        row = self.rec.read(self.rec._file("outcomes", when=wann))[0]
        self.assertEqual((row["id"], row["days"], row["return_pct"]), ("KO-1", 1, 10.0))


if __name__ == "__main__":
    unittest.main()
