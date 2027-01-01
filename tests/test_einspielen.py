"""Einspieldienst (Auftrag „eine Stelle für Änderungen“): nur vorwärts, geprüft, gesichert, mit Rückweg; Daten nie zurück.

Seit der Aufbauentscheidung „einfacher, mit kurzer Pause für den Bot“: jede Fassung in einem eigenen Ordner, umgeschaltet wird nur ein
Verweis. Git, rsync und pytest in der Wegwerfkopie sind echt. Nachgestellt sind nur GitHub (ein nacktes Repo daneben) und der Dienst: Er schreibt
wie `trbstfa watch` seine betrieb.json samt Durchlaufmeldung, hält dessen Sperre und schreibt sein Protokoll.
Das Installieren der Pakete ist nachgestellt, es bräuchte das Netz.
"""

import contextlib
import json
import os
import plistlib
import re
import resource
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import pytest

from trbstfa import betrieb, cli, einspielen, monitor, paper_runner
from trbstfa.broker import BrokerError
from trbstfa.journal import Journal
from trbstfa.models import Bar, Fill, Side
from trbstfa.view import VIENNA

REPO = Path(__file__).resolve().parents[1]
ABEND = datetime(2026, 12, 30, 22, 50, tzinfo=VIENNA)  # Mittwoch
DEPOT = {"cash": 7412.55, "positions": {"AAPL": {"quantity": 6, "avg_price": 251.3, "stop_loss": 238.7, "take_profit": 281.4}}, "last_prices": {"AAPL": 255.0}}


def sh(folder, *args):
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


class World:
    """GitHub (origin), die Werkstatt, aus der neue Fassungen kommen, der Programmordner und der Ordner des Bots."""

    def __init__(self, tmp):
        self.origin, self.work, self.program, self.bot = tmp / "origin.git", tmp / "werkstatt", tmp / "programm", tmp / "bot"
        self.backups, self.now = tmp / "sicherungen", ABEND
        self.broken: dict[str, str] = {}  # Fassung → wie ihr Start scheitert: Absturz, ohne Kurse oder danach beendet
        self.builds: list[str] = []
        self.side_effect = lambda commit: None
        self.started: list[str] = []
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.work)], check=True, capture_output=True)
        files = {".gitignore": ".venv/\n__pycache__/\n", "src/trbstfa/einspielen.py": "", "tests/test_ok.py": "def test_ok():\n    pass\n"}
        self.first = self.commit(files)
        for name, text in {"state/broker.json": json.dumps(DEPOT), "config.toml": "[trading]\nrisk_level = 3\n", "data/ki.json": "{}",
                           "data/versuche.jsonl": '{"id":1}\n', "data/app.json": '{"token":"geheim"}', "data/app.log": "x",
                           "data/konten/ibkr/broker.json": "{}", "data/training/kerzen.jsonl": "{}\n", "logs/watch.log": ""}.items():
            (self.bot / name).parent.mkdir(parents=True, exist_ok=True)
            (self.bot / name).write_text(text)
        journal = Journal(self.bot / "state" / "journal.sqlite")
        journal.conn.close()
        self.lock = betrieb.Lock(self.bot / "data" / betrieb.LOCK)
        assert einspielen.locked(self.setup(), lambda s: einspielen.set_up(s, str(self.origin))) == 0, self.log()
        self.boot(self.first)

    def build(self, setup, folder, env):
        self.builds.append(folder.name)
        python = folder / ".venv" / "bin" / "python"  # ein Link allein verlöre die Pakete des Testlaufs
        python.parent.mkdir(parents=True)
        python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
        python.chmod(0o755)

    def commit(self, files, message="neu"):
        for name, text in files.items():
            (self.work / name).parent.mkdir(parents=True, exist_ok=True)
            (self.work / name).write_text(text)
        sh(self.work, "add", "-A")
        sh(self.work, "commit", "-qm", message)
        sh(self.work, "push", "-q", "origin", "HEAD:main")
        return sh(self.work, "rev-parse", "HEAD")

    def boot(self, commit):
        """Was monitor.watch beim Start und im ersten Durchlauf hinterlässt, oder wie er scheitert."""
        self.started.append(commit)
        how = self.broken.get(commit)
        log = self.bot / "logs" / "watch.log"
        self.lock.close()
        self.lock = betrieb.Lock(self.bot / "data" / betrieb.LOCK)
        with log.open("a") as fh:
            if how == "Absturz":
                fh.write("Traceback (most recent call last):\n  ImportError: kaputt\n")
                return
            now = self.now.astimezone(timezone.utc).isoformat(timespec="seconds")
            info = {"pid": len(self.started), "seit": now, "fassung": {"commit": commit}} | ({} if how == "ohne Kurse" else {"durchlauf": now})
            (self.bot / "data" / betrieb.INFO).write_text(json.dumps(info))
            fh.write(f"TRBSTFA Dauerbetrieb: Takt 300 s\n{self.now:%Y-%m-%d %H:%M:%S} nachrichten\n")
        if how != "beendet":
            assert self.lock.take()

    def restart(self, label):
        commit = self.head()
        self.boot(commit)
        self.side_effect(commit)

    def setup(self, **more):
        return einspielen.Setup(program=self.program, bot=self.bot, backups=self.backups, clock=lambda: self.now.astimezone(timezone.utc),
                                restart=self.restart, build=self.build, wait=0.5, **more)

    def run(self, mode="abends", **more):
        return einspielen.locked(self.setup(**more), lambda s: einspielen.run(s, mode), einspielen.copy_private)

    def back(self, target=None):
        return einspielen.locked(self.setup(), lambda s: einspielen.go_back(s, target))

    def switch_by_hand(self, commit, boot=True):
        """Was ein abgebrochener Wechsel hinterlässt: der fertige Ordner und der schon umgesetzte Verweis."""
        setup = self.setup()
        sh(setup.repo, "fetch", "-q", "origin")
        einspielen.relink(setup.current, einspielen.prepare(setup, commit))
        if boot:
            self.boot(commit)

    def head(self):
        return (self.program / "aktuell").resolve().name

    def release(self, commit):
        return self.program / "fassungen" / commit

    def branch(self):
        return sh(self.origin, "for-each-ref", "--format=%(objectname)", "refs/heads/betrieb")

    def log(self):
        return (self.bot / "data" / "einspielen.log").read_text()

    def data(self):
        return {n: (self.bot / n).read_bytes() for n in ("state/broker.json", "config.toml", "data/versuche.jsonl")}


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


def test_new_version_is_tested_backed_up_started_and_published(world):
    new, before = world.commit({"neu.txt": "1"}), world.data()
    assert world.run() == 0, world.log()
    assert world.head() == new == world.started[-1] == world.branch() == (world.program / "dienst").resolve().name
    assert sh(world.release(new), "rev-parse", "HEAD") == new and sh(world.release(world.first), "status", "--porcelain") == ""
    (copy,) = world.backups.iterdir()
    assert (copy / "bot" / "state" / "broker.json").read_bytes() == before["state/broker.json"]
    assert (copy / "bot" / "config.toml").exists() and not (copy / "bot" / "data" / "app.json").exists()
    assert not (copy / "programm" / "neu.txt").exists() and not (copy / "programm" / ".venv").exists()  # der Stand davor
    assert world.data() == before and world.builds == [world.first, new]


def test_unchanged_files_are_only_linked_and_old_backups_stay(world):
    world.commit({"neu.txt": "1"})
    assert world.run() == 0
    world.commit({"neu.txt": "2"})
    world.now = world.now.replace(day=31)
    assert world.run() == 0, world.log()
    old, new = sorted(world.backups.iterdir(), key=lambda p: p.stat().st_mtime)
    assert (old / "bot" / "data" / "training" / "kerzen.jsonl").stat().st_ino == (new / "bot" / "data" / "training" / "kerzen.jsonl").stat().st_ino


def test_nothing_new_means_no_restart(world):
    assert world.run() == 0
    assert world.started == [world.first] and world.branch() == world.first and not world.backups.exists() and len(world.builds) == 1


def test_failing_tests_leave_the_bot_alone(world):
    world.commit({"tests/test_ok.py": "def test_ok():\n    assert False\n"})
    assert world.run() == 1
    assert world.head() == world.first and world.started == [world.first] and world.branch() == "" and not world.backups.exists()
    assert "Tests nicht bestanden" in world.log()


def test_tests_get_no_keys_and_cannot_open_windows(world, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", "/echte/anmeldung")
    monkeypatch.setenv("PYTEST_ADDOPTS", "--deselect tests/test_ok.py::test_zwei")
    monkeypatch.setenv("TRBSTFA_TWELVEDATA_KEY", "geheim")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "geheim")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "jemand")
    test = ("import os, shutil\n\ndef test_ok():\n"
            "    assert not [k for k in os.environ if k.endswith('_KEY') or k.startswith('GIT_')]\n"
            "    assert os.environ['XDG_CONFIG_HOME'].startswith(os.environ['HOME']) and 'PYTEST_ADDOPTS' not in os.environ\n"
            "    assert 'ersatz' in shutil.which('osascript') and 'ersatz' in shutil.which('open')\n")
    world.commit({"tests/test_ok.py": test})
    assert world.run() == 0, world.log()


@pytest.mark.parametrize("fehler", ["Absturz", "ohne Kurse", "beendet"])
def test_a_start_without_a_successful_pass_goes_back(world, fehler):
    """Freigegeben ist ein sauberer Durchlauf binnen 150 s, sonst läuft wieder die vorige Fassung."""
    new = world.commit({"neu.txt": "1"})
    world.broken[new] = fehler
    assert world.run() == 1
    assert world.head() == world.first == world.started[-1] == world.branch()
    assert f"Der Bot läuft wieder mit {world.first[:7]}" in world.log() and "BOT PRÜFEN" not in world.log()


@pytest.mark.parametrize("fehler", ["Portfolio", "Brokerkonto", "neues Konto", "Einstellungen", "Aufzeichnung gekürzt"])
def test_changed_data_goes_back_and_keeps_the_data(world, fehler):
    """Auftrag: Portfolio und Einstellungen vergleichen, Daten nie von selbst zurückspielen. Auch Konten im Auslauf zählen."""
    assert world.run() == 0
    new = world.commit({"neu.txt": "1"})
    path, text = {"Portfolio": ("state/broker.json", json.dumps({**DEPOT, "cash": 1.0})),
                  "Brokerkonto": ("data/konten/ibkr/broker.json", json.dumps({"cash": 2.0})),
                  "neues Konto": ("data/konten/alpaca/broker.json", json.dumps({"cash": 2.0})),
                  "Einstellungen": ("config.toml", "[trading]\nrisk_level = 9\n"),
                  "Aufzeichnung gekürzt": ("data/versuche.jsonl", "")}[fehler]
    (world.bot / "data" / "konten" / "alpaca").mkdir()
    world.side_effect = lambda commit: commit == new and (world.bot / path).write_text(text)
    assert world.run() == 1
    assert world.head() == world.first == world.started[-1] == world.branch()
    assert "BOT PRÜFEN: Die Daten weichen ab" in world.log() and (world.bot / path).read_text() == text


def test_an_unconfirmed_way_back_is_repeated_before_anything_else(world):
    assert world.run() == 0
    new = world.commit({"neu.txt": "1"})
    world.broken = {new: "Absturz", world.first: "ohne Kurse"}  # auch die alte schafft gerade keinen Durchlauf
    assert world.run() == 1
    notes = json.loads((world.bot / "data" / "einspielen.json").read_text())
    assert notes["offen"] == {"alt": world.first, "neu": new} and "gesperrt" not in notes
    del world.broken[world.first]
    del world.broken[new]
    starts = len(world.started)
    assert world.run() == 0, world.log()
    assert world.started[starts:] == [world.first, new] and world.head() == new == world.branch()


def test_an_interrupted_switch_returns_even_if_the_next_candidate_is_red(world):
    assert world.run() == 0
    new = world.commit({"neu.txt": "1"})
    world.switch_by_hand(new)  # Strom weg nach dem Neustart, vor dem Vergleich
    (world.bot / "data" / "einspielen.json").write_text(json.dumps({"offen": {"alt": world.first, "neu": new}, "fassung": world.first}))
    world.commit({"tests/test_ok.py": "def test_ok():\n    assert False\n"})
    assert world.run() == 1
    assert world.head() == world.first == world.started[-1] == world.branch()
    assert "Tests nicht bestanden" in world.log()


def test_a_failed_version_is_not_tried_again_until_a_newer_one(world):
    new = world.commit({"neu.txt": "1"})
    world.broken[new] = "Absturz"
    assert world.run() == 1
    starts = len(world.started)
    assert world.run() == 0 and len(world.started) == starts and "gesperrt" in world.log()
    fixed = world.commit({"neu.txt": "2"})
    assert world.run() == 0, world.log()
    assert world.head() == fixed == world.branch()


def test_a_rejected_push_is_a_failure_and_made_up_later(world):
    hook = world.origin / "hooks" / "update"
    hook.write_text('#!/bin/sh\n[ "$1" != refs/heads/betrieb ]\n')
    hook.chmod(0o755)
    new = world.commit({"neu.txt": "1"})
    assert world.run() == 1
    assert world.head() == new and world.branch() == "" and "noch nicht nachgeführt" in world.log() and f"Eingespielt: {new[:7]}" in world.log()
    hook.unlink()
    assert world.run("sichern") == 0, world.log()  # unabhängig vom nächsten Einspielen
    assert world.branch() == new


def test_every_version_keeps_its_own_packages_so_the_way_back_needs_no_network(world):
    """Auftrag: Der vorige Stand bleibt startfähig, ohne erneutes Installieren."""
    new = world.commit({"neu.txt": "1"})
    world.broken[new] = "Absturz"
    installer = []
    world.side_effect = lambda _: installer.append((world.program / "dienst").resolve().name)
    assert world.run() == 1
    assert world.head() == world.first == world.started[-1] and installer == [world.first, world.first]  # erst Bestätigtes wird Dienst
    assert world.builds == [world.first, new] and (world.release(world.first) / ".venv" / "bin" / "python").exists()


class PowerCut(BaseException):
    """Kein except Exception fängt das, wie beim Ausschalten."""


@pytest.mark.parametrize("wo", ["beim Bauen", "beim Umsetzen des Verweises"])
def test_a_cut_leaves_a_complete_version_to_start(world, wo):
    """Auftrag: Rückweg. Verweise zeigen immer auf einen vollständigen Ordner, ein halb gebauter wird nicht benutzt."""
    new = world.commit({"neu.txt": "1"})
    replace = os.replace

    def cut(source, target):
        if Path(target).name == "aktuell":
            raise PowerCut
        replace(source, target)

    def half(setup, folder, env):
        (folder / "halb").write_text("x")
        raise PowerCut
    setup = world.setup()
    setup.build = half if wo == "beim Bauen" else world.build
    with mock.patch.object(einspielen.os, "replace", cut), pytest.raises(PowerCut):
        einspielen.locked(setup, lambda s: einspielen.run(s, "abends"))
    assert world.head() == world.first and (world.program / "aktuell" / ".venv" / "bin" / "python").exists()
    assert world.run() == 0, world.log()
    assert world.head() == new == world.branch()
    if wo == "beim Bauen":
        (aside,) = world.program.glob(f"fassungen/{new}-abgebrochen-*")
        assert (aside / "halb").exists() and not (world.release(new) / "halb").exists()


def test_foreign_changes_in_a_version_survive_the_way_back(world):
    """Aufbauentscheidung: Rückweg und Einspieldienst löschen nie fremde Änderungen."""
    new = world.commit({"neu.txt": "1"})
    assert world.run() == 0
    for commit in (world.first, new):
        (world.release(commit) / "tests" / "test_ok.py").write_text("# von Hand\n")
        (world.release(commit) / "eigenes.txt").write_text("von Hand\n")
    assert world.back() == 0, world.log()
    assert world.head() == world.first
    for commit in (world.first, new):
        assert (world.release(commit) / "tests" / "test_ok.py").read_text() == "# von Hand\n" and (world.release(commit) / "eigenes.txt").exists()


def test_the_way_back_starts_from_a_fresh_process_even_if_the_new_version_is_broken(world):
    """Aufbauentscheidung: Dienst und Handbefehl laden nie Code aus dem gewechselten Ordner. `dienst` enthält hier den echten Code."""
    shutil.copytree(REPO / "src" / "trbstfa", world.work / "src" / "trbstfa", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    good = world.commit({})
    assert world.run() == 0, world.log()
    broken = world.commit({"src/trbstfa/einspielen.py": "def halb(", "src/trbstfa/betrieb.py": "def halb("})
    world.switch_by_hand(broken, boot=False)
    (world.bot / "data" / "einspielen.json").write_text(json.dumps({"offen": {"alt": good, "neu": broken}, "fassung": good}))
    driver = """
import sys, datetime, pathlib
from trbstfa import einspielen
program, bot, now = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), datetime.datetime.fromisoformat(sys.argv[3])
def restart(_):
    info = {"pid": 4711, "seit": now.isoformat(), "fassung": {"commit": (program / "aktuell").resolve().name}, "durchlauf": now.isoformat()}
    (bot / "data" / "betrieb.json").write_text(__import__("json").dumps(info))
setup = einspielen.Setup(program, bot, bot.parent / "s", clock=lambda: now, restart=restart, wait=0.1)
assert einspielen.locked(setup, lambda s: einspielen.go_back(s, None)) == 0
print(einspielen.__file__)
"""
    code = (world.program / "dienst").resolve() / "src"  # wie der Verweis, den pip in dessen .venv schreibt
    assert (world.program / "dienst").resolve().name == good
    done = subprocess.run([sys.executable, "-c", driver, str(world.program), str(world.bot), ABEND.isoformat()], capture_output=True, text=True,
                          env={**os.environ, "PYTHONPATH": str(code)}, cwd=world.bot)
    assert done.stdout.strip().endswith(str(world.release(good).resolve() / "src" / "trbstfa" / "einspielen.py")), done.stderr
    assert world.head() == good and f"Der Bot läuft wieder mit {good[:7]}" in world.log()


def test_the_predecessor_of_the_same_version_is_no_proof_of_a_restart(world):
    """Freigegeben ist ein sauberer Durchlauf des neu gestarteten Bots, nicht die Meldung des alten aus derselben Sekunde."""
    new = world.commit({"neu.txt": "1"})
    assert world.run() == 0, world.log()
    (world.bot / "data" / "einspielen.json").write_text(json.dumps({"offen": {"alt": new, "neu": world.first}, "fassung": new}))
    world.restart = lambda _: None
    assert world.back() == 1 and "BOT PRÜFEN" in world.log()


@pytest.mark.parametrize("fall", ["Sicherung scheitert", "Bot bucht endlos"])
def test_a_failed_precheck_never_restarts_even_on_the_same_commit(world, fall, monkeypatch):
    """Auftrag: Scheitert die Sicherung, bleibt der Bot unverändert, auch wenn `aktuell` schon auf dem Ziel steht."""
    new = world.commit({"neu.txt": "1"})
    world.switch_by_hand(new, boot=False)  # der Bot läuft noch mit der vorigen Fassung
    running = betrieb.Lock(world.bot / "data" / betrieb.PASSING)
    if fall == "Sicherung scheitert":
        (world.bot / "state" / "broker.json").write_text("{")
    else:
        monkeypatch.setattr(einspielen, "PASS_WAIT", 0)
        assert running.take()
    assert world.run() == 1
    running.close()
    assert world.started == [world.first] and "Rückweg" not in world.log()


@pytest.mark.parametrize("fall", ["offener Wechsel", "Verweis", "Abschluss", "Abschluss bei voller Platte", "Fehlermarke"])
def test_a_failed_save_leaves_the_confirmed_version_running(world, fall):
    """Auftrag: Was sich nicht speichern oder umstellen lässt, gilt nicht als eingespielt: Vorher startet nichts neu, danach geht es
    noch im selben Lauf zurück."""
    new = world.commit({"neu.txt": "1"})
    if fall == "Fehlermarke":
        world.side_effect = lambda commit: commit == new and (world.bot / "config.toml").write_text("anders\n")
    replace, failed = os.replace, []

    def full(source, target):
        name = Path(target).name
        notes = json.loads(Path(source).read_text()) if name == einspielen.STATE else {}
        hit = {"offener Wechsel": bool(notes.get("offen")), "Verweis": name == "aktuell",
               "Fehlermarke": bool((notes.get("offen") or {}).get("fehler"))}.get(fall, notes.get("fassung") == new)
        if hit and not failed:
            failed.append(name)
            raise OSError("kein Platz")
        replace(source, target)

    def log(path, *args, **more):
        if failed and fall == "Abschluss bei voller Platte" and Path(path).name == einspielen.LOG:
            raise OSError("kein Platz")
        return open(path, *args, **more)
    with mock.patch.object(einspielen.os, "replace", full), mock.patch.object(einspielen, "open", log, create=True):
        assert world.run() == 1
    state = world.bot / "data" / einspielen.STATE
    saved = json.loads(state.read_text()) if state.exists() else {}
    assert failed and world.head() == world.first == world.started[-1] and not saved.get("offen")
    assert (world.program / "dienst").resolve().name == world.first and world.branch() != new
    if fall in ("offener Wechsel", "Verweis"):
        assert world.started == [world.first] and "Rückweg" not in world.log()
    else:  # ein reiner Speicherfehler sperrt die neue Fassung nicht
        assert world.started == [world.first, new, world.first]
        assert (new in saved.get("gesperrt", [])) == (fall == "Fehlermarke")


@pytest.mark.parametrize("weg", ["Rückweg von Hand", "Abbruch nach dem Abschluss"])
def test_the_installer_follows_the_confirmed_version(world, weg):
    """Aufbauentscheidung: Der Dienst läuft aus der bestätigten Fassung, ohne dafür den Bot neu zu starten."""
    new = world.commit({"neu.txt": "1"})
    service = lambda: (world.program / "dienst").resolve().name
    if weg == "Rückweg von Hand":
        assert world.run() == 0 and service() == new
        assert world.back() == 0 and service() == world.first
        return
    said = einspielen.say

    def cut(setup, text):
        said(setup, text)
        if text.startswith("Eingespielt:"):
            raise PowerCut
    with mock.patch.object(einspielen, "say", cut), mock.patch.object(einspielen, "follow", lambda _: True), pytest.raises(PowerCut):
        world.run()
    starts = len(world.started)
    assert service() == world.first and world.run() == 0 and service() == new and len(world.started) == starts


@pytest.mark.parametrize("schaden", ["config.toml", "Buch abgeschnitten", "Buch fehlt", "Buch ist null", "Buch ist eine Liste"])
def test_a_way_back_cut_short_still_blocks_the_faulty_version(world, schaden):
    """Auftrag: Rückweg. Der schon festgestellte Datenfehler überlebt den Abbruch."""
    assert world.run() == 0
    new = world.commit({"neu.txt": "1"})
    book = world.bot / "state" / "broker.json"
    damage = {"config.toml": lambda: (world.bot / "config.toml").write_text("anders\n"),
              "Buch abgeschnitten": lambda: book.write_text("{"), "Buch fehlt": book.unlink,
              "Buch ist null": lambda: book.write_text("null"), "Buch ist eine Liste": lambda: book.write_text("[]")}[schaden]
    world.side_effect = lambda commit: commit == new and damage()

    def cut(*_, **__):
        raise PowerCut
    with mock.patch.object(einspielen, "way_back", cut), pytest.raises(PowerCut):
        world.run()
    assert world.run() == 0, world.log()
    assert world.head() == world.first == world.started[-1] and "gesperrt" in world.log() and world.started.count(new) == 1


@pytest.mark.parametrize("github", ["lehnt ab", "schweigt"])
def test_the_way_back_by_hand_needs_no_github(world, github):
    """Auftrag: Rückweg von Hand, nie zur Handelszeit: Auf GitHub wartet er erst, wenn die vorige Fassung läuft."""
    new = world.commit({"neu.txt": "1"})
    assert world.run() == 0
    sh(world.setup().repo, "remote", "set-url", "origin", str(world.program / "weg.git"))
    fetch = einspielen.fetch

    def silent(setup):
        world.now = world.now.replace(day=31, hour=15, minute=30)  # die Netzfrist lief bis zum Handelsbeginn
        fetch(setup)
    world.now = world.now.replace(day=31, hour=15, minute=15)
    with mock.patch.object(einspielen, "fetch", silent if github == "schweigt" else fetch):
        assert world.back() == 1  # nur der Zweig betrieb bleibt offen und wird gemeldet
    assert world.head() == world.first == world.started[-1] != new
    assert "GitHub nicht erreichbar" in world.log() and "noch nicht nachgeführt" in world.log()


def test_a_version_published_since_the_last_run_does_not_undo_the_way_back(world):
    """Auftrag: Rückweg von Hand. Auch was dieser Rechner erst danach von GitHub erfährt, spielt der nächste Lauf nicht ein."""
    world.commit({"neu.txt": "1"})
    assert world.run() == 0
    newer = world.commit({"neu.txt": "2"})
    assert world.back() == 0 and world.run() == 0, world.log()
    assert world.head() == world.first and newer not in world.started


@pytest.mark.parametrize("befehl", ["lauf", "zurueck"])
def test_each_command_settles_with_github_once(world, befehl):
    """Auftrag: ein Abschluss je Lauf. Ein zweiter Abruf wartete noch einmal die Netzfrist ab oder machte den fertigen Lauf rot."""
    world.commit({"neu.txt": "1"})
    assert world.run() == 0
    world.commit({"neu.txt": "2"})
    real, asked = einspielen.publish, []
    with mock.patch.object(einspielen, "publish", lambda s: asked.append(1) or real(s)):
        assert (world.run() if befehl == "lauf" else world.back()) == 0, world.log()
    assert asked == [1]


def test_the_stand_in_branch_does_not_wait_for_the_second_copy(world, tmp_path):
    new = world.commit({"neu.txt": "1"})
    (tmp_path / "ablage").mkdir()
    seen, copy = [], einspielen.copy_private
    with mock.patch.object(einspielen, "copy_private", lambda s: seen.append(world.branch()) or copy(s)):
        assert world.run(private=tmp_path / "ablage" / "trbstfa") == 0, world.log()
    assert seen == [new]


@pytest.mark.parametrize("stelle", ["Anlegen", "Prüfung", "Abschluss"])
def test_a_backup_that_hangs_outside_rsync_gives_the_bot_back_its_lock(world, stelle, monkeypatch):
    """Aufbauentscheidung: kurze Pause. Die Frist gilt für den ganzen Schritt, und was sie riss, gilt auch später nicht als fertig."""
    world.commit({"neu.txt": "1"})
    monkeypatch.setattr(einspielen, "PAUSE", 1)
    hang, check, rename = threading.Event(), einspielen.unreadable, Path.rename
    late = []

    def wait():
        hang.wait(10)
        late.append(threading.current_thread())

    def stuck_check(*args):
        wait()
        return check(*args)

    mkdir, real_rsync, sent = Path.mkdir, einspielen.subprocess.run, []

    def stuck_mkdir(path, *args, **more):
        if path.name.endswith("-unvollstaendig") and not late:
            wait()
        return mkdir(path, *args, **more)

    def watched(command, **more):
        if command[0] == "rsync":
            sent.append(command)
        return real_rsync(command, **more)

    def stuck_rename(path, target):
        if path.name.endswith("-unvollstaendig") and not late:
            wait()
        return rename(path, target)
    stuck = {"Anlegen": mock.patch.object(Path, "mkdir", stuck_mkdir), "Prüfung": mock.patch.object(einspielen, "unreadable", stuck_check),
             "Abschluss": mock.patch.object(Path, "rename", stuck_rename)}[stelle]
    with stuck, mock.patch.object(einspielen.subprocess, "run", watched):
        assert world.run() == 1
        assert free(world.bot) and world.started == [world.first] and "dauert länger als 1 s" in world.log()
        before = len(sent)
        hang.set()
        while not late:
            time.sleep(0.01)
        late[0].join()
        assert len(sent) == before  # nach dem gemeldeten Abbruch wird nichts mehr übertragen
    assert all(p.name.endswith("-unvollstaendig") for p in world.backups.iterdir()) and "Gesichert:" not in world.log()


def test_missing_packages_leave_the_bot_alone(world):
    world.commit({"neu.txt": "1"})

    def offline(*_):
        raise einspielen.Halt("Pakete ließen sich nicht vorbereiten: kein Netz")
    setup = world.setup()
    setup.build = offline
    assert einspielen.locked(setup, lambda s: einspielen.run(s, "abends")) == 1
    assert world.head() == world.first and world.started == [world.first]


@pytest.mark.parametrize("datei", ["state/broker.json", "state/journal.sqlite"])
def test_an_unreadable_backup_stops_before_the_switch(world, datei):
    """Auftrag: Scheitern die Tests oder die Sicherung, bleibt der Bot unverändert."""
    world.commit({"neu.txt": "1"})
    (world.bot / datei).write_bytes((world.bot / datei).read_bytes()[:40])  # mitten im Schreiben kopiert
    assert world.run() == 1
    assert world.head() == world.first and world.started == [world.first] and "Sicherung unbrauchbar" in world.log()
    assert all(p.name.endswith("-unvollstaendig") for p in world.backups.iterdir())


def test_the_backup_holds_a_readable_book_and_journal(world):
    world.commit({"neu.txt": "1"})
    assert world.run() == 0, world.log()
    (copy,) = world.backups.iterdir()
    assert json.loads((copy / "bot" / "state" / "broker.json").read_text()) == DEPOT
    db = sqlite3.connect(copy / "bot" / "state" / "journal.sqlite")
    assert db.execute("SELECT count(*) FROM fills").fetchone() == (0,)
    db.close()


def test_the_backup_waits_until_the_bot_has_finished_its_pass(world):
    """Auftrag: Sicherung als Rückhalt fürs Portfolio. Erst das Journal, dann das Buch: Beides muss aus demselben Durchlauf stammen."""
    world.commit({"neu.txt": "1"})
    running = betrieb.Lock(world.bot / "data" / betrieb.PASSING)
    assert running.take()
    journal = Journal(world.bot / "state" / "journal.sqlite")
    journal.record_fill(Fill(ABEND, "AAPL", Side.SELL, 6, 281.4, "USD", 1.0, 0.92, "Take-Profit"))
    journal.conn.close()
    sold = {**DEPOT, "cash": 9100.95, "positions": {}}
    pause, done = time.sleep, []

    def finish_the_pass(seconds):
        if not done:
            (world.bot / "state" / "broker.json").write_text(json.dumps(sold))
            running.close()
            done.append(True)
        pause(seconds)
    with mock.patch.object(betrieb.time, "sleep", finish_the_pass):
        assert world.run() == 0, world.log()
    (copy,) = world.backups.iterdir()
    assert json.loads((copy / "bot" / "state" / "broker.json").read_text()) == sold
    db = sqlite3.connect(copy / "bot" / "state" / "journal.sqlite")
    assert db.execute("SELECT symbol, side, quantity FROM fills").fetchall() == [("AAPL", "sell", 6.0)]
    db.close()


def free(bot):
    lock = betrieb.Lock(bot / "data" / betrieb.PASSING)
    try:
        return lock.take()
    finally:
        lock.close()


def test_the_bot_stands_still_for_backup_and_switch_and_runs_again_before_the_second_copy(world, tmp_path):
    """Aufbauentscheidung: anhalten, lokal sichern, neu starten; die zweite Kopie erst danach. Gewartet wird höchstens PAUSE."""
    world.commit({"neu.txt": "1"})
    real, seen, at_restart = einspielen.rsync, [], []

    def watched(sources, target, *options, timeout):
        seen.append((target.is_relative_to(world.backups), free(world.bot), len(world.started), timeout <= einspielen.PAUSE))
        real(sources, target, *options, timeout=timeout)
    world.side_effect = lambda commit: at_restart.append(free(world.bot))
    with mock.patch.object(einspielen, "rsync", watched):
        assert world.run(private=tmp_path / "zweite") == 0, world.log()
    assert seen == [(True, False, 1, True), (True, False, 1, True), (False, True, 2, False)] and at_restart == [False]


def test_a_backup_that_hangs_gives_the_bot_back_its_lock(world):
    world.commit({"neu.txt": "1"})
    assert world.run() == 0, world.log()
    world.commit({"neu.txt": "2"})
    run, complete = subprocess.run, {p.name for p in world.backups.iterdir()}

    def hang(command, **more):
        if command[0] == "rsync":
            raise subprocess.TimeoutExpired(command, more["timeout"])
        return run(command, **more)
    with mock.patch.object(einspielen.subprocess, "run", hang):
        assert world.run() == 1
    assert free(world.bot) and len(world.started) == 2 and "dauert länger als" in world.log()
    (partial,) = {p.name for p in world.backups.iterdir()} - complete
    assert partial.endswith("-unvollstaendig") and complete <= {p.name for p in world.backups.iterdir()}


def test_the_next_backup_works_within_the_file_limit_of_a_launchd_service(world):
    """Auftrag: Sicherung mit --link-dest durch den launchd-Dienst. Im Probelauf brach so die dritte mit „Too many open files“ ab,
    hier mit 600 geänderten Dateien schon die zweite."""
    records = world.bot / "data" / "training"
    for i in range(600):
        (records / f"tag{i}.jsonl").write_text(f"{i}\n")
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (256, hard))  # so startet launchd einen Dienst auf macOS
    try:
        assert world.run("sichern") == 0, world.log()
        for record in records.iterdir():
            os.utime(record, (0, 0))  # gleicher Inhalt, neue Zeit: wie der Programmordner nach einer neuen Fassung
        assert world.run("sichern") == 0, world.log()
    finally:
        resource.setrlimit(resource.RLIMIT_NOFILE, (soft, hard))


@pytest.mark.parametrize("warten", ["auf den Bot", "auf die Sicherung"])
def test_a_wait_that_runs_into_market_hours_switches_nothing(world, warten):
    """Auftrag: nie zur Handelszeit neu starten. Die Uhr zählt nach dem Warten, nicht davor."""
    world.commit({"neu.txt": "1"})
    real = einspielen.rsync if warten == "auf die Sicherung" else betrieb.passing

    def late(*args, **more):
        world.now = world.now.replace(day=31, hour=15, minute=25)
        return real(*args, **more)
    target = (einspielen, "rsync") if warten == "auf die Sicherung" else (einspielen.betrieb, "passing")
    with mock.patch.object(*target, late):
        assert world.run() == 1
    assert world.head() == world.first and world.started == [world.first] and "Handelszeit" in world.log()
    notes = world.bot / "data" / "einspielen.json"
    assert not notes.exists() or not json.loads(notes.read_text()).get("offen")


def test_a_bot_that_does_not_know_the_lock_is_not_copied_while_it_runs(world):
    """Die erste Sicherung vor der Umstellung: Ein älterer Bot schriebe mitten in die Kopie."""
    sh(world.work, "rm", "-q", "src/trbstfa/einspielen.py")
    older = world.commit({"a": "1"})
    world.boot(older)
    sh(world.setup().repo, "fetch", "-q", "origin")
    assert world.run("sichern") == 1 and not world.backups.exists() and "erst seinen Dienst beenden" in world.log()
    world.lock.close()
    assert world.run("sichern") == 0, world.log()


def test_a_book_step_that_never_ends_stops_before_the_switch(world, monkeypatch):
    world.commit({"neu.txt": "1"})
    monkeypatch.setattr(einspielen, "PASS_WAIT", 0)
    running = betrieb.Lock(world.bot / "data" / betrieb.PASSING)
    assert running.take()
    assert world.run() == 1 and world.run("sichern") == 1
    running.close()
    assert world.head() == world.first and world.started == [world.first]
    assert not world.backups.exists() and "Der Durchlauf des Bots endet nicht" in world.log()


def test_manual_paper_step_waits_for_the_backup(tmp_path, monkeypatch):
    """Der Befehl schreibt am selben Depot vorbei am angehaltenen Bot."""
    seen = []
    monkeypatch.chdir(tmp_path)
    with mock.patch.object(cli, "run_paper_step", lambda *a, **k: seen.append(free(tmp_path)) or ""):
        cli.main(["paper-step", "--state", str(tmp_path / "state")])
    assert seen == [False] and free(tmp_path)


KERZEN = [Bar(datetime(2026, 12, day, 21, tzinfo=timezone.utc), 250.0, 256.0, 248.0, 255.0, 1e6) for day in (28, 29, 30)]


def report_of_one_pass(tmp_path, cycle, sync_down=lambda _: None) -> bool:
    """Ein Durchlauf des echten monitor.watch. True, wenn er sich für den Einspieldienst als sauber gemeldet hat."""
    state = tmp_path / "state"
    state.mkdir(exist_ok=True)
    with mock.patch.multiple(monitor, sync_down=sync_down, cycle=cycle, sync_up=mock.DEFAULT, _wait=mock.Mock(side_effect=PowerCut)), \
            pytest.raises(PowerCut):
        monitor.watch(state, ["AAPL"], config=None)
    return "durchlauf" in json.loads((tmp_path / "data" / betrieb.INFO).read_text())


def checked(folder, by="Rechner"):
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (folder / "runner.json").write_text(json.dumps({"checked": {"time": stamp, "by": by}}))


@pytest.mark.parametrize("fall, gemeldet", [("Kurse da", True), ("keine Kurse", False), ("Broker nicht erreichbar", False),
                                           ("Kurs abgewiesen", False)])
def test_the_bot_reports_only_a_pass_with_checked_prices(tmp_path, fall, gemeldet):
    """Freigegeben ist ein sauberer Durchlauf: echter Tagesabschluss, gehaltene Aktie, ein unglaubhafter Kurssprung zählt nicht."""
    state = tmp_path / "state"
    state.mkdir()
    (state / "broker.json").write_text(json.dumps(DEPOT | {"last_prices": {"AAPL": 25.0 if fall == "Kurs abgewiesen" else 255.0}}))

    def fetch(_symbol):
        if fall == "keine Kurse":
            raise OSError("kein Netz")
        return KERZEN
    step = paper_runner.run_paper_step

    def booked(folder, symbols, **options):
        opened = mock.patch.object(paper_runner, "open_broker", side_effect=BrokerError("keine Verbindung"))
        with opened if fall == "Broker nicht erreichbar" else contextlib.nullcontext():
            return step(folder, symbols, fetch=fetch)
    stubs = {"run_paper_step": booked, "run_lab": mock.DEFAULT, "_reachable": lambda: True, "trading": lambda _: False}
    with mock.patch.multiple(monitor, **stubs), mock.patch("trbstfa.dashboard.build_dashboard"):
        assert report_of_one_pass(tmp_path, monitor.cycle) is gemeldet


@pytest.mark.parametrize("fall", ["Kurse des Vorgängers", "Kurse der Vertretung", "paper-step nebenher"])
def test_prices_checked_by_others_are_no_proof(tmp_path, fall):
    """Ein Nachweis derselben Sekunde von Vorgänger, Vertretung oder einem zweiten Befehl zählt nicht."""
    def checked(state, by="Rechner"):
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        (state / "runner.json").write_text(json.dumps({"checked": {"time": stamp, "by": by}}))

    def sync_down(state):
        if fall != "paper-step nebenher":
            checked(state, "GitHub" if fall == "Kurse der Vertretung" else "Rechner")

    def cycle(state, *_):
        if fall == "paper-step nebenher":
            checked(state)
        return "nachrichten"
    assert not report_of_one_pass(tmp_path, cycle, sync_down)


@pytest.mark.parametrize("fall, gemeldet", [("alles da", True), ("Konto nicht erreichbar", False), ("Kurs fehlt", False),
                                           ("Fehler danach", False)])
def test_accounts_winding_down_and_later_steps_belong_to_the_clean_pass(tmp_path, fall, gemeldet):
    """Freigegeben ist ein sauberer Durchlauf: auch das alte Brokerkonto mit Aktien, und gemeldet wird erst am Ende."""
    old = tmp_path / "data" / "konten" / "ibkr"
    old.mkdir(parents=True)
    (old / "broker.json").write_text(json.dumps(DEPOT))
    done = paper_runner.Report("x")
    done.complete = True

    def step(folder, *_, **__):
        incomplete = paper_runner.Report("x")
        return {"Konto nicht erreichbar": "Kein Durchlauf", "Kurs fehlt": incomplete}.get(fall, done)

    def cycle(*_):
        kind = paper_runner.Report("nachrichten")
        kind.complete = True
        return kind
    later = mock.patch("trbstfa.shadow.step", side_effect=OSError("kaputt") if fall == "Fehler danach" else None, return_value=None)
    with mock.patch.object(monitor, "run_paper_step", step), mock.patch.object(monitor.accounts, "winding_down", lambda *_: [old]), later:
        assert report_of_one_pass(tmp_path, cycle) is gemeldet


def test_the_bot_does_not_start_a_pass_while_the_installer_holds_it(tmp_path):
    """Aufbauentscheidung: angehalten wird an der Buchungsgrenze, ohne Sperren im Buchungscode."""
    holder = betrieb.Lock(tmp_path / "data" / betrieb.PASSING)
    assert holder.take()
    events, pause = [], time.sleep

    def release(seconds):
        events.append("wartet")
        holder.close()
        pause(seconds)
    with mock.patch.object(betrieb.time, "sleep", release):
        report_of_one_pass(tmp_path, lambda *_: events.append("Durchlauf") or "nachrichten")
    assert events == ["wartet", "Durchlauf"]


def test_a_hanging_second_target_ends_the_run_and_frees_the_way_back(world, tmp_path):
    """Auftrag: Rückweg von Hand. Ein hängendes Ziel darf keinen späteren Lauf sperren."""
    new = world.commit({"neu.txt": "1"})
    run = subprocess.run
    target = tmp_path / "ablage" / "trbstfa"
    target.parent.mkdir()

    def hang(command, **more):
        if command[0] == "rsync" and command[-1].startswith(str(target)):
            raise subprocess.TimeoutExpired(command, more["timeout"])
        return run(command, **more)
    with mock.patch.object(einspielen.subprocess, "run", hang):
        assert world.run(private=target) == 1
    assert world.head() == new and free(world.bot)
    assert world.back() == 0, world.log()
    assert world.head() == world.first


def test_a_second_target_that_hangs_before_the_copy_frees_the_way_back(world, tmp_path, monkeypatch):
    """Auftrag: Rückweg von Hand. Ein eingehängter Ordner kann schon beim Anlegen hängen, nicht erst in rsync."""
    world.commit({"neu.txt": "1"})
    target = tmp_path / "ablage" / "trbstfa"
    target.parent.mkdir()
    monkeypatch.setattr(einspielen, "COPY", 0.2)
    hang, mkdir = threading.Event(), Path.mkdir

    late, run, sent = [], einspielen.subprocess.run, []

    def stuck(path, *args, **more):
        if path.is_relative_to(target) and not late:
            late.append(threading.current_thread())
            hang.wait(10)
        return mkdir(path, *args, **more)

    def watched(command, **more):
        if command[0] == "rsync" and command[-1].startswith(str(target)):
            sent.append(command)
        return run(command, **more)
    with mock.patch.object(Path, "mkdir", stuck), mock.patch.object(einspielen.subprocess, "run", watched):
        started = time.monotonic()
        assert world.run(private=target) == 1 and time.monotonic() - started < 8
        assert world.back() == 0, world.log()
        hang.set()
        late[0].join()
    assert world.head() == world.first and not sent  # die freigegebene Sperre gehört schon anderen


@pytest.mark.parametrize("vorige", [None, "noch älter"])
def test_way_back_by_hand_after_a_cut_returns_to_the_last_confirmed_version(world, vorige):
    """Auftrag: Rückweg von Hand. Bei offenem Wechsel ist das die bestätigte Fassung, nicht die davor."""
    new = world.commit({"neu.txt": "1"})
    world.switch_by_hand(new)
    notes = {"offen": {"alt": world.first, "neu": new}, "fassung": world.first} | ({"vorige": "0" * 40} if vorige else {})
    (world.bot / "data" / "einspielen.json").write_text(json.dumps(notes))
    assert world.back() == 0, world.log()
    assert world.head() == world.first == world.started[-1] == world.branch()
    assert world.run() == 0 and world.head() == world.first


def test_backup_only_mode_reports_an_open_switch_and_starts_nothing(world):
    """Freigabekarte: Mit „jedes Mal fragen“ sichert der unbeaufsichtigte Dienst nur."""
    new = world.commit({"neu.txt": "1"})
    world.switch_by_hand(new, boot=False)
    (world.bot / "data" / "einspielen.json").write_text(json.dumps({"offen": {"alt": world.first, "neu": new}, "fassung": world.first}))
    assert world.run("sichern") == 1
    assert world.started == [world.first] and world.head() == new and len(list(world.backups.iterdir())) == 1
    assert "BOT PRÜFEN" in world.log() and json.loads((world.bot / "data" / "einspielen.json").read_text())["offen"]["neu"] == new


@pytest.mark.parametrize("weg", ["Rückweg von Hand", "Fehler nach dem Neustart"])
def test_a_cut_right_after_a_way_back_does_not_bring_the_version_back(world, weg):
    """Auftrag: Rückweg. Die verlassene Fassung bleibt gesperrt, auch wenn gleich danach Schluss ist."""
    new = world.commit({"neu.txt": "1"})
    if weg == "Rückweg von Hand":
        assert world.run() == 0
    else:
        world.broken[new] = "Absturz"
    said = einspielen.say

    def cut(setup, text):
        said(setup, text)
        if text.startswith(("Eingespielt:", "Der Bot läuft wieder")):
            raise PowerCut
    with mock.patch.object(einspielen, "say", cut), pytest.raises(PowerCut):
        world.back() if weg == "Rückweg von Hand" else world.run()
    world.broken.clear()
    assert world.run() == 0, world.log()
    assert world.head() == world.first == world.started[-1]


def test_new_records_are_no_deviation(world):
    new = world.commit({"neu.txt": "1"})
    world.side_effect = lambda commit: (world.bot / "data" / "versuche.jsonl").open("a").write('{"id":2}\n')
    assert world.run() == 0, world.log()
    assert world.head() == new


def test_manual_way_back_stays_until_a_newer_version(world):
    new = world.commit({"neu.txt": "1"})
    assert world.run() == 0
    assert world.back() == 0, world.log()
    assert world.head() == world.first == world.branch() == world.started[-1]
    assert world.run() == 0 and world.head() == world.first
    newer = world.commit({"neu.txt": "2"})
    assert world.run() == 0 and world.head() == newer != new


def test_manual_way_back_tests_a_version_that_never_ran(world):
    """Ein nächtliches Einspielen überspringt Fassungen. Nur bestätigt gelaufene gehen ungeprüft zurück."""
    skipped = world.commit({"tests/test_ok.py": "def test_ok():\n    assert False\n"})
    new = world.commit({"tests/test_ok.py": "def test_ok():\n    pass\n"})
    assert world.run() == 0, world.log()
    assert world.back(skipped) == 1 and world.head() == new and "Tests nicht bestanden" in world.log()
    assert world.back(world.first) == 0 and world.head() == world.first


def test_manual_way_back_refuses_a_version_without_the_service(world):
    sh(world.work, "rm", "-q", "src/trbstfa/einspielen.py")
    old = world.commit({"a": "1"})
    new = world.commit({"src/trbstfa/einspielen.py": "", "b": "1"})
    world.switch_by_hand(new)
    assert world.back(old) == 1 and world.head() == new and "Einspieldienst noch nicht" in world.log()


@pytest.mark.parametrize("wann, erlaubt", [
    ("2026-12-30 15:19", True), ("2026-12-30 15:30", False), ("2026-12-30 22:44", False), ("2026-12-30 22:45", True),
    ("2026-12-30 15:25", False),                # Neustart und Rückweg reichten hinein
    ("2027-01-02 18:00", True),                 # Samstag
    ("2027-03-22 14:45", False)])               # Europa noch in Winterzeit, New York schon in Sommerzeit
def test_never_while_the_market_is_open(wann, erlaubt):
    assert einspielen.quiet(datetime.fromisoformat(wann).replace(tzinfo=VIENNA)) is erlaubt


def test_in_market_hours_nothing_is_touched(world):
    world.commit({"neu.txt": "1"})
    world.now = world.now.replace(hour=18)
    assert world.run() == 1 and world.run("sichern") == 1 and world.back() == 1
    assert world.head() == world.first and world.started == [world.first] and not world.backups.exists()


@pytest.mark.parametrize("grund", ["nicht vorwärts", "nicht eingerichtet"])
def test_it_stops_before_touching_anything(world, grund):
    if grund == "nicht vorwärts":
        sh(world.work, "checkout", "-q", "--orphan", "anders")
        sh(world.work, "commit", "-qm", "ohne Vorgeschichte")
        sh(world.work, "push", "-qf", "origin", "HEAD:main")
    else:
        world.commit({"neu.txt": "1"})
        (world.program / "aktuell").unlink()
    assert world.run() == 1 and world.started == [world.first]
    assert ("nur vorwärts" if grund == "nicht vorwärts" else "noch nicht eingerichtet") in world.log().replace("Es geht nur", "nur")


def test_saturday_mode_waits_and_catches_up():
    day = lambda text: datetime.fromisoformat(text).replace(tzinfo=VIENNA)
    due = lambda now, last: einspielen.due("samstags", day(now), last and day(last).isoformat())
    assert due("2027-01-02 22:50", "2026-12-26 22:51") and not due("2027-01-01 22:50", "2026-12-26 22:51")
    assert due("2027-01-04 22:50", "2026-12-26 22:51")          # Samstag verschlafen
    assert not due("2027-01-03 22:50", "2027-01-02 22:51")
    assert einspielen.due("abends", day("2027-01-01 22:50"), None) and not einspielen.due("sichern", day("2027-01-02 22:50"), None)


@pytest.mark.parametrize("konto", [False, True])
def test_private_copy_takes_only_listed_data_and_deletes_nothing(world, tmp_path, konto):
    """Auftrag: zweiter Zielordner ohne config.toml, app.json, konten und Zugänge. Freigabekarte: Kontodaten kommen nicht mit."""
    if not konto:
        (world.bot / "data" / "konten" / "ibkr" / "broker.json").unlink()
        (world.bot / "data" / "konten" / "ibkr").rmdir()
    for name, text in {"data/dashboard.html": '<script>{"broker":"ibkr","cash":98765}</script>', "data/chatgpt.json": "geheim",
                       "data/werkstatt/x.key": "geheim", "data/werkstatt/regel.json": "{}", "data/gedaechtnis.jsonl": "{}\n",
                       "data/profil.json": '{"name": "Erika Muster"}'}.items():
        (world.bot / name).parent.mkdir(exist_ok=True)
        (world.bot / name).write_text(text)
    target = tmp_path / "ablage" / "trbstfa"
    (target / "data").mkdir(parents=True)
    (target / "data" / "frueher.txt").write_text("alt")
    assert world.run(private=target) == 0, world.log()
    copied = {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()}
    training = set() if konto else {"data/training/kerzen.jsonl"}  # mit Brokerkonto steht dessen Depot darin
    assert copied == {"data/frueher.txt", "data/ki.json", "data/versuche.jsonl", "data/gedaechtnis.jsonl", "data/werkstatt/regel.json"} | training


def test_missing_second_target_is_reported_but_nothing_is_created(world, tmp_path):
    assert world.run(private=tmp_path / "nicht" / "da" / "ziel") == 1
    assert not (tmp_path / "nicht").exists() and "Zweite Sicherung" in world.log()


def test_template_matches_the_script():
    text = (REPO / "src" / "trbstfa" / "mac" / "einspielen.plist").read_text()
    for name in ("PROGRAMM", "BOT", "SICHERUNGEN", "PRIVAT"):
        text = text.replace(f">{name}</", f">/x/{name.lower()}</").replace(f">{name}/", f">/x/{name.lower()}/")
    for mode in ("abends", "samstags", "sichern"):
        job = plistlib.loads(text.replace(">MODUS<", f">{mode}<").encode())
        args = job["ProgramArguments"]
        parsed = einspielen.parser().parse_args(args[args.index("trbstfa.einspielen") + 1:])
        assert (parsed.command, parsed.modus, parsed.bot) == ("lauf", mode, "/x/bot")
        assert job["StartCalendarInterval"] == {"Hour": 22, "Minute": 50}


def stand_in_step(world, tmp_path, url):
    """Der Schritt „Code holen“ aus paper-trading.yml, mit url als GitHub."""
    flow = (REPO / ".github" / "workflows" / "paper-trading.yml").read_text()
    step = flow.split("- name: Code holen")[1].split("run: |\n")[1].split("\n      - ")[0]
    step = re.sub(r'URL="https://[^"]+"', f'URL="{url}"', step)
    env = {**os.environ, "GITHUB_WORKSPACE": str(tmp_path), "GITHUB_ENV": str(tmp_path / "env"), "GITHUB_STEP_SUMMARY": str(tmp_path / "summary")}
    return subprocess.run(["bash", "-e", "-c", step], cwd=tmp_path, env=env, capture_output=True, text=True)


@pytest.mark.parametrize("zweig", [True, False])
def test_github_stand_in_clones_the_installed_version(world, tmp_path, zweig):
    installed = world.first
    world.commit({"neu.txt": "noch nicht eingespielt"})
    if zweig:
        sh(world.work, "push", "-q", "origin", f"{installed}:refs/heads/betrieb")
    done = stand_in_step(world, tmp_path, f"file://{world.origin}")
    assert done.returncode == 0, done.stderr
    assert sh(tmp_path / "repo", "rev-parse", "HEAD") == (installed if zweig else sh(world.origin, "rev-parse", "main"))


def test_github_stand_in_stops_when_it_cannot_ask_for_the_branch(world, tmp_path):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "git").write_text(f'#!/bin/sh\n[ "$1" = ls-remote ] && exit 128\nexec {shutil.which("git")} "$@"\n')
    (bin_ / "git").chmod(0o755)
    with mock.patch.dict(os.environ, {"PATH": f"{bin_}{os.pathsep}{os.environ['PATH']}"}):
        done = stand_in_step(world, tmp_path, f"file://{world.origin}")
    assert done.returncode == 128 and not (tmp_path / "repo").exists()
