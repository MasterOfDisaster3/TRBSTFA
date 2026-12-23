"""trading-bot: ein Server je Depot, im Hintergrund, mit sauberem Ende."""

import contextlib
import io
import os
import shutil
import stat
import tempfile
import time
import unittest
import urllib.request
from importlib.util import find_spec
from pathlib import Path
from unittest import mock

from test_assistant import home_in

from trbstfa import cli, launcher
from trbstfa.assistant.home import find_home
from trbstfa.assistant.session import ProviderError


@unittest.skipUnless(find_spec("trbstfa.app") and os.name == "posix", "braucht die App")
class LauncherTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = home_in(folder.name)
        self.addCleanup(lambda: launcher.stop(self.home))
        # Der Server startet in einem anderen Ordner, ein relativer PYTHONPATH gälte dort nicht.
        path = mock.patch.dict(os.environ, {"PYTHONPATH": str(Path(launcher.__file__).resolve().parents[1])})
        path.start()
        self.addCleanup(path.stop)

    def test_second_call_uses_the_running_app_and_an_update_restarts_it(self):
        self.assertIsNone(launcher.running(self.home))
        url = launcher.ensure(self.home)
        first = launcher.running(self.home)
        self.assertEqual(launcher.ensure(self.home), url)
        self.assertEqual(launcher.running(self.home)["pid"], first["pid"])
        self.assertEqual(stat.S_IMODE((self.home.data / "app.json").stat().st_mode), 0o600)
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url.split("#")[0], timeout=10) as answer:
            self.assertEqual(answer.status, 200)
        with mock.patch.object(launcher, "_code", lambda: -1):
            launcher.ensure(self.home)
        self.assertNotEqual(launcher.running(self.home)["pid"], first["pid"])
        self.assertTrue(launcher.stop(self.home))
        self.assertIsNone(launcher.running(self.home))
        self.assertFalse((self.home.data / "app.json").exists())
        self.assertFalse(launcher.stop(self.home))

    def test_command_opens_the_wanted_place(self):
        opened, out = [], io.StringIO()
        with mock.patch.object(launcher, "ensure", lambda home: "http://127.0.0.1:1/#token=x"), \
                mock.patch.object(launcher, "show", lambda url, browser: opened.append((url, browser))), contextlib.redirect_stdout(out):
            where = ["--config", str(self.home.config), "--state", str(self.home.state)]
            self.assertEqual(cli.main(["app", *where, "--area", "chart", "--symbol", "rhm.de"]), 0)
            self.assertEqual(cli.main([]), 0)
        self.assertEqual(opened, [("http://127.0.0.1:1/#token=x&area=chart&symbol=RHM.DE", False), ("http://127.0.0.1:1/#token=x", False)])
        self.assertIn("trading-bot stop", out.getvalue())

    def test_failed_start_names_the_reason(self):
        with mock.patch.object(launcher.sys, "executable", shutil.which("false")), self.assertRaises(ProviderError) as caught:
            launcher.ensure(self.home)
        self.assertIn("app.log", caught.exception.hint)


class HomeTest(unittest.TestCase):
    def test_foreign_config_in_the_current_folder_is_ignored(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, clear=False):
            os.environ.pop("TRBSTFA_HOME", None)
            root = Path(folder).resolve()
            (root / "bot").mkdir()
            bot = home_in(root / "bot")
            (root / "config.toml").write_text('model = "gpt"\n')
            with mock.patch.dict(os.environ, {"TRBSTFA_HOME": str(root / "bot")}), contextlib.chdir(root):
                self.assertEqual(find_home().config, bot.config)
            with contextlib.chdir(root / "bot"):
                self.assertEqual(find_home().config, bot.config)


if __name__ == "__main__":
    unittest.main()
