"""Mitteilungen: Nur der Dauerbetrieb meldet, nur für das echte Depot, und ein Klick führt an die richtige Stelle."""

import json
import plistlib
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import conftest
from test_assistant import home_in

from trbstfa import launcher, macapp, monitor, notify
from trbstfa.assistant.session import ProviderError
from trbstfa.broker.base import BrokerError
from trbstfa.models import Bar
from trbstfa.paper_runner import _load, _save, run_paper_step

TAGE = [Bar(datetime(2026, 1, 1, 21, tzinfo=timezone.utc) + timedelta(days=i), 100, 101, 99, 100, 1e6) for i in range(260)]


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.home = home_in(self.root / "bot") if (self.root / "bot").mkdir() is None else None
        self.gerufen = []

    def app(self, home) -> Path:
        """Eine eingerichtete Mac-App, die zu diesem Bot gehört."""
        app = self.root / "Programme" / "TRB-STFA.app"
        (app / "Contents").mkdir(parents=True, exist_ok=True)
        (app / "Contents" / "Info.plist").write_bytes(plistlib.dumps(macapp._info(home)))
        for p in (mock.patch.object(macapp, "_orte", lambda: (self.root / "leer", self.root / "Programme")), mock.patch.object(macapp.sys, "platform", "darwin"),
                  mock.patch.object(macapp, "installiert", conftest.INSTALLIERT), mock.patch.object(notify, "_mac", conftest.MAC),
                  mock.patch.object(notify.platform, "system", lambda: "Darwin"), mock.patch.object(notify, "push", lambda *a: False),
                  mock.patch.object(macapp.subprocess, "run", lambda args, **k: self.gerufen.append(args) or SimpleNamespace(returncode=0))):
            self.enterContext(p)
        return app


class MessageTest(Base):
    def loss(self, **more):
        """Ein Depot, das beim nächsten Durchlauf 13 % unter dem Start liegt."""
        state = self.home.state
        run_paper_step(state, ["AAPL"], fetch=lambda s: TAGE)
        runner = _load(state / "runner.json", {})
        _save(state / "runner.json", {**runner, "start_capital": runner["last_equity"] / 0.869})
        run_paper_step(state, ["AAPL"], fetch=lambda s: TAGE, **more)
        return _load(state / "runner.json", {})

    def test_a_run_without_the_service_tells_nobody(self):
        self.app(self.home)
        runner = self.loss()
        self.assertEqual((self.gerufen, runner["milestones"], runner.get("notifications")), ([], [], None))

    def test_one_message_even_when_several_steps_are_crossed(self):
        app = self.app(self.home)
        runner = self.loss(notify=notify.fuer(self.home.state))
        self.assertEqual(runner["milestones"], [-3, -5, -10])
        [eintrag] = runner["notifications"]
        self.assertEqual((eintrag["title"], eintrag["art"], eintrag["rendite_pct"], eintrag["channels"]), ("Depot 10 % im Minus", "verlust", -13.1, ["Mac"]))
        self.assertEqual(self.gerufen, [["open", "-g", "-a", str(app), "trbstfa://meldung"]])
        [datei] = (self.home.data / "mitteilungen").iterdir()
        abgelegt = json.loads(datei.read_text(encoding="utf-8"))
        self.assertEqual((abgelegt["title"], int(abgelegt["t"])), (eintrag["title"], int(datetime.fromisoformat(eintrag["time"]).timestamp())))

    def test_a_copy_stays_silent(self):
        """Kopien des Bots liegen in anderen Ordnern. Ihre Depots gehen den Anwender nichts an."""
        self.app(self.home)
        (self.root / "kopie").mkdir()
        self.home = home_in(self.root / "kopie")
        runner = self.loss(notify=notify.fuer(self.home.state))
        self.assertEqual((self.gerufen, runner["milestones"]), ([], []))

    def test_the_service_passes_the_messenger_on(self):
        seen = []
        with mock.patch.object(monitor, "run_paper_step", lambda *a, **k: seen.append(k["notify"])), mock.patch.object(monitor, "run_lab"), \
                mock.patch("trbstfa.dashboard.build_dashboard"):
            monitor.cycle(self.home.state, ["AAPL"], None, True, datetime(2026, 12, 29, 14, tzinfo=timezone.utc))
        self.assertTrue(callable(seen[0]))

    def test_broker_problem_is_told_once_and_kept(self):
        told = []
        with mock.patch("trbstfa.paper_runner.open_broker", side_effect=BrokerError("Keine Verbindung")), \
                mock.patch("trbstfa.paper_runner.OFFLINE_NOTICE", timedelta(0)):
            for _ in range(3):
                run_paper_step(self.home.state, ["AAPL"], notify=lambda *a: told.append(a) or ["Mac"])
        self.assertEqual(len(told), 1)
        self.assertEqual(_load(self.home.state / "runner.json", {})["notifications"][0]["art"], "broker")


class WindowTest(Base):
    def test_command_opens_the_own_window(self):
        app = self.app(self.home)
        with mock.patch.object(launcher, "ensure", side_effect=AssertionError("das Fenster fragt selbst")):
            launcher.run(self.home, "chart", "RHM.DE")
        self.assertEqual(self.gerufen, [["open", "-a", str(app), "trbstfa://zeigen?area=chart&symbol=RHM.DE"]])

    def test_rebuilt_only_after_a_change(self):
        app = self.app(self.home)
        self.assertFalse(macapp.veraltet(self.home))
        info = plistlib.loads((app / "Contents" / "Info.plist").read_bytes())
        (app / "Contents" / "Info.plist").write_bytes(plistlib.dumps({**info, "TRBBau": "alt"}))
        self.assertTrue(macapp.veraltet(self.home))
        with mock.patch.object(macapp, "einrichten", side_effect=ProviderError("Es fehlt etwas")):
            self.assertTrue(launcher._own_window(self.home, None, None))  # dann eben mit der alten

    def test_no_restart_while_the_ai_answers(self):
        laufend, gestoppt = {"pid": 1, "url": "http://127.0.0.1:1/#token=x", "code": -1}, []
        self.home.data.mkdir()
        for antwortet, erwartet in ((True, []), (False, [1])):
            with mock.patch.object(launcher, "running", side_effect=[laufend, laufend]), mock.patch.object(launcher, "_answering", lambda url: antwortet), \
                    mock.patch.object(launcher, "stop", lambda home: gestoppt.append(1)), mock.patch.object(launcher.subprocess, "Popen"):
                self.assertEqual(launcher.ensure(self.home, patient=True), laufend["url"])
            self.assertEqual(gestoppt, erwartet)

    def test_other_systems_are_told_why_not(self):
        with mock.patch.object(macapp.sys, "platform", "linux"), self.assertRaises(ProviderError):
            macapp.einrichten(self.home)


if __name__ == "__main__":
    unittest.main()
