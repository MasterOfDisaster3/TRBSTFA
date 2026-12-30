"""Lernkreis: beobachten, einordnen, aussortieren und in Sätzen sagen, was gelernt wurde."""

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from test_lab import synthetic

from trbstfa import lab, learn, lernen
from trbstfa.fees import FeeModel
from trbstfa.journal import Journal
from trbstfa.levels import Planner
from trbstfa.models import Bar, Fill, MarketSnapshot, Mode, Side
from trbstfa.paper_runner import RepertoireBrain, run_lab
from trbstfa.regime import REGIMES, classify
from trbstfa.strategies import RULE, StrategySpec, candidate_grid

RSI = StrategySpec("rsi_reversion", (5, 20, 70))


def seen(trades, t, quarters, edge=1.0):
    return {"trades": trades, "laufend": 0, "netto_pct": edge, "vorsprung_pct": edge, "t": t, "quartale": quarters}


def flat(bars):
    return [Bar(b.time, 100.0, 100.0, 100.0, 100.0, b.volume) for b in bars]


class Verdicts(unittest.TestCase):
    def test_history_throws_out_what_lost_against_the_market(self):
        self.assertEqual(lernen.verdict(RSI, "aufwaerts", None)[0], "pausiert")
        stand, proof, n = lernen.verdict(StrategySpec("rsi_reversion", (2, 10, 50)), "volatil", None)
        self.assertEqual((stand, n), ("erprobung", 4026))
        self.assertIn("4\u202f026 Trades seit 2003, +0,02 % je Trade gegen den Markt", proof)
        self.assertIn("Schnitt des Bausteins", lernen.verdict(StrategySpec("rsi_reversion", (3, 11, 52)), "aufwaerts", None)[1])

    def test_new_kind_of_rule_gets_its_chance(self):
        self.assertEqual(lernen.verdict(StrategySpec(RULE, ("{}",)), "aufwaerts", None)[0], "erprobung")

    def test_own_observation_wins_once_it_is_enough(self):
        def stand(*a):
            return lernen.verdict(RSI, "aufwaerts", seen(*a))[0]
        self.assertEqual(stand(500, 6.0, 8), "bewaehrt")
        self.assertEqual(stand(500, 3.0, 8), "pausiert")    # könnte Glück sein, es gilt weiter das Vorwissen
        self.assertEqual(stand(50, 12.0, 8), "pausiert")
        self.assertEqual(lernen.verdict(StrategySpec("rsi_reversion", (2, 10, 50)), "volatil", seen(500, -2.5, 4, -1.0))[0], "pausiert")

    def test_few_quarters_prove_nothing(self):
        rows = [("2026-12-21", 2.0, 1.5, False)] * 400
        self.assertIsNone(lernen.summary(rows)["t"])
        rows = [(f"202{y}-0{m}-05", 1.0, 1.0 + (m + y) % 3 * 0.1, False) for y in (4, 5) for m in (1, 4, 7) for _ in range(50)]
        self.assertGreater(lernen.summary(rows)["t"], 5)


class Observation(unittest.TestCase):
    def setUp(self):
        self.bars = synthetic(1300, 4)

    def test_same_trades_as_the_bot_and_open_ones_count(self):
        planner, regimes = Planner.of(self.bars, 0.08), classify([b.close for b in self.bars])
        since = self.bars[600].time.date().isoformat()
        trades = lernen.shadow_trades(RSI, planner, regimes, since)
        self.assertTrue(trades)
        self.assertTrue(all(day > since for _, day, *_ in trades))
        for regime in REGIMES:
            signal = [s if r == regime and i >= 600 else 0 for i, (s, r) in enumerate(zip(planner.signal(RSI), regimes))]
            _, fills = planner.positions(signal)
            self.assertEqual({t[2] for t in trades if t[0] == regime and not t[5]}, set(fills))
        entry = next(t for t in range(620, 1299) if (r := planner._trade(t)) and 2 < r[0] - t < 200)
        with mock.patch.object(planner, "signal", lambda spec: [int(i == entry) for i in range(len(self.bars))]):
            regimes[entry] = regimes[entry] or "volatil"
            self.assertFalse(lernen.shadow_trades(RSI, planner, regimes, since)[0][5])
        cut = Planner.of(self.bars[:planner._trade(entry)[0]], 0.08)
        with mock.patch.object(cut, "signal", lambda spec: [int(i == entry) for i in range(len(cut.bars))]):
            found = lernen.shadow_trades(RSI, cut, regimes, since)[0]
        self.assertTrue(found[5])
        self.assertAlmostEqual(found[3], (cut.bars[-1].close / cut.bars[entry + 1].close - 1) * 100 - lernen.COST_PCT)

    def test_edge_is_measured_against_the_market(self):
        start = self.bars[400].time.date().isoformat()
        same = lernen.observe({"A": self.bars}, self.bars, {RSI: start}, 0.08)
        calm = lernen.observe({"A": self.bars}, flat(self.bars), {RSI: start}, 0.08)
        for key, row in calm.items():
            self.assertAlmostEqual(row["vorsprung_pct"], row["netto_pct"], delta=0.02)
            self.assertNotEqual(same[key]["vorsprung_pct"], None)


class LabTests(unittest.TestCase):
    def test_lab_drops_refuted_strategies(self):
        closes = [b.close for b in synthetic(1300, 6)]
        with mock.patch.object(lab, "MIN_TEST_TRADES", 1), mock.patch.object(lab, "MIN_TRAIN_TRADES", 3):
            first = lab.update_repertoire({}, lab.research_symbol("A", closes, FeeModel()))
            self.assertTrue(first["A"])
            report = lab.research_symbol("A", closes, FeeModel(), first["A"], reject=lambda spec, regime: "schlechter als der Markt, Beleg")
        self.assertTrue(all(o.evaluation is None for o in report.outcomes))
        self.assertIn("schlechter als der Markt, Beleg", " ".join(o.note for o in report.outcomes))
        after = lab.update_repertoire(first, report)
        self.assertFalse(after["A"])
        self.assertNotIn("keine", {h["action"] for h in after["_history"]})

    def test_paused_strategy_does_not_buy(self):
        bars = synthetic(1300, 4)
        regimes, signal = classify([b.close for b in bars]), RSI.on(bars)
        for t in range(400, 1300):
            if signal[t] == 1 and signal[t - 1] == 0 and regimes[t]:
                entry = {"family": RSI.family, "params": list(RSI.params)}
                shot = MarketSnapshot("A", "USD", bars[t].close, {"1d": bars[:t + 1]})
                if RepertoireBrain({"A": {regimes[t]: entry}}, {}).propose(shot, Mode.SINGLE_STOCK):
                    break
        paused = RepertoireBrain({"A": {regimes[t]: {**entry, "stand": "pausiert"}}}, {})
        self.assertIsNone(paused.propose(shot, Mode.SINGLE_STOCK))
        self.assertEqual(paused.last_why["A"], "pausiert")


class Circle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name) / "state"
        self.state.mkdir()
        self.data = {"AAA": synthetic(1300, 2), "BBB": synthetic(1300, 3), "SPY": synthetic(1300, 6)}
        start = self.data["SPY"][-300].time.date().isoformat()
        old = {"family": "rsi_reversion", "params": [5, 20, 70], "since": "2026-12-20", "generation": 1,
               "test": {"net_return_pct": 1.0, "sharpe": 0.5}, "test_buy_hold": {"sharpe": 0.1}, "train": {}}
        (self.state / "runner.json").write_text(json.dumps({"start_date": start, "closed": [
            {"symbol": "AAA", "day": "2026-12-22", "pnl": 5.0, "cost": 500, "regime": "aufwaerts", "strategy": RSI.label()}]}))
        (self.state / "repertoire.json").write_text(json.dumps({"AAA": {"aufwaerts": old}}))

    def lab(self, **more):
        run_lab(self.state, ["AAA", "BBB", "SPY"], fetch=lambda s: self.data[s], **more)
        return {n: json.loads((self.state / f"{n}.json").read_text()) for n in ("lernbuch", "learnings", "repertoire")}

    def test_full_run_observes_sorts_out_and_tells(self):
        out = self.lab()
        self.assertGreater(len(out["lernbuch"]["beobachtet"]), 50)
        self.assertNotEqual(out["repertoire"]["AAA"].get("aufwaerts", {}).get("params"), [5, 20, 70])
        for entries in (out["repertoire"].get(s, {}) for s in self.data):
            for e in entries.values():
                self.assertIn(e["stand"], ("erprobung", "bewaehrt"))
                self.assertEqual(set(e["beobachtet"]), {"trades", "netto_pct", "vorsprung_pct", "seit"})
        rows = learn.gelernt(self.state)
        self.assertEqual({frozenset(r) for r in rows}, {frozenset(("id", "zeit", "art", "text", "beleg", "anzahl", "sicher", "folge", "symbole", "von", "strategie"))})
        texts = " ".join(r["text"] for r in rows)
        self.assertIn("Von 228 geprüften Kombinationen aus Strategie und Marktlage war keine nachweislich besser als der Markt, 140 waren", texts)
        self.assertIn("Rücksetzer 5/20/70 ist aussortiert (im Aufwärtstrend).", texts)
        self.assertEqual([r["zeit"] for r in rows], sorted((r["zeit"] for r in rows), reverse=True))
        self.assertEqual(len({r["id"] for r in rows}), len(rows))

    def test_every_trade_is_reviewed_once_a_day_once(self):
        self.assertEqual(len(self.lab()["learnings"][0]["facts"]["closed_trades"]), 1)
        self.assertEqual(len(self.lab()["learnings"]), 1)  # gleicher Tag, nichts Neues
        self.assertEqual(len(self.lab(clear_pending=False)["learnings"]), 1)
        rows = json.loads((self.state / "learnings.json").read_text())
        rows[0]["time"] = "2026-12-22T21:15:00+00:00"
        (self.state / "learnings.json").write_text(json.dumps(rows))
        later = self.lab()["learnings"]
        self.assertEqual((len(later), later[1]["facts"]["closed_trades"]), (2, []))

    def test_model_ideas_keep_being_watched(self):
        class Ideas:
            def _complete(self, system, user):
                return json.dumps({"comment": "x", "ideas": [{"family": "rsi_reversion", "params": [3, 12, 65], "why": "y"}]})
        book = self.lab(brain=Ideas())["lernbuch"]
        self.assertIn("rsi_reversion(3, 12, 65)", book["ideen"])
        self.assertEqual(self.lab()["lernbuch"]["ideen"].keys(), book["ideen"].keys())

    def test_nothing_learned_without_data(self):
        self.assertEqual(learn.gelernt(self.state / "leer"), [])


class Sentences(unittest.TestCase):
    def test_trades_are_compared_with_the_market(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            bought = datetime(2026, 12, 18, 21, tzinfo=timezone.utc)
            journal = Journal(state / "journal.sqlite")
            journal.record_fill(Fill(bought, "AAA", Side.BUY, 5, 100.0, "USD", 1.0, 0.9, "aufwaerts: x"))
            journal.record_fill(Fill(bought + timedelta(days=3), "AAA", Side.SELL, 5, 102.0, "USD", 1.0, 0.9, "x"))
            (state / "runner.json").write_text(json.dumps({"closed": [{"symbol": "AAA", "day": "2026-12-21", "pnl": 8.0, "cost": 501.0}]}))
            trades = learn.finished_trades(state, {"2026-12-18": 100.0, "2026-12-21": 103.0})
            self.assertEqual((trades[0]["netto_pct"], trades[0]["markt_pct"], trades[0]["gebuehren"]), (1.6, 3.0, 2.0))
            (state / "lernbuch.json").write_text(json.dumps({"trades": trades}))
            texts = [r["text"] for r in learn.gelernt(state)]
        self.assertIn("AAA brachte +1,60 %, der S&P 500 in denselben Tagen +3,00 %: schlechter als der Markt.", texts)
        self.assertIn("Gebühren kosteten 2,00 von 10,00 Dollar Handelsgewinn.", texts)


if __name__ == "__main__":
    unittest.main()
