"""Aktienauswahl des Denkers: speichern, prüfen, nie kaufen, was ausgeschlossen ist, und Aussteigen nur mit frischem Kurs."""

import json
import stat
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from trbstfa import cli, data, monitor, paper_runner, plan, universe, view
from trbstfa.assistant.tools import CHANGING, Toolbox
from trbstfa.models import Bar, MarketSnapshot, Mode
from trbstfa.paper_runner import EXCLUDED_REASON, RepertoireBrain, run_paper_step
from trbstfa.risk_profile import profile

from test_assistant import home_in
from test_lab import synthetic

SECRET = "Anwender will keine Waffen"


def ok(symbol):
    return {"name": f"{symbol} Inc."}


class StoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "data" / "universum.jsonl"

    def change(self, action, symbols, grund="x", **options):
        return universe.change(self.path, action, symbols, grund, base=["AAPL", "KO"], **({"check": ok} | options))

    def test_private_file_next_to_state(self):
        self.assertEqual(universe.default_path(self.path.parent.parent / "state"), self.path.resolve())

    def test_add_exclude_reset_and_stable_order(self):
        self.change("aufnehmen", ["msft", "NVDA"])
        self.change("ausschliessen", ["AAPL"], aussteigen=True)
        self.assertEqual(universe.selection(["AAPL", "KO"], self.path), ["KO", "MSFT", "NVDA"])
        now = universe.current(self.path)
        self.assertEqual(now["aussteigen"], {"AAPL"})
        self.assertEqual(now["aufgenommen"]["MSFT"]["name"], "MSFT Inc.")
        self.change("zuruecksetzen", ["AAPL", "MSFT"])
        self.assertEqual(universe.selection(["AAPL", "KO"], self.path), ["AAPL", "KO", "NVDA"])
        row = universe.history(self.path)[0]
        self.assertEqual(set(row), {"id", "time", "action", "symbol", "name", "grund", "aussteigen", "von"})
        self.assertEqual(len(universe.history(self.path)), 5)  # nur angehängt
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_reason_and_symbol_are_required(self):
        for symbols, grund in ((["AAPL"], "  "), ([], "x"), (["A B"], "x"), (["EURUSD=X"], "x"), (["^GSPC"], "x")):
            with self.assertRaises(ValueError):
                self.change("ausschliessen", symbols, grund)
        self.assertEqual(universe.history(self.path), [])

    def test_one_bad_symbol_writes_nothing(self):
        def check(symbol):
            if symbol == "SAP.DE":
                raise ValueError("nur USD")
            return ok(symbol)

        with self.assertRaises(ValueError):
            universe.change_many(self.path, {"aufnehmen": ["MSFT", "SAP.DE"], "ausschliessen": ["KO"]}, "x", check=check)
        self.assertFalse(self.path.exists())

    def test_at_most_forty(self):
        self.change("aufnehmen", [f"S{i}" for i in range(38)])
        with self.assertRaisesRegex(ValueError, "Höchstens 40"):
            self.change("aufnehmen", ["ONE"])
        universe.change_many(self.path, {"ausschliessen": ["S0"], "aufnehmen": ["ONE"]}, "Tausch", base=["AAPL", "KO"], check=ok)
        self.assertEqual(len(universe.selection(["AAPL", "KO"], self.path)), 40)
        with self.assertRaises(ValueError):
            self.change("aufnehmen", ["S0"])

    def test_no_op_writes_nothing_and_broken_lines_are_skipped(self):
        self.assertEqual(self.change("aufnehmen", ["AAPL"]), [])
        self.path.parent.mkdir(parents=True)
        self.path.write_text('kaputt\n{"action": "loeschen", "symbol": "KO"}\n[1]\n{"action": "aufnehm')
        self.change("ausschliessen", ["KO"])
        self.assertEqual(universe.selection(["AAPL", "KO"], self.path), ["AAPL"])

    def test_high_volatility_titles_cannot_slip_back_in(self):
        self.change("ausschliessen", ["TSLA", "KO"])
        self.assertNotIn("TSLA", universe.watched(["AAPL", "KO"], 9, universe.current(self.path)))


class CheckTests(unittest.TestCase):
    def check(self, currency="USD", kind="EQUITY", bars=600):
        meta = {"currency": currency, "type": kind, "name": "Firma"}
        with mock.patch.object(data, "fetch_meta", return_value=meta), mock.patch.object(data, "fetch_bars", return_value=[0] * bars):
            return universe.check_symbol("ABC")

    def test_rules(self):
        self.assertEqual(self.check(), {"name": "Firma"})
        for options, text in (({"currency": "EUR"}, "ADR"), ({"currency": None}, "USD"), ({"kind": "CRYPTOCURRENCY"}, "keine Aktie"),
                              ({"bars": 100}, "Handelstage")):
            with self.assertRaisesRegex(ValueError, text):
                self.check(**options)
        with mock.patch.object(data, "fetch_meta", side_effect=KeyError("result")), self.assertRaisesRegex(ValueError, "Kürzel"):
            universe.check_symbol("NIX")

    def test_meta_from_yahoo(self):
        answer = {"chart": {"result": [{"meta": {"currency": "USD", "instrumentType": "ETF", "shortName": "S&P"}}]}}
        with mock.patch.object(data, "_get_json", return_value=answer):
            self.assertEqual(data.fetch_meta("SPY"), {"currency": "USD", "type": "ETF", "name": "S&P"})


class StepBase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name) / "state"
        self.state.mkdir()
        self.data = {"AAA": synthetic(400, 2), "EURUSD=X": synthetic(10, 4)}
        self.price = self.data["AAA"][-1].close

    def hold(self, qty=10, **runner):
        positions = {"AAA": {"quantity": qty, "avg_price": self.price}} if qty else {}
        (self.state / "broker.json").write_text(json.dumps({"cash": 8000.0, "positions": positions, "last_prices": {}}))
        # mit Stop und Ziel gekauft: Die Strategie verkauft nicht, nur ein Ausschluss
        opened = {"AAA": {"regime": "aufwaerts", "cost": qty * self.price, "direction": "long", "ratio": 2.0}} if qty else {}
        (self.state / "runner.json").write_text(json.dumps({
            "processed": {}, "regime_stats": {}, "closed": [], "open": opened, "start_capital": 10_000.0, **runner}))

    def live(self, age_minutes=1):
        t = datetime.now(timezone.utc) - timedelta(minutes=age_minutes)
        return lambda s: [Bar(t, self.price, self.price, self.price, self.price, 1.0)]

    def step(self, **options):
        return run_paper_step(self.state, ["AAA"], fetch=lambda s: self.data[s], **options)

    def positions(self):
        return json.loads((self.state / "broker.json").read_text())["positions"]


class NoBuyTests(StepBase):
    def test_repertoire_does_not_buy(self):
        bars = self.data["AAA"]
        brain = RepertoireBrain({}, {})
        brain.blocked = {"AAA"}
        snapshot = MarketSnapshot("AAA", "USD", bars[-1].close, {"1d": bars}, time=bars[-1].time)
        with mock.patch("trbstfa.paper_runner.classify", return_value=["aufwaerts"] * len(bars)), \
                mock.patch("trbstfa.strategies.StrategySpec.build", return_value=lambda closes: [1] * len(closes)):
            brain.repertoire = {"AAA": {"aufwaerts": {"family": "sma_cross", "params": [5, 20]}}}
            self.assertIsNone(brain.propose(snapshot, Mode.SINGLE_STOCK))
        self.assertEqual(brain.last_why["AAA"], "gesperrt")

    def test_step_hands_no_buy_to_every_path(self):
        seen = {}

        def ipo(symbol, bars, info, broker, journal, prof, runner, stamp, decide, end_of_day):
            seen["ipo_decide"] = decide
            return paper_runner.StepResult(symbol, "hold", "IPO")

        def unusual(symbol, bars, runner, news_brain, brain, *a):
            seen["blocked"] = set(brain.blocked)
            return ""

        (self.state / "ipo.json").write_text(json.dumps({"AAA": {"ipo_date": "2026-01-01"}}))
        self.hold(0)
        with mock.patch.object(paper_runner, "_ipo_step", ipo), mock.patch.object(paper_runner, "_unusual_move", unusual):
            self.step(live_price=self.live(), no_buy={"AAA"})
        self.assertEqual(seen, {"ipo_decide": False, "blocked": {"AAA"}})

    def test_ipo_rules_do_not_buy(self):
        self.hold(0)
        (self.state / "ipo.json").write_text(json.dumps({"AAA": {"ipo_date": "2000-01-01"}}))
        with mock.patch("trbstfa.ipo.decide", return_value=("kaufen", "Ausbruch")), \
                mock.patch("trbstfa.ipo.plan", return_value={"anchor": 1.0, "zone": [1.0, 2.0], "stop_distance": self.price * 0.05}):
            self.step(live_price=self.live(), no_buy={"AAA"})
            self.assertEqual(self.positions(), {})
            self.step(live_price=self.live())
        self.assertIn("AAA", self.positions())  # ohne Ausschluss hätte er gekauft

    def test_no_dip_buy(self):
        bars = [Bar(b.time, 100, 101, 99, 100 + i % 2 * 0.2, 1) for i, b in enumerate(synthetic(30, 1))]
        bars[-1] = Bar(bars[-1].time, 80, 80, 80, 80, 1)
        broker = mock.Mock()
        broker.open_positions.return_value = {"AAA": 5}
        for blocked, expected in ((set(), 1), ({"AAA"}, 0)):
            brain = RepertoireBrain({}, {})
            brain.blocked = blocked
            with mock.patch.object(paper_runner, "_dip_buy", return_value="") as dip:
                paper_runner._unusual_move("AAA", bars, {}, None, brain, datetime.now(timezone.utc), broker, None, profile(8))
            self.assertEqual(dip.call_count, expected)

    def test_news_never_buys_an_excluded_stock(self):
        self.hold(10, news_seen={"AAA": []})
        brain = mock.Mock()
        brain._complete.return_value = '{"decision": "nachkaufen", "reason": "Panik"}'
        news = lambda s: [{"id": "1", "title": "AAA falls", "link": "", "time": ""}]
        self.step(live_price=self.live(), news_fetch=news, news_brain=brain, no_buy={"AAA"}, decide=False)
        self.assertLessEqual(self.positions().get("AAA", {}).get("quantity", 0), 10)


class ExitTests(StepBase):
    def test_sells_with_a_fresh_price_and_without_private_reason(self):
        self.hold()
        report = self.step(live_price=self.live(), no_buy={"AAA"}, sell_excluded={"AAA"}, decide=False)
        self.assertEqual(self.positions(), {})
        self.assertIn(EXCLUDED_REASON, report)
        runner = json.loads((self.state / "runner.json").read_text())
        self.assertEqual([c["symbol"] for c in runner["closed"]], ["AAA"])

    def test_old_price_or_no_live_run_sells_nothing(self):
        for options in ({"live_price": self.live(45)}, {}, {"intraday": True}):
            self.hold()
            self.step(no_buy={"AAA"}, sell_excluded={"AAA"}, decide=False, **options)
            self.assertIn("AAA", self.positions(), options)

    def test_only_the_trading_run_sells(self):
        auswahl = {"ausgeschlossen": {"AAA": {}}, "aussteigen": {"AAA"}}
        times = {"handel": datetime(2026, 12, 23, 15, tzinfo=timezone.utc), "nachrichten": datetime(2026, 12, 26, 15, tzinfo=timezone.utc)}
        path = self.state / "runner.json"  # der Abschluss vom Freitag ist erledigt, sonst holte ihn der Samstag nach
        path.write_text(json.dumps({**(json.loads(path.read_text()) if path.exists() else {}), "daily_stand_in": "2026-12-25"}))
        for kind, now in times.items():
            with mock.patch.object(monitor, "run_paper_step") as step, mock.patch("trbstfa.dashboard.build_dashboard"):
                self.assertEqual(monitor.cycle(self.state, ["AAA"], None, True, now, auswahl=auswahl), kind)
            self.assertEqual(step.call_args.kwargs.get("sell_excluded"), {"AAA"} if kind == "handel" else None)
            self.assertEqual(step.call_args.kwargs["no_buy"], {"AAA"})


class MonitorTests(StepBase):
    def cycle(self, auswahl, symbols):
        with mock.patch.object(monitor, "run_paper_step"), mock.patch("trbstfa.dashboard.build_dashboard"):
            monitor.cycle(self.state, symbols, None, False, datetime(2026, 12, 23, 15, tzinfo=timezone.utc), auswahl=auswahl)
        return json.loads((self.state / "runner.json").read_text())

    def test_selection_is_read_fresh_and_held_stocks_stay(self):
        self.hold()
        path = universe.default_path(self.state)
        self.assertEqual(monitor.selected(self.state, ["AAA", "BBB"], 5), (["AAA", "BBB"], None))
        universe.change(path, "ausschliessen", ["AAA", "BBB"], SECRET, check=ok)
        symbols, auswahl = monitor.selected(self.state, ["AAA", "BBB"], 5)
        self.assertEqual(symbols, ["AAA"])  # nicht mehr gewollt, aber noch im Portfolio
        self.assertEqual(set(auswahl["ausgeschlossen"]), {"AAA", "BBB"})

    def test_only_symbols_reach_the_public_state(self):
        self.hold()
        universe.change(universe.default_path(self.state), "ausschliessen", ["AAA", "BBB"], SECRET, check=ok)
        symbols, auswahl = monitor.selected(self.state, ["AAA", "BBB", "CCC"], 5)
        self.assertEqual(symbols, ["CCC", "AAA"])  # AAA liegt noch im Portfolio
        runner = self.cycle(auswahl, symbols)
        self.assertEqual(runner["auswahl"], {"aktien": ["CCC", "AAA"], "gesperrt": ["AAA"]})  # BBB verriete nur Vorlieben
        self.assertEqual(view.snapshot(self.state).watchlist, ["CCC", "AAA"])
        for file in self.state.iterdir():
            self.assertNotIn(SECRET.encode(), file.read_bytes())
        self.assertNotIn("auswahl", self.cycle(None, ["AAA"]))

    def test_paper_step_on_github_uses_the_stored_selection(self):
        self.hold(0, auswahl={"aktien": ["MSFT"], "gesperrt": ["KO"]})
        for argv, symbols in (([], ["MSFT"]), (["--symbols", "AAA,BBB"], ["AAA", "BBB"])):
            with mock.patch.object(cli, "run_paper_step", return_value="") as step:
                cli.main(["paper-step", "--state", str(self.state), *argv])
            self.assertEqual(step.call_args.args[1], symbols)
            self.assertEqual(step.call_args.kwargs["no_buy"], {"KO"})

    def test_paper_step_without_entry_is_as_before(self):
        with mock.patch.object(cli, "run_paper_step", return_value="") as step:
            cli.main(["paper-step", "--state", str(self.state)])
        self.assertEqual(step.call_args.args[1], paper_runner.DEFAULT_WATCHLIST)
        self.assertEqual(step.call_args.kwargs["no_buy"], set())

    def test_plan_shows_the_block_without_reason(self):
        self.hold(0)
        universe.change(universe.default_path(self.state), "ausschliessen", ["AAA"], SECRET, check=ok)
        with mock.patch.object(plan, "_strategy_actions") as compute:
            plan.next_actions(self.state, "AAA", self.data["AAA"])
        self.assertEqual(compute.call_args.args[7], plan.EXCLUDED_TEXT)
        self.assertNotIn(SECRET, plan.EXCLUDED_TEXT)


class ToolTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = home_in(tmp.name)
        self.box = Toolbox(self.home, check_symbol=ok)

    def call(self, name, args):
        text, success = self.box.call(name, args)
        return (json.loads(text) if success and text.startswith("{") else text), success

    def test_change_look_and_history(self):
        self.assertIn("auswahl_aendern", CHANGING)
        self.assertNotIn("auswahl_ansehen", CHANGING)
        result, success = self.call("auswahl_aendern", {"aufnehmen": ["NEE"], "ausschliessen": ["XOM"], "grund": SECRET})
        self.assertTrue(success, result)
        self.assertIn("Labor", result["was_jetzt_passiert"])
        seen, _ = self.call("auswahl_ansehen", {})
        self.assertIn("NEE", seen["beobachtet"])
        self.assertNotIn("XOM", seen["beobachtet"])
        self.assertEqual(seen["ausgeschlossen"][0]["grund"], SECRET)
        log, _ = self.call("verlauf", {"symbol": "XOM"})
        self.assertEqual(log["aenderungen_an_der_auswahl"][0]["grund"], SECRET)
        self.assertEqual([c["symbol"] for c in view.selection_history(self.home.state)], ["NEE", "XOM"])

    def test_says_when_a_held_stock_is_sold(self):
        (self.home.state / "broker.json").write_text(json.dumps({"cash": 1.0, "positions": {"KO": {"quantity": 1, "avg_price": 1}}}))
        result, _ = self.call("auswahl_aendern", {"ausschliessen": ["KO"], "aussteigen": True, "grund": "x"})
        self.assertIn("verkauft", result["was_jetzt_passiert"])
        seen, _ = self.call("auswahl_ansehen", {})
        self.assertIn("KO", seen["beobachtet"])

    def test_errors_go_back_to_the_model(self):
        for args in ({"grund": "x"}, {"aufnehmen": ["NEE"]}, {"aufnehmen": "NEE", "grund": "x"}):
            self.assertFalse(self.call("auswahl_aendern", args)[1], args)


if __name__ == "__main__":
    unittest.main()
