"""Ein Konto je Broker, der Wechsel dazwischen und der ganze Durchlauf des Bots bei Interactive Brokers gegen den Simulator."""

import importlib.util
import io
import json
import math
import stat
import sys
import tempfile
import threading
import tomllib
import unittest
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from trbstfa import app, cli, monitor
from trbstfa.account import Account
from trbstfa.assistant.home import Home, find_home
from trbstfa.broker import BrokerOffline, accounts, commands
from trbstfa.broker.ibkr import REQUIREMENT
from trbstfa.config import Config, load_config
from trbstfa.dashboard import default_path
from trbstfa.models import Bar
from trbstfa.paper_runner import _broker_problem, run_paper_step
from trbstfa.paths import account_dir, broker_of, data_dir

HAS_LIB = importlib.util.find_spec("ib_async") is not None
if HAS_LIB:
    sys.path.insert(0, str(Path(__file__).parent))
    from gateway_sim import GatewaySim

RULE = {"family": "rsi_reversion", "params": [5, 20, 70]}
REPERTOIRE = {"AAPL": {r: RULE for r in ("aufwaerts", "seitwaerts", "abwaerts", "volatil")}, "_history": []}


def dip():
    """Aufwärtstrend mit Rücksetzer an den letzten Tagen, dort kauft die Regel."""
    closes = [100 + 0.1 * i + 0.8 * math.sin(i / 12) + 0.2 * (-1) ** i for i in range(397)]
    closes += [closes[-1] * 0.992 ** n for n in (1, 2, 3, 4)]
    start = datetime.now(timezone.utc).replace(hour=14, minute=30, second=0, microsecond=0) - timedelta(days=400)
    return [Bar(start + timedelta(days=i), a, max(a, c) + 2.5, min(a, c) - 2.5, c, 1000)
            for i, (a, c) in enumerate(zip(closes[:1] + closes, closes))]


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.state, self.config = self.root / "state", self.root / "config.toml"
        self.state.mkdir()
        self.config.write_text('risk_level = 4\n\n[broker]\nname = "paper"\n')
        self.ibkr = self.root / "data" / "konten" / "ibkr"
        self.bars = dip()

    def put(self, folder, name, data):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(json.dumps(data))

    def get(self, folder, name="runner.json"):
        return json.loads((folder / name).read_text())

    def hold(self, folder):
        price = self.bars[-1].close
        self.put(folder, "broker.json", {"cash": 9000.0, "last_prices": {},
                                         "positions": {"AAPL": {"quantity": 5, "avg_price": price, "stop_loss": price * 0.9, "take_profit": price * 1.3}}})
        self.put(folder, "runner.json", {"processed": {}, "regime_stats": {}, "closed": [], "start_capital": 10_000.0,
                                         "open": {"AAPL": {"regime": "aufwaerts", "cost": 5 * price, "direction": "long", "ratio": 3.0}}})

    def live(self, factor=1.0, minutes=1):
        price = self.bars[-1].close * factor
        return lambda s: [Bar(datetime.now(timezone.utc) - timedelta(minutes=minutes), price, price, price, price, 1.0)]


class PathTests(Base):
    def test_accounts_of_real_brokers_are_never_in_the_public_folder(self):
        self.assertEqual(account_dir(self.state, "ibkr"), self.ibkr)
        self.assertEqual((broker_of(self.state), broker_of(self.ibkr)), ("paper", "ibkr"))
        self.assertEqual({data_dir(self.state), data_dir(self.ibkr)}, {self.root / "data"})
        self.assertEqual(account_dir(self.ibkr, "paper"), self.state)
        self.assertEqual(account_dir(self.ibkr, "ibkr"), self.ibkr)
        self.assertEqual({default_path(self.state), default_path(self.ibkr)}, {self.root / "data" / "dashboard.html"})

    def test_home_follows_the_selected_broker(self):
        with mock.patch.dict("os.environ", {"TRBSTFA_HOME": str(self.root)}):
            self.assertEqual(find_home().state, self.state)
            self.config.write_text('[broker]\nname = "ibkr"\n')
            home = find_home()
            self.assertEqual((home.state, home.data), (self.ibkr, self.root / "data"))
            self.assertEqual(find_home(state=self.state).state, self.state)

    def test_only_connected_brokers_can_be_configured(self):
        for name in ("scalable", "gibtsnicht"):
            self.config.write_text(f'[broker]\nname = "{name}"\n')
            with self.assertRaises(ValueError):
                load_config(self.config)


class SwitchTests(Base):
    def switch(self, to="ibkr", sell=False):
        done = accounts.switch(self.config, self.state, to, sell)
        accounts.follow(self.state, load_config(self.config))
        return done

    def test_knowledge_moves_and_money_stays(self):
        self.hold(self.state)
        self.put(self.state, "repertoire.json", REPERTOIRE)
        done = self.switch()
        self.assertEqual((done["im_alten_konto"], done["neu_rechnen"]), (["AAPL"], ["AAPL"]))
        cfg = load_config(self.config)
        self.assertEqual((cfg.broker, cfg.risk_level), ("ibkr", 4))
        self.assertEqual(self.get(self.ibkr, "repertoire.json"), REPERTOIRE)
        self.assertFalse((self.ibkr / "broker.json").exists())
        self.assertEqual((self.get(self.ibkr)["relab"], self.get(self.ibkr).get("auslauf")), (["AAPL"], None))
        self.assertEqual(self.get(self.state)["auslauf"], {"verkaufen": False})
        self.assertEqual(accounts.winding_down(self.state, "ibkr"), [self.state])
        for folder in (self.ibkr, self.ibkr.parent):
            self.assertEqual(stat.S_IMODE(folder.stat().st_mode), 0o700)

    def test_switching_back_reopens_the_old_account(self):
        self.hold(self.state)
        self.switch()
        self.put(self.ibkr, "repertoire.json", REPERTOIRE)
        self.switch("paper")
        self.assertEqual((self.get(self.state).get("auslauf"), self.get(self.state)["relab"]), (None, ["AAPL"]))
        self.assertEqual(self.get(self.ibkr)["auslauf"], {"verkaufen": False})
        self.assertEqual(accounts.winding_down(self.state, "paper"), [])

    def test_a_run_in_progress_cannot_undo_the_switch(self):
        """Der Bot sichert runner.json am Ende eines Durchlaufs und überschreibt damit, was inzwischen dort stand."""
        self.hold(self.state)
        before = self.get(self.state)
        self.switch(sell=True)
        self.put(self.state, "runner.json", before)
        accounts.follow(self.state, load_config(self.config))
        self.assertEqual(self.get(self.state)["auslauf"], {"verkaufen": True})

    def test_wrong_targets_change_nothing(self):
        for to in ("paper", "scalable"):
            with self.assertRaises(ValueError):
                accounts.switch(self.config, self.state, to)
        self.assertEqual(load_config(self.config).broker, "paper")

    def test_without_a_switch_nothing_is_written(self):
        self.hold(self.state)
        before = (self.state / "runner.json").read_bytes()
        accounts.follow(self.state, Config())
        self.assertEqual((self.state / "runner.json").read_bytes(), before)


class WindDownTests(Base):
    def step(self, **options):
        return run_paper_step(self.state, ["AAPL"], fetch=lambda s: self.bars, **options)

    def leaving(self, sell):
        self.hold(self.state)
        runner = self.get(self.state)
        self.put(self.state, "runner.json", runner | {"auslauf": {"verkaufen": sell}})

    def test_no_buy_in_the_old_account(self):
        self.put(self.state, "repertoire.json", REPERTOIRE)
        self.step()
        self.assertIn("AAPL", self.get(self.state, "broker.json")["positions"])  # ohne Wechsel kauft die Regel hier
        for name in ("broker.json", "journal.sqlite"):
            (self.state / name).unlink()
        self.put(self.state, "runner.json", accounts.empty_runner() | {"auslauf": {"verkaufen": False}})
        self.step()
        self.assertEqual(self.get(self.state, "broker.json")["positions"], {})

    def test_stop_still_works_in_the_old_account(self):
        self.leaving(False)
        self.step(live_price=self.live())
        self.assertIn("AAPL", self.get(self.state, "broker.json")["positions"])
        self.step(live_price=self.live(0.85))
        self.assertEqual(self.get(self.state, "broker.json")["positions"], {})

    def test_sells_only_with_a_fresh_price(self):
        self.leaving(True)
        self.step(live_price=self.live(minutes=90))
        self.assertIn("AAPL", self.get(self.state, "broker.json")["positions"])
        self.assertIn("Brokerwechsel", self.step(live_price=self.live()))
        self.assertEqual(self.get(self.state, "broker.json")["positions"], {})
        self.assertEqual([c["symbol"] for c in self.get(self.state)["closed"]], ["AAPL"])


class MonitorTests(Base):
    def test_new_broker_computes_before_it_decides(self):
        self.put(self.ibkr, "runner.json", accounts.empty_runner() | {"relab": ["AAPL"]})
        noon = datetime(2026, 12, 23, 15, tzinfo=timezone.utc)
        with mock.patch.object(monitor, "run_paper_step") as step, mock.patch.object(monitor, "run_lab") as lab, \
                mock.patch("trbstfa.dashboard.build_dashboard"):
            self.assertEqual(monitor.cycle(self.ibkr, ["AAPL"], None, True, noon, cfg=Config(broker="ibkr", broker_port=4010)), "handel+labor")
            self.assertEqual((step.call_args.kwargs["decide"], step.call_args.kwargs["port"]), (False, 4010))
            self.assertEqual(lab.call_args.args[1], ["AAPL"])
            monitor.cycle(self.ibkr, ["AAPL"], None, True, noon, cfg=Config(broker="ibkr"))
            self.assertTrue(step.call_args.kwargs["decide"])

    def test_no_buy_at_the_close_before_everything_is_computed(self):
        """Außerhalb der Handelszeit holt ein neues Konto zuerst den Tagesabschluss nach. Auch der darf nichts kaufen."""
        self.put(self.state, "runner.json", accounts.empty_runner() | {"relab": ["AAPL", "MSFT"]})
        night = datetime(2026, 12, 24, 1, tzinfo=timezone.utc)
        with mock.patch.object(monitor, "run_paper_step") as step, mock.patch.object(monitor, "run_lab") as lab, \
                mock.patch("trbstfa.dashboard.build_dashboard"), mock.patch.object(monitor, "fetch_bars", return_value=["Kerze"]):
            self.assertEqual(monitor.cycle(self.state, ["AAPL"], None, True, night), "tagesabschluss+labor")
        self.assertEqual(step.call_args.kwargs["no_buy"], {"AAPL", "MSFT"})
        self.assertEqual([c.args[1] for c in lab.call_args_list], [["AAPL"], ["MSFT"]])  # nichts doppelt
        self.assertFalse(self.get(self.state).get("relab"))

    def test_github_stops_once_the_paper_account_is_empty(self):
        self.put(self.state, "runner.json", accounts.empty_runner() | {"auslauf": {"verkaufen": False}})
        noon = datetime(2026, 12, 23, 15, tzinfo=timezone.utc)
        clock = mock.Mock(now=lambda tz=None: noon.astimezone(tz))
        with mock.patch.object(monitor, "sync_down"), mock.patch.object(monitor, "sync_up"), mock.patch.object(monitor, "datetime", clock), \
                mock.patch.object(monitor, "laptop_active", return_value=False), mock.patch.object(monitor.time, "sleep"), \
                mock.patch.object(monitor, "cycle", return_value="handel") as cycle, redirect_stdout(io.StringIO()):
            self.assertFalse(monitor.stand_in(self.state, ["AAPL"], 60))
            cycle.assert_not_called()
            self.put(self.state, "broker.json", {"positions": {"AAPL": {"quantity": 5}}})  # Stop und Ziel gelten weiter
            monitor.stand_in(self.state, ["AAPL"], 0.0001)
            cycle.assert_called()

    def test_watch_trades_the_selected_account_and_winds_down_the_old_one(self):
        self.hold(self.state)
        accounts.switch(self.config, self.state, "ibkr")
        seen = []
        with mock.patch.object(monitor, "cycle", side_effect=lambda state, *a: seen.append(state) or "handel"), \
                mock.patch.object(monitor, "run_paper_step", side_effect=lambda state, symbols, **o: seen.append((state, symbols, o["no_buy"]))), \
                mock.patch.object(monitor, "sync_down") as down, mock.patch.object(monitor, "sync_up") as up, \
                mock.patch("trbstfa.shadow.step", return_value=0), mock.patch("trbstfa.world.step", return_value=0), redirect_stdout(io.StringIO()):
            monitor.watch(self.state, ["AAPL"], config=str(self.config), once=True)
        self.assertEqual(seen, [self.ibkr, (self.state, ["AAPL"], ["AAPL"])])
        self.assertEqual({down.call_args.args[0], up.call_args.args[0]}, {self.state})  # hochgeladen wird nur der öffentliche Ordner

    def test_open_orders_stay_watched(self):
        self.put(self.ibkr, "broker.json", {"positions": {}, "auftraege": [{"symbol": "MSFT"}]})
        self.assertEqual(monitor.with_holdings(self.ibkr, ["AAPL"]), ["AAPL", "MSFT"])


class ProblemTests(Base):
    def test_outage_is_reported_once_after_ten_minutes(self):
        sent = []
        notify = lambda title, text, t: sent.append(title) or ["Mac"]
        _broker_problem(self.ibkr.parent.parent.parent / "state", "weg", notify)
        self.assertEqual(sent, [])
        runner = self.get(self.state)
        runner["broker_problem"]["seit"] = (datetime.now(timezone.utc) - timedelta(minutes=11)).isoformat()
        self.put(self.state, "runner.json", runner)
        for _ in range(2):
            _broker_problem(self.state, "weg", notify)
        self.assertEqual(len(sent), 1)
        run_paper_step(self.state, ["AAPL"], fetch=lambda s: self.bars)
        self.assertNotIn("broker_problem", self.get(self.state))

    def test_same_candle_twice_counts_costs_once(self):
        """Zwei Durchläufe mit derselben Kerzenzeit: Der Kauf darf im zweiten nicht noch einmal als Kosten zählen."""
        self.put(self.state, "repertoire.json", REPERTOIRE)
        live = self.live()
        candle = live("AAPL")
        for _ in range(2):
            run_paper_step(self.state, ["AAPL"], fetch=lambda s: self.bars, live_price=lambda s: candle)
        pos = self.get(self.state, "broker.json")["positions"]["AAPL"]
        self.assertAlmostEqual(self.get(self.state)["open"]["AAPL"]["cost"], pos["quantity"] * pos["avg_price"], delta=2.0)


class NoticeTests(Base):
    def test_names_are_listed_like_in_a_sentence(self):
        for symbols, text in ((["KO"], "KO hält"), (["KO", "JPM"], "JPM und KO hält"), (["KO", "JPM", "AAPL"], "AAPL, JPM und KO hält")):
            self.put(self.state, "broker.json", {"positions": dict.fromkeys(symbols, {})})
            self.assertIn(f"nichts mehr. {text} er dort bis", accounts.notice(self.state, "paper", "ibkr", False))
        self.put(self.state, "broker.json", {"positions": {}})
        self.assertNotIn("hält", accounts.notice(self.state, "paper", "ibkr", False))


class CommandTests(Base):
    def run_cli(self, *args, tty=False, answer="n"):
        out = io.StringIO()
        with mock.patch.dict("os.environ", {"TRBSTFA_HOME": str(self.root)}), redirect_stdout(out), redirect_stderr(out), \
                mock.patch.object(commands.sys.stdin, "isatty", return_value=tty, create=True), mock.patch("builtins.input", return_value=answer):
            code = cli.main(["broker", *args])
        return code, out.getvalue()

    def test_list_and_suggestion(self):
        code, text = self.run_cli()
        self.assertEqual(code, 0)
        self.assertIn("● Paper-Trading", text)
        code, text = self.run_cli("vorschlag", "--orders", "50")
        self.assertEqual(code, 0)
        self.assertLess(text.index("Interactive Brokers"), text.index("Scalable Capital"))

    def test_only_a_human_switches(self):
        for options in ({}, {"tty": True, "answer": ""}):
            self.run_cli("wechseln", "ibkr", **options)
            self.assertEqual(load_config(self.config).broker, "paper")
        with mock.patch.object(accounts, "check"):
            self.assertEqual(self.run_cli("wechseln", "ibkr", "--verkaufen", tty=True, answer="j")[0], 0)
        cfg = load_config(self.config)
        self.assertEqual((cfg.broker, cfg.sell_old), ("ibkr", True))
        self.assertEqual(self.run_cli("wechseln", "ibkr", tty=True, answer="j")[0], 1)

    def test_no_switch_without_a_connection(self):
        with mock.patch.object(accounts, "check", side_effect=BrokerOffline("Keine Verbindung")):
            code, text = self.run_cli("wechseln", "ibkr", tty=True, answer="j")
        self.assertEqual((code, load_config(self.config).broker), (1, "paper"))
        self.assertIn("Keine Verbindung", text)


class AppTests(Base):
    """Der Wechsel aus der App: über den Server, mit Rückfrage."""

    def setUp(self):
        super().setUp()
        self.hold(self.state)
        self.chats = []
        patch = mock.patch.object(app, "_chat", lambda home: self.chats.append(mock.Mock(home=home)) or self.chats[-1])
        patch.start()
        self.addCleanup(patch.stop)
        self.server = app.AppServer(Home(self.config, self.state), port=0).start()
        self.addCleanup(self.server.stop)

    def post(self, action="broker", **body):
        request = urllib.request.Request(f"http://127.0.0.1:{self.server.port}/api/profile/{action}", json.dumps(body).encode(),
                                         {"X-TRB-Token": self.server.token})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=20) as answer:
            return json.load(answer)

    def test_asks_first_and_then_shows_the_new_account(self):
        where = self.server.url()
        with mock.patch.object(accounts, "check"):
            for sell, text in ((False, "AAPL hält er dort bis zum Stop oder Ziel"), (True, "AAPL verkauft er dort")):
                answer = self.post(id="ibkr", verkaufen=sell)
                self.assertFalse(answer["ok"])
                self.assertIn(text, answer["warnung"])
            self.assertEqual((load_config(self.config).broker, self.server.home.state), ("paper", self.state))
            self.assertTrue(self.post(id="ibkr", verkaufen=True, bestaetigt=True)["ok"])
        cfg = load_config(self.config)
        self.assertEqual((cfg.broker, cfg.sell_old), ("ibkr", True))
        self.assertEqual({self.server.home.state, self.server.data.state, self.server.person.home.state, self.server.chat.home.state}, {self.ibkr})
        self.assertEqual(self.server.url(), where)  # das offene Fenster bleibt gültig
        self.chats[0].stop_all.assert_called_once()
        self.chats[1].start.assert_called_once()
        status = {p["id"]: (p["status"], p["wechselbar"]) for p in self.server.person.lesen()["plattformen"]}
        self.assertEqual((status["ibkr"], status["paper"], status["scalable"]), (("aktiv", False), ("bereit", True), ("geplant", False)))

    def test_only_a_clear_yes_switches(self):
        with mock.patch.object(accounts, "check"):
            for yes in ("true", 1, None):
                self.assertFalse(self.post(id="ibkr", bestaetigt=yes)["ok"])
        for wrong in ("scalable", "../state"):
            self.assertNotIn("warnung", self.post(id=wrong, bestaetigt=True))
        self.assertEqual(load_config(self.config).broker, "paper")

    def test_refuses_without_a_connection(self):
        with mock.patch.object(accounts, "check", side_effect=BrokerOffline("Keine Verbindung")):
            answer = self.post(id="ibkr", bestaetigt=True)
        self.assertEqual((answer["ok"], answer["text"]), (False, "Keine Verbindung."))
        self.assertEqual(load_config(self.config).broker, "paper")

    def test_new_account_has_no_made_up_value_and_the_old_one_stays_visible(self):
        accounts.switch(self.config, self.state, "ibkr")
        accounts.follow(self.state, load_config(self.config))
        shown = app.account(self.ibkr, datetime.now(timezone.utc))
        self.assertFalse(shown["exists"])
        [old] = shown["auslauf"]
        self.assertEqual((old["broker"], old["verkaufen"], [p["symbol"] for p in old["positionen"]]), ("Paper-Trading", False, ["AAPL"]))
        self.assertEqual(app.account(self.state, datetime.now(timezone.utc))["auslauf"], [])

    def test_missing_package_is_installed_on_request(self):
        with mock.patch.dict(sys.modules, {"ib_async": None}):
            answer = self.post(id="ibkr", bestaetigt=True)
        self.assertEqual((answer["ok"], answer["paket_fehlt"], load_config(self.config).broker), (False, True, "paper"))
        done = mock.Mock(returncode=0)
        with mock.patch.object(accounts.subprocess, "run", return_value=done) as run:
            self.assertTrue(self.post("broker-paket", id="ibkr")["ok"])
            self.assertFalse(self.post("broker-paket", id="requests")["ok"])
        self.assertEqual([c.args[0][-1] for c in run.call_args_list], [REQUIREMENT])
        done.returncode, done.stderr = 1, "Suche\nERROR: kein Netz"
        with mock.patch.object(accounts.subprocess, "run", return_value=done):
            self.assertIn("kein Netz", self.post("broker-paket", id="ibkr")["text"])

    def test_package_matches_the_project_file(self):
        project = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text())
        self.assertEqual(project["project"]["optional-dependencies"]["ibkr"], [REQUIREMENT])

    def test_follows_a_switch_at_the_terminal(self):
        accounts.switch(self.config, self.state, "ibkr")
        self.server.follow()
        self.assertEqual(self.server.home.state, self.ibkr)
        self.config.write_text("kaputt = [")
        self.server.follow()  # mitten im Bearbeiten unlesbar: beim Konto bleiben
        self.assertEqual((self.server.home.state, len(self.chats)), (self.ibkr, 2))


@unittest.skipUnless(HAS_LIB, "ib_async ist nicht installiert")
class InteractiveBrokersTests(Base):
    """Der unveränderte Durchlauf des Bots, Orders gehen über ib_async an den Simulator."""

    def setUp(self):
        super().setUp()
        self.sim = GatewaySim()
        self.sim.start()
        self.addCleanup(self.sim.stop)
        self.sim.set_price("AAPL", self.bars[-1].close)
        self.put(self.ibkr, "repertoire.json", REPERTOIRE)

    def step(self, factor=1.0, folder=None, **options):
        self.sim.set_price("AAPL", round(self.bars[-1].close * factor, 2))
        return run_paper_step(folder or self.ibkr, ["AAPL"], fetch=lambda s: self.bars, live_price=self.live(factor), port=self.sim.port,
                              notify=lambda *a: True, **options)

    def open_orders(self):
        return sorted(o.order.orderType for o in self.sim.orders if not o.done)

    def test_buy_protect_and_stop(self):
        report = self.step()
        self.assertIn("Interactive Brokers, Papierkonto", report)
        self.assertIn("AAPL", self.get(self.ibkr, "broker.json")["positions"], report)
        self.assertEqual(self.open_orders(), ["LMT", "STP"])
        self.assertGreater(self.get(self.ibkr)["open"]["AAPL"]["ratio"], 1.9)
        count = len(self.sim.orders)
        self.step()
        self.assertEqual(len(self.sim.orders), count)  # der nächste Durchlauf ändert nichts
        self.step(0.8, decide=False)
        self.assertEqual((self.get(self.ibkr, "broker.json")["positions"], self.open_orders()), ({}, []))
        self.assertEqual([c["symbol"] for c in self.get(self.ibkr)["closed"]], ["AAPL"])
        self.assertEqual(list(self.state.iterdir()), [])  # nichts davon im öffentlichen Ordner
        for path in self.ibkr.iterdir():
            self.assertNotIn(self.sim.account.encode(), path.read_bytes(), path.name)

    def test_sell_after_leaving_this_broker(self):
        self.step()
        self.assertIn("AAPL", self.get(self.ibkr, "broker.json")["positions"])
        runner = self.get(self.ibkr)
        self.put(self.ibkr, "runner.json", runner | {"auslauf": {"verkaufen": True}})
        self.step(1.01)
        self.assertEqual((self.get(self.ibkr, "broker.json")["positions"], self.open_orders()), ({}, []))

    def test_gateway_not_running(self):
        port, before = self.sim.port, self.get(self.ibkr, "repertoire.json")
        self.sim.stop()
        text = run_paper_step(self.ibkr, ["AAPL"], fetch=lambda s: self.bars, port=port, notify=lambda *a: True)
        self.assertIn("Kein Durchlauf", text)
        self.assertIn("broker_problem", self.get(self.ibkr))
        self.assertFalse((self.ibkr / "broker.json").exists())
        self.assertEqual(self.get(self.ibkr, "repertoire.json"), before)

    def test_connection_lost_in_the_middle_keeps_the_purchase(self):
        from trbstfa.broker.ibkr import IBKRBroker
        update, seen = IBKRBroker.update_price, []

        def drops(broker, symbol, *args, **kwargs):
            seen.append(symbol) if symbol not in seen else None
            if symbol == "MSFT":
                raise BrokerOffline("Verbindung verloren")
            return update(broker, symbol, *args, **kwargs)

        self.sim.set_price("AAPL", round(self.bars[-1].close, 2))
        with mock.patch.object(IBKRBroker, "update_price", drops):
            text = run_paper_step(self.ibkr, ["AAPL", "MSFT", "KO"], fetch=lambda s: self.bars, live_price=self.live(), port=self.sim.port)
        self.assertEqual(seen, ["AAPL", "MSFT"])
        self.assertIn("Abgebrochen bei MSFT", text)
        self.assertIn("AAPL", self.get(self.ibkr, "broker.json")["positions"])
        self.assertIn("AAPL", self.get(self.ibkr)["open"])

    def test_app_checks_the_connection_from_its_own_thread(self):
        """Der Server der App beantwortet jede Anfrage in einem eigenen Thread, dort gibt es keine Ereignisschleife."""
        self.config.write_text(f'[broker]\nname = "paper"\nport = {self.sim.port}\n')
        account, answers = Account(Home(self.config, self.state)), []
        for confirmed in (False, True):
            thread = threading.Thread(target=lambda: answers.append(account.broker_wechseln("ibkr", bestaetigt=confirmed)))
            thread.start()
            thread.join(20)
        self.assertEqual([(a["ok"], "warnung" in a) for a in answers], [(False, True), (True, False)], answers)
        self.assertEqual((load_config(self.config).broker, len(self.sim.orders)), ("ibkr", 0))

    def test_check_command_touches_no_order(self):
        self.step()
        count, saved = len(self.sim.orders), (self.ibkr / "broker.json").read_bytes()
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(commands._check(Config(broker="ibkr", broker_port=self.sim.port)), 0)
        self.assertIn("Verbunden mit dem Papierkonto", out.getvalue())
        self.assertNotIn(self.sim.account, out.getvalue())
        self.assertEqual((len(self.sim.orders), (self.ibkr / "broker.json").read_bytes()), (count, saved))


if __name__ == "__main__":
    unittest.main()
