"""Einspieldienst (Auftrag „eine Stelle für Änderungen“): nur vorwärts, geprüft, gesichert, mit Rückweg; Daten nie zurück.

Git, rsync und pytest in der Wegwerfkopie sind echt. Nachgestellt sind nur GitHub (ein nacktes Repo daneben) und der Dienst: Er schreibt
wie `trbstfa watch` seine betrieb.json samt Durchlaufmeldung, hält dessen Sperre und schreibt sein Protokoll.
Das Bauen einer neuen Paket-Umgebung ist nachgestellt, es bräuchte das Netz.
"""

import contextlib
import json
import os
import plistlib
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import pytest

from trbstfa import betrieb, einspielen, monitor, paper_runner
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
        self.broken: dict[str, str] = {}  # Fassung → wie ihr Start scheitert: Absturz, ohne Kurse, alte Kurse oder danach beendet
        self.builds: list[tuple[Path, int]] = []  # gebaute Umgebungen und wie oft der Bot bis dahin gestartet war
        self.side_effect = lambda commit: None
        self.started: list[str] = []
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.work)], check=True, capture_output=True)
        files = {".gitignore": ".venv/\n__pycache__/\n", "pyproject.toml": "[project]\nname = 'bot'\n", "src/trbstfa/einspielen.py": "", "tests/test_ok.py": "def test_ok():\n    pass\n"}
        self.first = self.commit(files)
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.program)], check=True)
        first = tmp / "programm-Umgebungen" / sh(self.program, "rev-parse", "HEAD:pyproject.toml")  # so richtet ARCHITEKTUR.md es ein
        self.environment(first)
        (self.program / ".venv").symlink_to(first)
        for name, text in {"state/broker.json": json.dumps(DEPOT), "config.toml": "[trading]\nrisk_level = 3\n", "data/ki.json": "{}",
                           "data/versuche.jsonl": '{"id":1}\n', "data/app.json": '{"token":"geheim"}', "data/app.log": "x",
                           "data/konten/ibkr/broker.json": "{}", "data/training/kerzen.jsonl": "{}\n", "logs/watch.log": ""}.items():
            (self.bot / name).parent.mkdir(parents=True, exist_ok=True)
            (self.bot / name).write_text(text)
        journal = Journal(self.bot / "state" / "journal.sqlite")
        journal.conn.close()
        self.lock = betrieb.Lock(self.bot / "data" / betrieb.LOCK)
        self.boot(self.first)

    def environment(self, folder):
        (folder / "bin").mkdir(parents=True, exist_ok=True)
        python = folder / "bin" / "python"  # ein Link allein verlöre die Pakete des Testlaufs
        python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
        python.chmod(0o755)

    def build(self, setup, target, work, env):
        self.builds.append((target, len(self.started)))
        self.environment(target)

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
            info = {"seit": now, "fassung": {"commit": commit}} | ({} if how == "ohne Kurse" else {"durchlauf": now})
            (self.bot / "data" / betrieb.INFO).write_text(json.dumps(info))
            fh.write(f"TRBSTFA Dauerbetrieb: Takt 300 s\n{self.now:%Y-%m-%d %H:%M:%S} nachrichten\n")
        if how != "beendet":
            assert self.lock.take()

    def restart(self, label):
        commit = sh(self.program, "rev-parse", "HEAD")
        self.boot(commit)
        self.side_effect(commit)

    def setup(self, **more):
        return einspielen.Setup(program=self.program, bot=self.bot, backups=self.backups, clock=lambda: self.now.astimezone(timezone.utc),
                                restart=self.restart, build=self.build, wait=0.5, **more)

    def run(self, mode="abends", **more):
        return einspielen.locked(self.setup(**more), lambda s: einspielen.run(s, mode))

    def back(self, target=None):
        return einspielen.locked(self.setup(), lambda s: einspielen.go_back(s, target))

    def head(self):
        return sh(self.program, "rev-parse", "HEAD")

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
    assert world.head() == new == world.started[-1] == world.branch()
    (copy,) = world.backups.iterdir()
    assert (copy / "bot" / "state" / "broker.json").read_bytes() == before["state/broker.json"]
    assert (copy / "bot" / "config.toml").exists() and not (copy / "bot" / "data" / "app.json").exists()
    assert not (copy / "programm" / "neu.txt").exists() and not (copy / "programm" / ".venv").exists()  # der Stand davor
    assert world.data() == before and sh(world.program, "worktree", "list").count("\n") == 0  # Testkopie ist weg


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
    assert world.started == [world.first] and world.branch() == world.first and not world.backups.exists()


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


@pytest.mark.parametrize("fehler", ["Portfolio", "Brokerkonto", "Einstellungen", "Aufzeichnung gekürzt"])
def test_changed_data_goes_back_and_keeps_the_data(world, fehler):
    """Auftrag: Portfolio und Einstellungen vergleichen, Daten nie von selbst zurückspielen. Auch Konten im Auslauf zählen."""
    assert world.run() == 0
    new = world.commit({"neu.txt": "1"})
    path, text = {"Portfolio": ("state/broker.json", json.dumps({**DEPOT, "cash": 1.0})),
                  "Brokerkonto": ("data/konten/ibkr/broker.json", json.dumps({"cash": 2.0})),
                  "Einstellungen": ("config.toml", "[trading]\nrisk_level = 9\n"),
                  "Aufzeichnung gekürzt": ("data/versuche.jsonl", "")}[fehler]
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
    sh(world.program, "fetch", "-q", "origin")
    sh(world.program, "checkout", "-q", "--detach", new)
    world.boot(new)  # Strom weg nach dem Neustart, vor dem Vergleich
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


def test_packages_are_ready_before_the_bot_is_touched_and_the_old_ones_stay(world):
    """Auftrag: Fehler nach dem Neustart, vorige Fassung starten. Sie braucht ihre alten Pakete, ohne erneutes Installieren."""
    new = world.commit({"pyproject.toml": "[project]\nname = 'bot'\nversion = '2'\n"})
    world.broken[new] = "Absturz"
    assert world.run() == 1
    link = world.program / ".venv"
    ((built, starts_before),) = world.builds
    assert starts_before == 1 and built.name == sh(world.program, "rev-parse", f"{new}:pyproject.toml")
    assert link.is_symlink() and link.resolve().name == sh(world.program, "rev-parse", f"{world.first}:pyproject.toml")
    assert world.head() == world.first == world.started[-1]
    newer = world.commit({"neu.txt": "1"})
    assert world.run() == 0, world.log()
    assert world.head() == newer and link.resolve() == built.resolve() and len(world.builds) == 1


class PowerCut(BaseException):
    """Kein except Exception fängt das, wie beim Ausschalten."""


def test_a_cut_while_switching_packages_leaves_a_start_path(world):
    """Auftrag: Rückweg. Bot und Einspieldienst starten über .venv/bin/python, auch nach einem Abbruch beim Umsetzen des Links."""
    new = world.commit({"pyproject.toml": "[project]\nname = 'bot'\nversion = '2'\n"})
    replace = os.replace

    def cut(source, target):
        if Path(target).name == ".venv":
            raise PowerCut
        replace(source, target)
    with mock.patch.object(einspielen.os, "replace", cut), pytest.raises(PowerCut):
        world.run()
    assert (world.program / ".venv" / "bin" / "python").exists()
    assert world.run() == 0, world.log()
    assert world.head() == new == world.branch() and (world.program / ".venv").resolve() == world.builds[0][0].resolve()


def test_the_new_environment_keeps_its_installation_and_points_to_the_program_folder(tmp_path):
    """Auftrag: geprüfte Fassung starten. Die .pth-Datei hat die Form, die pip bei `-e` mit src-Layout schreibt."""
    work, program, site = tmp_path / "kopie", tmp_path / "programm", tmp_path / "umgebung" / "lib" / "python3.12" / "site-packages"
    site.mkdir(parents=True)
    pth = site / "__editable__.trbstfa-0.1.0.pth"
    pth.write_text(f"{work.resolve() / 'src'}")
    einspielen.repoint(tmp_path / "umgebung", work, program)
    assert pth.read_text() == str(program / "src")
    with pytest.raises(einspielen.Halt, match="kein Verweis"):
        einspielen.repoint(tmp_path / "umgebung", work, program)


def test_missing_packages_leave_the_bot_alone(world):
    world.commit({"pyproject.toml": "[project]\nname = 'anders'\n"})

    def offline(*_):
        raise einspielen.Halt("Pakete ließen sich nicht vorbereiten: kein Netz")
    setup = world.setup()
    setup.build = offline
    assert einspielen.locked(setup, lambda s: einspielen.run(s, "abends")) == 1
    assert world.head() == world.first and world.started == [world.first]
    assert (world.program / ".venv").resolve().name == sh(world.program, "rev-parse", f"{world.first}:pyproject.toml")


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


def test_the_backup_waits_until_the_bot_has_booked(world):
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


def test_the_bot_can_book_while_the_backup_target_hangs(world):
    """Auftrag: den laufenden Bot nicht aufhalten. Gesperrt ist nur das Kopieren der Bücher in den lokalen Zwischenordner, mit Frist."""
    world.commit({"neu.txt": "1"})
    real, seen = einspielen.rsync, []

    def watched(sources, target, *options, timeout=None):
        seen.append((target.is_relative_to(world.backups), free(world.bot), timeout))
        real(sources, target, *options, timeout=timeout)
    with mock.patch.object(einspielen, "rsync", watched):
        assert world.run("sichern") == 0, world.log()
    assert {(False, False, einspielen.LOCKED), (True, True, None)} == set(seen)


def test_a_copy_of_the_books_that_hangs_gives_the_bot_back_its_lock(world):
    world.commit({"neu.txt": "1"})
    run = subprocess.run

    def hang(command, **more):
        if command[0] == "rsync":
            raise subprocess.TimeoutExpired(command, more["timeout"])
        return run(command, **more)
    with mock.patch.object(einspielen.subprocess, "run", hang):
        assert world.run() == 1
    assert free(world.bot) and world.started == [world.first] and "dauert länger als 60 s" in world.log()


def test_a_bot_that_does_not_know_the_lock_is_not_copied_while_it_runs(world):
    """Die erste Sicherung vor der Umstellung: Ein älterer Bot schriebe mitten in die Kopie."""
    sh(world.work, "rm", "-q", "src/trbstfa/einspielen.py")
    older = world.commit({"a": "1"})
    sh(world.program, "fetch", "-q", "origin")
    world.boot(older)
    assert world.run("sichern") == 1 and not world.backups.exists() and "Dienst anhalten" in world.log()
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
    assert all(p.name.endswith("-unvollstaendig") for p in world.backups.iterdir())
    assert "Der Durchlauf des Bots endet nicht" in world.log()


def test_every_book_step_holds_the_lock(tmp_path):
    """Gegenstück zur Sicherung: auch `trbstfa paper-step` und der Auslauf alter Konten schreiben über run_paper_step."""
    seen = []
    with mock.patch.object(paper_runner, "_step", lambda *a, **k: seen.append(free(tmp_path)) or ""):
        paper_runner.run_paper_step(tmp_path / "state", ["AAPL"])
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


@pytest.mark.parametrize("fall, gemeldet", [("Kurse da", True), ("keine Kurse", False), ("Broker nicht erreichbar", False)])
def test_the_bot_reports_only_a_pass_its_own_booking_completed(tmp_path, fall, gemeldet):
    """Freigegeben ist ein sauberer Durchlauf. Die Art „tagesabschluss“ allein sagt nicht, dass er gelang."""
    def fetch(_symbol):
        if fall == "keine Kurse":
            raise OSError("kein Netz")
        return KERZEN

    def cycle(state, symbols, *_):
        opened = mock.patch.object(paper_runner, "open_broker", side_effect=BrokerError("keine Verbindung"))
        with opened if fall == "Broker nicht erreichbar" else contextlib.nullcontext():
            paper_runner.run_paper_step(state, ["AAPL"], fetch=fetch)
        return "tagesabschluss"
    assert report_of_one_pass(tmp_path, cycle) is gemeldet


@pytest.mark.parametrize("fall", ["Kurse des Vorgängers", "Kurse der Vertretung", "paper-step nebenher"])
def test_prices_checked_by_others_are_no_proof(tmp_path, fall):
    """Ein Nachweis derselben Sekunde von Vorgänger, Vertretung oder einem zweiten Befehl zählt nicht."""
    def sync_down(state):
        if fall != "paper-step nebenher":
            checked(state, "GitHub" if fall == "Kurse der Vertretung" else "Rechner")

    def cycle(state, *_):
        if fall == "paper-step nebenher":
            checked(state)
        return "nachrichten"
    assert not report_of_one_pass(tmp_path, cycle, sync_down)


def test_taking_over_the_stand_in_state_waits_for_the_backup(tmp_path):
    """Auftrag: brauchbare Sicherung. `git reset` ersetzt Buch und Journal, das Holen davor darf ungesperrt laufen."""
    origin, other, state = tmp_path / "origin.git", tmp_path / "vertretung", tmp_path / "state"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "paper-state", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(other)], check=True, capture_output=True)
    (other / "broker.json").write_text("alt")
    for folder, text in ((other, "alt"), (other, "neu")):
        (folder / "broker.json").write_text(text)
        sh(folder, "add", "-A")
        sh(folder, "commit", "-qm", text)
        sh(folder, "push", "-q", "origin", "HEAD:paper-state")
        if text == "alt":
            subprocess.run(["git", "clone", "-q", str(origin), str(state)], check=True)
    backup = betrieb.Lock(tmp_path / "data" / betrieb.PASSING)
    assert backup.take()
    pause, during = time.sleep, []

    def copy_done(seconds):
        if not during:
            during.append((state / "broker.json").read_text())
            backup.close()
        pause(seconds)
    with mock.patch.object(betrieb.time, "sleep", copy_done):
        monitor.sync_down(state)
    assert during == ["alt"] and (state / "broker.json").read_text() == "neu"


def test_the_bot_is_not_switched_or_killed_while_it_books(world):
    """Auftrag: Portfolio unversehrt. Zwischen Vergleichsstand und Neustart beginnt der alte Bot eine Buchung."""
    new = world.commit({"neu.txt": "1"})
    booking = betrieb.Lock(world.bot / "data" / betrieb.PASSING)
    remember, pause, at_switch, free_at_restart = einspielen.remember, time.sleep, [], []

    def start_booking(s, **changes):
        remember(s, **changes)
        if changes.get("offen"):
            assert booking.take()

    def finish_booking(seconds):
        if not at_switch:
            at_switch.append(world.head())
            booking.close()
        pause(seconds)
    world.side_effect = lambda commit: free_at_restart.append(free(world.bot))
    with mock.patch.object(einspielen, "remember", start_booking), mock.patch.object(betrieb.time, "sleep", finish_booking):
        assert world.run() == 0, world.log()
    assert at_switch == [world.first] and free_at_restart == [False] and world.head() == new


@pytest.mark.parametrize("fremd", [False, True])
def test_a_cut_inside_the_checkout_keeps_the_way_back_open(world, fremd):
    """Auftrag: Rückweg. Halb geschriebene eigene Dateien und eine liegen gebliebene Git-Sperre; fremde Änderungen bleiben."""
    new = world.commit({"tests/test_ok.py": "def test_ok():\n    assert 1\n", "neu.txt": "ganz"})
    sh(world.program, "fetch", "-q", "origin")
    (world.program / "tests" / "test_ok.py").write_text("def test_ok():\n    ass")
    (world.program / "neu.txt").write_text("ga")
    (world.program / ".git" / "index.lock").write_text("")
    if fremd:
        (world.program / "src" / "trbstfa" / "einspielen.py").write_text("# von Hand\n")
    (world.bot / "data" / "einspielen.json").write_text(json.dumps({"offen": {"alt": world.first, "neu": new}, "fassung": world.first}))
    if fremd:
        assert world.back() == 1 and (world.program / "neu.txt").read_text() == "ga" and "liegen Änderungen" in world.log()
    else:
        assert world.back() == 0, world.log()
        assert world.head() == world.first == world.started[-1] and not (world.program / "neu.txt").exists()


def test_a_hanging_backup_target_ends_the_run_and_frees_the_way_back(world, tmp_path):
    """Auftrag: Rückweg von Hand. Ein hängendes Ziel darf weder den nächsten Lauf noch die zweite Kopie sperren."""
    assert world.run() == 0
    world.commit({"neu.txt": "1"})
    assert world.run() == 0, world.log()
    world.commit({"neu.txt": "2"})
    run, seen = subprocess.run, []

    def hang(command, **more):
        if command[0] == "rsync" and command[-1].startswith(str(world.backups)):
            seen.append(more["timeout"])
            raise subprocess.TimeoutExpired(command, more["timeout"])
        return run(command, **more)
    target = tmp_path / "ablage" / "trbstfa"
    target.parent.mkdir()
    complete = sorted(p.name for p in world.backups.iterdir())
    with mock.patch.object(einspielen.subprocess, "run", hang):
        assert world.run(private=target) == 1
    assert seen == [einspielen.COPY] and (target / "data" / "ki.json").exists()
    assert [p.name for p in world.backups.iterdir() if not p.name.endswith("-unvollstaendig")].sort() == complete.sort()
    assert world.back() == 0, world.log()
    assert world.head() == world.first


@pytest.mark.parametrize("vorige", [None, "noch älter"])
def test_way_back_by_hand_after_a_cut_returns_to_the_last_confirmed_version(world, vorige):
    """Auftrag: Rückweg von Hand. Bei offenem Wechsel ist das die bestätigte Fassung, nicht die davor."""
    new = world.commit({"neu.txt": "1"})
    sh(world.program, "pull", "-q")
    world.boot(new)
    notes = {"offen": {"alt": world.first, "neu": new}, "fassung": world.first} | ({"vorige": "0" * 40} if vorige else {})
    (world.bot / "data" / "einspielen.json").write_text(json.dumps(notes))
    assert world.back() == 0, world.log()
    assert world.head() == world.first == world.started[-1] == world.branch()
    assert world.run() == 0 and world.head() == world.first


def test_backup_only_mode_reports_an_open_switch_and_starts_nothing(world):
    """Freigabekarte: Mit „jedes Mal fragen“ sichert der unbeaufsichtigte Dienst nur."""
    new = world.commit({"neu.txt": "1"})
    sh(world.program, "pull", "-q")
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
    sh(world.program, "pull", "-q")
    world.boot(new)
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
    assert world.run() == 1 and world.head() == world.first and world.back() == 1 and world.started == [world.first]


@pytest.mark.parametrize("grund", ["geändert", "nicht vorwärts", "ein Ordner", "Umgebung ist kein Link"])
def test_it_stops_before_touching_anything(world, grund, tmp_path):
    world.commit({"neu.txt": "1"})
    if grund == "geändert":
        (world.program / "tests" / "test_ok.py").write_text("# von Hand\n")
    elif grund == "Umgebung ist kein Link":
        (world.program / ".venv").unlink()
        world.environment(world.program / ".venv")
    elif grund == "nicht vorwärts":
        sh(world.program, "commit", "--allow-empty", "-qm", "nur hier")
    more, head = {}, world.head()
    if grund == "ein Ordner":  # auch wenn der Ordner des Bots selbst ein Klon ist, wie vor der Umstellung
        subprocess.run(["git", "clone", "-q", str(world.origin), str(world.backups.parent / "beides")], check=True)
        more = {"program": world.backups.parent / "beides", "bot": world.backups.parent / "beides"}
        (more["bot"] / "data").mkdir()
    assert einspielen.locked(einspielen.Setup(**{**world.setup().__dict__, **more}), lambda s: einspielen.run(s, "abends")) == 1
    assert world.head() == head and world.started == [world.first]
    if grund == "ein Ordner":
        assert "getrennt vom Ordner des Bots" in (more["bot"] / "data" / "einspielen.log").read_text()
    if grund == "Umgebung ist kein Link":
        assert "muss .venv ein Link sein" in world.log()


def test_saturday_mode_waits_and_catches_up():
    day = lambda text: datetime.fromisoformat(text).replace(tzinfo=VIENNA)
    due = lambda now, last: einspielen.due("samstags", day(now), last and day(last).isoformat())
    assert due("2027-01-02 22:50", "2026-12-26 22:51") and not due("2027-01-01 22:50", "2026-12-26 22:51")
    assert due("2027-01-04 22:50", "2026-12-26 22:51")          # Samstag verschlafen
    assert not due("2027-01-03 22:50", "2027-01-02 22:51")
    assert einspielen.due("abends", day("2027-01-01 22:50"), None) and not einspielen.due("sichern", day("2027-01-02 22:50"), None)


def test_backup_only_mode_works_before_the_bot_has_its_own_folder(world):
    world.commit({"neu.txt": "1"})
    setup = world.setup()
    setup.program = world.program
    assert einspielen.locked(setup, lambda s: einspielen.run(s, "sichern")) == 0
    assert world.head() == world.first and world.started == [world.first] and len(list(world.backups.iterdir())) == 1
    both = einspielen.Setup(**{**setup.__dict__, "program": world.bot, "bot": world.bot})
    sh(world.bot, "init", "-q")
    sh(world.bot, "commit", "--allow-empty", "-qm", "x")
    world.lock.close()  # der alte Bot ist angehalten, er kennt die Sicherungssperre noch nicht
    assert einspielen.locked(both, lambda s: einspielen.run(s, "sichern")) == 0, world.log()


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
