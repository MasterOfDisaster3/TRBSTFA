import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from test_lab import synthetic

from trbstfa.models import Bar
from trbstfa.paper_runner import run_paper_step
from trbstfa.record import Recorder, RecordingBrain, indicators


def daily(closes, start=datetime(2026, 1, 1, 14, 30, tzinfo=timezone.utc)):
    return [Bar(start + timedelta(days=i), c, c + 1, c - 1, c, 100) for i, c in enumerate(closes)]


class RecordTests(unittest.TestCase):
    def test_refuses_public_state_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                Recorder(Path(tmp) / "training", Path(tmp))

    def test_indicators_known_values(self):
        bars = daily([100 + i for i in range(300)])
        ind = indicators(bars)
        self.assertEqual(ind["rsi14"], 100.0)
        self.assertAlmostEqual(ind["ret_1d_pct"], (399 / 398 - 1) * 100, places=3)
        self.assertAlmostEqual(ind["fib_retracement60"], 1 / 61, places=4)  # Hoch 400, Tief 339, Kurs 399
        self.assertEqual((ind["fib_swing60"], ind["ichimoku_cloud"]), ("auf", "ueber"))
        self.assertIsNone(indicators(bars[:30])["dist_sma200_pct"])

    def test_provisional_bar_does_not_distort_range_and_volume(self):
        bars = daily([100.0] * 60)
        live = bars + [Bar(bars[-1].time + timedelta(days=1), 100, 100, 100, 100, 0)]
        ind = indicators(live, provisional=True)
        self.assertEqual((ind["atr14_pct"], ind["volume_ratio20"]), (2.0, 1.0))

    def test_bars_are_appended_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec, bars = Recorder(Path(tmp)), daily([1, 2, 3])
            self.assertEqual([rec.bars("1d", "A", bars[:2]), rec.bars("1d", "A", bars), rec.bars("1d", "A", bars)], [2, 1, 0])
            self.assertEqual(len(rec.read(Path(tmp) / "bars-1d.jsonl")), 3)

    def test_outcomes_only_when_known_once_and_split_safe(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec = Recorder(Path(tmp))
            bars = daily([100, 100, 110, 120, 130, 140, 150])
            rec.write("decisions", {"id": "x", "symbol": "A", "price": 200.0, "price_time": bars[1].time.isoformat(),
                                    "prev_day": "2026-01-01", "prev_close": 200.0})  # danach Split 2:1
            self.assertEqual(rec.label_outcomes(lambda s: bars[:3]), 1)
            self.assertEqual(rec.label_outcomes(lambda s: bars), 1)
            self.assertEqual(rec.label_outcomes(lambda s: bars), 0)
            rows = [r for p in Path(tmp).glob("outcomes-*") for r in rec.read(p)]
            self.assertEqual([(r["days"], r["return_pct"], r["max_down_pct"]) for r in rows], [(1, 10.0, 9.0), (5, 50.0, 9.0)])

    def test_lab_logs_every_trial_and_changes_no_result(self):
        from trbstfa.paper_runner import run_lab
        data = {"AAA": synthetic(1300, 2), "BBB": synthetic(1300, 5)}
        with tempfile.TemporaryDirectory() as tmp:
            rec = Recorder(Path(tmp) / "data")
            run_lab(Path(tmp) / "a", list(data), fetch=lambda s: data[s], recorder=rec)
            run_lab(Path(tmp) / "b", list(data), fetch=lambda s: data[s])
            strategies = [[(s, r, e["family"], e["params"]) for s, v in json.loads((Path(tmp) / x / "repertoire.json").read_text()).items()
                           if s != "_history" for r, e in v.items()] for x in "ab"]
            self.assertEqual(*strategies)
            rows = [r for p in rec.dir.glob("trials-*") for r in rec.read(p)]
            self.assertGreater(len(rows), 100)
            self.assertTrue(any(not r["passes"] for r in rows))
            self.assertEqual(len({r["run"] for r in rows}), 1)
            self.assertLess(rows[0]["range"][0], rows[0]["range"][1])
            self.assertIn("sharpe", rows[0]["test"])
            for s, regime, family, params in strategies[0]:
                self.assertTrue(any(r["chosen"] and (r["symbol"], r["regime"], r["family"], r["params"]) == (s, regime, family, params)
                                    for r in rows))

    def test_splits_and_dividends_once(self):
        from trbstfa.data import parse_events
        ev = parse_events({"events": {"dividends": {"1": {"amount": 0.5, "date": 1735828200}},
                                      "splits": {"2": {"date": 1718026200, "numerator": 10, "denominator": 1}}}})
        self.assertEqual([e["type"] for e in ev], ["split", "dividende"])
        self.assertEqual(parse_events({}), [])
        with tempfile.TemporaryDirectory() as tmp:
            rec = Recorder(Path(tmp))
            self.assertEqual([rec.events("A", ev), rec.events("A", ev), rec.events("B", ev)], [2, 0, 2])

    def test_model_calls_are_logged_with_raw_answer(self):
        class Model:
            model = "m"
            def _complete(self, system, user):
                if user == "kaputt":
                    raise RuntimeError("aus")
                return "kein json"
        with tempfile.TemporaryDirectory() as tmp:
            brain = RecordingBrain(Model(), Recorder(Path(tmp)))
            self.assertEqual(brain._complete("sys", "frage"), "kein json")
            with self.assertRaises(RuntimeError):
                brain._complete("sys", "kaputt")
            rows = [r for p in Path(tmp).glob("llm-*") for r in Recorder.read(p)]
            self.assertEqual([(r["answer"], r["error"]) for r in rows], [("kein json", None), (None, "aus")])
            self.assertEqual(len(Recorder.read(Path(tmp) / "prompts.jsonl")), 1)

    def test_decisions_recorded_even_without_trade(self):
        data = {"AAA": synthetic(1300, 2), "EURUSD=X": synthetic(10, 4)}
        now = data["AAA"][-1].time + timedelta(hours=15)
        px = data["AAA"][-1].close * 1.001
        live = lambda s: [Bar(now, px, px, px, px, 1)]
        feed = [{"id": "1", "title": "alt", "time": "", "link": ""}]
        with tempfile.TemporaryDirectory() as tmp:
            state, rec = Path(tmp) / "state", Recorder(Path(tmp) / "data")
            step = lambda **kw: run_paper_step(state, ["AAA"], fetch=lambda s: data[s], live_price=live,
                                               news_fetch=lambda s: list(feed), recorder=rec, **kw)
            step()
            step()  # gleicher Kursstand: keine doppelte Zeile
            step(decide=False)
            feed.insert(0, {"id": "2", "title": "AAA agrees to acquire BBB", "time": "", "link": ""})
            step(decide=False)
            rows = [r for p in rec.dir.glob("decisions-*") for r in rec.read(p)]
            self.assertEqual(len(rows), 1)
            self.assertEqual((rows[0]["why"], rows[0]["signal"], rows[0]["fills"]), ("keine_strategie", 0, []))
            self.assertIn("rsi14", rows[0]["indicators"])
            news = [r for p in rec.dir.glob("news-*") for r in rec.read(p)]
            self.assertEqual(news[0]["items"][0]["title"], "AAA agrees to acquire BBB")

    def test_buy_is_recorded_and_broken_recorder_does_not_stop_trading(self):
        bars = synthetic(1300, 2)
        top = max(b.high for b in bars[-130:])  # neues Hoch nach ruhigen Tagen: kein Widerstand, Stop nah genug
        quiet = [top * (1 - 0.0005 * i) for i in range(1, 13)]  # leicht fallend, damit erst der letzte Kurs das Signal auslöst
        bars += [Bar(bars[-1].time + timedelta(days=i), c, c, c * 0.98, c, 1) for i, c in enumerate(quiet, 1)]
        data = {"AAA": bars, "EURUSD=X": synthetic(10, 4)}
        rep = {"AAA": {r: {"family": "sma_cross", "params": [2, 3], "test": {"net_return_pct": 1, "sharpe": 1}}
                       for r in ("aufwaerts", "abwaerts", "seitwaerts", "volatil")}}

        class Broken(Recorder):
            def decision(self, row):
                raise OSError("Platte voll")

        for cls in (Recorder, Broken):
            with tempfile.TemporaryDirectory() as tmp:
                state, rec = Path(tmp) / "state", cls(Path(tmp) / "data")
                state.mkdir()
                (state / "repertoire.json").write_text(json.dumps(rep))
                now = data["AAA"][-1].time + timedelta(hours=15)
                px = top * 1.03
                report = run_paper_step(state, ["AAA"], fetch=lambda s: data[s], recorder=rec, risk_level=9,
                                        live_price=lambda s: [Bar(now, px, px, px, px, 1)])
                self.assertIn("Bisher 1 Transaktionen", report)
                if cls is Recorder:
                    row = [r for p in rec.dir.glob("decisions-*") for r in rec.read(p)][0]
                    self.assertEqual((row["signal"], row["action"], len(row["fills"]), row["before"]["qty"]), (1, "executed", 1, 0))


if __name__ == "__main__":
    unittest.main()
