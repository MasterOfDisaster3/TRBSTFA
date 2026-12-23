import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from trbstfa.assistant.home import Home
from trbstfa.assistant.thinker import _task
from trbstfa.record import Recorder
from trbstfa.world import briefing, open_orders, parse, step


class Model:
    model = "test"

    def __init__(self, event=0.9, severity=2.5, effect="leidet"):
        self.event, self.severity, self.effect, self.asked = event, severity, effect, []

    def ask(self, state, asked):
        self.asked.append(state)
        if "ereignis" in asked:
            return {"ereignis": self.event, "tragweite": self.severity}
        return {k: {"wahl": self.effect if k == "aktie1" else "nicht_betroffen", "p": {self.effect: 0.8}} for k in asked}


class WorldTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name) / "state"
        self.state.mkdir()
        (self.state / "repertoire.json").write_text(json.dumps({"KO": {}, "RHM.DE": {}, "_info": {}}))
        self.rec = Recorder(Path(tmp.name) / "data" / "training", self.state)
        self.now = datetime.now(timezone.utc)

    def item(self, title="Peace deal signed", minutes=7, id_="1"):
        return {"id": id_, "title": title, "source": "Reuters", "time": (self.now - timedelta(minutes=minutes)).isoformat()}

    def rows(self):
        return self.rec.read(self.rec._file("welt"))

    def test_important_event_reaches_thinker_once_with_affected_stock_and_delay(self):
        model = Model()
        run = lambda: step(self.state, self.rec, self.now, model, lambda: [self.item(), self.item(id_="2")])
        self.assertEqual((run(), run()), (1, 0))
        row = self.rows()[0]
        self.assertEqual((row["betroffen"], row["gesehen_nach_s"], row["entschieden_nach_s"]),
                         ({"RHM.DE": {"wirkung": "leidet", "p": 0.8}}, 420, 420))
        home = Home(self.state.parent / "config.toml", self.state)
        self.assertIn("Peace deal signed [Reuters]; Einschätzung: RHM.DE leidet", _task(home))
        self.assertEqual(open_orders(self.state, since=(self.now + timedelta(minutes=1)).isoformat()), [])

    def test_unimportant_old_or_failing_never_reach_thinker(self):
        for model, item in ((Model(event=0.2), self.item()), (Model(severity=0.5), self.item("b", id_="2")), (Model(), self.item("c", 300, "3"))):
            self.assertEqual(step(self.state, self.rec, self.now, model, lambda: [item]), 0)
        self.assertEqual(len(self.rows()), 2)

        def offline():
            raise OSError("kein Netz")
        self.assertEqual(step(self.state, self.rec, self.now, Model(), offline), 0)
        self.assertEqual(step(self.state, self.rec, self.now), 0)  # kein Modell eingestellt
        self.assertEqual((open_orders(self.state), briefing([])), ([], ""))

    def test_parse(self):
        xml = (b"<rss><channel><item><title>A b - Reuters</title><guid>g</guid><pubDate>Wed, 23 Dec 2026 10:00:00 GMT</pubDate>"
               b"<source url='x'>Reuters</source></item><item><title>ohne Datum</title></item></channel></rss>")
        self.assertEqual(parse(xml), [{"id": "g", "title": "A b", "source": "Reuters", "time": "2026-12-23T10:00:00+00:00"}])


if __name__ == "__main__":
    unittest.main()
