"""Der Branch paper-state ist öffentlich: keine Kurse, keine Schlagzeilen."""

import json
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from test_assistant import home_in

from trbstfa import monitor, view
from trbstfa.assistant.prompt import situation_parts
from trbstfa.dashboard import build_dashboard

TITLE = "Schlagzeile \"einer\" Zeitung für alle"


def git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, check=True).stdout


class PublicStateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.state = self.root / "state"
        git(self.root, "init", "-q", "--bare", "origin.git")
        git(self.root, "clone", "-q", str(self.root / "origin.git"), "state")
        (self.state / "runner.json").write_text(json.dumps({"news_log": [
            {"symbol": "KO", "reason": f"kein Einfluss: {TITLE}", "headlines": [{"title": TITLE, "link": "https://example.org/a"}]}], "open": {}}))

    def test_headlines_stay_on_the_computer(self):
        for text in ("eins", "zwei"):
            (self.state / "bericht.md").write_text(f"{text} {TITLE}")
            (self.state / "learnings.json").write_text(json.dumps([{"reason": TITLE}]))
            monitor.sync_up(self.state, "handel")
        public = git(self.root / "origin.git", "log", "-p", "paper-state")
        self.assertIn("kein Einfluss", public)
        self.assertIn("zwei", public)
        self.assertNotIn("Zeitung", public)
        self.assertNotIn("example.org", public)
        self.assertEqual(json.loads((self.state / "runner.json").read_text())["news_log"][0]["headlines"][0]["title"], TITLE)
        self.assertIn(TITLE, (self.state / "bericht.md").read_text())

    def test_dashboard_is_private(self):
        (self.state / "dashboard.html").write_text("alt")
        out = build_dashboard(self.state, [], lambda s: [])
        self.assertEqual(out.resolve(), (self.root / "data" / "dashboard.html").resolve())
        self.assertTrue(out.exists())
        self.assertFalse((self.state / "dashboard.html").exists())

    def runs(self, minutes=320, laptop_after=None, laptop_for=1):
        """Vertretung mit gestellter Uhr. laptop_after: nach so vielen Läufen meldet sich der Rechner, laptop_for: so oft."""
        git(self.root, "clone", "-q", str(self.root / "origin.git"), "laptop")
        clock, done = [datetime(2026, 12, 23, 14, tzinfo=timezone.utc)], []
        laptop_runs = []

        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return clock[0].astimezone(tz)

        def cycle(state, symbols, brain, decide, now, settings, auswahl=None):
            done.append((decide, settings.risk_level))
            (state / "bericht.md").write_text(f"Lauf {len(done)}")
            return "handel"

        def sleep(seconds):
            clock[0] += timedelta(seconds=seconds)
            if len(done) == laptop_after and len(laptop_runs) < laptop_for:
                laptop_runs.append(clock[0])
                laptop = self.root / "laptop"
                git(laptop, "fetch", "-q", "origin")
                git(laptop, "checkout", "-q", "origin/paper-state")
                (laptop / "bericht.md").write_text(f"Laptop {len(laptop_runs)}")
                with mock.patch.dict("os.environ", {"GIT_COMMITTER_DATE": f"{int(clock[0].timestamp())} +0000"}):
                    monitor.sync_up(laptop, "handel")
        with mock.patch.object(monitor, "cycle", cycle), mock.patch.object(monitor, "datetime", Clock), \
                mock.patch.object(monitor, "time", SimpleNamespace(time=lambda: clock[0].timestamp(), sleep=sleep)):  # nur hier, git wartet echt
            return monitor.stand_in(self.state, ["KO"], minutes), done

    def test_stand_in_until_the_time_is_up_or_the_market_closes(self):
        (self.state / "runner.json").write_text(json.dumps({"risk_level": 7}))
        again, done = self.runs(minutes=60)
        self.assertTrue(again)
        self.assertEqual([d for d, _ in done], [True, False, False, False])
        self.assertEqual(done[0][1], 7)

    def test_stand_in_ends_at_market_close(self):
        again, done = self.runs(minutes=9999)  # 15 bis 22 Uhr Wien
        self.assertFalse(again)
        self.assertEqual(len(done), 28 + 1)  # und einmal der Tagesabschluss um 22:15

    def test_stand_in_leaves_when_the_computer_is_back(self):
        again, done = self.runs(laptop_after=2, laptop_for=99)
        self.assertFalse(again)
        self.assertEqual(len(done), 2)
        self.assertIn("Laptop", git(self.root / "origin.git", "log", "-1", "--format=%s", "paper-state"))

    def test_a_single_run_of_the_computer_only_pauses_the_stand_in(self):
        again, done = self.runs(minutes=120, laptop_after=2)
        self.assertTrue(again)
        self.assertEqual(len(done), 2 + 4)  # Läufe nach 0 und 15 Minuten, Rechner nach 30, weiter nach 60, 75, 90 und 105

    def test_last_close(self):
        for now, due in (((24, 0, 30), "2026-12-23"), ((23, 21, 14), "2026-12-22"), ((23, 21, 15), "2026-12-23"), ((27, 12, 0), "2026-12-25")):
            self.assertEqual(monitor.last_close(datetime(2026, 12, *now, tzinfo=timezone.utc)), due)

    def test_the_close_waits_for_the_internet(self):
        """Ohne Kurse gälte der Abschluss sonst als erledigt, und die neuen Versuche fehlten einen Tag."""
        night, before = datetime(2026, 12, 24, 1, tzinfo=timezone.utc), (self.state / "runner.json").read_text()
        with mock.patch.object(monitor, "run_paper_step") as step, mock.patch.object(monitor, "run_lab") as lab, \
                mock.patch.object(monitor, "fetch_bars", side_effect=OSError("nodename nor servname provided")):
            self.assertEqual(monitor.cycle(self.state, ["KO"], None, True, night), monitor.NO_PRICES)
        self.assertFalse(step.called or lab.called)
        self.assertEqual((self.state / "runner.json").read_text(), before)

    def test_missed_close_is_made_up_at_night_once_and_separately(self):
        steps, archived = [], []

        class Recorder:
            def end_of_day(self, *args):
                archived.append(args[0])
        night = datetime(2026, 12, 24, 1, tzinfo=timezone.utc)
        with mock.patch.object(monitor, "run_paper_step", lambda *a, **k: steps.append("live_price" in k)), \
                mock.patch.object(monitor, "run_lab"), mock.patch("trbstfa.dashboard.build_dashboard"), \
                mock.patch.object(monitor, "fetch_bars", return_value=["Kerze"]):
            kinds = [monitor.cycle(self.state, ["KO"], None, True, night, recorder=r) for r in (None, None, Recorder(), Recorder())]
        self.assertEqual(kinds, ["tagesabschluss", "nachrichten"] * 2)
        self.assertEqual((steps, archived), ([False, True] * 2, [["KO"]]))
        runner = json.loads((self.state / "runner.json").read_text())
        self.assertEqual((runner["daily_stand_in"], runner["daily_done"]), ("2026-12-23", "2026-12-23"))


class CheckedTests(unittest.TestCase):
    def check(self, last, now, by="Rechner"):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "runner.json").write_text(json.dumps({"checked": {"time": last.isoformat(), "by": by}}))
            return view.pruefung(Path(tmp), now)

    def test_warning(self):
        at = lambda day, hour, minute=0: datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)
        self.assertFalse(self.check(at(23, 14), at(23, 14, 30))["warnung"])
        late = self.check(at(23, 11, 31), at(23, 13, 41))
        self.assertTrue(late["warnung"])
        self.assertIn("2 Std. 10 Min.", late["text"])
        self.assertTrue(self.check(at(23, 11, 31), at(23, 22))["warnung"], "der Börsentag ist nicht bis zum Schluss geprüft")
        self.assertFalse(self.check(at(25, 22), at(27, 12))["warnung"], "am Wochenende ändert sich kein Kurs")
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(view.pruefung(Path(tmp), at(23, 12)))

    def test_terminal_and_ai_say_the_same(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = home_in(tmp)
            for days, late in ((9, True), (0, False)):
                seen = datetime.now(timezone.utc) - timedelta(days=days)
                (home.state / "runner.json").write_text(json.dumps({"checked": {"time": seen.isoformat(), "by": "Rechner"}}))
                s = view.snapshot(home.state)
                self.assertEqual((s.late, s.checked), (late, seen))
                self.assertEqual("betrieb" in situation_parts(home), late)
                if find_spec("rich"):
                    from trbstfa.tui.pages import waiting_for_you
                    self.assertEqual(any("zuletzt am" in line for line in waiting_for_you(home, s)), late)


if __name__ == "__main__":
    unittest.main()
