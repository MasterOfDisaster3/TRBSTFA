import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from trbstfa.brain import BrainError, RuleBasedBrain, parse_proposal
from trbstfa.broker import PaperBroker
from trbstfa.config import load_config
from trbstfa.engine import Engine
from trbstfa.fees import FeeModel
from trbstfa.journal import Journal
from trbstfa.models import Bar, Fill, MarketSnapshot, Mode, Proposal, Side
from trbstfa.risk import AccountState, RiskConfig, RiskManager
from trbstfa.tax_at import build_report

ROOT = Path(__file__).resolve().parents[1]


def account(equity=10_000.0, cash=10_000.0, positions=None, day_start=10_000.0):
    return AccountState(equity, cash, positions or {}, day_start)


class FeeTests(unittest.TestCase):
    def test_tiered_minimum(self):
        self.assertAlmostEqual(FeeModel().commission(10, 100), 0.35)

    def test_fixed_capped_at_one_percent(self):
        # 1 Aktie zu 50 USD: Mindestgebühr 1 USD > 1 % von 50 -> 0,50
        self.assertAlmostEqual(FeeModel(model="ibkr_fixed").commission(1, 50), 0.5)


class ParseTests(unittest.TestCase):
    def test_valid_buy(self):
        raw = 'Hier: {"action":"buy","confidence":0.8,"entry_price":100,"stop_loss":95,"take_profit":115,"reasoning":"x"}'
        p = parse_proposal(raw, "AAPL")
        self.assertEqual(p.side, Side.BUY)
        self.assertEqual(p.stop_loss, 95)

    def test_hold_returns_none(self):
        self.assertIsNone(parse_proposal('{"action":"hold"}', "AAPL"))

    def test_garbage_rejected(self):
        with self.assertRaises(BrainError):
            parse_proposal("kaufen!", "AAPL")
        with self.assertRaises(BrainError):
            parse_proposal('{"action":"buy","confidence":3,"entry_price":1}', "AAPL")


class RiskTests(unittest.TestCase):
    def setUp(self):
        self.risk = RiskManager(RiskConfig(), FeeModel())

    def proposal(self, **kw):
        base = dict(symbol="AAPL", side=Side.BUY, confidence=0.8, entry_price=100.0,
                    stop_loss=95.0, take_profit=115.0, reasoning="test")
        base.update(kw)
        return Proposal(**base)

    def test_approves_and_sizes_position(self):
        d = self.risk.evaluate(self.proposal(), account())
        self.assertTrue(d.approved, d.reason)
        self.assertEqual(d.order.quantity, 10)  # 10 % von 10.000 / 100

    def test_requires_stop_loss(self):
        self.assertFalse(self.risk.evaluate(self.proposal(stop_loss=None), account()).approved)

    def test_rejects_when_gain_does_not_cover_fees(self):
        d = self.risk.evaluate(self.proposal(take_profit=100.2), account())
        self.assertFalse(d.approved)
        self.assertIn("Kosten", d.reason)

    def test_daily_loss_limit(self):
        d = self.risk.evaluate(self.proposal(), account(equity=9_700, day_start=10_000))
        self.assertFalse(d.approved)

    def test_position_limit_per_symbol(self):
        # bereits 10 Stück zu 100 = 10 % des Depots -> kein Nachkauf
        d = self.risk.evaluate(self.proposal(), account(positions={"AAPL": 10}, cash=9_000))
        self.assertFalse(d.approved)
        self.assertIn("Positionsgrenze", d.reason)

    def test_low_confidence(self):
        self.assertFalse(self.risk.evaluate(self.proposal(confidence=0.3), account()).approved)

    def test_no_short_selling(self):
        self.assertFalse(self.risk.evaluate(self.proposal(side=Side.SELL), account()).approved)


class PaperBrokerTests(unittest.TestCase):
    def test_stop_loss_triggers(self):
        broker = PaperBroker(cash=10_000, fees=FeeModel(slippage_bps=0))
        broker.update_price("AAPL", 100)
        from trbstfa.models import Order
        broker.place_order(Order("AAPL", Side.BUY, 10, 100, 95, 120))
        fills = broker.update_price("AAPL", 94)
        self.assertEqual(len(fills), 1)
        self.assertEqual(fills[0].order_reason, "Stop-Loss")
        self.assertEqual(broker.open_positions(), {})


class EngineTests(unittest.TestCase):
    def test_trend_buy_is_executed_and_journaled(self):
        fees = FeeModel()
        broker = PaperBroker(cash=10_000, fees=fees)
        journal = Journal()
        engine = Engine(RuleBasedBrain(), RiskManager(RiskConfig(), fees), broker, journal, Mode.SINGLE_STOCK)
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        bars = [Bar(start + timedelta(days=i), 0, 0, 0, 100 + i, 0) for i in range(40)]
        result = engine.step(MarketSnapshot("AAPL", "USD", 139.0, {"1d": bars}))
        self.assertEqual(result.action, "executed", result.detail)
        self.assertEqual(len(journal.fills()), 1)


class TaxTests(unittest.TestCase):
    def test_moving_average_fx_and_fees_excluded(self):
        j = Journal()
        t = lambda m, d: datetime(2026, m, d, tzinfo=timezone.utc)
        # 10 Stück zu 100 USD (Kurs 0,90) und 10 Stück zu 120 USD (Kurs 0,90): Ø 99 EUR
        j.record_fill(Fill(t(1, 5), "AAPL", Side.BUY, 10, 100, "USD", 1.0, 0.90))
        j.record_fill(Fill(t(2, 5), "AAPL", Side.BUY, 10, 120, "USD", 1.0, 0.90))
        # 10 Stück zu 130 USD (Kurs 0,80) -> Erlös 1.040 EUR, Basis 990 EUR, Gewinn 50 EUR
        j.record_fill(Fill(t(3, 5), "AAPL", Side.SELL, 10, 130, "USD", 1.0, 0.80))
        # Verlusttrade
        j.record_fill(Fill(t(4, 5), "MSFT", Side.BUY, 5, 400, "USD", 1.0, 0.90))
        j.record_fill(Fill(t(5, 5), "MSFT", Side.SELL, 5, 380, "USD", 1.0, 0.90))
        j.record_dividend(t(6, 1), "AAPL", 10.0, 1.5, "USD", 0.90)

        r = build_report(j, 2026)
        self.assertAlmostEqual(r.kz994_gains, 50.0)
        self.assertAlmostEqual(r.kz892_losses, 90.0)
        self.assertAlmostEqual(r.kz863_dividends, 9.0)
        self.assertAlmostEqual(r.kz998_withholding, 1.35)
        self.assertAlmostEqual(round(r.fees_total_eur, 2), 4.40)  # 1 USD je Trade zum jeweiligen Kurs
        self.assertEqual(r.estimated_tax_eur, 0.0)  # Verlust überwiegt

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "r.csv"
            r.write_csv(out)
            self.assertIn("KZ 994", out.read_text(encoding="utf-8"))

    def test_prior_year_buys_count_for_basis(self):
        j = Journal()
        j.record_fill(Fill(datetime(2025, 6, 1, tzinfo=timezone.utc), "X", Side.BUY, 1, 100, "EUR", 0, 1.0))
        j.record_fill(Fill(datetime(2026, 6, 1, tzinfo=timezone.utc), "X", Side.SELL, 1, 150, "EUR", 0, 1.0))
        self.assertAlmostEqual(build_report(j, 2026).kz994_gains, 50.0)
        self.assertEqual(build_report(j, 2025).sales, [])


class ConfigTests(unittest.TestCase):
    def test_example_config_loads(self):
        cfg = load_config(ROOT / "config.example.toml")
        self.assertEqual(cfg.mode, Mode.PORTFOLIO)
        self.assertEqual(cfg.brain.provider, "anthropic")

    def test_live_and_inline_keys_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "c.toml"
            p.write_text('trading_stage = "live"\n')
            with self.assertRaises(ValueError):
                load_config(p)
            p.write_text('[brain]\napi_key = "sk-123"\n')
            with self.assertRaises(ValueError):
                load_config(p)


if __name__ == "__main__":
    unittest.main()
