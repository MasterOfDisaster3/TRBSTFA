"""Einspieldienst: bringt die Fassung von origin/main zum laufenden Bot, geprüft, gesichert und mit Rückweg. Ohne KI.

Zwei Ordner: der Programmordner (eigener Klon mit .venv, nur dieses Skript stellt ihn um) und der Ordner des Bots (state, data,
config.toml, logs), dessen Daten es liest und sichert, aber nie zurückspielt: Sonst gingen Trades verloren, die nach der Sicherung
entstanden sind. Sicherungen werden nie gelöscht. Anleitung in docs/ARCHITEKTUR.md.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import betrieb
from .paths import ACCOUNTS
from .twelve import session_open
from .view import VIENNA, load

STATE, LOG, LOCK = "einspielen.json", "einspielen.log", "einspielen.sperre"  # alle in data
BRANCH = "betrieb"      # zeigt auf GitHub die eingespielte Fassung, die Vertretung klont ihn
WAIT = 150              # Sekunden bis zum ersten sauberen Durchlauf
PASS_WAIT = 600         # so lange darf der Bot noch buchen, bevor die Sicherung aufgibt
LOCKED = 60             # so lange darf das Kopieren der Bücher höchstens dauern, der Bot wartet währenddessen
COPY = 1800             # so lange darf eine Kopie ans Sicherungsziel dauern, sonst blockierte ein hängendes Ziel auch den Rückweg
MARGIN = timedelta(minutes=10)  # Neustart samt Rückweg darf nicht in die Handelszeit hineinreichen
BANNER = "TRBSTFA Dauerbetrieb:"  # erste Zeile von monitor.watch
# Was an den zweiten Ort darf: Gespräche, Gedächtnis, Versuchsbuch, Trainingsdaten, eigene Vorgaben. Alles andere in data bleibt hier,
# vor allem konten, Zugänge, profil.json (der Name bleibt auf diesem Rechner) und dashboard.html mit den Kontoständen aller Broker.
PRIVATE = ("denker.jsonl", "denker-auftraege.jsonl", "notizen.jsonl", "gedaechtnis.jsonl", "versuche.jsonl", "ideen.jsonl", "werkstatt",
           "gegenprobe", "training", "stellschrauben.jsonl", "universum.jsonl", "ki.json", "termine.json", "vorschlag.json",
           "branchen.json", "glueck.json")
PRIVATE_OFF = ("*.key", ".env*", "schluessel.json", "chatgpt.json")
EXTRAS = {"sprache": "faster_whisper", "ibkr": "ib_async"}  # Zusätze, die eine neue Umgebung wieder braucht, wenn die alte sie hat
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
    build: Callable[[Setup, Path, Path, dict], None] | None = None  # sonst build_environment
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


def publish(s: Setup) -> bool:
    """Setzt den Zweig betrieb auf die bestätigte Fassung, beim Rückweg auch rückwärts. False, solange GitHub eine andere zeigt:
    Jeder weitere Lauf holt das nach."""
    commit = s.notes.get("fassung")
    if not commit:
        return True
    there = git(s.program, "ls-remote", "origin", f"refs/heads/{BRANCH}", check=False)
    if there.returncode == 0 and there.stdout.partition("\t")[0] == commit:
        return True
    done = git(s.program, "push", "--quiet", "origin", f"+{commit}:refs/heads/{BRANCH}", check=False)
    say(s, f"Zweig {BRANCH} steht auf {commit[:7]}." if done.returncode == 0
        else f"Zweig {BRANCH} noch nicht nachgeführt, die Vertretung hat eine andere Fassung als dieser Rechner: {done.stderr.strip()[-200:]}")
    return done.returncode == 0


# Prüfen und sichern

@contextlib.contextmanager
def worktree(s: Setup, commit: str):
    """Die Fassung als Wegwerfkopie in einem eigenen Ordner, dazu eine Umgebung ohne Zugänge: Nichts aus der des Aufrufers außer
    PATH, Sprache und Temp-Ordner, sonst fänden Tests Anmeldungen (XDG_CONFIG_HOME) oder ließen sich kürzen (PYTEST_ADDOPTS)."""
    with tempfile.TemporaryDirectory() as tmp:
        work, stubs = Path(tmp) / "kopie", Path(tmp) / "ersatz"
        stubs.mkdir()
        for name in ("open", "osascript"):
            (stubs / name).write_text("#!/bin/sh\nexit 0\n")
            (stubs / name).chmod(0o755)
        env = {k: v for k, v in os.environ.items() if k in ("LANG", "LC_ALL", "LC_CTYPE", "TMPDIR")}
        env |= {"PATH": f"{stubs}{os.pathsep}{os.environ.get('PATH', '/usr/bin:/bin')}", "HOME": tmp, "XDG_CONFIG_HOME": str(Path(tmp) / "config"),
                "TRBSTFA_KEYSTORE": str(Path(tmp) / "keine-schluessel.json"), "TRBSTFA_CACHE_DIR": str(Path(tmp) / "cache")}
        git(s.program, "worktree", "add", "--quiet", "--detach", str(work), commit)
        try:
            yield work, env
        finally:
            git(s.program, "worktree", "remove", "--force", str(work))


# Pakete: Je Stand von pyproject.toml liegt eine Umgebung neben dem Programmordner, .venv ist ein Link darauf. So ist vor dem Wechsel
# alles installiert, der Rückweg braucht kein Netz, und der Startpfad der Dienste ist in jedem Augenblick benutzbar.

def environments(s: Setup) -> Path:
    return s.program.parent / f"{s.program.name}-Umgebungen"


def packages(s: Setup, commit: str) -> str:
    return git(s.program, "rev-parse", "--verify", "--quiet", f"{commit}:pyproject.toml", check=False).stdout.strip() or "ohne"


def current_packages(s: Setup) -> str:
    return (s.program / ".venv").readlink().name


def build_environment(s: Setup, target: Path, work: Path, env: dict) -> None:
    python = str(target / "bin" / "python")
    extras = ["cli", *(e for e, module in EXTRAS.items() if subprocess.run([s.python, "-c", f"import {module}"], capture_output=True).returncode == 0)]
    for command in ([s.python, "-m", "venv", "--clear", str(target)],
                    [python, "-m", "pip", "install", "--quiet", "-e", f"{work}[{','.join(extras)}]", "pytest"]):
        done = subprocess.run(command, env=env, capture_output=True, text=True, errors="replace", timeout=900)
        if done.returncode:
            raise Halt(f"Pakete ließen sich nicht vorbereiten: {done.stderr.strip()[-300:]}")
    repoint(target, work, s.program)


def repoint(environment: Path, work: Path, program: Path) -> None:
    """Die Installation der neuen Fassung (Metadaten, Befehle) bleibt, wie sie geprüft wird. Nur ihr Verweis auf den Quelltext zeigt
    statt auf die Wegwerfkopie auf den Programmordner."""
    found = False
    for path in environment.glob("lib/python*/site-packages/*.pth"):
        text = path.read_text(encoding="utf-8")
        new = text.replace(str(work.resolve()), str(program)).replace(str(work), str(program))  # auf macOS /private/var und /var
        if new != text:
            path.write_text(new, encoding="utf-8")
            found = True
    if not found:
        raise Halt("Pakete ließen sich nicht vorbereiten: kein Verweis auf den Quelltext gefunden.")


def prepare(s: Setup, commit: str) -> Path:
    """Die Umgebung, mit der commit laufen wird. Fehlt sie, entsteht sie jetzt, während der Bot unberührt weiterläuft."""
    wanted = packages(s, commit)
    if wanted == current_packages(s):
        return s.program / ".venv"
    target = environments(s) / wanted
    if not (target / ".fertig").exists():
        say(s, f"{commit[:7]} braucht andere Pakete, sie werden vorbereitet.")
        target.parent.mkdir(exist_ok=True)
        with worktree(s, commit) as (work, env):
            (s.build or build_environment)(s, target, work, env)
        (target / ".fertig").touch()
    return target


def use_environment(s: Setup, commit: str) -> None:
    wanted, current, link = packages(s, commit), current_packages(s), s.program / ".venv"
    if wanted == current:
        return
    if not (environments(s) / wanted / ".fertig").exists():
        raise Halt(f"Die Pakete für {commit[:7]} sind nicht vorbereitet.")
    environments(s).mkdir(exist_ok=True)
    (link / ".fertig").touch()  # die laufende ist erprobt, auch die von Hand eingerichtete: dahin führt der Rückweg
    fresh = environments(s) / ".neu"  # außerhalb des Programmordners: Ein Rest nach einem Abbruch macht ihn nicht unsauber
    fresh.unlink(missing_ok=True)
    fresh.symlink_to(environments(s) / wanted)
    os.replace(fresh, link)


def run_tests(s: Setup, commit: str, environment: Path) -> None:
    """Alle Tests in einer Wegwerfkopie, ohne Schlüssel, ohne Fenster, ohne Mitteilungen."""
    with worktree(s, commit) as (work, env):
        done = subprocess.run([str(environment / "bin" / "python"), "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=work,
                              env=env | {"PYTHONPATH": str(work / "src")}, capture_output=True, text=True, errors="replace", timeout=1800)
    if done.returncode:
        raise Halt("Tests nicht bestanden, der Bot bleibt, wie er ist:\n" + "\n".join((done.stdout + done.stderr).strip().splitlines()[-12:]))


def rsync(sources: list, target: Path, *options: str, timeout: float | None = None) -> None:
    timeout = timeout or COPY
    try:
        done = subprocess.run(["rsync", "-a", *options, *map(str, sources), f"{target}/"], capture_output=True, text=True, errors="replace",
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Halt(f"rsync nach {target.name} dauert länger als {timeout:.0f} s.") from None
    if done.returncode not in (0, 24):  # 24: eine Datei des laufenden Bots war schon wieder weg, ob ein Buch fehlt, prüft unreadable
        raise Halt(f"rsync nach {target.name} fehlgeschlagen: {done.stderr.strip()[-300:]}")


def unreadable(source: Path, copy: Path) -> list[str]:
    """Bücher und Journale, die in der Kopie fehlen oder beschädigt sind."""
    bad = []
    for pattern in ("state/*.json", "state/*.sqlite", f"data/{ACCOUNTS}/*/*.json", f"data/{ACCOUNTS}/*/*.sqlite"):
        for original in source.glob(pattern):
            name = original.relative_to(source)
            try:
                if original.suffix == ".json":
                    json.loads((copy / name).read_text(encoding="utf-8"))
                    continue
                pending = copy / f"{name}-journal"
                if pending.exists() and pending.stat().st_size:
                    raise ValueError("Buchung noch offen")
                # immutable: Die Kopie teilt sich Dateien mit älteren Sicherungen und darf beim Prüfen nicht verändert werden
                with contextlib.closing(sqlite3.connect(f"{(copy / name).as_uri()}?mode=ro&immutable=1", uri=True)) as db:
                    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                        raise ValueError("beschädigt")
            except (OSError, ValueError, sqlite3.Error):
                bad.append(str(name))
    return bad


def check_writer(s: Setup) -> None:
    """Die Sperre kennt erst ein Bot, dessen Fassung den Einspieldienst enthält. Ein älterer schriebe mitten in die Kopie."""
    if (alive := betrieb.service(s.data)) is None:
        return
    commit = (alive.get("fassung") or {}).get("commit")
    if not commit or git(s.program, "cat-file", "-e", f"{commit}:src/trbstfa/einspielen.py", check=False).returncode:
        raise Halt("Der laufende Bot kennt die Sicherungssperre noch nicht: Dienst anhalten, sichern, dann wieder starten.")


def copy_books(s: Setup, target: Path) -> None:
    """Bücher und Journale in einen lokalen Zwischenordner. Nur dafür wartet der Bot, nicht auf das Ziel der Sicherung."""
    with paused(s):
        for part in ("state", f"data/{ACCOUNTS}"):
            if (s.bot / part).is_dir():
                (target / part).mkdir(parents=True)
                rsync([f"{s.bot / part}/"], target / part, timeout=LOCKED)


def backup(s: Setup, commit: str) -> Path:
    """Programm, state, data und Einstellungen. Was seit der letzten Sicherung gleich blieb, ist nur verlinkt."""
    check_writer(s)
    name = f"sicherung-vor-{commit[:7]}-{s.clock().astimezone(VIENNA):%Y%m%d-%H%M%S}"
    stem, count = name, 1
    while (s.backups / name).exists() or (s.backups / f"{name}-unvollstaendig").exists():  # zwei in derselben Sekunde
        count += 1
        name = f"{stem}-{count}"
    partial = s.backups / f"{name}-unvollstaendig"
    complete = [p for p in s.backups.glob("sicherung-vor-*") if (p / "bot").is_dir() and not p.name.endswith("-unvollstaendig")]
    previous = max(complete, key=lambda p: p.stat().st_mtime, default=None)
    partial.mkdir(parents=True)
    for part, source in (("bot", s.bot), ("programm", s.program)):
        if part == "programm" and s.program == s.bot:
            continue
        link = [f"--link-dest={previous / part}"] if previous and (previous / part).is_dir() else []
        skip = ["--exclude=.venv", "--exclude=/data/app.json"]
        if part == "programm":
            rsync([f"{source}/"], partial / part, *skip, *link)
            continue
        with tempfile.TemporaryDirectory() as books:
            copy_books(s, Path(books))
            rsync([f"{source}/"], partial / part, *skip, "--exclude=/state", f"--exclude=/data/{ACCOUNTS}", *link)
            rsync([f"{books}/"], partial / part, *link)
        if bad := unreadable(source, partial / part):
            raise Halt(f"Sicherung unbrauchbar, nicht lesbar: {', '.join(bad)}")
    partial.rename(s.backups / name)
    say(s, f"Gesichert: {name}")
    return s.backups / name


@contextlib.contextmanager
def paused(s: Setup):
    """Zwischen zwei Durchläufen: Journal und Buch schreibt der Bot nacheinander, nur dann gehören beide zusammen."""
    try:
        with betrieb.passing(s.data, PASS_WAIT):
            yield
    except TimeoutError:
        raise Halt("Der Durchlauf des Bots endet nicht, es wird nichts geändert.") from None


def copy_private(s: Setup) -> bool:
    """Private Daten an den zweiten Ort, nur die in PRIVATE genannten. Dort wird nichts gelöscht."""
    if not s.private:
        return True
    names = list(PRIVATE)
    if any((s.data / ACCOUNTS).glob("*")):  # dann steht in den Trainingsdaten auch das Depot eines Brokerkontos
        names.remove("training")
    try:
        if not s.private.parent.is_dir():  # zum Beispiel ein nicht eingehängtes Laufwerk, dort nichts anlegen
            raise Halt(f"{s.private.parent} gibt es nicht")
        (s.private / "data").mkdir(parents=True, exist_ok=True)
        if found := [s.data / n for n in names if (s.data / n).exists()]:
            rsync(found, s.private / "data", *(f"--exclude={p}" for p in PRIVATE_OFF))
    except (Halt, OSError) as exc:
        say(s, f"Zweite Sicherung der privaten Daten fehlgeschlagen: {exc}")
        return False
    return True


# Vergleich

def snapshot(bot: Path) -> dict:
    """Portfolios aller Konten, Einstellungen und Aufzeichnungen. Kurse ändern sich laufend und zählen nicht."""
    paper = bot / "state"
    books = [paper / "broker.json", *sorted((bot / "data" / ACCOUNTS).glob("*/broker.json"))]
    out = {}
    for path in books:
        depot = json.loads(path.read_text(encoding="utf-8"))
        depot.pop("last_prices", None)
        out[f"Portfolio {path.parent.name}"] = depot
    read = lambda name: (bot / name).read_bytes() if (bot / name).exists() else b""
    return out | {n: read(n) for n in (*SETTINGS, *RECORDS)}


def differences(before: dict, after: dict) -> list[str]:
    """Aufzeichnungen dürfen wachsen (die App läuft weiter), alles andere muss gleich sein."""
    return [n for n, old in before.items() if (not after[n].startswith(old) if n in RECORDS else after.get(n) != old)]


# Umstellen

def switch(s: Setup, commit: str) -> None:
    """Stellt auf commit um, startet den Dienst neu und wartet, bis der neue, noch lebende Prozess selbst einen Durchlauf meldet."""
    log = s.bot / "logs" / "watch.log"
    offset, since = 0, s.clock()

    def crashed() -> bool:
        if not log.exists():
            return False
        with log.open("rb") as fh:
            fh.seek(offset)
            return "Traceback" in fh.read().decode("utf-8", "replace").partition(BANNER)[2]

    def started() -> dict:
        """Angaben der neuen Instanz, sobald sie sich angemeldet hat. Die alte ist dann beendet."""
        alive = betrieb.service(s.data) or {}
        mine = (alive.get("fassung") or {}).get("commit") == commit and datetime.fromisoformat(alive["seit"]) >= since
        return alive if mine else {}

    with paused(s):  # der alte Bot bucht nicht, während er umgestellt und beendet wird, der neue wartet so lange
        use_environment(s, commit)
        git(s.program, "checkout", "--quiet", "--detach", commit)
        offset, since = log.stat().st_size if log.exists() else 0, s.clock().replace(microsecond=0)
        s.restart(s.label)
        end = time.monotonic() + s.wait
        while not (started() or crashed()) and time.monotonic() < end:
            time.sleep(min(2.0, s.wait / 10))
    while True:
        if crashed():
            raise Halt("Der erste Durchlauf endete mit einem Fehler, siehe logs/watch.log.")
        if started().get("durchlauf"):
            return
        if time.monotonic() >= end:
            raise Halt(f"Kein sauberer Durchlauf in {s.wait:.0f} s.")
        time.sleep(min(2.0, s.wait / 10))


def way_back(s: Setup, old: str, block: tuple = ()) -> None:
    """Bringt die letzte bestätigte Fassung wieder zum Laufen. Bis das nachgewiesen ist, bleibt `offen` stehen."""
    say(s, f"Rückweg zu {old[:7]}.")
    try:
        switch(s, old)
    except Exception as exc:
        raise Halt(f"BOT PRÜFEN: Auch {old[:7]} läuft nicht sauber. Der nächste Lauf versucht es zuerst wieder. {exc}") from exc
    remember(s, offen=None, fassung=old, gesperrt=[*s.notes.get("gesperrt", []), *block])
    say(s, f"Der Bot läuft wieder mit {old[:7]}.")


def change(s: Setup, old: str, new: str, tested: bool = False, leaving: tuple = ()) -> bool:
    """Von old auf new. Geht nach dem Umstellen etwas schief, läuft wieder old und new ist gesperrt. True, wenn new läuft, dann sind
    die Fassungen in leaving gesperrt. Die Sperre steht immer im selben Schreiben wie der Abschluss, sonst hebt ein Abbruch sie auf."""
    environment = prepare(s, new)
    if not tested:
        run_tests(s, new, environment)
    backup(s, new)
    with paused(s):
        before = snapshot(s.bot)
    if not quiet(s.clock()):  # Pakete, Tests und Sicherung dauern, inzwischen kann die Börse offen sein
        raise Halt("Inzwischen ist Handelszeit, der Bot bleibt, wie er ist.")
    remember(s, offen={"alt": old, "neu": new})  # bricht der Lauf ab, kennt der nächste die letzte bestätigte Fassung
    try:
        switch(s, new)
        if changed := differences(before, snapshot(s.bot)):
            raise Halt(f"Nach dem Neustart weicht ab: {', '.join(changed)}.")
    except Exception as exc:
        say(s, f"Fehler mit {new[:7]}: {exc}")
        way_back(s, old, block=(new,))  # nur wenn die alte läuft: sonst lag es nicht an der neuen
        try:
            changed = differences(before, snapshot(s.bot))
        except (OSError, ValueError) as broken:
            changed = [str(broken)]
        if changed:
            say(s, f"BOT PRÜFEN: Die Daten weichen ab ({', '.join(changed)}). Sie bleiben, wie sie sind.")
        return False
    remember(s, offen=None, fassung=new, vorige=old, bestaetigt=[*s.notes.get("bestaetigt", []), old, new][-20:],
             gesperrt=[*s.notes.get("gesperrt", []), *leaving])
    say(s, f"Eingespielt: {new[:7]}, vorher {old[:7]}.")
    if git(s.program, "diff", "--quiet", old, new, "--", "src/trbstfa/mac/Fenster.swift", "src/trbstfa/macapp.py", check=False).returncode:
        say(s, "Die Mac-App hat sich geändert: einmal `trading-bot einrichten` ausführen.")
    return True


def finish_own_switch(s: Setup) -> None:
    """Nach einem Abbruch mitten im Checkout: halb geschriebene Dateien und liegen gebliebene Git-Sperren. Zurückgesetzt wird nur, wenn
    alles Geänderte zu den Dateien gehört, in denen sich die beiden Fassungen des offenen Wechsels unterscheiden."""
    if not (offen := s.notes.get("offen")):
        return
    for name in ("index.lock", "HEAD.lock"):  # den Programmordner stellt nur dieser Dienst um, und er läuft nur einmal
        (s.program / ".git" / name).unlink(missing_ok=True)
    own = set(git(s.program, "diff", "--name-only", "--no-renames", "-z", offen["alt"], offen["neu"]).stdout.split("\0"))
    entries = git(s.program, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", "--", ".", ":(exclude).venv").stdout
    dirty = {e[3:]: e[:2] for e in entries.split("\0") if e}
    if dirty and set(dirty) <= own:
        for name, status in dirty.items():
            if status == "??":
                (s.program / name).unlink()
        git(s.program, "checkout", "--quiet", "--force", "--detach", offen["alt"])


def clean(s: Setup) -> None:
    """Darf der Programmordner jetzt umgestellt werden?"""
    if s.program == s.bot or not (s.program / ".git").exists():
        raise Halt("Der Programmordner muss ein eigener Klon sein, getrennt vom Ordner des Bots.")
    if not (s.program / ".venv").is_symlink():
        raise Halt("Im Programmordner muss .venv ein Link sein, siehe docs/ARCHITEKTUR.md, Einspielen.")
    if not quiet(s.clock()):
        raise Halt("Handelszeit, der Bot bleibt, wie er ist.")
    finish_own_switch(s)
    if dirty := git(s.program, "status", "--porcelain", "--", ".", ":(exclude).venv").stdout.strip():  # .venv kann ein Link sein
        raise Halt(f"Im Programmordner liegen Änderungen:\n{dirty[:500]}")


def fetch(s: Setup) -> None:
    git(s.program, "fetch", "--quiet", "origin", "+refs/heads/main:refs/remotes/origin/main")


def install(s: Setup) -> bool:
    """Spielt origin/main ein, falls es etwas Neues gibt. False, wenn etwas schiefging."""
    clean(s)
    fetch(s)
    head, new, started = rev(s, "HEAD"), rev(s, "refs/remotes/origin/main"), running(s)
    old = rev(s, s.notes.get("fassung") or started or head)
    if new in s.notes.get("gesperrt", []):
        say(s, f"{new[:7]} ist gesperrt, weil damit ein Fehler oder ein Rückweg war. Es geht erst mit einer neueren Fassung weiter.")
        return True
    if not (ancestor(s, head, new) and ancestor(s, old, new)):
        raise Halt(f"origin/main ({new[:7]}) liegt nicht vor der laufenden Fassung ({old[:7]}). Es geht nur vorwärts.")
    if new == head == started and betrieb.service(s.data):
        remember(s, fassung=new)
        say(s, f"Nichts Neues, es läuft {new[:7]}.")
        return True
    return change(s, old, new)


def go_back(s: Setup, target: str | None) -> bool:
    """Rückweg von Hand, auf die vorige oder eine genannte Fassung."""
    clean(s)
    if not target and (offen := s.notes.get("offen")):  # ein abgebrochener Wechsel: zurück heißt zur letzten bestätigten Fassung
        way_back(s, offen["alt"], block=(offen["neu"],))
        return True
    fetch(s)
    head, newest = rev(s, "HEAD"), rev(s, "refs/remotes/origin/main")
    target = target or s.notes.get("vorige")
    if not target:
        raise Halt("Keine vorige Fassung bekannt, bitte eine nennen.")
    target = rev(s, target)
    if target == head or not ancestor(s, target, head):
        raise Halt(f"{target[:7]} ist keine ältere Fassung als {head[:7]}.")
    if git(s.program, "cat-file", "-e", f"{target}:src/trbstfa/einspielen.py", check=False).returncode:
        raise Halt(f"In {target[:7]} gibt es den Einspieldienst noch nicht, danach liefe er nicht mehr.")
    fallback = (s.notes.get("offen") or {}).get("alt") or head
    # Was schon einmal bestätigt lief, braucht keine Tests: Rote Tests von damals dürfen den Rückweg nicht aufhalten.
    # leaving: sonst hebt der nächste Lauf den Rückweg gleich wieder auf
    return change(s, fallback, target, tested=target in s.notes.get("bestaetigt", []), leaving=(head, newest))


def run(s: Setup, mode: str) -> bool:
    """Ein Lauf des Dienstes: einspielen oder nur sichern, dazu immer die zweite Sicherung der privaten Daten."""
    ok = True
    try:
        offen = s.notes.get("offen")  # ein abgebrochener Wechsel: erst die bestätigte Fassung, dann alles Weitere
        if offen and mode != "sichern":
            clean(s)
            way_back(s, offen["alt"])
        if mode == "sichern":
            if offen:  # ohne Frage wird in diesem Modus nichts neu gestartet
                say(s, f"BOT PRÜFEN: Ein Wechsel auf {offen['neu'][:7]} ist offen. Hier wird nur gesichert, der Rückweg ist `zurueck` oder ein Lauf, der einspielt.")
                ok = False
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
        ok = attempt(s, action)
        return 0 if attempt(s, publish) and ok else 1  # auch nach einem Halt: GitHub zeigt, was hier läuft
    finally:
        lock.close()


def attempt(s: Setup, action: Callable[[Setup], bool]) -> bool:
    try:
        return action(s)
    except Halt as exc:
        say(s, str(exc))
    except Exception as exc:
        say(s, f"Unerwarteter Fehler: {type(exc).__name__}: {exc}")
    return False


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
