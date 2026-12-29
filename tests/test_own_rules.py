"""Eigene Regeln der KI: vom Werkzeug über das Labor bis zum Bot, überall mit denselben Signalen."""

import json
import tempfile
import unittest
from unittest import mock

from test_assistant import home_in
from test_lab import synthetic

from trbstfa import explain, ideas, lab, pine, view
from trbstfa.assistant import forschung, present, versuchsbuch
from trbstfa.assistant.tools import EXAMPLE, Toolbox
from trbstfa.fees import FeeModel
from trbstfa.lab import mutate, research_symbol, update_repertoire
from trbstfa.levels import Planner
from trbstfa.models import MarketSnapshot, Mode
from trbstfa.paper_runner import RepertoireBrain, run_lab
from trbstfa.plan import next_actions
from trbstfa.regime import classify
from trbstfa.strategies import RULE, StrategySpec, readable


def rule(n=3, low=35, high=70, name="Geheimer Name"):
    rsi = {"groesse": "rsi", "n": n}
    near = {"links": {"groesse": "abstand_hoch_pct", "n": 20}, "vergleich": ">", "rechts": -15}
    return {"name": name, "einstieg": {"alle": [{"links": rsi, "vergleich": "<", "rechts": low}, near]},
            "ausstieg": {"links": rsi, "vergleich": ">", "rechts": high}}


class OwnRulesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home, self.bars = home_in(folder.name), synthetic(1300, 4)
        self.box = Toolbox(self.home, view.Bars(self.home.state, lambda s: self.bars))

    def call(self, name, **args):
        text, ok = self.box.call(name, args)
        return (json.loads(text) if ok else text), ok

    def test_label_leads_back_to_the_same_strategy_and_hides_the_name(self):
        spec = ideas.choose(rule=rule())
        self.assertEqual(spec, ideas.choose(rule=json.dumps(rule(name="Anders"))))
        self.assertEqual(StrategySpec.parse(spec.label()), spec)
        self.assertNotIn("Geheimer", spec.label())
        self.assertEqual(spec.title(), "Eigene Regel (RSI 3, Abstand zum Hoch der 20 Kerzen davor in %)")
        self.assertEqual({readable(spec.label()), present.strategy_name(spec.label()), present.strategy_name(spec.title())}, {spec.title()})
        self.assertEqual((readable("sma_cross(5, 20)"), StrategySpec.parse('regel({"einstieg": 1})'), StrategySpec.parse("regel(kaputt)")),
                         ("sma_cross(5, 20)", None, None))
        self.assertIn("Kaufsignal: Eigene Regel: RSI 3 liegt unter 35 und", explain.reason_text(f"aufwaerts: {spec.label()}"))
        self.assertIn("Verkaufssignal: RSI 3 liegt über 70", explain.reason_text(f"aufwaerts: {spec.label()} steigt aus"))
        self.assertEqual(mutate(spec), [])

    def test_a_rule_gives_the_signals_of_the_fixed_strategy(self):
        same = {"name": "x", "einstieg": {"links": {"groesse": "rsi", "n": 5}, "vergleich": "<", "rechts": 20},
                "ausstieg": {"links": {"groesse": "rsi", "n": 5}, "vergleich": ">", "rechts": 70}}
        fixed = StrategySpec("rsi_reversion", (5, 20, 70))
        own = ideas.choose(rule=same)
        self.assertEqual(own.on(self.bars), fixed.on(self.bars))
        self.assertEqual(Planner.of(self.bars).signal(own), Planner([b.close for b in self.bars]).signal(fixed))
        with self.assertRaises(ValueError):
            Planner([b.close for b in self.bars]).signal(own)

    def test_the_ai_tests_and_queues_its_own_rule(self):
        found, _ = self.call("regel_bausteine")
        self.assertEqual(found["beispiel"], EXAMPLE)
        self.assertIn("ichimoku", found["groessen"])
        first, ok = self.call("strategie_testen", regel=rule(), symbol="KO", vermutung="Test")
        self.assertTrue(ok, first)
        self.assertIn("Eine einzelne Aktie beweist nichts", first["achtung"])
        self.call("strategie_testen", regel=rule(name="egal"), symbol="KO", vermutung="dieselbe Regel zählt nicht doppelt")
        self.assertEqual(versuchsbuch.anzahl(self.home.versuche), 1)
        self.call("strategie_testen", baustein="sma_cross", parameter=[5, 20], symbol="KO", vermutung="Trend")
        self.assertEqual(versuchsbuch.anzahl(self.home.versuche), 2)
        with mock.patch.object(forschung, "STUDY_UNIVERSE", ["KO"]):
            self.assertEqual(self.call("strategie_vormerken", regel=rule(), warum="Test", trotzdem=True)[0]["vorgemerkt"], "Geheimer Name")
        self.assertEqual(len([z for z in self.call("lernprotokoll")[0]["warten_auf_den_start"] if "Geheimer Name" in z]), 1)
        for bad in ({"regel": rule()}, {"regel": {"name": "x"}}, {"regel": rule(), "baustein": "sma_cross", "parameter": [5, 20]}, {}):
            self.assertFalse(self.call("strategie_vormerken", warum="x", **bad)[1], bad)  # doppelt, unvollständig, beides, nichts
        self.assertEqual(present.tool_summary("strategie_testen", {"regel": rule()}), "Geheimer Name")

    def test_lab_adopts_it_and_the_bot_trades_it(self):
        spec = ideas.choose(rule=rule())
        ideas.queue_idea(self.home.ideas, spec, "privater Grund", {"verluste_in_folge": 4, "verlust_pct": -7}, "Geheimer Name")
        with mock.patch.object(lab, "MIN_TEST_TRADES", 1), mock.patch.object(lab, "MIN_TRAIN_TRADES", 3):  # kurze Testreihe
            run_lab(self.home.state, ["AAA"], fetch=lambda s: self.bars, luck=mock.Mock(**{"grund.return_value": None, "bereit.return_value": False}))
        repertoire = json.loads((self.home.state / "repertoire.json").read_text())
        regime, entry = next((r, e) for r, e in repertoire["AAA"].items() if e["family"] == RULE)
        self.assertEqual((StrategySpec.of(entry), entry["widerlegt_wenn"]), (spec, {"verluste_in_folge": 4, "verlust_pct": -7.0}))
        self.assertEqual(ideas.chat_ideas(self.home.ideas)[0]["result"]["uebernommen_fuer"], [f"AAA {regime}"])
        for path in self.home.state.rglob("*"):  # state ist öffentlich
            if path.is_file():
                self.assertNotRegex(path.read_text(errors="replace"), "Geheimer Name|privater Grund", path)

        regimes, signal = classify([b.close for b in self.bars]), spec.on(self.bars)
        days = [t for t in range(400, 1300) if regimes[t] == regime and signal[t] == 1 and signal[t - 1] == 0]
        brain, bought = RepertoireBrain(repertoire, {}), None
        for t in days:
            shown = self.bars[:t + 1]
            bought = brain.propose(MarketSnapshot("AAA", "USD", shown[-1].close, {"1d": shown}), Mode.SINGLE_STOCK)
            self.assertEqual(brain.last_signal["AAA"], 1)
            if bought:
                break
        self.assertEqual(bought.reasoning, f"{regime}: {spec.label()}")
        self.assertGreaterEqual((bought.take_profit - bought.entry_price) / (bought.entry_price - bought.stop_loss), 1.99)

        rows = next_actions(self.home.state, "AAA", self.bars[:t + 1])
        self.assertTrue(all("{" not in json.dumps([r["strategy"], r["reason"]], ensure_ascii=False) for r in rows))
        shown = next(s for s in view.strategies(self.home.state) if s.family == RULE)
        self.assertEqual((shown.label, shown.source), (spec.title(), "Sprachmodell"))
        self.assertIn("nicht nach Pine", pine.to_pine("AAA", repertoire["AAA"]))

    def test_a_lucky_rule_without_the_check_on_earlier_years_stays_out(self):
        with mock.patch.object(lab, "robust_ok", lambda windows: False):
            rep = update_repertoire({}, research_symbol("AAA", [b.close for b in self.bars], FeeModel(), extra=[ideas.choose(rule=rule())],
                                                        planner=Planner.of(self.bars, 0.08)))
        self.assertNotIn(RULE, [e["family"] for e in rep["AAA"].values()])


if __name__ == "__main__":
    unittest.main()
