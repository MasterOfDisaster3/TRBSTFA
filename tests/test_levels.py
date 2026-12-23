import json
import math
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from trbstfa.backtest import run
from trbstfa.fees import FeeModel
from trbstfa.levels import Planner, plan_trade
from trbstfa.models import Bar, MarketSnapshot, Mode, Proposal, Side
from trbstfa.paper_runner import RepertoireBrain, run_paper_step
from trbstfa.risk import AccountState, RiskConfig, RiskManager
from trbstfa.strategies import StrategySpec


def chart(top):
    """20 ruhige Tage bei 100, davor ein Zwischenhoch bei top."""
    highs = [100.0] * 10 + [top] + [100.0] * 20
    return highs, [98.0] * len(highs)


class PlanTests(unittest.TestCase):
    def test_stop_and_target_from_chart(self):
        plan = plan_trade(*chart(110), 100)
        self.assertAlmostEqual(plan.stop, 97.51)
        self.assertEqual((plan.target, plan.refusal), (110, None))
        self.assertAlmostEqual(plan.ratio, 10 / 2.49)

    def test_apple_case_is_refused(self):
        """Kauf vom 21.12.: bis zum Widerstand war nur ein Bruchteil des möglichen Verlusts drin."""
        self.assertEqual(plan_trade(*chart(103), 100).refusal, "ziel_zu_nah")

    def test_no_resistance_uses_double_risk(self):
        plan = plan_trade(*chart(100), 100)
        self.assertAlmostEqual(plan.target - 100, 2 * (100 - plan.stop))
        self.assertIsNone(plan.refusal)

    def test_stop_too_far_or_missing(self):
        self.assertEqual(plan_trade(*chart(110), 100, 0.02).refusal, "stop_zu_weit")
        self.assertIsNone(plan_trade(*chart(110), 97.6))

    def test_backtest_sells_at_target_stop_or_gap(self):
        highs, lows = chart(110)
        for next_open, next_high, next_low, expected in ((101, 111, 100, 110), (101, 102, 97, 97.51), (95, 96, 94, 95),
                                                         (112, 113, 111, 112), (101, 111, 97, 97.51)):
            closes = [100.0] * len(highs) + [100.0, 101.0, 101.0, 101.0]
            opens = [100.0] * (len(highs) + 1) + [next_open, 101, 101]
            h, l = highs + [100, next_high, 101, 101], lows + [99, next_low, 101, 101]
            signal = [0] * (len(highs) - 1) + [1] * 5
            pos, fills = Planner(closes, h, l, opens=opens).positions(signal)
            self.assertEqual({k: round(v, 2) for k, v in fills.items()}, {len(highs) + 1: expected})
            self.assertEqual(sum(pos), 1)
            free = FeeModel(spread_bps=0, slippage_bps=0, tiered_per_share=0, tiered_min=0)
            result = run(closes, pos, 1, len(closes), free, capital=1000, fractional=True, fills=fills)
            self.assertAlmostEqual(result.net_return_pct, expected - 100, places=2)

    def test_open_trade_at_end_of_data_stays_open(self):
        highs, lows = chart(110)
        pos, fills = Planner([100.0] * 33, highs + [100, 101], lows + [99, 99]).positions([0] * 30 + [1] * 3)
        self.assertEqual((pos[30:], fills), ([1, 1, 1], {}))


class RuleTests(unittest.TestCase):
    def test_risk_manager_enforces_ratio_for_every_source(self):
        rm = RiskManager(RiskConfig(), FeeModel())
        account = AccountState(10_000, 10_000, {}, 10_000)
        buy = lambda target: rm.evaluate(Proposal("A", Side.BUY, 0.9, 100, 95, target, "KI"), account)
        self.assertTrue(buy(110.5).approved)
        self.assertIn("nötig sind 2:1", buy(109).reason)

    def test_costs_can_push_trade_below_limit(self):
        rm = RiskManager(RiskConfig(min_reward_to_cost_ratio=0), FeeModel())
        d = rm.evaluate(Proposal("A", Side.BUY, 0.9, 100, 99, 102, "KI"), AccountState(1_500, 1_500, {}, 1_500))
        self.assertIn("Nach Gebühren", d.reason)

    def test_label_round_trip(self):
        for spec in (StrategySpec("rsi_reversion", (5, 20, 70)), StrategySpec("sma_cross", (20, 50))):
            self.assertEqual(StrategySpec.parse(spec.label()), spec)
        self.assertEqual([StrategySpec.parse(x) for x in ("IPO-Regeln", None, "")], [None] * 3)


class HoldTests(unittest.TestCase):
    def brain(self, opened, repertoire=("rsi_reversion", [2, 1, 2])):
        closes = [100 * 1.002 ** i for i in range(320)]
        start = datetime(2025, 1, 1, tzinfo=timezone.utc)
        bars = [Bar(start + timedelta(days=i), c, c, c, c, 1) for i, c in enumerate(closes)]
        entry = {"family": repertoire[0], "params": repertoire[1]}  # verkauft hier sofort
        brain = RepertoireBrain({"A": {r: entry for r in ("aufwaerts", "seitwaerts", "abwaerts", "volatil")}}, {"A": 5})
        brain.opened = {"A": opened}
        return brain, brain.propose(MarketSnapshot("A", "USD", closes[-1], {"1d": bars}, time=bars[-1].time), Mode.SINGLE_STOCK)

    def test_planned_position_ignores_strategy_signal(self):
        brain, proposal = self.brain({"ratio": 2.4, "regime": "aufwaerts", "strategy": "sma_cross(20, 50)"})
        self.assertEqual((proposal, brain.last_why["A"]), (None, "plan_laeuft"))

    def test_old_position_keeps_rule_of_its_purchase(self):
        """Fall AAPL: Das Labor hat die Strategie gewechselt, während die Aktie gehalten wurde."""
        brain, proposal = self.brain({"regime": "aufwaerts", "strategy": "sma_cross(20, 50)"})
        self.assertEqual((proposal, brain.last_strategy["A"]), (None, "sma_cross(20, 50)"))
        self.assertEqual(self.brain({})[1].side, Side.SELL)  # ohne bekannte Kaufstrategie gilt die aktuelle

    def test_whole_run_buys_with_fixed_stop_and_target(self):
        """Ein nachgezogener Stop würde den Trade vor dem Ziel beenden."""
        start = datetime(2025, 1, 1, 14, 30, tzinfo=timezone.utc)
        closes = [100 + 0.1 * i + 0.8 * math.sin(i / 12) for i in range(400)]
        closes.append(closes[-1] * 0.985)
        bars = [Bar(start + timedelta(days=i), a, max(a, c) + 2.5, min(a, c) - 2.5, c, 1000)
                for i, (a, c) in enumerate(zip(closes[:1] + closes, closes))]
        rule = {"family": "rsi_reversion", "params": [5, 20, 70]}
        with tempfile.TemporaryDirectory() as folder:
            state = Path(folder)
            (state / "repertoire.json").write_text(json.dumps({"A": {r: rule for r in ("aufwaerts", "seitwaerts", "abwaerts", "volatil")}}))
            run_paper_step(state, ["A"], fetch=lambda s: bars)
            bought = json.loads((state / "broker.json").read_text())["positions"]["A"]
            deal = json.loads((state / "runner.json").read_text())["open"]["A"]
        self.assertIsNone(bought.get("trail_pct"))
        self.assertAlmostEqual(bought["stop_loss"], min(b.low for b in bars[-10:]) * 0.995, places=3)
        self.assertGreater(bought["take_profit"], bought["avg_price"])
        self.assertGreater(deal["ratio"], 1.9)


if __name__ == "__main__":
    unittest.main()
