import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from test_lab import synthetic

from trbstfa import monitor, settings
from trbstfa.config import load_config
from trbstfa.odds import level_risk, odds, required_yearly_pct
from trbstfa.paper_runner import run_paper_step
from trbstfa.settings import Settings, apply, propose, read, write

EXAMPLE = Path(__file__).resolve().parents[1] / "config.example.toml"


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.config = Path(self.tmp.name) / "config.toml"

    def test_write_keeps_comments_and_other_keys(self):
        self.config.write_text(EXAMPLE.read_text())
        write(self.config, Settings(7, 90, "2026-12-23", 15.0, 2500.0))
        text, cfg = self.config.read_text(), load_config(self.config)
        self.assertIn("# Risikoregler 1", text)
        self.assertIn("# erwarteter Gewinn muss", text)
        self.assertEqual((cfg.risk_level, cfg.horizon_days, cfg.max_loss_pct, cfg.starting_cash), (7, 90, 15.0, 2500.0))
        self.assertEqual(cfg.brain, load_config(EXAMPLE).brain)
        self.assertEqual(read(self.config).horizon_end, "2027-03-23")
        self.assertEqual(sorted(p.name for p in Path(self.tmp.name).iterdir()), ["config.toml"])

    def test_new_file_and_unbounded_horizon(self):
        write(self.config, Settings(3))
        self.assertEqual(read(self.config), Settings(3))

    def test_broken_change_leaves_file_untouched(self):
        self.config.write_text(EXAMPLE.read_text())
        with self.assertRaises(ValueError):
            settings.set_values(self.config, [(None, "risk_level", '"viel"')])
        self.assertEqual(self.config.read_text(), EXAMPLE.read_text())

    def test_proposal_needs_confirmation(self):
        p = propose(Settings(), risk_level=8, horizon_days=60, max_loss_pct=20, today=date(2026, 12, 23))
        self.assertEqual(p.new, Settings(8, 60, "2026-12-23", 20.0))
        self.assertFalse(self.config.exists())  # ein Vorschlag schreibt nichts
        with self.assertRaises(ValueError):
            apply(self.config, p)
        apply(self.config, p, risk_ack=True)
        self.assertEqual(read(self.config), p.new)

    def test_unchanged_horizon_keeps_its_start(self):
        old = Settings(5, 60, "2026-12-01")
        self.assertEqual(propose(old, risk_level=4, horizon_days=60, today=date(2026, 12, 23)).new.horizon_start, "2026-12-01")
        self.assertIsNone(propose(old, horizon_days=0).new.horizon_start)

    def test_invalid_values(self):
        for bad in ({"risk_level": 11}, {"horizon_days": -1}, {"max_loss_pct": 0.5}, {"starting_cash": 0}):
            with self.assertRaises(ValueError):
                propose(Settings(), **bad)


class OddsTests(unittest.TestCase):
    def test_wild_goal_is_practically_impossible(self):
        o = odds(10, 1000, 10_000, 60, 0)
        self.assertLess(o.target_pct, 0.1)

    def test_probabilities_add_up_and_limit_costs_chances(self):
        with_limit, without = odds(5, 10_000, 11_000, 365, 10), odds(5, 10_000, 11_000, 365, 0)
        self.assertAlmostEqual(with_limit.target_pct + with_limit.loss_pct + with_limit.between_pct, 100, delta=0.5)
        self.assertLess(with_limit.target_pct, without.target_pct)
        self.assertEqual(without.loss_pct, 0)
        self.assertLess(without.low, without.mid)
        self.assertLess(without.mid, without.high)

    def test_grid_matches_closed_form(self):
        self.assertAlmostEqual(odds(5, 10_000, 11_000, 365, 99).target_pct, odds(5, 10_000, 11_000, 365, 0).target_pct, delta=0.5)

    def test_simulation_agrees(self):
        import math
        import random
        level, days, capital, target, limit = 6, 252, 10_000, 11_500, 12
        r, rng, hits, losses, n = level_risk(level), random.Random(7), 0, 0, 4000
        sigma = r.volatility_pct / 100
        from trbstfa.odds import MARKET_RETURN
        mu, dt = MARKET_RETURN * r.invested_pct / 100, 1 / 365
        for _ in range(n):
            x = 0.0
            for _ in range(days):
                x += (mu - sigma ** 2 / 2) * dt + sigma * math.sqrt(dt) * rng.gauss(0, 1)
                if x >= math.log(target / capital):
                    hits += 1
                    break
                if x <= math.log(1 - limit / 100):
                    losses += 1
                    break
        o = odds(level, capital, target, days, limit)
        # die Simulation prüft nur einmal je Tag und sieht deshalb etwas weniger Berührungen
        self.assertAlmostEqual(o.target_pct, hits / n * 100, delta=4)
        self.assertAlmostEqual(o.loss_pct, losses / n * 100, delta=4)

    def test_required_return(self):
        self.assertAlmostEqual(required_yearly_pct(1000, 1100, 365), 10, delta=0.1)


def _state(tmp, positions, cash, start="2026-06-01"):
    state = Path(tmp) / "state"
    state.mkdir()
    (state / "broker.json").write_text(json.dumps({"cash": cash, "positions": positions, "last_prices": {}}))
    (state / "runner.json").write_text(json.dumps({
        "processed": {}, "regime_stats": {}, "closed": [], "start_capital": 10_000.0, "start_date": start,
        "open": {s: {"regime": "aufwaerts", "cost": p["quantity"] * p["avg_price"], "direction": "long", "time": f"{start}T15:00:00+00:00"}
                 for s, p in positions.items()}}))
    return state


class RunnerLimitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = {"AAA": synthetic(400, 2), "BBB": synthetic(400, 3), "EURUSD=X": synthetic(10, 4)}
        self.price = {s: b[-1].close for s, b in self.data.items()}

    def positions(self, factor):
        """Zwei Positionen, deren Einstand um den Faktor über dem heutigen Kurs liegt."""
        return {s: {"quantity": round(3000 / self.price[s], 4), "avg_price": self.price[s] * factor} for s in ("AAA", "BBB")}

    def step(self, state, **options):
        return run_paper_step(state, ["AAA", "BBB"], fetch=lambda s: self.data[s], fx_symbol="EURUSD=X", **options)

    def load(self, state, name="runner.json"):
        return json.loads((state / name).read_text())

    def test_loss_limit_sells_everything_and_stays_shut(self):
        state = _state(self.tmp.name, self.positions(1.5), 2000.0)  # 6000 + 2000 = 8000 von 10.000
        self.step(state, max_loss_pct=15)
        self.step(state, max_loss_pct=15, intraday=True)  # Titel vor dem Auslösen folgen im nächsten Durchlauf (5 Min.)
        runner = self.load(state)
        self.assertEqual(self.load(state, "broker.json")["positions"], {})
        self.assertEqual(runner["loss_halt"]["limit_pct"], 15)
        self.assertEqual({c["symbol"] for c in runner["closed"]}, {"AAA", "BBB"})
        self.assertEqual(runner["open"], {})
        runner["processed"] = {}
        (state / "runner.json").write_text(json.dumps(runner))
        self.step(state, max_loss_pct=15)
        self.assertEqual(self.load(state, "broker.json")["positions"], {})
        self.step(state, max_loss_pct=40)  # Anwender ändert die Grenze: der Handel darf weitergehen
        self.assertNotIn("loss_halt", self.load(state))

    def test_no_limit_no_sale(self):
        state = _state(self.tmp.name, self.positions(1.0), 2000.0)
        self.step(state, max_loss_pct=0)
        self.assertNotIn("loss_halt", self.load(state))

    def test_horizon_counts_from_the_day_it_was_set(self):
        today = datetime.now(timezone.utc).date()
        state = _state(self.tmp.name, self.positions(1.0), 4000.0, start=(today - timedelta(days=200)).isoformat())
        self.step(state, horizon_days=60, horizon_start=today.isoformat())
        self.assertEqual(self.load(state)["horizon_end"], (today + timedelta(days=60)).isoformat())
        self.step(state, horizon_days=60, horizon_start=(today - timedelta(days=60)).isoformat())
        runner = self.load(state)
        self.assertEqual(self.load(state, "broker.json")["positions"], {})
        self.assertEqual(len(runner["closed"]), 2)  # Verkauf am Horizontende zählt als geschlossene Position


class WatchTests(unittest.TestCase):
    def test_settings_are_read_again_every_cycle(self):
        with tempfile.TemporaryDirectory() as d:
            state, config = Path(d) / "state", Path(d) / "config.toml"
            state.mkdir()
            write(config, Settings(3))
            seen = []

            def fake_cycle(state, symbols, brain, decide, now, current, recorder, think, auswahl, cfg):
                seen.append(current)
                if len(seen) == 1:
                    write(config, Settings(6, 30, "2026-12-23", 10.0))
                elif len(seen) == 2:
                    config.write_text("kaputt = [")
                elif len(seen) == 3:
                    raise KeyboardInterrupt
                return "handel"

            with mock.patch.object(monitor, "cycle", fake_cycle), mock.patch.object(monitor.time, "sleep"), \
                    mock.patch.object(monitor, "sync_down"), mock.patch.object(monitor, "sync_up"), \
                    mock.patch("builtins.print"):
                with self.assertRaises(KeyboardInterrupt):
                    monitor.watch(state, ["AAPL"], 300, 60, str(config), False)
            self.assertEqual([s.risk_level for s in seen], [3, 6, 6])
            self.assertEqual(seen[2].max_loss_pct, 10.0)

    def test_held_symbols_stay_watched(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "broker.json").write_text(json.dumps({"positions": {"TSLA": {"quantity": 1}}}))
            self.assertEqual(monitor.with_holdings(Path(d), ["AAPL"]), ["AAPL", "TSLA"])


if __name__ == "__main__":
    unittest.main()
