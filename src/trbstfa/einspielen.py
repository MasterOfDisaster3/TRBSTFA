"""Einspieldienst: bringt die Fassung von origin/main zum laufenden Bot, geprüft, gesichert und mit Rückweg. Ohne KI.

Zwei Ordner: der Programmordner (eigener Klon mit .venv, nur dieses Skript stellt ihn um) und der Ordner des Bots (state, data,
config.toml, logs), dessen Daten es liest und sichert, aber nie zurückspielt: Sonst gingen Trades verloren, die nach der Sicherung
entstanden sind. Sicherungen werden nie gelöscht. Anleitung in docs/ARCHITEKTUR.md.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import betrieb
from .twelve import session_open
from .view import VIENNA, load

STATE, LOG, LOCK = "einspielen.json", "einspielen.log", "einspielen.sperre"  # alle in data
BRANCH = "betrieb"      # zeigt auf GitHub die eingespielte Fassung, die Vertretung klont ihn
WAIT = 150              # Sekunden bis zum ersten sauberen Durchlauf
MARGIN = timedelta(minutes=10)  # Neustart samt Rückweg darf nicht in die Handelszeit hineinreichen
BANNER, PASS = "TRBSTFA Dauerbetrieb:", re.compile(r"^20\d\d-\d\d-\d\d \d\d:\d\d:\d\d ", re.M)  # Zeilen aus monitor.watch
PRIVATE_OFF = ("app.*", "konten", "*.sperre", "config.toml*", ".env*", "*.key", "secrets", "schluessel.json", "chatgpt.json")
RECORDS = ("data/versuche.jsonl", "data/ideen.jsonl", "data/stellschrauben.jsonl", "data/gedaechtnis.jsonl")
SETTINGS = ("config.toml", "data/ki.json")


class Halt(Exception):
    """Hier geht es nicht weiter. Der Text steht im Protokoll."""


def restart_service(label: str) -> None:
    subprocess.run(["launchctl", "kickstart", "-k", f"gui/{os.getuid()}/{label}"], check=True, capture_output=True, timeout=120)


@dataclass
class Setup:
    program: Path
    bot: Path
    backups: Path
    private: Path | None = None
    label: str = "at.trbstfa.watch"
    clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)
    restart: Callable[[str], None] = restart_service
    wait: float = WAIT
    notes: dict = field(default_factory=dict)  # Inhalt von einspielen.json

    @property
    def data(self) -> Path:
        return self.bot / "data"

    @property
    def python(self) -> str:
        return str(self.program / ".venv" / "bin" / "python")


def say(s: Setup, text: str) -> None:
    line = f"{s.clock().astimezone(VIENNA):%Y-%m-%d %H:%M:%S} {text}"
    print(line, flush=True)
    with open(s.data / LOG, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def remember(s: Setup, **changes) -> None:
    s.notes.update(changes)
    tmp = s.data / f"{STATE}.neu"
    tmp.write_text(json.dumps(s.notes, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, s.data / STATE)


# Zeit

def quiet(now: datetime) -> bool:
    """Darf der Bot jetzt neu starten? Nie 15:30 bis 22:45 Uhr Wien an Wochentagen. Die US-Börse selbst zählt zusätzlich, weil sie
    in den Wochen mit verschobener Sommerzeit schon um 14:30 Uhr öffnet."""
    def busy(t: datetime) -> bool:
        local = t.astimezone(VIENNA)
        return local.weekday() < 5 and (15, 30) <= (local.hour, local.minute) < (22, 45) or session_open(t)
    return not busy(now) and not busy(now + MARGIN)


def due(mode: str, now: datetime, last: str | None) -> bool:
    """Soll in diesem Modus jetzt eingespielt werden? samstags holt einen verschlafenen Samstag beim nächsten Lauf nach."""
    if mode != "samstags":
        return mode == "abends"
    local = now.astimezone(VIENNA)
    slot = (local - timedelta(days=(local.weekday() - 5) % 7)).replace(hour=22, minute=50, second=0, microsecond=0)
    if slot > local:
        slot -= timedelta(days=7)
    return not last or datetime.fromisoformat(last) < slot


# Git

def git(folder: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, timeout=300,
                          env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if check and done.returncode:
        raise Halt(f"git {args[0]} fehlgeschlagen: {done.stderr.strip()[-300:]}")
    return done


def rev(s: Setup, name: str) -> str:
    return git(s.program, "rev-parse", "--verify", f"{name}^{{commit}}").stdout.strip()


def ancestor(s: Setup, older: str, newer: str) -> bool:
    return git(s.program, "merge-base", "--is-ancestor", older, newer, check=False).returncode == 0


def running(s: Setup) -> str | None:
    """Fassung, mit der der Bot zuletzt gestartet ist."""
    return (load(s.data / betrieb.INFO, {}).get("fassung") or {}).get("commit")


def publish(s: Setup) -> None:
    """Setzt den Zweig betrieb auf die eingespielte Fassung, beim Rückweg auch rückwärts. Scheitert es, versucht es der nächste Lauf."""
    commit = s.notes.get("fassung")
    if not commit:
        return
    there = git(s.program, "ls-remote", "origin", f"refs/heads/{BRANCH}", check=False).stdout.partition("\t")[0]
    if there == commit:
        return
    done = git(s.program, "push", "--quiet", "origin", f"+{commit}:refs/heads/{BRANCH}", check=False)
    say(s, f"Zweig {BRANCH} steht auf {commit[:7]}." if done.returncode == 0
        else f"Zweig {BRANCH} ließ sich nicht setzen, die Vertretung hat noch die alte Fassung: {done.stderr.strip()[-200:]}")


# Prüfen und sichern

def run_tests(s: Setup, commit: str) -> None:
    """Alle Tests in einer Kopie, die danach verschwindet. Ohne Schlüssel, ohne Fenster, ohne Mitteilungen."""
    with tempfile.TemporaryDirectory() as tmp:
        work, stubs = Path(tmp) / "kopie", Path(tmp) / "ersatz"
        stubs.mkdir()
        for name in ("open", "osascript"):
            (stubs / name).write_text("#!/bin/sh\nexit 0\n")
            (stubs / name).chmod(0o755)
        git(s.program, "worktree", "add", "--quiet", "--detach", str(work), commit)
        try:
            # GIT_*: GIT_COMMITTER_NAME aus der Shell überstimmt Namen, an denen Tests Rechner und Vertretung unterscheiden
            env = {k: v for k, v in os.environ.items() if not k.startswith(("TRBSTFA_", "GIT_")) and not k.endswith(("_KEY", "_TOKEN"))}
            env |= {"PYTHONPATH": str(work / "src"), "PATH": f"{stubs}{os.pathsep}{env.get('PATH', '/usr/bin:/bin')}", "HOME": tmp,
                    "TRBSTFA_KEYSTORE": str(Path(tmp) / "keine-schluessel.json"), "TRBSTFA_CACHE_DIR": str(Path(tmp) / "cache")}
            done = subprocess.run([s.python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=work, env=env,
                                  capture_output=True, text=True, errors="replace", timeout=1800)
        finally:
            git(s.program, "worktree", "remove", "--force", str(work))
    if done.returncode:
        raise Halt("Tests nicht bestanden, der Bot bleibt, wie er ist:\n" + "\n".join((done.stdout + done.stderr).strip().splitlines()[-12:]))


def rsync(source: Path, target: Path, *options: str) -> None:
    done = subprocess.run(["rsync", "-a", *options, f"{source}/", f"{target}/"], capture_output=True, text=True, errors="replace")
    if done.returncode not in (0, 24):  # 24: eine Zwischendatei des laufenden Bots war schon wieder weg
        raise Halt(f"rsync von {source.name} fehlgeschlagen: {done.stderr.strip()[-300:]}")


def backup(s: Setup, commit: str) -> Path:
    """Programm, state, data und Einstellungen. Was seit der letzten Sicherung gleich blieb, ist nur verlinkt."""
    name = f"sicherung-vor-{commit[:7]}-{s.clock().astimezone(VIENNA):%Y%m%d-%H%M%S}"
    partial = s.backups / f"{name}-unvollstaendig"
    complete = [p for p in s.backups.glob("sicherung-vor-*") if (p / "bot").is_dir() and not p.name.endswith("-unvollstaendig")]
    previous = max(complete, key=lambda p: p.stat().st_mtime, default=None)
    partial.mkdir(parents=True)
    for part, source in (("bot", s.bot), ("programm", s.program)):
        if part == "programm" and s.program == s.bot:
            continue
        link = [f"--link-dest={previous / part}"] if previous and (previous / part).is_dir() else []
        rsync(source, partial / part, "--exclude=.venv", "--exclude=/data/app.json", *link)
    partial.rename(s.backups / name)
    say(s, f"Gesichert: {name}")
    return s.backups / name


def copy_private(s: Setup) -> bool:
    """Private Daten an den zweiten Ort, ohne Einstellungen, Zugänge und Kontodaten. Dort wird nichts gelöscht."""
    if not s.private:
        return True
    try:
        if not s.private.parent.is_dir():  # zum Beispiel ein nicht eingehängtes Laufwerk, dort nichts anlegen
            raise Halt(f"{s.private.parent} gibt es nicht")
        s.private.mkdir(exist_ok=True)
        rsync(s.data, s.private / "data", *(f"--exclude={p}" for p in PRIVATE_OFF))
    except (Halt, OSError) as exc:
        say(s, f"Zweite Sicherung der privaten Daten fehlgeschlagen: {exc}")
        return False
    return True


# Vergleich

def snapshot(bot: Path) -> dict:
    """Portfolio, Einstellungen und Aufzeichnungen. Kurse ändern sich laufend und zählen nicht."""
    depot = json.loads((bot / "state" / "broker.json").read_text(encoding="utf-8"))
    depot.pop("last_prices", None)
    read = lambda name: (bot / name).read_bytes() if (bot / name).exists() else b""
    return {"Portfolio": depot, **{n: read(n) for n in (*SETTINGS, *RECORDS)}}


def differences(before: dict, after: dict) -> list[str]:
    """Aufzeichnungen dürfen wachsen (die App läuft weiter), alles andere muss gleich sein."""
    return [n for n, old in before.items() if (not after[n].startswith(old) if n in RECORDS else after[n] != old)]


# Umstellen

def place(s: Setup, commit: str) -> None:
    before = rev(s, "HEAD")
    git(s.program, "checkout", "--quiet", "--detach", commit)
    if git(s.program, "diff", "--quiet", before, commit, "--", "pyproject.toml", check=False).returncode:
        done = subprocess.run([s.python, "-m", "pip", "install", "--quiet", "-e", ".[cli]"], cwd=s.program,
                              capture_output=True, text=True, errors="replace", timeout=900)
        if done.returncode:
            raise Halt(f"Pakete ließen sich nicht installieren: {done.stderr.strip()[-300:]}")


def start_and_wait(s: Setup, commit: str) -> None:
    """Startet den Dienst und wartet, bis der neue Prozess seinen ersten Durchlauf ohne Fehler gemeldet hat."""
    log = s.bot / "logs" / "watch.log"
    offset, since = log.stat().st_size if log.exists() else 0, s.clock().replace(microsecond=0)
    s.restart(s.label)
    end = time.monotonic() + s.wait
    while True:
        new = log.read_bytes()[offset:].decode("utf-8", "replace") if log.exists() else ""
        _, started, after = new.partition(BANNER)
        first = PASS.search(after)
        if "Traceback" in (after[:first.start()] if first else after):
            raise Halt("Der erste Durchlauf endete mit einem Fehler, siehe logs/watch.log.")
        info = load(s.data / betrieb.INFO, {})
        if started and first and running(s) == commit and datetime.fromisoformat(info["seit"]) >= since:
            return
        if time.monotonic() >= end:
            raise Halt(f"Kein sauberer Durchlauf in {s.wait:.0f} s.")
        time.sleep(min(2.0, s.wait / 10))


def switch(s: Setup, commit: str, before: dict) -> None:
    place(s, commit)
    start_and_wait(s, commit)
    if changed := differences(before, snapshot(s.bot)):
        raise Halt(f"Nach dem Neustart weicht ab: {', '.join(changed)}. Die Daten bleiben, wie sie sind.")


def change(s: Setup, old: str, new: str, tested: bool = False) -> bool:
    """Von old auf new. Geht nach dem Umstellen etwas schief, läuft wieder old. True, wenn new läuft."""
    if not tested:
        run_tests(s, new)
    backup(s, new)
    if not quiet(s.clock()):  # die Tests dauern, inzwischen kann die Börse offen sein
        raise Halt("Inzwischen ist Handelszeit, der Bot bleibt, wie er ist.")
    before = snapshot(s.bot)
    remember(s, offen={"alt": old, "neu": new})  # bricht der Lauf ab, kennt der nächste die letzte gute Fassung
    try:
        switch(s, new, before)
    except Exception as exc:
        say(s, f"Fehler mit {new[:7]}: {exc}")
        say(s, f"Rückweg zu {old[:7]}.")
        try:
            switch(s, old, before)
            say(s, f"Der Bot läuft wieder mit {old[:7]}.")
        except Exception as again:
            say(s, f"BOT PRÜFEN: Auch der Rückweg meldet einen Fehler: {again}")
        remember(s, offen=None, fassung=old)
        publish(s)
        return False
    remember(s, offen=None, fassung=new, vorige=old)
    say(s, f"Eingespielt: {new[:7]}, vorher {old[:7]}.")
    if git(s.program, "diff", "--quiet", old, new, "--", "src/trbstfa/mac/Fenster.swift", "src/trbstfa/macapp.py", check=False).returncode:
        say(s, "Die Mac-App hat sich geändert: einmal `trading-bot einrichten` ausführen.")
    publish(s)
    return True


def ready(s: Setup) -> None:
    if s.program == s.bot or not (s.program / ".git").exists():
        raise Halt("Der Programmordner muss ein eigener Klon sein, getrennt vom Ordner des Bots.")
    if not quiet(s.clock()):
        raise Halt("Handelszeit, der Bot bleibt, wie er ist.")
    if dirty := git(s.program, "status", "--porcelain").stdout.strip():
        raise Halt(f"Im Programmordner liegen Änderungen:\n{dirty[:500]}")
    git(s.program, "fetch", "--quiet", "origin", "+refs/heads/main:refs/remotes/origin/main")


def install(s: Setup) -> bool:
    """Spielt origin/main ein, falls es etwas Neues gibt. False, wenn etwas schiefging."""
    ready(s)
    head, new, started = rev(s, "HEAD"), rev(s, "refs/remotes/origin/main"), running(s)
    interrupted = s.notes.get("offen")
    old = interrupted["alt"] if interrupted else rev(s, started) if started else head
    if new in s.notes.get("gesperrt", []) and not interrupted:
        say(s, f"{new[:7]} ist gesperrt, weil damit ein Fehler oder ein Rückweg war. Es geht erst mit einer neueren Fassung weiter.")
        publish(s)
        return True
    if not (ancestor(s, head, new) and ancestor(s, old, new)):
        raise Halt(f"origin/main ({new[:7]}) liegt nicht vor der laufenden Fassung ({old[:7]}). Es geht nur vorwärts.")
    if not interrupted and new == head == started:
        remember(s, fassung=new)
        say(s, f"Nichts Neues, es läuft {new[:7]}.")
        publish(s)
        return True
    if change(s, old, new):
        return True
    remember(s, gesperrt=[*s.notes.get("gesperrt", []), new])
    return False


def go_back(s: Setup, target: str | None) -> bool:
    """Rückweg von Hand, auf die vorige oder eine genannte Fassung."""
    ready(s)
    head, newest = rev(s, "HEAD"), rev(s, "refs/remotes/origin/main")
    target = target or s.notes.get("vorige")
    if not target:
        raise Halt("Keine vorige Fassung bekannt, bitte eine nennen.")
    target = rev(s, target)
    if target == head or not ancestor(s, target, head):
        raise Halt(f"{target[:7]} ist keine ältere Fassung als {head[:7]}.")
    if git(s.program, "cat-file", "-e", f"{target}:src/trbstfa/einspielen.py", check=False).returncode:
        raise Halt(f"In {target[:7]} gibt es den Einspieldienst noch nicht, danach liefe er nicht mehr.")
    done = change(s, head, target, tested=True)  # lief schon; rote Tests von damals dürfen den Rückweg nicht aufhalten
    if done:  # sonst hebt der nächste Lauf den Rückweg gleich wieder auf
        remember(s, gesperrt=[*s.notes.get("gesperrt", []), head, newest])
    return done


def run(s: Setup, mode: str) -> bool:
    """Ein Lauf des Dienstes: einspielen oder nur sichern, dazu immer die zweite Sicherung der privaten Daten."""
    ok = True
    try:
        if mode == "sichern":
            backup(s, rev(s, "HEAD"))
        elif due(mode, s.clock(), s.notes.get("geprueft")):
            ok = install(s)
            remember(s, geprueft=s.clock().isoformat(timespec="seconds"))
    finally:
        ok = copy_private(s) and ok
    return ok


def locked(s: Setup, action: Callable[[Setup], bool]) -> int:
    """Nur ein Lauf zur Zeit. Jedes Ende steht im Protokoll in data."""
    s.data.mkdir(parents=True, exist_ok=True)
    for folder in (s.backups, s.private):
        if folder and any(folder.is_relative_to(source) for source in (s.program, s.bot)):
            say(s, f"{folder} liegt im Programm- oder Bot-Ordner und würde sich selbst mitsichern.")
            return 1
    lock = betrieb.Lock(s.data / LOCK)
    try:
        if not lock.take():
            say(s, "Es läuft schon ein Einspielen.")
            return 1
        s.notes = load(s.data / STATE, {})
        return 0 if action(s) else 1
    except Halt as exc:
        say(s, str(exc))
        return 1
    except Exception as exc:
        say(s, f"Unerwarteter Fehler: {type(exc).__name__}: {exc}")
        return 1
    finally:
        lock.close()


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m trbstfa.einspielen", description="Neue Fassung geprüft und gesichert zum laufenden Bot bringen.")
    p.add_argument("--bot", required=True, help="Ordner mit state, data, config.toml und logs")
    p.add_argument("--programm", default=str(Path(__file__).resolve().parents[2]), help="eigener Klon mit .venv, sonst der dieses Skripts")
    p.add_argument("--sicherungen", help="Ordner für die Sicherungen, sonst <bot>-Sicherungen")
    p.add_argument("--privat-ziel", help="zweiter Ordner für eine Kopie der privaten Daten")
    p.add_argument("--dienst", default="at.trbstfa.watch", help="Label des launchd-Dienstes")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("lauf", help="ein Lauf des Dienstes").add_argument("--modus", choices=("abends", "samstags", "sichern"), default="abends")
    sub.add_parser("zurueck", help="Rückweg von Hand").add_argument("fassung", nargs="?", help="Commit, sonst die vorige Fassung")
    return p


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    bot = Path(a.bot).expanduser().resolve()
    s = Setup(program=Path(a.programm).expanduser().resolve(), bot=bot,
              backups=Path(a.sicherungen).expanduser().resolve() if a.sicherungen else bot.parent / f"{bot.name}-Sicherungen",
              private=Path(a.privat_ziel).expanduser().resolve() if a.privat_ziel else None, label=a.dienst)
    return locked(s, (lambda s: run(s, a.modus)) if a.command == "lauf" else (lambda s: go_back(s, a.fassung)))


if __name__ == "__main__":
    sys.exit(main())
