"""Einspieldienst (Auftrag „eine Stelle für Änderungen“): nur vorwärts, geprüft, gesichert, mit Rückweg; Daten nie zurück.

Git, rsync und pytest in der Wegwerfkopie sind echt. Nachgestellt sind nur GitHub (ein nacktes Repo daneben) und der Dienst: Er schreibt
wie `trbstfa watch` seine betrieb.json und sein Protokoll.
"""

import json
import os
import plistlib
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from trbstfa import einspielen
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
        self.broken: set[str] = set()     # Fassungen, deren Bot keinen Durchlauf schafft
        self.side_effect = lambda commit: None
        self.started: list[str] = []
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.work)], check=True, capture_output=True)
        files = {".gitignore": ".venv/\n__pycache__/\n", "src/trbstfa/einspielen.py": "", "tests/test_ok.py": "def test_ok():\n    pass\n"}
        self.first = self.commit(files)
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.program)], check=True)
        (self.program / ".venv" / "bin").mkdir(parents=True)
        python = self.program / ".venv" / "bin" / "python"  # ein Link allein verlöre die Pakete des Testlaufs
        python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
        python.chmod(0o755)
        for name, text in {"state/broker.json": json.dumps(DEPOT), "config.toml": "[trading]\nrisk_level = 3\n", "data/ki.json": "{}",
                           "data/versuche.jsonl": '{"id":1}\n', "data/app.json": '{"token":"geheim"}', "data/app.log": "x",
                           "data/konten/ibkr/broker.json": "{}", "data/training/kerzen.jsonl": "{}\n", "logs/watch.log": ""}.items():
            (self.bot / name).parent.mkdir(parents=True, exist_ok=True)
            (self.bot / name).write_text(text)
        self.boot(self.first)

    def commit(self, files, message="neu"):
        for name, text in files.items():
            (self.work / name).parent.mkdir(parents=True, exist_ok=True)
            (self.work / name).write_text(text)
        sh(self.work, "add", "-A")
        sh(self.work, "commit", "-qm", message)
        sh(self.work, "push", "-q", "origin", "HEAD:main")
        return sh(self.work, "rev-parse", "HEAD")

    def boot(self, commit):
        """Was monitor.watch beim Start hinterlässt, bei einer kaputten Fassung nur ein Traceback."""
        self.started.append(commit)
        log = self.bot / "logs" / "watch.log"
        with log.open("a") as fh:
            if commit in self.broken:
                fh.write("Traceback (most recent call last):\n  ImportError: kaputt\n")
                return
            (self.bot / "data" / "betrieb.json").write_text(json.dumps({"seit": self.now.astimezone(timezone.utc).isoformat(timespec="seconds"), "fassung": {"commit": commit}}))
            fh.write(f"TRBSTFA Dauerbetrieb: Takt 300 s\n{self.now:%Y-%m-%d %H:%M:%S} handel, 1 Kurs\n")

    def restart(self, label):
        commit = sh(self.program, "rev-parse", "HEAD")
        self.boot(commit)
        self.side_effect(commit)

    def setup(self, **more):
        return einspielen.Setup(program=self.program, bot=self.bot, backups=self.backups, clock=lambda: self.now.astimezone(timezone.utc),
                                restart=self.restart, wait=0.5, **more)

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
    monkeypatch.setenv("TRBSTFA_TWELVEDATA_KEY", "geheim")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "geheim")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "jemand")
    world.commit({"tests/test_ok.py": "import os, shutil\n\ndef test_ok():\n    assert not [k for k in os.environ if k.endswith('_KEY') or k.startswith('GIT_')]\n"
                                      "    assert 'ersatz' in shutil.which('osascript') and 'ersatz' in shutil.which('open')\n"})
    assert world.run() == 0, world.log()


@pytest.mark.parametrize("fehler", ["kein Durchlauf", "Portfolio", "Einstellungen", "Aufzeichnung gekürzt"])
def test_a_bad_start_goes_back_and_keeps_the_data(world, fehler):
    assert world.run() == 0
    new = world.commit({"neu.txt": "1"})

    def damage(commit):
        if commit != new:
            return
        if fehler == "Portfolio":
            (world.bot / "state" / "broker.json").write_text(json.dumps({**DEPOT, "cash": 1.0}))
        elif fehler == "Einstellungen":
            (world.bot / "config.toml").write_text("[trading]\nrisk_level = 9\n")
        elif fehler == "Aufzeichnung gekürzt":
            (world.bot / "data" / "versuche.jsonl").write_text("")
    world.side_effect = damage
    if fehler == "kein Durchlauf":
        world.broken.add(new)
    assert world.run() == 1
    assert world.head() == world.first == world.started[-1] == world.branch()
    assert f"Rückweg zu {world.first[:7]}" in world.log()
    if fehler != "kein Durchlauf":  # die Daten bleiben, wie die neue Fassung sie hinterlassen hat
        assert "BOT PRÜFEN" in world.log()
        assert json.loads((world.bot / "state" / "broker.json").read_text())["cash"] == (1.0 if fehler == "Portfolio" else DEPOT["cash"])


def test_a_failed_version_is_not_tried_again_until_a_newer_one(world):
    new = world.commit({"neu.txt": "1"})
    world.broken.add(new)
    assert world.run() == 1
    starts = len(world.started)
    assert world.run() == 0 and len(world.started) == starts and "gesperrt" in world.log()
    fixed = world.commit({"neu.txt": "2"})
    assert world.run() == 0, world.log()
    assert world.head() == fixed == world.branch()


def test_new_records_are_no_deviation(world):
    new = world.commit({"neu.txt": "1"})
    world.side_effect = lambda commit: (world.bot / "data" / "versuche.jsonl").open("a").write('{"id":2}\n')
    assert world.run() == 0, world.log()
    assert world.head() == new


def test_an_interrupted_run_is_checked_again_and_can_go_back(world):
    new = world.commit({"neu.txt": "1"})
    world.broken.add(new)
    sh(world.program, "fetch", "-q", "origin")
    sh(world.program, "checkout", "-q", "--detach", new)
    (world.bot / "data" / "betrieb.json").write_text(json.dumps({"fassung": {"commit": new}}))  # Strom weg nach dem Neustart, vor dem Vergleich
    (world.bot / "data" / "einspielen.json").write_text(json.dumps({"offen": {"alt": world.first, "neu": new}}))
    assert world.run() == 1
    assert world.head() == world.first == world.started[-1]


def test_manual_way_back_stays_until_a_newer_version(world):
    new = world.commit({"neu.txt": "1"})
    assert world.run() == 0
    assert world.back() == 0, world.log()
    assert world.head() == world.first == world.branch() == world.started[-1]
    assert world.run() == 0 and world.head() == world.first
    newer = world.commit({"neu.txt": "2"})
    assert world.run() == 0 and world.head() == newer != new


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


@pytest.mark.parametrize("grund", ["geändert", "nicht vorwärts", "ein Ordner"])
def test_it_stops_before_touching_anything(world, grund, tmp_path):
    world.commit({"neu.txt": "1"})
    if grund == "geändert":
        (world.program / "tests" / "test_ok.py").write_text("# von Hand\n")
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
    assert einspielen.locked(both, lambda s: einspielen.run(s, "sichern")) == 0, world.log()


def test_private_copy_leaves_out_access_and_accounts_and_deletes_nothing(world, tmp_path):
    for name in ("data/chatgpt.json", "data/schluessel.json", "data/x.key"):
        (world.bot / name).write_text("geheim")
    target = tmp_path / "ablage" / "trbstfa"
    target.parent.mkdir()
    (target / "data").mkdir(parents=True)
    (target / "data" / "frueher.txt").write_text("alt")
    assert world.run(private=target) == 0, world.log()
    copied = {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()}
    assert {"data/frueher.txt", "data/ki.json", "data/versuche.jsonl", "data/training/kerzen.jsonl", "data/einspielen.log"} <= copied
    assert not [n for n in copied if re.search(r"app\.|konten|config\.toml|chatgpt|schluessel|\.key|state", n)]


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


@pytest.mark.parametrize("zweig", [True, False])
def test_github_stand_in_clones_the_installed_version(world, tmp_path, zweig):
    """Der Schritt „Code holen“ aus paper-trading.yml, mit dem lokalen Repo als GitHub."""
    installed = world.first
    world.commit({"neu.txt": "noch nicht eingespielt"})
    if zweig:
        sh(world.work, "push", "-q", "origin", f"{installed}:refs/heads/betrieb")
    flow = (REPO / ".github" / "workflows" / "paper-trading.yml").read_text()
    step = flow.split("- name: Code holen")[1].split("run: |\n")[1].split("\n      - ")[0]
    step = re.sub(r'URL="https://[^"]+"', f'URL="file://{world.origin}"', step)
    env = {**os.environ, "GITHUB_WORKSPACE": str(tmp_path), "GITHUB_ENV": str(tmp_path / "env"), "GITHUB_STEP_SUMMARY": str(tmp_path / "summary")}
    subprocess.run(["bash", "-e", "-c", step], cwd=tmp_path, env=env, check=True, capture_output=True)
    assert sh(tmp_path / "repo", "rev-parse", "HEAD") == (installed if zweig else sh(world.origin, "rev-parse", "main"))
