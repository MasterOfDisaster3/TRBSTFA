"""`trading-bot`: öffnet die App in einem eigenen Fenster.

Die App ist ein kleiner Server auf diesem Rechner (app.py). Er läuft im Hintergrund weiter, damit das Terminal frei ist
und geschlossen werden kann. Ein zweiter Aufruf benutzt den laufenden Server. Nach einem Update startet er neu.
`trading-bot stop` beendet ihn. Mit dem Handel hat er nichts zu tun, der läuft im eigenen Dienst weiter.
"""

from __future__ import annotations

import contextlib
import json
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path
from urllib.parse import quote

from . import macapp
from .assistant.home import Home
from .assistant.session import ProviderError

IDLE = 12 * 3600       # so lange läuft der Server ohne offenes Fenster weiter
START_TIMEOUT = 30.0
WINDOWS = ("Google Chrome", "Microsoft Edge", "Brave Browser", "Chromium", "Vivaldi")  # können eine Seite als eigenes Fenster zeigen


def _info(home: Home) -> Path:
    return home.data / "app.json"


def _log(home: Home) -> Path:
    return home.data / "app.log"


class _Lock:
    """Hält der Server, solange er lebt. Stirbt er, gibt das Betriebssystem die Sperre frei."""

    def __init__(self, home: Home):
        home.data.mkdir(parents=True, exist_ok=True)
        self._fd = os.open(home.data / "app.sperre", os.O_RDWR | os.O_CREAT, 0o600)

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


def _code() -> int:
    """Ändert sich mit jedem Update des Programms."""
    root = Path(__file__).parent
    return max(p.stat().st_mtime_ns for p in root.rglob("*") if p.suffix in (".py", ".js", ".css"))


def _alive(home: Home) -> bool:
    lock = _Lock(home)
    try:
        return not lock.take()
    finally:
        lock.close()


def running(home: Home) -> dict | None:
    """Angaben zum laufenden Server oder None."""
    if not _alive(home):
        return None
    try:
        return json.loads(_info(home).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None  # startet oder endet gerade


def serve(home: Home) -> int:
    """Der Server selbst. Läuft, bis er ein Signal bekommt oder zwölf Stunden niemand hinsieht."""
    from .app import AppServer
    lock = _Lock(home)
    patience = time.monotonic() + 5.0  # ein Vorgänger beendet sich noch, oder ein anderer Aufruf sieht gerade nach
    while not lock.take():
        if _info(home).exists() or time.monotonic() > patience:
            return 0  # ein zweiter Aufruf war schneller
        time.sleep(0.05)
    end = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: end.set())
    server, info = AppServer(home), _info(home)
    server.start()
    try:
        tmp = info.with_suffix(".neu")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # die Adresse enthält den Zugangsschlüssel
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump({"pid": os.getpid(), "url": server.url(), "code": _code()}, fh)
        os.replace(tmp, info)
        started = time.monotonic()
        while not end.wait(1.0):
            server.follow()
            if time.monotonic() - max(started, server.last_seen or 0.0) > IDLE:
                break
    finally:
        info.unlink(missing_ok=True)
        server.stop()
        lock.close()
    return 0


def stop(home: Home, timeout: float = 10.0) -> bool:
    """Beendet den laufenden Server. False, wenn keiner lief."""
    found = running(home)
    if found is None:
        return False
    os.kill(found["pid"], signal.SIGTERM)
    end = time.monotonic() + timeout
    while _alive(home) and time.monotonic() < end:
        time.sleep(0.05)
    return True


def _answering(url: str) -> bool:
    """Spricht die KI in der laufenden App gerade?"""
    address, _, token = url.partition("#token=")
    try:
        direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with direct.open(urllib.request.Request(address + "api/chat", headers={"X-TRB-Token": token}), timeout=5) as r:
            return json.load(r)["antwortet"]
    except (OSError, ValueError, KeyError):
        return False


def ensure(home: Home, patient: bool = False) -> str:
    """Adresse der laufenden App. Startet sie, wenn nötig, nach einem Update neu. patient: nicht mitten in einer Antwort der KI."""
    found = running(home)
    if found and found["code"] != _code() and not (patient and _answering(found["url"])):
        stop(home)
        found = None
    if found:
        return found["url"]
    with open(_log(home), "w", encoding="utf-8") as log:
        child = subprocess.Popen([sys.executable, "-m", "trbstfa", "app", "--serve", "--config", str(home.config), "--state", str(home.state)],
                                 stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True, cwd=home.data)
    end = time.monotonic() + START_TIMEOUT
    while time.monotonic() < end:
        if found := running(home):
            return found["url"]
        if child.poll() not in (None, 0):
            break
        time.sleep(0.05)
    lines = _log(home).read_text(encoding="utf-8", errors="replace").strip().splitlines()
    raise ProviderError(f"Die App ist nicht gestartet{': ' + lines[-1][:200] if lines else ''}", f"Mehr dazu in {_log(home)}")


def show(url: str, browser: bool = False) -> None:
    """Eigenes Fenster ohne Adressleiste, wenn ein passender Browser da ist, sonst der Standardbrowser. Nur ohne eigene Mac-App."""
    if sys.platform == "darwin" and not browser:
        for name in WINDOWS:
            if any((folder / f"{name}.app").exists() for folder in (Path("/Applications"), Path.home() / "Applications")):
                if subprocess.run(["open", "-na", name, "--args", f"--app={url}"], check=False, timeout=20).returncode == 0:
                    return
    if not webbrowser.open(url):
        raise ProviderError("Es ließ sich kein Browser öffnen", f"Adresse zum Kopieren: {url}")


def _own_window(home: Home, area: str | None, symbol: str | None) -> bool:
    """Gibt es die Mac-App, zeigt sie die Oberfläche. So ist immer nur ein Fenster offen."""
    with contextlib.suppress(ProviderError):  # lässt sie sich gerade nicht neu bauen, tut es die alte
        if macapp.veraltet(home):
            macapp.einrichten(home)
    return macapp.zeigen(home, area=area, symbol=symbol)


def run(home: Home, area: str | None = None, symbol: str | None = None, browser: bool = False) -> int:
    if not browser and _own_window(home, area, symbol):
        return 0
    url = ensure(home)
    url += "".join(f"&{key}={quote(value)}" for key, value in (("area", area), ("symbol", symbol)) if value)
    show(url, browser)
    print("Die App ist offen. Das Terminal kannst du schließen. Beenden: trading-bot stop")
    return 0
