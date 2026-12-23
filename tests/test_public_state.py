"""Der Branch paper-state ist öffentlich: keine Kurse, keine Schlagzeilen."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from trbstfa import monitor
from trbstfa.dashboard import build_dashboard

TITLE = "Schlagzeile einer Zeitung"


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
            {"symbol": "KO", "reason": "kein Einfluss", "headlines": [{"title": TITLE, "link": "https://example.org/a"}]}], "open": {}}))

    def test_headlines_stay_on_the_computer(self):
        for text in ("eins", "zwei"):
            (self.state / "bericht.md").write_text(text)
            monitor.sync_up(self.state, "handel")
        public = git(self.root / "origin.git", "log", "-p", "paper-state")
        self.assertIn("kein Einfluss", public)
        self.assertIn("zwei", public)
        self.assertNotIn(TITLE, public)
        self.assertNotIn("example.org", public)
        self.assertIn(TITLE, (self.state / "runner.json").read_text())

    def test_dashboard_is_private(self):
        (self.state / "dashboard.html").write_text("alt")
        out = build_dashboard(self.state, [], lambda s: [])
        self.assertEqual(out.resolve(), (self.root / "data" / "dashboard.html").resolve())
        self.assertTrue(out.exists())
        self.assertFalse((self.state / "dashboard.html").exists())


if __name__ == "__main__":
    unittest.main()
