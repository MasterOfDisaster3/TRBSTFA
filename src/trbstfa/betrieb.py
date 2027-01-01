"""Welcher Bot läuft? Fassung, Ort, seit wann und dass es nur einer ist.

Der Dauerbetrieb (`trbstfa watch`) hält eine Sperre im privaten Ordner data. Ein zweiter mit demselben Ordner fängt gar nicht erst an, sonst
würden zwei Bots dasselbe Depot führen. Daneben steht in betrieb.json, wer läuft. Beides bleibt auf dem Rechner, der Ordnername verrät den
Benutzer. Ob GitHub vertritt, steht im Zustand (`checked`).
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .twelve import last_close, session_open
from .view import ago, load

INFO, LOCK, LATEST = "betrieb.json", "betrieb.sperre", "fassung.json"
PASSING = "durchlauf.sperre"
LOOK_AGAIN = 1800    # so oft wird höchstens nach der neuesten Fassung gefragt
HANDOVER = 60.0      # so lange darf der Vorgänger nach einem Update noch zu Ende arbeiten
SILENT = timedelta(minutes=45)  # nachts prüft der Dauerbetrieb alle 30 Minuten
ROOT = Path(__file__).resolve().parent
_BOT = re.compile(r"\btrbstfa\b.*\s(watch|app\b.*--serve)\b")
_STATE = re.compile(r"--state[ =](.+?)(?= --|$)")


class Lock:
    """Gilt, solange der Prozess lebt. Stirbt er, gibt das Betriebssystem die Sperre frei."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)

    def take(self) -> bool:
        try:
            if sys.platform == "win32":
                import msvcrt
                msvcrt.locking(self._fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self._fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False

    def close(self) -> None:
        os.close(self._fd)


@contextlib.contextmanager
def passing(data: Path, wait: float = float("inf")):
    """Durchlauf und Einspieldienst schließen sich aus: Journal und Buch werden nacheinander geschrieben. TimeoutError, wenn der andere nach wait Sekunden noch läuft."""
    lock = Lock(data / PASSING)
    try:
        end = time.monotonic() + wait
        while not lock.take():
            if time.monotonic() >= end:
                raise TimeoutError
            time.sleep(min(0.2, wait))
        yield
    finally:
        lock.close()


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, timeout=15, check=True,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def version() -> dict | None:
    """Fassung des Programms auf der Platte: Commit und wann er entstand. Beim Start lesen, danach können die Dateien neuer sein."""
    commit, _, when = _git("log", "-1", "--format=%H|%cI").partition("|")
    return {"commit": commit, "zeit": when} if when else None


def _contains(commit: str, older: str) -> bool:
    """Steckt older schon in commit? Ein Stand, den es hier nicht gibt, ist neuer."""
    try:
        return subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", older, commit], capture_output=True, timeout=15).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


# Der Dienst

def begin(data: Path, state: Path, wait: float = HANDOVER) -> Lock | None:
    """Der Dauerbetrieb meldet sich an. None, wenn für diesen Ordner schon einer läuft."""
    lock, end = Lock(data / LOCK), time.monotonic() + wait
    while not lock.take():
        if time.monotonic() >= end:
            lock.close()
            return None
        time.sleep(0.2)
    info = {"pid": os.getpid(), "seit": datetime.now(timezone.utc).isoformat(timespec="seconds"), "fassung": version(), "ordner": str(Path(state).resolve())}
    tmp = data / f"{INFO}.neu"
    tmp.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, data / INFO)
    return lock


def proof(data: Path) -> None:
    """Der Dauerbetrieb hat einen sauberen Durchlauf geschafft. begin schreibt betrieb.json bei jedem Start neu, ohne diesen Eintrag."""
    info = load(data / INFO, {})
    if info.get("pid") != os.getpid():
        return
    tmp = data / f"{INFO}.neu"
    tmp.write_text(json.dumps(info | {"durchlauf": datetime.now(timezone.utc).isoformat(timespec="seconds")}, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, data / INFO)


def service(data: Path) -> dict | None:
    """Angaben des laufenden Dienstes oder None."""
    if not (data / LOCK).exists():
        return None
    lock = Lock(data / LOCK)
    try:
        return None if lock.take() else load(data / INFO, {})
    finally:
        lock.close()


# Gibt es noch andere?

def processes() -> list[tuple[int, str]] | None:
    """Laufende Python-Programme mit ihrer Befehlszeile. None, wenn sich das hier nicht feststellen lässt."""
    try:
        out = subprocess.run(["ps", "-axww", "-o", "pid=,ucomm=,command="], capture_output=True, text=True, errors="replace", timeout=10, check=True).stdout
    except (OSError, subprocess.SubprocessError):  # Windows
        return None
    rows = (line.split(None, 2) for line in out.splitlines())
    return [(int(r[0]), r[2]) for r in rows if len(r) == 3 and r[1].lower().startswith("python")]


def others(known: set[int], running: list[tuple[int, str]]) -> list[dict]:
    """Weitere Bots und Apps auf diesem Rechner, zum Beispiel aus einer Testkopie."""
    out = []
    for pid, command in running:
        found, folder = _BOT.search(command), _STATE.search(command)
        if found and pid not in known:
            out.append({"bot": found[1] == "watch", "ordner": folder[1].strip("'\"").replace(str(Path.home()), "~") if folder else ""})
    return out


# Ist es die neueste Fassung?

class Newest:
    """Fragt GitHub im Hintergrund nach der neuesten Fassung. Gesendet wird nur die Abfrage des öffentlichen Repos."""

    def __init__(self, data: Path):
        self.path, self._busy = data / LATEST, threading.Lock()

    def commit(self, now: datetime) -> str:
        known = load(self.path, {})
        if not known or (now - datetime.fromisoformat(known["geprueft"])).total_seconds() > LOOK_AGAIN:
            threading.Thread(target=self.ask, args=(now,), daemon=True).start()
        return known.get("commit", "")

    def ask(self, now: datetime) -> None:
        if not self._busy.acquire(blocking=False):
            return
        try:
            heads = _git("ls-remote", "origin", "refs/heads/betrieb", "refs/heads/main")
            found = dict(line.split("\t")[::-1] for line in heads.splitlines())
            commit = found.get("refs/heads/betrieb") or found.get("refs/heads/main")  # betrieb: was der Einspieldienst eingespielt hat
            if commit:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.path.write_text(json.dumps({"commit": commit, "geprueft": now.isoformat(timespec="seconds")}), encoding="utf-8")
        finally:
            self._busy.release()


# Für die Anzeige

def _hint(other: dict) -> str:
    return f"Auf diesem Rechner läuft {'noch ein Bot' if other['bot'] else 'noch eine App'}{', Ordner ' + other['ordner'] if other['ordner'] else ''}."


def explain(check: dict | None, running: dict, held: list[str], now: datetime) -> dict | None:
    """Ergänzt die Warnung „niemand hat die Kurse geprüft“ um den Grund und darum, ob etwas verpasst wurde. Die Dauer allein beunruhigt nur."""
    if not check or not check["warnung"]:
        return check
    seen, since, computer = datetime.fromisoformat(check["zuletzt"]), running.get("seit"), "Mac" if sys.platform == "darwin" else "Rechner"
    if since and datetime.fromisoformat(since) > seen:
        why = f"Der {computer} war aus oder der Bot angehalten. Jetzt läuft er wieder und holt gleich die Kurse."
    elif since:
        why = f"Der Bot läuft, hat aber seit {ago(check['minuten'])} keine Kurse bekommen. Meist war der {computer} im Ruhezustand oder ohne Internet."
    else:
        why = f"Der Bot läuft nicht. Seit {ago(check['minuten'])} hat niemand die Kurse geprüft."
    shut = not session_open(now) and seen >= last_close(now) and not any("." in s for s in held)  # mit Punkt: andere Börsen als die der USA
    return {**check, "text": f"{why} {'Verpasst ist nichts, die US-Börse war seitdem geschlossen.' if shut else 'Stops und Ziele wirken erst beim nächsten Lauf.'}"}


def overview(state: Path, data: Path, now: datetime, app: dict | None = None, newest: Callable[[datetime], str] = lambda _: "",
             running: list[tuple[int, str]] | None = None) -> dict:
    """Wo der Bot läuft, seit wann, in welcher Fassung und ob es nur einer ist. Nur für die App am eigenen Rechner, nie für den Export.
    app: Fassung der App selbst. newest: nennt die neueste Fassung, gefragt wird nur, wenn hier ein Bot läuft."""
    own, checked = service(data), load(state / "runner.json", {}).get("checked") or {}
    fresh = bool(checked) and now - datetime.fromisoformat(checked["time"]) <= SILENT
    here = own is not None or fresh and checked["by"] == "Rechner"  # ältere Fassungen melden sich noch nicht an
    deputy = not here and fresh and checked["by"] == "GitHub"
    computer, loaded, running = "Mac" if sys.platform == "darwin" else "Rechner", (own or {}).get("fassung"), processes() if running is None else running
    extra = others({os.getpid(), (own or {}).get("pid"), load(data / "app.json", {}).get("pid")}, running or [])
    mine = next((o for o in extra if o["bot"]), None)
    if own is None and here and mine:  # dann ist einer der gefundenen der eigene
        extra.remove(mine)
    hints = [_hint(o) for o in extra]
    if loaded and app and loaded["commit"] != app["commit"]:
        hints.append("Die App läuft noch in einer älteren Fassung als der Bot. Öffne sie neu, dann passt es wieder."
                     if _contains(loaded["commit"], app["commit"]) else "Der Bot läuft noch in einer älteren Fassung als die App, bis er neu startet.")
    latest = newest(now) if loaded else ""
    return {"ort": computer if here else "GitHub" if deputy else "", "wo": f"diesem {computer}" if here else f"GitHub, dein {computer} meldet sich nicht" if deputy else "",
            "seit": (own or {}).get("seit"), "fassung": loaded, "aktuell": (loaded["commit"] == latest or _contains(loaded["commit"], latest)) if latest else None,
            "bots": None if running is None else sum(o["bot"] for o in extra), "hinweise": hints}
