"""TRB-STFA als richtige Mac-App: eigenes Fenster, Symbol in den Programmen, Mitteilungen unter eigenem Namen.

Die App ist ein kleines Programm in Swift (mac/Fenster.swift), das auf diesem Rechner gebaut wird. So braucht es weder Download noch
Entwicklerkonto. Sie gehört zu genau einem Ordner des Bots. Kopien und Probeläufe können über sie nichts melden und nichts öffnen.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import plistlib
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlencode

from .assistant.home import Home
from .assistant.session import ProviderError

NAME, KENNUNG, SCHEMA = "TRB-STFA", "at.trbstfa.app", "trbstfa"
QUELLE = Path(__file__).parent / "mac"
ANMELDEN = "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"


def _orte() -> tuple[Path, ...]:
    return Path("/Applications"), Path.home() / "Applications"


def _angaben(app: Path) -> dict:
    try:
        return plistlib.loads((app / "Contents" / "Info.plist").read_bytes())
    except (OSError, ValueError, plistlib.InvalidFileException):
        return {}


def installiert() -> Path | None:
    if sys.platform != "darwin":
        return None
    return next((app for ort in _orte() if _angaben(app := ort / f"{NAME}.app").get("CFBundleIdentifier") == KENNUNG), None)


def zustaendig(daten: Path) -> Path | None:
    """Die App, wenn sie zu diesem Datenordner gehört."""
    app = installiert()
    return app if app and Path(_angaben(app).get("TRBDaten", "")) == daten.resolve() else None


def veraltet(home: Home) -> bool:
    app = zustaendig(home.data)
    return app is not None and _angaben(app).get("TRBBau") != _info(home)["TRBBau"]


def _info(home: Home) -> dict:
    """TRBBau ändert sich nur, wenn die App neu gebaut werden muss. Nach jedem Neubau fragt macOS womöglich wieder nach dem Mikrofon."""
    info = {"CFBundleName": NAME, "CFBundleDisplayName": NAME, "CFBundleIdentifier": KENNUNG, "CFBundleExecutable": NAME, "CFBundleIconFile": "symbol",
            "CFBundlePackageType": "APPL", "CFBundleShortVersionString": "1.0",
            "CFBundleDevelopmentRegion": "de", "LSMinimumSystemVersion": "13.0", "NSHighResolutionCapable": True,
            "LSApplicationCategoryType": "public.app-category.finance",
            "NSMicrophoneUsageDescription": "Damit du mit der KI sprechen kannst. Die Aufnahme wird auf diesem Rechner in Text umgewandelt.",
            "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True, "NSExceptionDomains": {"127.0.0.1": {"NSExceptionAllowsInsecureHTTPLoads": True}}},
            "CFBundleURLTypes": [{"CFBundleURLName": KENNUNG, "CFBundleURLSchemes": [SCHEMA]}],
            "TRBPython": sys.executable, "TRBOrdner": str(home.config.parent.resolve()), "TRBDaten": str(home.data.resolve())}
    quelle = b"".join((QUELLE / f).read_bytes() for f in ("Fenster.swift", "symbol.icns"))
    bau = hashlib.sha256(quelle + json.dumps(info, sort_keys=True).encode()).hexdigest()[:12]
    return {**info, "TRBBau": bau, "CFBundleVersion": str(int(time.time()))}


def _tun(*befehl: str) -> None:
    lauf = subprocess.run(befehl, capture_output=True, text=True, timeout=300)
    if lauf.returncode:
        raise ProviderError("Die Mac-App ließ sich nicht bauen", (lauf.stderr or lauf.stdout).strip()[-600:])


def einrichten(home: Home) -> Path:
    """Baut die App und legt sie in die Programme. Eine ältere Fassung wird ersetzt."""
    if sys.platform != "darwin":
        raise ProviderError("Die App mit eigenem Fenster gibt es bisher nur für den Mac", "Überall sonst öffnet trading-bot sie im Browser")
    if subprocess.run(["xcode-select", "-p"], capture_output=True).returncode:
        raise ProviderError("Zum Bauen fehlen die Entwicklerwerkzeuge von Apple", "Im Terminal: xcode-select --install")
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp) / f"{NAME}.app"
        inhalt = app / "Contents"
        for ordner in ("MacOS", "Resources"):
            (inhalt / ordner).mkdir(parents=True)
        _tun("xcrun", "swiftc", "-O", "-swift-version", "5", "-target", f"{platform.machine()}-apple-macos13.0", str(QUELLE / "Fenster.swift"), "-o", str(inhalt / "MacOS" / NAME))
        shutil.copy(QUELLE / "symbol.icns", inhalt / "Resources")
        (inhalt / "Info.plist").write_bytes(plistlib.dumps(_info(home)))
        _tun("codesign", "--force", "--sign", "-", str(app))
        ziel = installiert() or next(o for o in _orte() if os.access(o, os.W_OK) or o != Path("/Applications")) / app.name
        ziel.parent.mkdir(exist_ok=True)
        if ziel.exists():
            shutil.rmtree(ziel)
        shutil.move(app, ziel)
    subprocess.run([ANMELDEN, "-f", str(ziel)], capture_output=True, timeout=60)  # damit macOS trbstfa:// und das Symbol sofort kennt
    return ziel


def _rufen(app: Path, wohin: str, *mehr: str) -> bool:
    return subprocess.run(["open", *mehr, "-a", str(app), f"{SCHEMA}://{wohin}"], capture_output=True, timeout=20).returncode == 0


def zeigen(home: Home, **ziel: str | None) -> bool:
    """Holt das eine Fenster nach vorn. False, wenn es die App hier nicht gibt."""
    app = zustaendig(home.data)
    orte = urlencode({k: v for k, v in ziel.items() if v})
    return app is not None and _rufen(app, "zeigen" + (f"?{orte}" if orte else ""))


def melden(app: Path, daten: Path, title: str, body: str, t: int) -> bool:
    """Legt die Mitteilung ab und sagt der App Bescheid. Ein Klick darauf öffnet sie in der App."""
    ordner = daten / "mitteilungen"
    ordner.mkdir(parents=True, exist_ok=True)
    fertig = ordner / f"{t}-{time.time_ns()}.json"
    entwurf = fertig.with_suffix(".neu")
    entwurf.write_text(json.dumps({"title": title, "body": body, "t": str(t)}, ensure_ascii=False), encoding="utf-8")
    os.replace(entwurf, fertig)
    if _rufen(app, "meldung", "-g"):
        return True
    fertig.unlink(missing_ok=True)
    return False
