import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from test_lab import synthetic

from trbstfa.explain import reason_text, strategy_text
from trbstfa.fees import FeeModel
from trbstfa.ideas import validate
from trbstfa.lab import robust_ok, robustness
from trbstfa.models import Bar
from trbstfa.news import german, model_review, rule_review
from trbstfa.paper_runner import run_lab, run_paper_step
from trbstfa.regime import classify
from trbstfa.strategies import StrategySpec


class ExplainTests(unittest.TestCase):
    def test_reason_in_plain_language(self):
        text = reason_text("aufwaerts: rsi_reversion(5, 20, 70)")
        self.assertIn("Aufwärtstrend", text)
        self.assertIn("unter 20", text)
        self.assertIn("über 70", text)
        self.assertIn("Verlustbegrenzung", reason_text("Stop-Loss"))
        self.assertEqual(len(strategy_text("trend_rsi", (4, 30, 50, 100))), 2)


class NewsAndIdeasTests(unittest.TestCase):
    def test_rule_review(self):
        self.assertEqual(rule_review([{"title": "Company faces fraud allegations"}])["decision"], "verkaufen")
        self.assertEqual(rule_review([{"title": "Regulators open probe into unit"}])["decision"], "kauf_pausieren")
        self.assertEqual(rule_review([{"title": "X agrees to acquire Y"}])["decision"], "neu_pruefen")
        self.assertEqual(rule_review([{"title": "Shares edge higher"}])["decision"], "unveraendert")

    def test_a_long_reason_ends_with_a_whole_sentence(self):
        class Chatty:
            def _complete(self, system, user):
                return json.dumps({"decision": "neu_pruefen", "reason": "Die Behörde prüft z. B. Verträge mit Kunden in Europa. " * 5 + "Offen bleibt, wie die Aufsichtsbehörde entscheidet"})
        r = model_review(Chatty(), "AAA", "x", [{"title": "Probe widens", "time": ""}])
        self.assertTrue(r["reason"].endswith("in Europa."))
        self.assertLessEqual(len(r["reason"]), 300)

    def test_a_missing_reason_is_asked_for_once(self):
        def ask(*answers):
            left, seen = list(answers), []

            class Model:
                def _complete(self, system, user):
                    seen.append(user)
                    if isinstance(got := left.pop(0), Exception):
                        raise got
                    return got
            return model_review(Model(), "AAA", "x", [{"title": "Shares edge higher", "time": ""}]), seen
        bare, full = '{"decision": "neu_pruefen"}', '{"decision": "kauf_pausieren", "reason": "Die Behörde ermittelt."}'
        r, seen = ask(bare, full)
        self.assertEqual((r["decision"], r["reason"], len(seen)), ("kauf_pausieren", "Die Behörde ermittelt.", 2))
        self.assertIn("reason", seen[1])
        self.assertEqual(len(ask(full)[1]), 1)
        self.assertEqual(ask(OSError("HTTP Error 500"), full)[0]["by"], "Sprachmodell")
        for answers in ((bare, OSError("HTTP Error 500")), (bare, bare), ("kein JSON", bare)):  # die Einschätzung zählt auch ohne Begründung
            self.assertEqual((ask(*answers)[0]["decision"], ask(*answers)[0]["reason"]), ("neu_pruefen", "Das Sprachmodell nannte keinen verständlichen Grund"))
        chinese = json.dumps({"decision": "neu_pruefen", "reason": "谷歌已修复漏洞，无风险。"})
        self.assertEqual(ask(chinese, full)[0]["reason"], "Die Behörde ermittelt.")
        self.assertEqual(ask(chinese, chinese)[0]["reason"], "Das Sprachmodell nannte keinen verständlichen Grund")
        with mock.patch("trbstfa.news.time.monotonic", side_effect=[0.0, 170.0]):  # wer so lange brauchte, wird nicht noch einmal gefragt
            r, seen = ask(OSError("timed out"), full)
        self.assertEqual((r["by"], len(seen)), ("Regel", 1))

    def test_it_tells_german_from_other_languages(self):
        for text in ("Hackerangriff auf Google beeinträchtigt AI-Sicherheit", "Fremde Millionenfahrzeug-Rückrufe", "The Trade Desk meldet starke Zahlen",
                     "Bank of America erhöht die Prognose für das Jahr", "Nvidia profitiert von der Nachfrage nach KI-Chips", ""):
            self.assertTrue(german(text), text)
        for text in ("Hacker attack on Google Gemini AI code", "Recall of vehicles could hurt the margin", "谷歌已修复漏洞", "Google устранил уязвимость"):
            self.assertFalse(german(text), text)

    def test_model_review_falls_back_on_garbage(self):
        class Bad:
            def _complete(self, s, u):
                return "ich weiß nicht"
        r = model_review(Bad(), "AAA", "x", [{"title": "Shares edge higher", "time": ""}])
        self.assertEqual(r["by"], "Regel")

    def test_validate_ideas(self):
        self.assertEqual(validate({"family": "rsi_reversion", "params": [3, 15, 60]}), StrategySpec("rsi_reversion", (3, 15, 60)))
        self.assertIsNone(validate({"family": "rsi_reversion", "params": [3, 80, 60]}))
        self.assertIsNone(validate({"family": "sma_cross", "params": [50, 20]}))
        self.assertIsNone(validate({"family": "os.system", "params": []}))

    def test_robustness_windows(self):
        closes = [b.close for b in synthetic(1300, 5)]
        regimes = classify(closes)
        w = robustness(StrategySpec("rsi_reversion", (5, 20, 70)), closes, regimes, "aufwaerts", 1000, FeeModel())
        self.assertEqual(len(w), 4)
        self.assertTrue(robust_ok([None, None]))
        self.assertFalse(robust_ok([-1.0, -2.0, 3.0]))

    def test_lab_uses_model_ideas(self):
        data = {"AAA": synthetic(1300, 2), "BBB": synthetic(1300, 3), "CCC": synthetic(1300, 6)}

        class IdeaBrain:
            def _complete(self, s, u):
                return json.dumps({"comment": "Mehr Rücksetzer testen.",
                                   "ideas": [{"family": "rsi_reversion", "params": [3, 12, 65], "why": "kürzer",
                                              "widerlegt_wenn": {"verluste_in_folge": 4, "verlust_pct": -6}},
                                             {"family": "evil", "params": [1]}]})
        with tempfile.TemporaryDirectory() as tmp:
            text = run_lab(Path(tmp), list(data), fetch=lambda s: data[s], brain=IdeaBrain())
            self.assertIn("Ideen des Sprachmodells", text)
            ideas = json.loads((Path(tmp) / "ideas.json").read_text())
            self.assertEqual([i["strategy"] for i in ideas[0]["ideas"]], ["rsi_reversion(3, 12, 65)"])
            self.assertEqual(ideas[0]["ideas"][0]["widerlegt_wenn"]["verluste_in_folge"], 4)
            self.assertTrue((Path(tmp) / "learnings.json").exists())


class LiveTests(unittest.TestCase):
    def test_empty_minute_bars_skip_only_that_symbol(self):
        """Zur Börseneröffnung liefert die Kursquelle manchmal noch keine Minutenkerze."""
        data = {"AAA": synthetic(1300, 2), "BBB": synthetic(1300, 3), "EURUSD=X": synthetic(10, 4)}
        last = data["BBB"][-1]
        live = lambda s: [] if s == "AAA" else [Bar(last.time + timedelta(hours=15), *[last.close] * 4, 1)]
        with tempfile.TemporaryDirectory() as tmp:
            report = run_paper_step(Path(tmp), ["AAA", "BBB"], fetch=lambda s: data[s], live_price=live)
            self.assertIn("AAA: kein aktueller Kurs (noch keine Minutenkerzen)", report)
            self.assertIn("BBB", json.loads((Path(tmp) / "runner.json").read_text())["last_check"])

    def after_a_break(self, minutes, trail=None):
        """AAA liegt im Portfolio (Kauf 100, Stop 90, Ziel 120, mit trail zieht der Stop nach). Letzte Prüfung an Tag 0, der Bot wacht an Tag 2 wieder auf."""
        first = datetime(2026, 12, 21, 15, tzinfo=timezone.utc)
        bars = [Bar(first + timedelta(days=d, minutes=m), o, h, l, c, 1) for d, m, o, h, l, c in minutes]
        daily = [Bar(first - timedelta(days=300 - i), 100, 101, 99, 100, 1) for i in range(300)]
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            (state / "broker.json").write_text(json.dumps({"cash": 9000.0, "last_prices": {"AAA": 100.0}, "positions": {"AAA": {
                "quantity": 10.0, "avg_price": 100.0, "stop_loss": 90.0, "take_profit": 120.0, "trail_pct": trail, "high_water": None}}}))
            (state / "runner.json").write_text(json.dumps({
                "processed": {}, "regime_stats": {}, "closed": [], "last_check": {"AAA": first.isoformat()}, "open": {
                "AAA": {"regime": "seitwaerts", "strategy": "rsi_reversion(2, 10, 70)", "direction": "long", "cost": 1000.0}}}))
            run_paper_step(state, ["AAA"], fetch=lambda s: daily, live_price=lambda s: bars, fees=FeeModel(), decide=False)
            return json.loads((state / "runner.json").read_text()), json.loads((state / "broker.json").read_text())

    def test_stop_on_a_missed_day_is_found(self):
        runner, broker = self.after_a_break([(0, 0, 100, 100, 80, 100), (1, 0, 95, 96, 89, 95), (2, 0, 101, 102, 100, 101)])
        self.assertEqual(broker["positions"], {})
        self.assertEqual(runner["open"], {})
        self.assertEqual(runner["closed"][-1]["day"], "2026-12-22")
        self.assertLess(runner["closed"][-1]["pnl"], -95)
        self.assertGreater(runner["closed"][-1]["pnl"], -115)

    def test_gap_over_night_counts_the_opening_price(self):
        runner, _ = self.after_a_break([(1, 0, 95, 96, 94, 95), (2, 0, 80, 82, 79, 81)])
        self.assertLess(runner["closed"][-1]["pnl"], -195)

    def test_catching_up_books_the_order_that_was_reached_first(self):
        """Fehler vom 31.12.2026: Der nachgeholte Tag galt als eine einzige Kerze, dann zählte immer der Stop, auch wenn das Ziel zuerst erreicht war."""
        up, down = (118, 121, 117, 119), (92, 93, 88, 91)
        for name, first, second, pnl in (("Ziel zuerst", up, down, 200), ("Stop zuerst", down, up, -100), ("in derselben Minute", (100, 121, 88, 100), up, -100)):
            for day in (1, 2):  # verpasster Tag und laufender Tag
                with self.subTest(name, day=day):
                    runner, broker = self.after_a_break([(day, 0, *first), (day, 60, *second), (day, 120, 101, 102, 100, 101)])
                    self.assertEqual(broker["positions"], {})
                    self.assertAlmostEqual(runner["closed"][-1]["pnl"], pnl, delta=15)  # Gebühren und Slippage
                    self.assertEqual(runner["closed"][-1]["day"], f"2026-12-{21 + day}")

    def test_catching_up_moves_the_trailing_stop_before_the_fall(self):
        """Derselbe Fehler: Steigt der Kurs auf 118, liegt der Stop bei 106,20. Der Rückgang danach fiel nicht auf."""
        runner, broker = self.after_a_break([(1, 0, 110, 118, 109, 117), (1, 60, 108, 109, 104, 105), (1, 120, 110, 112, 109, 111)], trail=0.1)
        self.assertEqual(broker["positions"], {})
        self.assertAlmostEqual(runner["closed"][-1]["pnl"], 62, delta=5)  # Gebühren und Slippage

    def test_low_before_the_last_check_does_not_count(self):
        runner, broker = self.after_a_break([(0, -5, 100, 100, 80, 100), (0, 0, 100, 100, 80, 100), (2, 0, 101, 102, 100, 101)])
        self.assertIn("AAA", broker["positions"])

    def test_live_step_with_news(self):
        data = {"AAA": synthetic(1300, 2), "EURUSD=X": synthetic(10, 4)}
        rep = {"AAA": {r: {"family": "sma_cross", "params": [2, 3], "test": {"net_return_pct": 1, "sharpe": 1},
                           "test_buy_hold": {"sharpe": 0}} for r in ("aufwaerts", "abwaerts", "seitwaerts", "volatil")}}
        headlines = [[{"id": "1", "title": "Old news", "time": "", "link": ""}]]
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            (state / "repertoire.json").write_text(json.dumps(rep))
            now = data["AAA"][-1].time + timedelta(hours=15)
            px = data["AAA"][-1].close * 1.001
            live = lambda s: [Bar(now, px, px, px, px, 1)]
            run_paper_step(state, ["AAA"], fetch=lambda s: data[s], live_price=live, news_fetch=lambda s: headlines[0])
            runner = json.loads((state / "runner.json").read_text())
            self.assertNotIn("news_log", runner)  # erste Meldungen werden nur gemerkt
            headlines[0] = [{"id": "2", "title": "AAA agrees to acquire BBB", "time": "", "link": ""}] + headlines[0]
            report = run_paper_step(state, ["AAA"], fetch=lambda s: data[s], live_price=live, news_fetch=lambda s: headlines[0])
            runner = json.loads((state / "runner.json").read_text())
            self.assertEqual(runner["news_log"][-1]["decision"], "neu_pruefen")
            self.assertNotIn("relab", runner)  # nicht sofort rechnen, nur vormerken
            self.assertEqual(runner["relab_pending"]["AAA"]["count"], 1)
            self.assertIn("neu_pruefen", report)


class YahooClosingPriceTests(unittest.TestCase):
    """Echte Antwort vom 23.12.2026: Am 22.12. fehlte bei Yahoo den ganzen Vormittag nur der Schlusskurs."""

    def answer(self, seen=1797973202, last=None):
        quote = {"open": [93.0, 94.09], "high": [93.33, 94.09], "low": [92.14, 92.785], "close": [92.78, last], "volume": [16611100, 15216709]}
        return {"chart": {"result": [{"timestamp": [1797863400, 1797949800], "indicators": {"quote": [quote]},
                                      "meta": {"regularMarketPrice": 93.28, "regularMarketTime": seen, "exchangeTimezoneName": "America/New_York"}}]}}

    def bars(self, now=datetime(2026, 12, 23, 11, tzinfo=timezone.utc), interval="1d", **answer):
        from trbstfa import data
        with mock.patch.object(data, "_get_json", return_value=self.answer(**answer)), mock.patch.object(data, "datetime", wraps=datetime) as clock:
            clock.now.return_value = now
            return data.fetch_yahoo("KO", interval=interval)

    def test_missing_close_is_taken_from_the_last_regular_price(self):
        bar = self.bars()[-1]
        self.assertEqual((bar.time.date().isoformat(), bar.open, bar.close), ("2026-12-22", 94.09, 93.28))
        self.assertEqual(self.bars(datetime(2026, 12, 22, 21, 15, tzinfo=timezone.utc))[-1].close, 93.28)  # Tagesabschluss um 22:15

    def test_running_day_other_day_and_minutes_stay_open(self):
        running = int(datetime(2026, 12, 22, 18, 0, tzinfo=timezone.utc).timestamp())
        self.assertEqual(len(self.bars(datetime(2026, 12, 22, 18, 5, tzinfo=timezone.utc), seen=running)), 1)
        self.assertEqual(len(self.bars(seen=1797886801)), 1)  # letzter Kurs vom Vortag
        self.assertEqual(len(self.bars(interval="5m")), 1)
        self.assertEqual(self.bars(last=93.1)[-1].close, 93.1)  # Yahoo hat den Schluss: der gilt


class NewsGateTests(unittest.TestCase):
    def test_prefilter_needs_company_in_title(self):
        from trbstfa.news import relevant_items
        items = [{"id": "1", "title": "AI in Healthcare Market Forecast, Profiling Microsoft, NVIDIA, Siemens", "link": ""},
                 {"id": "2", "title": "Sector Update: Tech Stocks Decline Late Afternoon", "link": ""},
                 {"id": "3", "title": "Uber will match government contributions", "link": ""},
                 {"id": "4", "title": "Why I'm Bearish on Anthropic (ANT) Despite Claude's Growth", "link": ""}]
        self.assertEqual([i["id"] for i in relevant_items("MSFT", items)], ["1"])
        self.assertEqual([i["id"] for i in relevant_items("ANT", items)], ["4"])
        self.assertEqual(relevant_items("META", [{"id": "5", "title": "Metaverse metadata study", "link": ""}]), [])
        self.assertEqual(len(relevant_items("UNBEKANNT", items)), 4)  # ohne Namensliste kein Filter

    def test_next_evaluation_is_next_daily_close(self):
        from datetime import datetime, timezone
        from trbstfa.schedule import next_evaluation
        night = datetime(2026, 12, 22, 1, 5, tzinfo=timezone.utc)  # Di 02:05 Wien
        self.assertEqual(next_evaluation(night).strftime("%a %H:%M %d"), "Tue 22:15 22")
        friday_late = datetime(2026, 12, 25, 22, 0, tzinfo=timezone.utc)  # Fr 23:00 Wien
        self.assertEqual(next_evaluation(friday_late).strftime("%a %d"), "Mon 28")

    def test_filtered_headlines_do_not_ask_and_dip_hint_without_position(self):
        from trbstfa.paper_runner import _check_news
        asked = []

        class FakeModel:
            def _complete(self, system, user):
                asked.append(user)
                return '{"decision": "nachkaufen", "reason": "Panik"}'

        class FakeBrain:
            last_strategy, blocked = {"NVDA": "rsi_reversion(5, 30, 50)"}, set()
            research = {}

        class FakeBroker:
            last_prices = {}
            def open_positions(self):
                return {}

        runner = {"news_seen": {"NVDA": ["0"]}}
        now = datetime(2026, 12, 22, 5, 0, tzinfo=timezone.utc)
        feed = [{"id": "1", "title": "Stocks close higher to start the holiday week", "link": ""}]
        _check_news("NVDA", runner, lambda s: feed, FakeModel(), FakeBrain(), FakeBroker(), None, None, now)
        self.assertEqual(asked, [])
        self.assertEqual(runner["news_log"][-1]["decision"], "nicht_gefragt")
        feed = [{"id": "2", "title": "Caught Out By NVIDIA's Fall? Here's What Bears Saw", "link": ""}]
        _check_news("NVDA", runner, lambda s: feed, FakeModel(), FakeBrain(), FakeBroker(), None, None, now)
        self.assertEqual(len(asked), 1)
        self.assertIn("Tageskerzen", asked[0])
        self.assertIn("nicht im Portfolio", asked[0])
        self.assertEqual(runner["news_log"][-1]["decision"], "unveraendert")
        self.assertIn("kein Nachkauf", runner["news_log"][-1]["reason"])


class StandingOrderTests(unittest.TestCase):
    def test_stop_triggers_on_interval_low_at_stop_price(self):
        from trbstfa.broker import PaperBroker
        from trbstfa.models import Order, Side
        fees = FeeModel(slippage_bps=0)
        b = PaperBroker(cash=10_000, fees=fees, trail_pct=0.08)
        b.update_price("AAA", 100.0)
        b.place_order(Order("AAA", Side.BUY, 10, 100.0, 92.0, 130.0, "x"))
        self.assertEqual(b.update_price("AAA", 110.0, high=120.0, low=105.0), [])
        self.assertAlmostEqual(b.positions["AAA"].stop_loss, 120.0 * 0.92)  # Trailing-Stop nachgezogen
        fills = b.update_price("AAA", 112.0, high=113.0, low=109.0, open_=112.5)
        self.assertEqual(fills[0].order_reason, "Trailing-Stop")
        self.assertAlmostEqual(fills[0].price, 110.4)  # zum Orderkurs, nicht zum Schlusskurs

    def test_gap_below_stop_fills_at_open(self):
        from trbstfa.broker import PaperBroker
        from trbstfa.models import Order, Side
        b = PaperBroker(cash=10_000, fees=FeeModel(slippage_bps=0))
        b.update_price("AAA", 100.0)
        b.place_order(Order("AAA", Side.BUY, 10, 100.0, 92.0, 130.0, "x"))
        fills = b.update_price("AAA", 88.0, high=89.0, low=85.0, open_=89.0)
        self.assertAlmostEqual(fills[0].price, 89.0)
        self.assertEqual(fills[0].order_reason, "Stop-Loss")


class FalsificationTests(unittest.TestCase):
    def _setup(self):
        rep = {"AAA": {"aufwaerts": {"family": "rsi_reversion", "params": [5, 20, 70], "since": "2026-01-01",
                                     "widerlegt_wenn": {"verluste_in_folge": 3, "verlust_pct": -5.0}}}}
        runner = {"closed": [{"symbol": "AAA", "regime": "aufwaerts", "strategy": "rsi_reversion(5, 20, 70)",
                              "day": f"2026-02-0{i}", "pnl": -10.0} for i in range(1, 4)]}
        return rep, runner

    def test_without_model_strategy_is_falsified(self):
        from trbstfa.paper_runner import _check_falsification
        rep, runner = self._setup()
        with tempfile.TemporaryDirectory() as tmp:
            note = _check_falsification("AAA", runner["closed"][-1], runner, rep, None, 10_000, Path(tmp),
                                        datetime(2026, 2, 3, tzinfo=timezone.utc))
        self.assertIn("widerlegt", note)
        self.assertNotIn("aufwaerts", rep["AAA"])
        self.assertEqual(runner["relab"], ["AAA"])

    def test_model_can_reject_falsification(self):
        from trbstfa.paper_runner import _check_falsification
        rep, runner = self._setup()

        class Calm:
            def _complete(self, s, u):
                return '{"widerlegt": false, "reason": "normale Pechsträhne"}'
        with tempfile.TemporaryDirectory() as tmp:
            note = _check_falsification("AAA", runner["closed"][-1], runner, rep, Calm(), 10_000, Path(tmp),
                                        datetime(2026, 2, 3, tzinfo=timezone.utc))
        self.assertIn("nicht widerlegt", note)
        self.assertEqual(rep["AAA"]["aufwaerts"]["widerlegt_wenn"]["verluste_in_folge"], 4)

    def test_backtest_reports_loss_streak(self):
        from trbstfa.backtest import run
        closes = [100, 100, 90, 90, 100, 100, 90, 90, 100, 100]
        r = run(closes, [1, 0, 0, 1, 0, 0, 1, 0, 0, 0], 0, 10, FeeModel())
        self.assertGreaterEqual(r.max_losses_in_row, 1)


class LearningTests(unittest.TestCase):
    def test_review_flags_missed_moves_and_uses_model(self):
        from trbstfa.learn import collect_facts, review
        closes = [100.0 + (i % 2) * 0.5 for i in range(30)] + [110.0]
        facts = collect_facts({"closed": [{"symbol": "AAA", "day": "2026-12-20", "pnl": 1.0}]}, {"AAA": closes}, {}, "2026-12-01")
        self.assertTrue(facts["big_moves"][0]["missed"])
        out = review(None, facts, fees_paid=5.0)
        self.assertIn("Gebühren", out["lessons"][0])

        class Critic:
            def _complete(self, s, u):
                return '{"lessons": ["Quartalszahlen fehlen"], "missing_info": ["Termine"], "missed": []}'
        out = review(Critic(), facts, 5.0)
        self.assertEqual(out["by"], "Sprachmodell")
        self.assertEqual(out["missing_info"], ["Termine"])


class CapitalStudyTests(unittest.TestCase):
    def test_small_capital_and_fractional(self):
        from trbstfa.backtest import run
        from trbstfa.capstudy import run_cap_study
        closes = [500.0 + i for i in range(10)]
        whole = run(closes, [1] * 10, 0, 10, FeeModel(), capital=100)
        frac = run(closes, [1] * 10, 0, 10, FeeModel(), capital=100, fractional=True)
        self.assertEqual(whole.trades, 0)  # 100 reichen nicht für ein ganzes Stück zu 500
        self.assertEqual(frac.trades, 1)
        self.assertAlmostEqual(FeeModel(model="ibkr_eu").commission(1, 100.0), 1.25)
        text = run_cap_study({"AAA": [b.close for b in synthetic(1300, 8)], "BBB.DE": [b.close for b in synthetic(1300, 9)]})
        self.assertIn("Mindestkapital je Aktie", text)
        self.assertIn("| 50 |", text)


class RiskAndNotifyTests(unittest.TestCase):
    def test_profile_levels(self):
        from trbstfa.risk_profile import profile, watchlist_for
        p5 = profile(5)
        self.assertEqual((p5.max_position_pct, round(p5.stop_pct, 2), round(p5.target_pct, 2)), (10.0, 0.08, 0.3))
        self.assertLess(profile(1).max_position_pct, profile(10).max_position_pct)
        self.assertIsNone(profile(10).max_volatility)
        self.assertIn("TSLA", watchlist_for(["AAPL"], 9))
        with self.assertRaises(ValueError):
            profile(11)

    def test_milestones_both_directions(self):
        from trbstfa.notify import message, milestones
        self.assertEqual(milestones(11.0, [5]), [10])
        self.assertEqual(milestones(-6.0, []), [-3, -5])
        self.assertEqual(message(10, 11.0, 11_100, 10_000), ("Glückwunsch, 10 % im Plus", "Paper Trading mit Spielgeld: 11.100,00 statt 10.000,00 "
                                                             "zum Start, das sind +11,0 %."))
        title, body = message(-5, -6.0, 9_400, 10_000, paper=False)
        self.assertEqual((title, body[:12], "−6,0 %" in body, "Spielgeld" in body), ("Depot 5 % im Minus", "Dein Depot: ", True, False))

    def test_lab_score_prefers_less_drawdown(self):
        from trbstfa.backtest import Result
        from trbstfa.lab import score
        calm = Result(10, 0, 4, 5, 1, 1, 50)
        wild = Result(12, 0, 20, 5, 1, 1, 50)
        self.assertGreater(score(calm), score(wild))


class ShortInfrastructureTests(unittest.TestCase):
    def test_paper_short_and_cover(self):
        from trbstfa.broker import PaperBroker
        from trbstfa.models import Order, Side
        b = PaperBroker(cash=10_000, fees=FeeModel(slippage_bps=0))
        b.update_price("AAA", 100.0)
        with self.assertRaises(ValueError):
            b.place_order(Order("AAA", Side.SELL, 10, None, 108.0, 70.0, "x"))  # Spot: kein Leerverkauf
        b.allow_short = True
        b.place_order(Order("AAA", Side.SELL, 10, None, 108.0, 70.0, "x"))
        self.assertEqual(b.positions["AAA"].quantity, -10)
        fills = b.update_price("AAA", 109.0, high=110.0, low=101.0, open_=101.0)
        self.assertEqual(fills[0].side, Side.BUY)
        self.assertAlmostEqual(fills[0].price, 108.0)
        self.assertNotIn("AAA", b.positions)

    def test_backtest_short_profits_in_decline(self):
        from trbstfa.backtest import run
        closes = [100.0 - i for i in range(30)]
        r = run(closes, [-1] * 30, 0, 30, FeeModel())
        self.assertGreater(r.net_return_pct, 0)


class ResearchAndDipTests(unittest.TestCase):
    def test_assess_two_step_research(self):
        from trbstfa.research import assess_symbol
        calls = []

        class Analyst:
            def _complete(self, system, user):
                calls.append(user)
                if len(calls) == 1:
                    return '{"related": ["CL=F", "bad ticker!"], "topics": ["Waffenstillstand Ukraine"]}'
                return '{"bias": "negativ", "reason": "Friedensdruck steigt.", "risks": ["Zahlungsausfälle"]}'
        data = {"RHM.DE": synthetic(30, 1), "CL=F": synthetic(30, 2)}
        res = assess_symbol(Analyst(), "RHM.DE", {}, lambda t: data[t],
                            ticker_news=lambda t: [f"{t} headline"], topic_news=lambda q: [f"{q} news"])
        self.assertEqual(res["bias"], "negativ")
        self.assertEqual(res["related"], ["CL=F"])
        self.assertIn("Waffenstillstand Ukraine news", calls[1])

    def test_dip_buy_is_bounded(self):
        from trbstfa.broker import PaperBroker
        from trbstfa.journal import Journal
        from trbstfa.paper_runner import _dip_buy
        from trbstfa.risk_profile import profile
        with tempfile.TemporaryDirectory() as tmp:
            b = PaperBroker(cash=10_000, fees=FeeModel())
            b.update_price("AAA", 50.0)
            runner, prof, j = {}, profile(8), Journal(Path(tmp) / "j.sqlite")
            note = _dip_buy("AAA", 50.0, runner, b, j, prof, "Panik")
            self.assertIn("Nachkauf", note)
            self.assertLessEqual(b.positions["AAA"].quantity * 50.0, 10_000 * prof.max_position_pct / 100 * 1.5)
            self.assertIn("Grenze", _dip_buy("AAA", 45.0, runner, b, j, prof, "Panik"))


class SetupTests(unittest.TestCase):
    def test_wizard_writes_valid_config(self):
        from trbstfa.config import load_config
        from trbstfa.setup_wizard import run_setup
        answers = iter(["5000", "8", "ja", "monate", "ja"])
        with tempfile.TemporaryDirectory() as tmp:
            path = run_setup(Path(tmp) / "config.toml", ask=lambda _: next(answers), say=lambda *_: None)
            cfg = load_config(path)
        self.assertEqual((cfg.risk_level, cfg.horizon_days, cfg.starting_cash), (8, 120, 5000.0))
        self.assertEqual(cfg.brain.provider, "openai_compatible")


class IpoTests(unittest.TestCase):
    def _bars(self):
        start = datetime(2026, 11, 19, 21, tzinfo=timezone.utc)
        out, p = [], 90.0
        for i in range(21):
            p *= 1.03 if i % 4 else 0.97
            out.append(Bar(start + timedelta(days=i), p * 0.99, p * 1.03, p * 0.96, p, 1e6 * (1 + i % 3)))
        return out

    def test_event_window_blocks_and_zone_buys(self):
        from trbstfa.ipo import decide, plan
        bars = self._bars()
        info = {"ipo_date": "2026-11-19", "ipo_price": 83.0, "events": [{"date": "2026-12-21", "what": "Index"}]}
        p = plan(bars, info)
        lo, hi = p["zone"]
        self.assertEqual(decide(p, (lo + hi) / 2, datetime(2026, 12, 22).date(), info, 1e6)[0], "abwarten")
        self.assertEqual(decide(p, (lo + hi) / 2, datetime(2026, 12, 30).date(), info, 1e6)[0], "kaufen")
        self.assertEqual(decide(p, p["anchor"] * 0.9, datetime(2026, 12, 30).date(), info, 1e6)[0], "verkaufen_wenn_gehalten")

    def test_ipo_symbol_bypasses_repertoire(self):
        bars = self._bars()
        data = {"ANT": bars, "EURUSD=X": synthetic(10, 4), "SPY": synthetic(300, 3)}
        with tempfile.TemporaryDirectory() as tmp:
            text = run_paper_step(Path(tmp), ["ANT"], fetch=lambda s: data[s])
            runner = json.loads((Path(tmp) / "runner.json").read_text())
        self.assertIn("ANT", runner["ipo"])
        self.assertIn("ANT", text)


class TimeframeStudyTests(unittest.TestCase):
    def test_study_sections(self):
        from trbstfa.tfstudy import run_tf_study
        daily = synthetic(1300, 7)
        start = daily[-20].time
        intraday = {}
        for tf, step in (("60m", 60), ("15m", 15), ("5m", 5)):
            bars, t, p = [], start, daily[-20].close
            for d in range(19):
                for k in range(390 // step):
                    p *= 1 + 0.001 * ((k * 7 + d) % 5 - 2)
                    bars.append(Bar(start + timedelta(days=d, hours=14, minutes=30 + k * step), p, p * 1.001, p * 0.999, p, 1))
            intraday[tf] = bars
        data = {"AAA": {"1d": daily[:-19], **intraday}}
        rep = {"AAA": {"aufwaerts": {"family": "rsi_reversion", "params": [5, 20, 70]},
                       "seitwaerts": {"family": "rsi_reversion", "params": [5, 20, 70]}}}
        text = run_tf_study(data, rep)
        self.assertIn("Zeitraster", text)
        self.assertIn("Alle 15 Minuten", text)


if __name__ == "__main__":
    unittest.main()
