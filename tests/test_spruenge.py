import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from trbstfa import trades
from trbstfa.journal import Journal
from trbstfa.models import Bar, Fill, Side
from trbstfa.paper_runner import run_paper_step
from trbstfa.spruenge import check, too_early
from trbstfa.tax_at import build_report

DAY = datetime(2026, 12, 14, 14, 30, tzinfo=timezone.utc)


def bars(closes, end=DAY):
    out = []
    for i, c in enumerate(closes):
        out.append(Bar(end - timedelta(days=len(closes) - 1 - i), c, c, c, c, 1000.0))
    return out


class Judging(unittest.TestCase):
    def test_small_moves_and_real_crashes_count(self):
        before = bars([100.0] * 20 + [101.0])
        for price, verdict in ((97.0, "echt"), (60.0, "echt"), (68.0, "echt"), (150.0, "echt"), (50.5, "warten"), (202.0, "warten")):
            self.assertEqual(check(before, price, 101.0, "2026-12-13", None, "2026-12-14")[0], verdict, price)
        self.assertEqual(check(before, 50.5, 101.0, "2026-12-13", "2026-12-12", "2026-12-14")[0], "echt")  # nach zwei Tagen gilt er

    def test_split_is_known_from_the_rewritten_history(self):
        self.assertEqual(check(bars([10.0] * 20 + [10.1]), 10.1, 101.0, "2026-12-13", None, "2026-12-14"), ("split", 10))
        self.assertEqual(check(bars([200.0] * 21), 205.0, 20.0, "2026-12-13", None, "2026-12-14"), ("split", 0.1))
        self.assertEqual(check(bars([66.0] * 21), 67.0, 100.0, "2026-12-13", None, "2026-12-14"), ("split", 1.5))

    def test_event_booked_too_early_waits_until_the_source_corrects_it(self):
        real = [50.11, 50.32, 49.87, 50.05, 50.4, 50.21]
        wrong = bars(real + [30.123456, 30.234567])
        self.assertTrue(too_early(wrong))
        self.assertEqual(check(wrong, 30.2, 50.21, "2026-12-12", "2026-12-01", "2026-12-14")[0], "warten")
        self.assertFalse(too_early(bars([30.123456] * 6 + [50.11, 50.32])))  # so herum ist es richtig
        self.assertFalse(too_early(bars(real + [30.12, 30.25])))
        self.assertEqual(check(bars(real + [30.12]), 30.12, 50.21, "2026-12-13", None, "2026-12-14")[0], "echt")


class Running(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = Path(self.tmp.name) / "state"
        self.state.mkdir()
        self.now = datetime.now(timezone.utc).replace(microsecond=0)
        bought = self.now - timedelta(days=1)
        position = {"quantity": 10, "avg_price": 100.0, "stop_loss": 92.0, "take_profit": 116.0, "trail_pct": None, "high_water": None}
        (self.state / "broker.json").write_text(json.dumps({"cash": 9000.0, "positions": {"AAPL": position}, "last_prices": {"AAPL": 101.0}}))
        (self.state / "runner.json").write_text(json.dumps({
            "processed": {}, "regime_stats": {}, "closed": [], "last_check": {"AAPL": bought.isoformat()},
            "open": {"AAPL": {"regime": "aufwaerts", "strategy": "x", "direction": "long", "cost": 1000.0, "price": 100.0, "stop": 92.0, "target": 116.0}}}))
        Journal(self.state / "journal.sqlite").record_fill(Fill(bought, "AAPL", Side.BUY, 10, 100.0, "USD", 0.0, 0.9, "x"))

    def step(self, history, *prices):
        """prices: Minutenkerzen seit der letzten Prüfung, die letzte ist von jetzt."""
        daily = bars(history, self.now - timedelta(days=1))
        live = [Bar(self.now - timedelta(minutes=len(prices) - 1 - i), p, p, p, p, 1.0) for i, p in enumerate(prices)]
        return run_paper_step(self.state, ["AAPL"], fetch=lambda s: daily, live_price=lambda s: live, decide=False, notify=self.told)

    def told(self, title, body, stamp):
        self.messages.append(title)
        return ["Mac"]

    messages: list = []

    def broker(self):
        return json.loads((self.state / "broker.json").read_text())

    def test_split_keeps_the_value_and_moves_stop_and_target(self):
        self.step([10.0] * 299 + [10.1], 10.2)
        pos = self.broker()["positions"]["AAPL"]
        self.assertEqual((pos["quantity"], pos["avg_price"], pos["stop_loss"], pos["take_profit"]), (100, 10.0, 9.2, 11.6))
        opened = json.loads((self.state / "runner.json").read_text())["open"]["AAPL"]
        self.assertEqual((opened["stop"], opened["cost"]), (9.2, 1000.0))
        self.now += timedelta(minutes=5)
        self.step([10.0] * 299 + [10.1], 9.0)  # jetzt greift der umgerechnete Stop
        self.assertEqual(self.broker()["positions"], {})
        buy, sell = trades.trade_rows(self.state)
        self.assertEqual((buy["stop"], buy["target"], buy["ratio"]), (92.0, 116.0, 2.0))
        self.assertAlmostEqual(sell["reached"], -1.25, delta=0.05)
        sale, = build_report(Journal(self.state / "journal.sqlite"), self.now.year).sales
        self.assertAlmostEqual(sale.cost_basis_eur, 900.0)

    def test_stop_in_the_minutes_before_the_split_was_noticed_keeps_the_tax_report(self):
        """Der Split steht mit der letzten Minute im Journal. Trüge der Verkauf eine frühere, fehlten im Steuerbericht 90 Stücke."""
        self.now = self.now.replace(hour=12)  # beide Minuten am selben Tag, auch wenn der Test um Mitternacht läuft
        self.step([10.0] * 299 + [10.1], 9.0, 10.2)
        self.assertEqual(self.broker()["positions"], {})
        sale, = build_report(Journal(self.state / "journal.sqlite"), self.now.year).sales
        self.assertEqual(sale.quantity, 100)

    def test_split_before_the_source_noticed_sells_nothing(self):
        self.messages = []
        for _ in range(2):
            self.step([100.0] * 299 + [101.0], 10.2)
            self.now += timedelta(minutes=5)
        self.assertEqual(self.broker()["positions"]["AAPL"]["quantity"], 10)
        self.assertEqual(self.broker()["last_prices"]["AAPL"], 101.0)
        self.assertEqual(self.messages, ["AAPL: Kurs unklar"])  # nur einmal
        self.step([10.0] * 299 + [10.1], 10.2)
        self.assertEqual(self.broker()["positions"]["AAPL"]["quantity"], 100)

    def test_a_real_crash_still_sells(self):
        self.step([100.0] * 299 + [101.0], 60.0)
        self.assertEqual(self.broker()["positions"], {})


if __name__ == "__main__":
    unittest.main()
