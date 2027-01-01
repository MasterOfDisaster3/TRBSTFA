"""Einspieldienst: bringt die Fassung von origin/main zum laufenden Bot, geprüft, gesichert und mit Rückweg. Ohne KI.

Zwei Ordner: der Programmordner, in dem jede Fassung samt .venv in einem eigenen, danach unveränderten Ordner liegt, und der Ordner
des Bots (state, data, config.toml, logs), dessen Daten es liest und sichert, aber nie zurückspielt: Sonst gingen Trades verloren, die
nach der Sicherung entstanden sind. Umgeschaltet wird nur ein Verweis: `aktuell` für den Bot, `dienst` für diesen Dienst, der so nie Code
lädt, der gerade entsteht oder wechselt. Sicherungen und Fassungen werden nie gelöscht. Anleitung in docs/ARCHITEKTUR.md.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import resource
import sqlite3
import subprocess
import sys
import tempfile
import threading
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
PASS_WAIT = 600         # so lange darf der Bot seinen Durchlauf noch beenden, bevor es ohne Änderung endet
PAUSE = 600             # so lange darf die Sicherung dauern, während der Bot angehalten ist: nicht länger als MARGIN
COPY = 1800             # so lange darf die zweite Kopie dauern, sonst blockierte ein hängendes Ziel auch den Rückweg
MARGIN = timedelta(minutes=10)  # Neustart samt Rückweg darf nicht in die Handelszeit hineinreichen
BANNER = "TRBSTFA Dauerbetrieb:"  # erste Zeile von monitor.watch
# Was an den zweiten Ort darf: Gespräche, Gedächtnis, Versuchsbuch, Trainingsdaten, eigene Vorgaben. Alles andere in data bleibt hier,
# vor allem konten, Zugänge, profil.json (der Name bleibt auf diesem Rechner) und dashboard.html mit den Kontoständen aller Broker.
PRIVATE = ("denker.jsonl", "denker-auftraege.jsonl", "notizen.jsonl", "gedaechtnis.jsonl", "versuche.jsonl", "ideen.jsonl", "werkstatt",
           "gegenprobe", "training", "stellschrauben.jsonl", "universum.jsonl", "ki.json", "termine.json", "vorschlag.json",
           "branchen.json", "glueck.json")
PRIVATE_OFF = ("*.key", ".env*", "schluessel.json", "chatgpt.json")
FILES = 65536  # offene Dateien je Lauf, siehe allow_files
EXTRAS = {"sprache": "faster_whisper", "ibkr": "ib_async"}  # Zusätze, die eine neue Umgebung wieder braucht, wenn die alte sie hat
RECORDS = ("data/versuche.jsonl", "data/ideen.jsonl", "data/stellschrauben.jsonl", "data/gedaechtnis.jsonl")
SETTINGS = ("config.toml", "data/ki.json")


class Halt(Exception):
    """Hier geht es nicht weiter. Der Text steht im Protokoll."""


class Deviation(Halt):
    """Die neue Fassung hat Daten verändert oder unlesbar gemacht: Das liegt an ihr, auch wenn der Rückweg erst später gelingt."""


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
    def repo(self) -> Path:
        return self.program / "quelle"  # Klon zum Holen und für den Zweig betrieb, aus ihm läuft nichts

    @property
    def current(self) -> Path:
        return self.program / "aktuell"

    @property
    def service(self) -> Path:
        return self.program / "dienst"

    def release(self, commit: str) -> Path:
        return self.program / "fassungen" / commit

    def head(self) -> str:
        """Fassung, auf die `aktuell` zeigt."""
        return self.current.resolve().name


def say(s: Setup, text: str) -> None:
    line = f"{s.clock().astimezone(VIENNA):%Y-%m-%d %H:%M:%S} {text}"
    print(line, flush=True)
    with contextlib.suppress(OSError), open(s.data / LOG, "a", encoding="utf-8") as fh:  # eine volle Platte hält keinen Rückweg auf
        fh.write(line + "\n")


def remember(s: Setup, **changes) -> None:
    notes = s.notes | changes
    tmp = s.data / f"{STATE}.neu"
    tmp.write_text(json.dumps(notes, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, s.data / STATE)
    s.notes = notes  # erst jetzt: Danach richten sich Neustart, `dienst` und betrieb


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
    return git(s.repo, "rev-parse", "--verify", f"{name}^{{commit}}").stdout.strip()


def ancestor(s: Setup, older: str, newer: str) -> bool:
    return git(s.repo, "merge-base", "--is-ancestor", older, newer, check=False).returncode == 0


def running(s: Setup) -> str | None:
    """Fassung, mit der der Bot zuletzt gestartet ist."""
    return (load(s.data / betrieb.INFO, {}).get("fassung") or {}).get("commit")


def publish(s: Setup) -> bool:
    """Setzt den Zweig betrieb auf die bestätigte Fassung, beim Rückweg auch rückwärts. False, solange GitHub eine andere zeigt:
    Jeder weitere Lauf holt das nach."""
    commit = s.notes.get("fassung")
    if not commit:
        return True
    there = git(s.repo, "ls-remote", "origin", f"refs/heads/{BRANCH}", check=False)
    if there.returncode == 0 and there.stdout.partition("\t")[0] == commit:
        return True
    done = git(s.repo, "push", "--quiet", "origin", f"+{commit}:refs/heads/{BRANCH}", check=False)
    say(s, f"Zweig {BRANCH} steht auf {commit[:7]}." if done.returncode == 0
        else f"Zweig {BRANCH} noch nicht nachgeführt, die Vertretung hat eine andere Fassung als dieser Rechner: {done.stderr.strip()[-200:]}")
    return done.returncode == 0


# Fassungen: ein Ordner je Commit mit eigener .venv. Fertig gebaut wird er nie mehr verändert, so bleibt jeder frühere Stand ohne Netz
# startfähig.

@contextlib.contextmanager
def isolated():
    """Wegwerfordner und eine Umgebung ohne Zugänge: Nichts aus der des Aufrufers außer PATH, Sprache und Temp-Ordner, sonst fänden
    Tests Anmeldungen (XDG_CONFIG_HOME) oder ließen sich kürzen (PYTEST_ADDOPTS)."""
    with tempfile.TemporaryDirectory() as tmp:
        stubs = Path(tmp) / "ersatz"
        stubs.mkdir()
        for name in ("open", "osascript"):
            (stubs / name).write_text("#!/bin/sh\nexit 0\n")
            (stubs / name).chmod(0o755)
        env = {k: v for k, v in os.environ.items() if k in ("LANG", "LC_ALL", "LC_CTYPE", "TMPDIR")}
        env |= {"PATH": f"{stubs}{os.pathsep}{os.environ.get('PATH', '/usr/bin:/bin')}", "HOME": tmp, "XDG_CONFIG_HOME": str(Path(tmp) / "config"),
                "TRBSTFA_KEYSTORE": str(Path(tmp) / "keine-schluessel.json"), "TRBSTFA_CACHE_DIR": str(Path(tmp) / "cache")}
        yield Path(tmp), env


def checkout(s: Setup, commit: str, folder: Path) -> None:
    """Ein eigener Klon mit GitHub als origin, damit der Bot darin seine Fassung kennt und nach neuen fragt."""
    git(s.program, "clone", "--quiet", "--no-checkout", str(s.repo), str(folder))
    git(folder, "remote", "set-url", "origin", git(s.repo, "remote", "get-url", "origin").stdout.strip())
    git(folder, "checkout", "--quiet", "--detach", commit)


def build_environment(s: Setup, folder: Path, env: dict) -> None:
    python = str(folder / ".venv" / "bin" / "python")
    probe = s.current / ".venv" / "bin" / "python" if s.current.exists() else sys.executable  # welche Zusätze bisher da sind
    extras = ["cli", *(e for e, module in EXTRAS.items() if subprocess.run([probe, "-c", f"import {module}"], capture_output=True).returncode == 0)]
    for command in ([sys.executable, "-m", "venv", str(folder / ".venv")],
                    [python, "-m", "pip", "install", "--quiet", "-e", f"{folder}[{','.join(extras)}]", "pytest"]):
        done = subprocess.run(command, env=env, capture_output=True, text=True, errors="replace", timeout=900)
        if done.returncode:
            raise Halt(f"Pakete ließen sich nicht vorbereiten: {done.stderr.strip()[-300:]}")


def prepare(s: Setup, commit: str) -> Path:
    """Der fertige Ordner zu commit. Fehlt er, entsteht er jetzt, während der Bot unberührt weiterläuft."""
    folder = s.release(commit)
    done = folder.with_name(f"{commit}.fertig")  # neben dem Ordner, darin ändert sich nichts mehr
    if done.exists():
        return folder
    if folder.exists():  # ein abgebrochener Bau: beiseite, nicht löschen
        folder.rename(folder.with_name(f"{commit}-abgebrochen-{s.clock():%Y%m%d%H%M%S%f}"))
    say(s, f"{commit[:7]} wird vorbereitet.")
    folder.parent.mkdir(parents=True, exist_ok=True)
    checkout(s, commit, folder)
    with isolated() as (_, env):
        (s.build or build_environment)(s, folder, env)
    done.touch()
    return folder


def relink(link: Path, target: Path) -> None:
    """In einem Schritt: Der Verweis zeigt zu jeder Zeit auf einen vollständigen Ordner."""
    fresh = link.with_name(f"{link.name}.neu")
    fresh.unlink(missing_ok=True)
    fresh.symlink_to(target)
    os.replace(fresh, link)


def follow(s: Setup) -> bool:
    """`dienst` zeigt auf die bestätigte Fassung, auch nach einem Rückweg oder einem Abbruch gleich nach dem Abschluss. Der Bot bleibt
    davon unberührt. Eine Fassung von vor dem Einspieldienst kommt dafür nicht in Frage."""
    commit = s.notes.get("fassung")
    if commit and s.release(commit).with_name(f"{commit}.fertig").exists() and has_installer(s, commit):
        relink(s.service, s.release(commit))
    return True


# Prüfen und sichern

def run_tests(s: Setup, commit: str) -> None:
    """Alle Tests in einer Wegwerfkopie mit den Paketen der Fassung, ohne Schlüssel, ohne Fenster, ohne Mitteilungen."""
    python = str(prepare(s, commit) / ".venv" / "bin" / "python")
    with isolated() as (tmp, env):
        work = tmp / "kopie"
        checkout(s, commit, work)
        done = subprocess.run([python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=work,
                              env=env | {"PYTHONPATH": str(work / "src")}, capture_output=True, text=True, errors="replace", timeout=1800)
    if done.returncode:
        raise Halt("Tests nicht bestanden, der Bot bleibt, wie er ist:\n" + "\n".join((done.stdout + done.stderr).strip().splitlines()[-12:]))


def rsync(sources: list, target: Path, *options: str, timeout: float) -> None:
    if timeout <= 0:  # der Aufrufer hat schon aufgegeben, der Bot bucht womöglich wieder
        raise Halt(f"Frist abgelaufen, nach {target.name} wird nichts mehr übertragen.")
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


def has_installer(s: Setup, commit: str) -> bool:
    return git(s.repo, "cat-file", "-e", f"{commit}:src/trbstfa/einspielen.py", check=False).returncode == 0


def check_writer(s: Setup) -> None:
    """Anhalten lässt sich erst ein Bot, dessen Fassung den Einspieldienst enthält. Ein älterer buchte mitten in die Kopie."""
    if (alive := betrieb.service(s.data)) is None:
        return
    commit = (alive.get("fassung") or {}).get("commit")
    if not commit or not has_installer(s, commit):
        raise Halt("Der laufende Bot lässt sich noch nicht anhalten: erst seinen Dienst beenden.")


def bounded(work: Callable, seconds: float):
    """work mit Frist, auch wenn es nicht in einem Unterprozess hängt (Zugriff aufs Ziel, Prüfung der Kopie)."""
    result = []

    def call():
        try:
            result.append((True, work()))
        except BaseException as exc:  # auch er gehört zum Aufrufer
            result.append((False, exc))
    thread = threading.Thread(target=call, daemon=True)
    thread.start()
    thread.join(seconds)
    if not result:
        raise Halt(f"Die Sicherung dauert länger als {seconds:.0f} s.")
    done, value = result[0]
    if not done:
        raise value
    return value


def backup(s: Setup, commit: str) -> Path:
    """Sichert, solange der Bot steht, höchstens PAUSE Sekunden."""
    end = time.monotonic() + PAUSE
    return bounded(lambda: copy_all(s, commit, end), PAUSE)


def copy_all(s: Setup, commit: str, end: float) -> Path:
    """Programm, state, data und Einstellungen, nur bei angehaltenem Bot. Was seit der letzten Sicherung gleich blieb, ist nur verlinkt."""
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
    for part, source in (("bot", s.bot), ("programm", s.current.resolve())):
        link = [f"--link-dest={previous / part}"] if previous and (previous / part).is_dir() else []
        rsync([f"{source}/"], partial / part, "--exclude=.venv", "--exclude=/data/app.json", *link, timeout=end - time.monotonic())
    if bad := unreadable(s.bot, partial / "bot"):
        raise Halt(f"Sicherung unbrauchbar, nicht lesbar: {', '.join(bad)}")
    if time.monotonic() >= end:  # der Bot bucht womöglich schon wieder, die Kopie gilt dann nicht als vollständig
        raise Halt("Die Sicherung wurde nicht rechtzeitig fertig.")
    partial.rename(s.backups / name)
    if time.monotonic() >= end:  # das Umbenennen selbst hing, der Lauf hat die Sicherung schon als gescheitert behandelt
        (s.backups / name).rename(partial)
        raise Halt("Die Sicherung wurde nicht rechtzeitig fertig.")
    say(s, f"Gesichert: {name}")
    return s.backups / name


@contextlib.contextmanager
def paused(s: Setup):
    """Der Bot steht an einer Buchungsgrenze: Er hält die Sperre während jedes Durchlaufs und wartet solange vor dem nächsten."""
    try:
        with betrieb.passing(s.data, PASS_WAIT):
            yield
    except TimeoutError:
        raise Halt("Der Durchlauf des Bots endet nicht, es wird nichts geändert.") from None


def copy_private(s: Setup) -> bool:
    """Private Daten an den zweiten Ort, nur die in PRIVATE genannten. Dort wird nichts gelöscht."""
    if not s.private:
        return True
    try:
        end = time.monotonic() + COPY
        bounded(lambda: copy_second(s, end), COPY)  # auch ein hängendes Laufwerk gibt die Einspielsperre wieder frei
    except (Halt, OSError) as exc:
        say(s, f"Zweite Sicherung der privaten Daten fehlgeschlagen: {exc}")
        return False
    return True


def copy_second(s: Setup, end: float) -> None:
    names = list(PRIVATE)
    if any((s.data / ACCOUNTS).glob("*")):  # dann steht in den Trainingsdaten auch das Depot eines Brokerkontos
        names.remove("training")
    if not s.private.parent.is_dir():  # zum Beispiel ein nicht eingehängtes Laufwerk, dort nichts anlegen
        raise Halt(f"{s.private.parent} gibt es nicht")
    (s.private / "data").mkdir(parents=True, exist_ok=True)
    if found := [s.data / n for n in names if (s.data / n).exists()]:
        rsync(found, s.private / "data", *(f"--exclude={p}" for p in PRIVATE_OFF), timeout=end - time.monotonic())


# Vergleich

def snapshot(bot: Path) -> dict:
    """Portfolios aller Konten, Einstellungen und Aufzeichnungen. Kurse ändern sich laufend und zählen nicht."""
    paper = bot / "state"
    books = [paper / "broker.json", *sorted((bot / "data" / ACCOUNTS).glob("*/broker.json"))]
    out = {}
    for path in books:
        depot = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(depot, dict):  # gültiges JSON, aber kein Buch
            raise ValueError(f"{path.relative_to(bot)} ist kein Buch")
        depot.pop("last_prices", None)
        out[f"Portfolio {path.parent.name}"] = depot
    read = lambda name: (bot / name).read_bytes() if (bot / name).exists() else b""
    return out | {n: read(n) for n in (*SETTINGS, *RECORDS)}


def differences(before: dict, after: dict) -> list[str]:
    """Aufzeichnungen dürfen wachsen (die App läuft weiter), alles andere muss gleich sein. Auch ein neu hinzugekommenes Konto zählt."""
    return [n for n in before | after if (not after[n].startswith(before[n]) if n in RECORDS else after.get(n) != before.get(n))]


def deviations(before: dict, bot: Path) -> list[str]:
    """Wie differences; ein Buch, das sich nicht mehr lesen lässt, ist selbst eine Abweichung."""
    try:
        return differences(before, snapshot(bot))
    except (OSError, ValueError) as broken:
        return [str(broken)]


# Umstellen

def in_window(s: Setup) -> None:
    if not quiet(s.clock()):
        raise Halt("Handelszeit, der Bot bleibt, wie er ist.")


def registration(s: Setup) -> tuple:
    info = load(s.data / betrieb.INFO, {})
    return info.get("pid"), info.get("seit")


def start(s: Setup, commit: str, switch: dict | None = None) -> tuple[int, tuple]:
    """Verweis umsetzen und Dienst neu starten, nur bei angehaltenem Bot. Gibt zurück, ab wo der neue Start zu erkennen ist."""
    in_window(s)  # das Warten auf den Bot und die Sicherung dauern, inzwischen kann die Börse offen sein
    log = s.bot / "logs" / "watch.log"
    previous = s.notes.get("offen")
    if switch:
        remember(s, offen=switch)  # bricht der Lauf ab, kennt der nächste die letzte bestätigte Fassung
    try:
        relink(s.current, s.release(commit))
    except OSError:
        remember(s, offen=previous)  # nichts umgestellt, also steht auch kein Wechsel offen
        raise
    mark = log.stat().st_size if log.exists() else 0, registration(s)
    s.restart(s.label)
    return mark


def await_pass(s: Setup, commit: str, mark: tuple[int, tuple]) -> None:
    """Wartet, bis der neue, noch lebende Prozess selbst einen sauberen Durchlauf meldet."""
    offset, predecessor = mark
    log = s.bot / "logs" / "watch.log"
    end = time.monotonic() + s.wait
    while True:
        if log.exists():
            with log.open("rb") as fh:
                fh.seek(offset)
                if "Traceback" in fh.read().decode("utf-8", "replace").partition(BANNER)[2]:
                    raise Halt("Der erste Durchlauf endete mit einem Fehler, siehe logs/watch.log.")
        alive = betrieb.service(s.data) or {}
        fresh = (alive.get("pid"), alive.get("seit")) != predecessor  # der Vorgänger kann dieselbe Fassung haben
        if fresh and (alive.get("fassung") or {}).get("commit") == commit and alive.get("durchlauf"):
            return
        if time.monotonic() >= end:
            raise Halt(f"Kein sauberer Durchlauf in {s.wait:.0f} s.")
        time.sleep(min(2.0, s.wait / 10))


def way_back(s: Setup, old: str, block: tuple = ()) -> None:
    """Bringt die letzte bestätigte Fassung wieder zum Laufen. Bis das nachgewiesen ist, bleibt `offen` stehen."""
    say(s, f"Rückweg zu {old[:7]}.")
    try:
        prepare(s, old)
        with paused(s):
            mark = start(s, old)
        await_pass(s, old, mark)
    except Exception as exc:
        raise Halt(f"BOT PRÜFEN: {old[:7]} läuft noch nicht sauber. Der nächste Lauf versucht es zuerst wieder. {exc}") from exc
    remember(s, offen=None, fassung=old, gesperrt=[*s.notes.get("gesperrt", []), *block])
    say(s, f"Der Bot läuft wieder mit {old[:7]}.")


def change(s: Setup, old: str, new: str, tested: bool = False, leaving: tuple = ()) -> bool:
    """Von old auf new. Geht nach dem Umstellen etwas schief, läuft wieder old und new ist gesperrt. True, wenn new läuft, dann sind
    die Fassungen in leaving gesperrt. Die Sperre steht immer im selben Schreiben wie der Abschluss, sonst hebt ein Abbruch sie auf."""
    prepare(s, old)  # der Rückweg steht, bevor etwas geschieht
    prepare(s, new)
    if not tested:
        run_tests(s, new)
    switch, before = {"alt": old, "neu": new}, None
    try:
        with paused(s):
            in_window(s)
            backup(s, new)
            before = snapshot(s.bot)  # nach der letzten Buchung des alten Bots, vor der ersten des neuen
            mark = start(s, new, switch)
        await_pass(s, new, mark)
        if changed := deviations(before, s.bot):
            raise Deviation(f"Nach dem Neustart weicht ab: {', '.join(changed)}.")
    except Exception as exc:
        if s.notes.get("offen") is not switch:  # nichts umgestellt, also auch kein Neustart als Rückweg
            raise
        say(s, f"Fehler mit {new[:7]}: {exc}")
        if isinstance(exc, Deviation):  # wird der Rückweg unterbrochen, bleibt new trotzdem als fehlerhaft bekannt
            with contextlib.suppress(OSError):  # der Rückweg geht vor, auch wenn die Marke nicht zu speichern ist
                remember(s, offen={**switch, "fehler": True})
        way_back(s, old, block=(new,))  # nur wenn die alte läuft: sonst lag es nicht an der neuen
        if changed := deviations(before, s.bot):
            say(s, f"BOT PRÜFEN: Die Daten weichen ab ({', '.join(changed)}). Sie bleiben, wie sie sind.")
        return False
    try:
        remember(s, offen=None, fassung=new, vorige=old, bestaetigt=[*s.notes.get("bestaetigt", []), old, new][-20:],
                 gesperrt=[*s.notes.get("gesperrt", []), *leaving])
    except OSError as exc:  # unbestätigt läuft nichts weiter; gesperrt wird new nicht, es liegt nicht an ihm
        say(s, f"Der Abschluss ließ sich nicht speichern: {exc}")
        way_back(s, old)
        return False
    say(s, f"Eingespielt: {new[:7]}, vorher {old[:7]}.")
    if git(s.repo, "diff", "--quiet", old, new, "--", "src/trbstfa/mac/Fenster.swift", "src/trbstfa/macapp.py", check=False).returncode:
        say(s, "Die Mac-App hat sich geändert: einmal `trading-bot einrichten` ausführen.")
    return True


def clean(s: Setup) -> None:
    """Darf jetzt umgestellt werden?"""
    if not s.current.is_symlink():
        raise Halt("Der Programmordner ist noch nicht eingerichtet, siehe docs/ARCHITEKTUR.md, Einspielen.")
    in_window(s)


def fetch(s: Setup) -> None:
    git(s.repo, "fetch", "--quiet", "origin", "+refs/heads/main:refs/remotes/origin/main")


def install(s: Setup) -> bool:
    """Spielt origin/main ein, falls es etwas Neues gibt. False, wenn etwas schiefging."""
    clean(s)
    fetch(s)
    head, new, started = s.head(), rev(s, "refs/remotes/origin/main"), running(s)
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
    head = s.head()
    target = target or s.notes.get("vorige")
    if not target:
        raise Halt("Keine vorige Fassung bekannt, bitte eine nennen.")
    target = rev(s, target)
    if target == head or not ancestor(s, target, head):
        raise Halt(f"{target[:7]} ist keine ältere Fassung als {head[:7]}.")
    if not has_installer(s, target):
        raise Halt(f"In {target[:7]} gibt es den Einspieldienst noch nicht, danach ließe sich der Bot nicht mehr anhalten.")
    fallback = (s.notes.get("offen") or {}).get("alt") or head
    # Was schon einmal bestätigt lief, braucht keine Tests: Rote Tests von damals dürfen den Rückweg nicht aufhalten.
    # leaving: sonst hebt der nächste Lauf den Rückweg gleich wieder auf
    # Bis zum Umschalten ohne Netz: Ein schweigendes GitHub schöbe den Rückweg sonst in die Handelszeit
    if not change(s, fallback, target, tested=target in s.notes.get("bestaetigt", []), leaving=(head, newest_main(s))):
        return False
    try:
        fetch(s)
    except (Halt, subprocess.TimeoutExpired) as exc:
        say(s, f"GitHub nicht erreichbar, gesperrt ist nur, was hier schon bekannt war: {exc}")
    remember(s, gesperrt=[*s.notes.get("gesperrt", []), newest_main(s)])
    return True


def newest_main(s: Setup) -> str:
    """Stand von origin/main beim letzten Abruf."""
    return rev(s, "refs/remotes/origin/main")


def set_up(s: Setup, url: str) -> bool:
    """Einmalig: Klon, erste geprüfte Fassung und die beiden Verweise. Der laufende Bot bleibt unberührt."""
    if s.current.is_symlink():
        raise Halt("Schon eingerichtet.")
    if not s.repo.exists():
        s.program.mkdir(parents=True, exist_ok=True)
        git(s.program, "clone", "--quiet", url, str(s.repo))
    fetch(s)
    new = rev(s, "refs/remotes/origin/main")
    run_tests(s, new)
    relink(s.service, s.release(new))
    relink(s.current, s.release(new))  # zuletzt: erst er heißt „eingerichtet“
    say(s, f"Eingerichtet mit {new[:7]}.")
    return True


def run(s: Setup, mode: str) -> bool:
    """Ein Lauf des Dienstes: einspielen oder nur sichern."""
    ok = True
    offen = s.notes.get("offen")  # ein abgebrochener Wechsel: erst die bestätigte Fassung, dann alles Weitere
    if offen and mode != "sichern":
        clean(s)
        way_back(s, offen["alt"], block=(offen["neu"],) if offen.get("fehler") else ())
    if mode == "sichern":
        if offen:  # ohne Frage wird in diesem Modus nichts neu gestartet
            say(s, f"BOT PRÜFEN: Ein Wechsel auf {offen['neu'][:7]} ist offen. Hier wird nur gesichert, der Rückweg ist `zurueck` oder ein Lauf, der einspielt.")
            ok = False
        clean(s)  # der Bot steht während der Sicherung
        with paused(s):
            backup(s, s.head())
    elif due(mode, s.clock(), s.notes.get("geprueft")):
        ok = install(s)
        remember(s, geprueft=s.clock().isoformat(timespec="seconds"))
    return ok


def allow_files() -> None:
    """launchd gibt Diensten nur 256 offene Dateien. Das rsync von macOS hält mit --link-dest für jede Datei eine offen, die es aus der
    vorigen Sicherung neu kopiert. Sind das zu viele, scheitert sie daran, frühestens die zweite Sicherung. rsync erbt die Grenze."""
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    if soft < FILES:
        resource.setrlimit(resource.RLIMIT_NOFILE, (min(FILES, hard), hard))


def locked(s: Setup, action: Callable[[Setup], bool], then: Callable[[Setup], bool] | None = None) -> int:
    """Nur ein Lauf zur Zeit. Jedes Ende steht im Protokoll in data. then läuft nach dem Abschluss, die Vertretung wartet nicht darauf."""
    s.data.mkdir(parents=True, exist_ok=True)
    allow_files()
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
        ok = attempt(s, follow) and ok
        ok = attempt(s, publish) and ok  # auch nach einem Halt: GitHub zeigt, was hier läuft
        if then:
            ok = then(s) and ok
        return 0 if ok else 1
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
    p.add_argument("--programm", required=True, help="Ordner mit quelle, fassungen und den Verweisen aktuell und dienst")
    p.add_argument("--sicherungen", help="Ordner für die Sicherungen, sonst <bot>-Sicherungen")
    p.add_argument("--privat-ziel", help="zweiter Ordner für eine Kopie der privaten Daten")
    p.add_argument("--dienst", default="at.trbstfa.watch", help="Label des launchd-Dienstes")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("lauf", help="ein Lauf des Dienstes").add_argument("--modus", choices=("abends", "samstags", "sichern"), default="abends")
    sub.add_parser("einrichten", help="einmalig").add_argument("quelle", help="Adresse des Repositorys auf GitHub")
    sub.add_parser("zurueck", help="Rückweg von Hand").add_argument("fassung", nargs="?", help="Commit, sonst die vorige Fassung")
    return p


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    bot = Path(a.bot).expanduser().resolve()
    s = Setup(program=Path(a.programm).expanduser().resolve(), bot=bot,
              backups=Path(a.sicherungen).expanduser().resolve() if a.sicherungen else bot.parent / f"{bot.name}-Sicherungen",
              private=Path(a.privat_ziel).expanduser().resolve() if a.privat_ziel else None, label=a.dienst)
    actions = {"lauf": lambda s: run(s, a.modus), "zurueck": lambda s: go_back(s, a.fassung), "einrichten": lambda s: set_up(s, a.quelle)}
    return locked(s, actions[a.command], copy_private if a.command == "lauf" else None)


if __name__ == "__main__":
    sys.exit(main())
