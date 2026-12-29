"""Testbetrieb: Versuche entwerfen, beobachten, aussortieren und im Paper-Trading kaufen."""

import json
import random
import tempfile
import unittest
from collections import Counter
from datetime import datetime
from pathlib import Path
from unittest import mock

from test_lab import synthetic

from trbstfa import ideas, learn, lernen, monitor, testbetrieb, universe
from trbstfa.broker import PaperBroker
from trbstfa.broker.base import Broker
from trbstfa.fees import FeeModel
from trbstfa.levels import plan_trade
from trbstfa.models import MarketSnapshot, Mode
from trbstfa.paper_runner import _attempt_stocks, RepertoireBrain, run_lab, run_paper_step
from trbstfa.paths import data_dir
from trbstfa.regime import REGIMES, classify
from trbstfa.strategies import RULE, StrategySpec, candidate_grid

DAY = "2026-12-29"


def seen(trades, edge, t=None, quarters=1):
    return {"trades": trades, "laufend": 0, "netto_pct": edge, "vorsprung_pct": edge, "t": t, "quartale": quarters}


def entry(spec, regime="aufwaerts", since="2026-12-01", p=0.1):
    return testbetrieb._entry(spec, regime, "neu", since, p=p)


class Luck:
    """Glückszahl ohne Kurse: jede zweite Strategie besteht."""

    def __init__(self, ready=True, p=None):
        self.ready, self.fixed = ready, p

    def bereit(self):
        return self.ready

    def p(self, spec, regime):
        return self.fixed if self.fixed is not None else 0.2 if len(spec.label()) % 2 else 0.77

    def grund(self, spec, regime):
        return None

    def sichern(self):
        pass


class Drafts(unittest.TestCase):
    def test_fixed_strategies_give_the_same_signals_as_rules(self):
        bars = synthetic(700, 4)
        for spec in candidate_grid()[::7]:
            if spec.family == "trend_rsi":
                continue  # verkauft als fester Baustein auch beim Bruch des Trends
            rule = testbetrieb._spec(**{k: v for k, v in zip(("entry", "exit_"), testbetrieb.as_rule(spec).values())})
            self.assertEqual(rule.on(bars)[250:], spec.on(bars)[250:], spec)

    def test_drafts_are_valid_and_varied(self):
        rng = random.Random(1)
        drafts = {testbetrieb.fresh(rng).label() for _ in range(300)}
        self.assertGreater(len(drafts), 250)
        for name in ("rsi", "macd", "ichimoku", "fibonacci", "bollinger", "volumen_verhaeltnis", "stochastik"):
            self.assertTrue(any(f'"{name}"' in d for d in drafts), name)
        for spec in candidate_grid():
            for _ in range(5):
                try:
                    out = testbetrieb.sharpen(spec, rng)
                except testbetrieb.rules.RuleError:
                    continue
                self.assertEqual((out.family, StrategySpec.parse(out.label())), (RULE, out))

    def test_rules_with_only_standard_values_can_be_sharpened(self):
        macd, signal = {"groesse": "macd"}, {"groesse": "macd", "linie": "signal"}
        spec = testbetrieb._spec({"links": macd, "vergleich": "kreuzt_ueber", "rechts": signal}, {"links": macd, "vergleich": "<", "rechts": signal})
        self.assertNotIn("12", spec.label())
        changed = set()
        for seed in range(40):
            try:
                changed.add(testbetrieb.sharpen(spec, random.Random(seed)))
            except testbetrieb.rules.RuleError:
                continue
        self.assertGreater(len(changed), 10)

    def test_pool_fills_every_market_and_is_repeatable(self):
        series = {str(i): synthetic(1300, i) for i in range(6)}
        books = [{}, {}]
        for book in books:
            testbetrieb.evolve(book, series, series["0"], 0.08, DAY, Luck())
        self.assertEqual(*books)
        count = Counter((e["marktlage"], e["herkunft"]) for e in books[0]["versuche"].values())
        self.assertEqual({r for r, _ in count}, set(REGIMES))
        self.assertEqual({h for _, h in count}, {"neu", "geschaerft"})
        self.assertGreater(min(count[r, "neu"] + count[r, "geschaerft"] for r in REGIMES), 0)
        self.assertLessEqual(max(count[r, "neu"] + count[r, "geschaerft"] for r in REGIMES), testbetrieb.SLOTS)
        self.assertEqual({e["zufall_p"] for e in books[0]["versuche"].values()}, {0.2})
        self.assertGreater(books[0]["entwuerfe"]["aufwaerts"]["geprueft"], books[0]["entwuerfe"]["aufwaerts"]["aufgenommen"])

    def test_more_than_a_quarter_luck_is_neither_kept_nor_bought(self):
        a, b, c, d = candidate_grid()[:4]
        keys = [testbetrieb.key_of(s.label(), "aufwaerts") for s in (a, b, c, d)]
        book = {"versuche": {k: entry(s, p=p) for k, s, p in zip(keys, (a, b, c, d), (0.25, 0.26, None, 0.9))}}
        book["versuche"][keys[3]]["stand"] = "bewaehrt"
        choice = testbetrieb.Choice({"versuche": {k: e for k, e in book["versuche"].items() if k != keys[3]}}, {})
        self.assertEqual(choice.candidates("aufwaerts"), [a])  # die Grenze gehört dazu, Ungeprüftes wartet
        testbetrieb.gate(book, Luck(ready=False), DAY)
        self.assertEqual(set(book["versuche"]), {keys[0], keys[2], keys[3]})
        self.assertIn("zu 26 % auch durch Glück", book["verworfen"][0]["grund"])
        testbetrieb.gate(book, Luck(p=0.77), DAY)
        self.assertEqual(set(book["versuche"]), {keys[0], keys[3]})
        testbetrieb.refill(book, None, Luck(ready=False), DAY, "x")  # ohne alte Kurse kommt nichts dazu
        self.assertEqual(len(book["versuche"]), 2)


class Judging(unittest.TestCase):
    def test_weak_and_silent_ones_leave_good_ones_stay(self):
        a, b, c, d, e = candidate_grid()[:5]
        keys = [testbetrieb.key_of(s.label(), "aufwaerts") for s in (a, b, c, d, e)]
        book = {"versuche": {k: entry(s) for k, s in zip(keys, (a, b, c, d, e))},
                "beobachtet": {keys[0]: seen(40, -0.5), keys[1]: seen(40, 0.5), keys[2]: seen(400, 1.0, 12.0, 5), keys[3]: seen(12, -2.0)}}
        book["versuche"][keys[4]]["seit"] = "2026-09-01"
        testbetrieb.judge(book, DAY)
        self.assertEqual({k: v["stand"] for k, v in book["versuche"].items()}, {keys[1]: "laeuft", keys[2]: "bewaehrt", keys[3]: "laeuft"})
        self.assertEqual([x["grund"] for x in book["verworfen"]],
                         ["40 Trades auf dem Papier, je Trade -0,50 % gegen den Markt", "In 60 Tagen nur 0 Trades, daraus lernt man nichts"])
        testbetrieb.add_ideas(book, [(a, "aufwaerts")], "modell", DAY)
        self.assertNotIn(keys[0], book["versuche"])  # schon gescheitert

    def test_least_tried_first_and_proven_before_all(self):
        a, b, c = candidate_grid()[:3]
        ka, kb, kc = (testbetrieb.key_of(s.label(), "aufwaerts") for s in (a, b, c))
        book = {"versuche": {ka: entry(a), kb: entry(b), kc: entry(c)}, "beobachtet": {kc: seen(10, 0.4)}}
        runner = {"closed": [{"symbol": "X", "strategy": a.label(), "regime": "aufwaerts"}], "open": {}}
        self.assertEqual(testbetrieb.Choice(book, runner).candidates("aufwaerts"), [c, b, a])
        self.assertEqual(testbetrieb.Choice(book, runner).candidates("volatil"), [])
        book["versuche"][ka]["stand"] = "bewaehrt"
        self.assertEqual(testbetrieb.Choice(book, runner).candidates("aufwaerts"), [a])

    def test_observation_starts_with_the_attempt(self):
        bars, spec = synthetic(1300, 4), StrategySpec("rsi_reversion", (3, 25, 60))
        start, later = bars[500].time.date().isoformat(), bars[1100].time.date().isoformat()
        books = [{}, {}]
        for book, since in zip(books, (start, later)):
            lernen.watch(book, {"A": bars}, bars, start, 0.08, {(spec, r): since for r in REGIMES} | {(spec, "volatil"): start})
        total = [sum(v["trades"] for k, v in b["beobachtet"].items() if k.startswith(spec.label()) and "volatil" not in k) for b in books]
        self.assertGreater(total[0], total[1])


class Trading(unittest.TestCase):
    def setUp(self):
        self.bars, self.spec = synthetic(1300, 4), StrategySpec("rsi_reversion", (5, 20, 70))
        regimes, signal = classify([b.close for b in self.bars]), self.spec.on(self.bars)
        for t in range(400, 1300):
            if signal[t] == 1 and signal[t - 1] == 0 and regimes[t]:
                self.regime = regimes[t]
                self.shot = MarketSnapshot("AAA", "USD", self.bars[t].close, {"1d": self.bars[:t + 1]})
                if self.brain().propose(self.shot, Mode.SINGLE_STOCK):
                    self.now = t
                    return
        self.fail("kein Signal")

    def brain(self, repertoire=None):
        brain = RepertoireBrain(repertoire or {}, {})
        brain.tests = testbetrieb.Choice({"versuche": {testbetrieb.key_of(self.spec.label(), self.regime): entry(self.spec, self.regime)}}, {})
        return brain

    def test_attempt_only_without_anything_proven(self):
        brain = self.brain()
        order = brain.propose(self.shot, Mode.SINGLE_STOCK)
        self.assertGreaterEqual((order.take_profit - order.entry_price) / (order.entry_price - order.stop_loss), 1.99)
        self.assertEqual((brain.trying, brain.last_why["AAA"], brain.last_strategy["AAA"]), ({"AAA"}, "versuch", self.spec.label()))
        quiet = {"family": "sma_cross", "params": [2, 3], "stand": "bewaehrt"}
        with mock.patch.object(RepertoireBrain, "_from_repertoire", lambda b, *_: b.last_why.update(AAA="kein_signal") or b.last_regime.update(AAA=self.regime)):
            self.assertIsNone(self.brain({"AAA": {self.regime: quiet}}).propose(self.shot, Mode.SINGLE_STOCK))
            self.assertIsNotNone(self.brain({"AAA": {self.regime: {**quiet, "stand": "erprobung"}}}).propose(self.shot, Mode.SINGLE_STOCK))
        for name, value in (("blocked", {"AAA"}), ("holdings", {"AAA": 3}), ("days_left", 1), ("tests", None)):
            brain = self.brain()
            setattr(brain, name, value)
            order = brain.propose(self.shot, Mode.SINGLE_STOCK)
            self.assertFalse(brain.trying, name)

    def test_paper_account_buys_and_marks_the_attempt(self):
        self.assertTrue(PaperBroker(1, FeeModel()).spielgeld)
        self.assertFalse(Broker.spielgeld)
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state"
            state.mkdir()
            key = testbetrieb.key_of(self.spec.label(), self.regime)
            (state / "lernbuch.json").write_text(json.dumps({"versuche": {key: entry(self.spec, self.regime)}}))
            run_paper_step(state, ["AAA"], fetch=lambda s: self.bars[:self.now + 1], risk_level=8)
            runner = json.loads((state / "runner.json").read_text())
            self.assertTrue(runner["open"]["AAA"]["versuch"])
            row = testbetrieb.uebersicht(state)[0]
            self.assertEqual((row["kaeufe"], row["stand"], row["marktlage"], row["label"]), (1, "laeuft", self.regime, self.spec.label()))


class MoreStocks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = Path(self.tmp.name) / "state"
        self.state.mkdir()

    def test_only_stocks_that_could_be_bought_are_marked(self):
        always = testbetrieb._spec({"links": testbetrieb.CLOSE, "vergleich": ">", "rechts": 0}, {"links": testbetrieb.CLOSE, "vergleich": "<", "rechts": 0})
        series = {str(i): synthetic(600 + i, i) for i in range(30)}
        book = {"versuche": {testbetrieb.key_of(always.label(), r): entry(always, r) for r in REGIMES}}
        with mock.patch.object(testbetrieb, "signal_age", return_value=0):
            testbetrieb.mark(book, {}, series, 0.08)
        self.assertTrue(0 < len(book["vorgemerkt"]) <= testbetrieb.MAX_MARKED)
        for s in book["vorgemerkt"]:
            bars = series[s]
            plan = plan_trade([b.high for b in bars[-120:]], [b.low for b in bars[-10:]], bars[-1].close, 0.08)
            self.assertIsNone(plan.refusal)
        testbetrieb.mark(book, {}, {}, 0.08)
        self.assertEqual(book["vorgemerkt"], [])

    def test_marked_stocks_are_watched_live_unless_excluded(self):
        (self.state / "lernbuch.json").write_text(json.dumps({"vorgemerkt": ["CAT", "PG"]}))
        self.assertEqual(monitor.selected(self.state, ["AAPL"], 5)[0], ["AAPL", "CAT", "PG"])
        universe.change(universe.default_path(self.state), "ausschliessen", ["CAT"], "Wunsch", base=["AAPL"])
        self.assertEqual(monitor.selected(self.state, ["AAPL"], 5)[0], ["AAPL", "PG"])
        fetched = _attempt_stocks(self.state, {}, {"PG": []}, lambda s: [s])
        self.assertEqual(set(fetched), set(testbetrieb.AKTIEN) - {"CAT", "PG"})

    def test_stand_in_without_the_private_list_takes_none(self):
        self.assertEqual(_attempt_stocks(self.state, {"auswahl": {"aktien": ["AAPL"]}}, {}, lambda s: [s]), {})

    def test_a_missing_price_does_not_stop_the_others(self):
        def fetch(symbol):
            if symbol == "BA":
                raise OSError("weg")
            return [symbol]
        with mock.patch("builtins.print"):
            self.assertEqual(len(_attempt_stocks(self.state, {}, {}, fetch)), len(testbetrieb.AKTIEN) - 1)


class Clock(unittest.TestCase):
    def test_wakes_up_in_time_for_the_daily_close(self):
        at = lambda day, hour, minute: datetime(2026, 12, day, hour, minute, tzinfo=monitor.VIENNA)
        self.assertEqual(monitor.pause(at(29, 22, 4), 1800), 11 * 60 + 5)
        self.assertEqual(monitor.pause(at(29, 21, 58), 300), 300)
        self.assertEqual(monitor.pause(at(29, 22, 40), 1800), 1800)
        self.assertEqual(monitor.pause(at(26, 22, 4), 1800), 1800)  # Samstag


class Circle(unittest.TestCase):
    def test_lab_takes_ideas_of_the_ai_into_the_attempts(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state"
            state.mkdir()
            data = {"AAA": synthetic(1300, 2), "BBB": synthetic(1300, 3), "SPY": synthetic(1300, 6)}
            path, spec = data_dir(state) / "ideen.jsonl", StrategySpec("rsi_reversion", (3, 12, 65))
            ideas.queue_idea(path, spec, "geheimer Grund", None, "geheimer Name")
            line = json.loads(path.read_text())
            path.write_text(json.dumps({**line, "experiment": True, "marktlage": "volatil"}) + "\n")
            run_lab(state, list(data), fetch=lambda s: data[s], luck=Luck(p=0.1))
            rows = testbetrieb.uebersicht(state)
            mine = [r for r in rows if r["herkunft"] == "denker"]
            self.assertEqual([(r["label"], r["marktlage"]) for r in mine], [(spec.label(), "volatil")])
            self.assertGreater(len(rows), 1)  # zwei Aktien geben nur wenige brauchbare Entwürfe
            self.assertNotIn("geheim", (state / "lernbuch.json").read_text())
            self.assertIsNotNone(ideas.chat_ideas(path)[0]["result"])
            learn.gelernt(state)

    def test_sentences_about_attempts(self):
        a, b = candidate_grid()[:2]
        ka = testbetrieb.key_of(a.label(), "aufwaerts")
        gone = {**entry(b), "stand": "verworfen", "grund": "zu schwach", "bis": DAY, "trades": 31}
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "lernbuch.json").write_text(json.dumps({"zeit": f"{DAY}T21:20:00+00:00", "versuche": {ka: entry(a)},
                                                                 "beobachtet": {ka: seen(20, 0.8)}, "verworfen": [gone]}))
            rows = learn.gelernt(tmp)
        self.assertEqual([r["text"] for r in rows], ["Von 1 laufenden Versuchen liegt Trendfolge 5/30 vorn (im Aufwärtstrend).", "1 Versuch aussortiert."])
        self.assertEqual(rows[0]["sicher"], "zu_wenig")


if __name__ == "__main__":
    unittest.main()
