import json
import math
import random
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from trbstfa.fees import FeeModel
from trbstfa.lab import mutate, research_symbol, update_repertoire
from trbstfa.models import Bar
from trbstfa.paper_runner import run_lab, run_paper_step
from trbstfa.regime import REGIMES, classify
from trbstfa.strategies import StrategySpec, candidate_grid, sma_cross


def synthetic(n=1300, seed=1):
    random.seed(seed)
    price, out = 100.0, []
    start = datetime(2021, 1, 4, tzinfo=timezone.utc)
    for i in range(n):
        drift = 0.0008 * math.sin(i / 120)  # wechselnde Marktlagen
        price *= math.exp(drift + random.gauss(0, 0.015 if (i // 200) % 3 else 0.03))
        out.append(Bar(start + timedelta(days=i), price, price * 1.01, price * 0.99, price, 1e6))
    return out


class StrategyTests(unittest.TestCase):
    def test_signals_have_no_lookahead(self):
        closes = [b.close for b in synthetic(400)]
        full = sma_cross(10, 30)(closes)
        partial = sma_cross(10, 30)(closes[:300])
        self.assertEqual(full[:300], partial)

    def test_grid_and_mutation(self):
        self.assertGreater(len(candidate_grid()), 50)
        for v in mutate(StrategySpec("sma_cross", (10, 50))):
            self.assertLess(v.params[0], v.params[1])


class RegimeTests(unittest.TestCase):
    def test_regimes_are_causal_and_known(self):
        closes = [b.close for b in synthetic(800)]
        full, part = classify(closes), classify(closes[:600])
        self.assertEqual(full[:600], part)
        self.assertTrue(set(r for r in full if r) <= set(REGIMES))


class LabTests(unittest.TestCase):
    def test_research_builds_repertoire_and_history(self):
        closes = [b.close for b in synthetic()]
        report = research_symbol("TEST", closes, FeeModel())
        self.assertEqual({o.regime for o in report.outcomes}, set(REGIMES))
        for o in report.outcomes:
            if o.evaluation:
                self.assertTrue(o.evaluation.passes)
        rep = update_repertoire({}, report)
        self.assertIn("_history", rep)
        # zweiter Lauf mit bestehendem Repertoire: nichts wird ohne Grund ersetzt
        report2 = research_symbol("TEST", closes, FeeModel(), rep.get("TEST", {}))
        for o in report2.outcomes:
            if o.regime in rep.get("TEST", {}):
                self.assertEqual(o.action, "behalten")

    def test_paper_loss_discards_strategy(self):
        closes = [b.close for b in synthetic()]
        rep = update_repertoire({}, research_symbol("TEST", closes, FeeModel()))
        kept = [r for r in REGIMES if r in rep.get("TEST", {})]
        if not kept:
            self.skipTest("Synthetische Daten ergaben kein Repertoire")
        regime = kept[0]
        stats = {regime: {"return_pct": -10.0}}
        report = research_symbol("TEST", closes, FeeModel(), rep["TEST"], stats)
        outcome = next(o for o in report.outcomes if o.regime == regime)
        self.assertNotEqual(outcome.action, "behalten")


class RunnerTests(unittest.TestCase):
    def test_lab_and_paper_steps_persist_state(self):
        data = {"AAA": synthetic(1300, 2), "BBB": synthetic(1300, 3), "EURUSD=X": synthetic(10, 4)}

        def fetch(symbol, cut=None):
            return data[symbol]

        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            text = run_lab(state, ["AAA", "BBB"], fetch=fetch)
            self.assertIn("Laborbericht", text)
            # Paper-Handel Tag für Tag über die letzten 60 Kerzen
            full = dict(data)
            for cut in range(1240, 1300):
                data = {k: (v[:cut + 1] if k != "EURUSD=X" else v) for k, v in full.items()}
                run_paper_step(state, ["AAA", "BBB"], fetch=fetch)
            runner = json.loads((state / "runner.json").read_text())
            self.assertEqual(len(runner["equity_curve"]), 60)
            self.assertTrue((state / "journal.sqlite").exists())
            # derselbe Tag wird nicht doppelt verarbeitet
            before = (state / "broker.json").read_text()
            run_paper_step(state, ["AAA", "BBB"], fetch=fetch)
            self.assertEqual(json.loads(before)["cash"], json.loads((state / "broker.json").read_text())["cash"])


if __name__ == "__main__":
    unittest.main()


class StudyTests(unittest.TestCase):
    def test_study_report_sections(self):
        from trbstfa.study import run_study
        data = {"AAA": [b.close for b in synthetic(1100, 5)], "BBB": [b.close for b in synthetic(1100, 6)]}
        text = run_study(data)
        for heading in ("## 1.", "## 2.", "## 3.", "## 4.", "## 5."):
            self.assertIn(heading, text)


class PineTests(unittest.TestCase):
    def test_pine_export(self):
        from trbstfa.pine import to_pine
        text = to_pine("AAPL", {"aufwaerts": {"family": "trend_rsi", "params": [2, 10, 50, 200]},
                                "seitwaerts": {"family": "sma_cross", "params": [5, 50]}})
        self.assertIn("//@version=5", text)
        self.assertIn('regime == "aufwaerts"', text)
        self.assertIn("ta.rsi(close, 2)", text)


class DashboardTests(unittest.TestCase):
    def test_dashboard_renders_self_contained(self):
        from trbstfa.dashboard import build_dashboard
        data = {"AAA": synthetic(1300, 2), "SPY": synthetic(1300, 3), "EURUSD=X": synthetic(10, 4)}
        fetch = lambda s: data[s]
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            run_lab(state, ["AAA", "SPY"], fetch=fetch)
            run_paper_step(state, ["AAA", "SPY"], fetch=fetch)
            html = build_dashboard(state, ["AAA", "SPY"], fetch, state / "dash.html").read_text()
            self.assertIn("LightweightCharts", html)
            self.assertNotIn("__DATA__", html)
            self.assertNotIn("https://unpkg", html)
