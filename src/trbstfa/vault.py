"""Schlüssel und Zugänge des Anwenders. Der einzige Ort, an dem das Programm sie ablegt oder nachschlägt.

Auf dem Mac liegen sie im Schlüsselbund, sonst in einer Datei, die nur der eigene Benutzer lesen kann
(~/.config/trbstfa/schluessel.json). Eine gleichnamige Umgebungsvariable hat immer Vorrang. TRBSTFA_KEYSTORE nennt eine
andere Datei, dann bleibt auch der Schlüsselbund unberührt (Tests, Server ohne Anmeldung).

Kein Werkzeug der KI kommt hier heran, und nichts davon steht je in config.toml, im state-Ordner oder in einer Meldung.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from . import net

SERVICE = "TRB-STFA"
SECURITY = "/usr/bin/security"
REMEMBER = 30.0  # Sekunden, bis eine Änderung aus einem anderen Programm bemerkt wird
_ALLOWED = re.compile(r"[A-Za-z0-9_\-.+/=:]{8,512}")
_SECRET = re.compile(r"\b(?:sk-[A-Za-z0-9_\-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_\-]{30,}|xox[abprs]-[\w\-]{10,})")
_NOT_FOUND = 44  # errSecItemNotFound, so meldet es das Programm security


class VaultError(RuntimeError):
    pass


@dataclass(frozen=True)
class Access:
    id: str
    env: str           # so heißt er als Umgebungsvariable und im Schlüsselbund
    name: str
    purpose: str
    link: str          # hier gibt es den Schlüssel
    pattern: str = ""  # daran ist er zu erkennen
    wrong: str = ""    # Hinweis, wenn er anders aussieht
    check: str = ""    # Adresse für die kostenlose Prüfung
    headers: tuple[tuple[str, str], ...] = ()


ACCESS = {a.id: a for a in (
    Access("anthropic", "ANTHROPIC_API_KEY", "Claude", "Claude als Denker im Chat. Wird nach Verbrauch abgerechnet.",
           "https://platform.claude.com/settings/keys", r"sk-ant-api",
           "Ein API-Schlüssel für Claude beginnt mit sk-ant-api. Zugangsdaten aus einem Claude-Abo sind hier nicht erlaubt.",
           "https://api.anthropic.com/v1/models?limit=1", (("x-api-key", "{}"), ("anthropic-version", "2023-06-01"))),
    Access("openai", "OPENAI_API_KEY", "OpenAI", "OpenAI-Modelle im Chat. Wird nach Verbrauch abgerechnet. Mit einem ChatGPT-Abo brauchst du ihn nicht.",
           "https://platform.openai.com/api-keys", r"sk-(?!ant-|or-)", "Ein API-Schlüssel von OpenAI beginnt mit sk-.",
           "https://api.openai.com/v1/models", (("authorization", "Bearer {}"),)),
    Access("openrouter", "OPENROUTER_API_KEY", "OpenRouter", "Für Entscheidungsmodelle aus dem Netz. Wird nach Verbrauch abgerechnet.",
           "https://openrouter.ai/settings/keys", r"sk-or-", "Ein Schlüssel von OpenRouter beginnt mit sk-or-.",
           "https://openrouter.ai/api/v1/key", (("authorization", "Bearer {}"),)),
    Access("alpaca", "APCA_API_KEY_ID", "Alpaca: Schlüssel-ID", "Kurse und Nachrichten für US-Aktien. Kostenlos mit einem reinen Papierkonto.",
           "https://app.alpaca.markets/signup"),
    Access("alpaca_geheim", "APCA_API_SECRET_KEY", "Alpaca: geheimer Schlüssel", "Gehört zur Schlüssel-ID. Erst mit beiden holt der Bot Kurse von dort.",
           "https://app.alpaca.markets/signup"),
    Access("twelvedata", "TRBSTFA_TWELVEDATA_KEY", "Twelve Data", "Zweite Quelle für Kurse, falls Yahoo ausfällt. Es gibt einen kostenlosen Zugang.",
           "https://twelvedata.com/account/api-keys", check="https://api.twelvedata.com/api_usage", headers=(("authorization", "apikey {}"),)),
    Access("ntfy", "TRBSTFA_NTFY_TOPIC", "ntfy", "Meldungen aufs Handy. Erfinde einen langen Themennamen und abonniere ihn in der App ntfy.",
           "https://ntfy.sh", r"[A-Za-z0-9_\-]{16,64}$", "Mindestens 16 Zeichen, nur Buchstaben, Ziffern, _ und -. Wer den Namen errät, liest mit."),
)}

_lock = threading.RLock()
_known: dict[str, tuple[float, str | None]] = {}
_blocked = 0.0  # bis dahin nicht noch einmal fragen, damit ein gesperrter Schlüsselbund den Handel nicht aufhält


def file() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME")
    return Path(os.environ.get("TRBSTFA_KEYSTORE") or (Path(base) if base else Path.home() / ".config") / "trbstfa" / "schluessel.json").expanduser()


def _keychain() -> bool:
    return sys.platform == "darwin" and not os.environ.get("TRBSTFA_KEYSTORE")


def place() -> str:
    return "Schlüsselbund" if _keychain() else "Datei auf diesem Rechner"


def _security(args: list[str], line: str | None = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run([SECURITY, *args], input=line, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        raise VaultError("Der Schlüsselbund antwortet nicht") from None  # die Ausnahme selbst könnte den Schlüssel enthalten


def _read_file() -> dict:
    try:
        data = json.loads(file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_file(data: dict) -> None:
    path = file()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_name(path.name + ".neu")
    tmp.unlink(missing_ok=True)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.write(fd, json.dumps(data).encode())
    finally:
        os.close(fd)
    os.replace(tmp, path)


def _stored(env: str) -> str | None:
    if not _keychain():
        value = _read_file().get(env)
        return value if isinstance(value, str) and value else None
    found = _security(["find-generic-password", "-s", SERVICE, "-a", env, "-w"])
    if found.returncode == _NOT_FOUND:
        return None
    if found.returncode:
        raise VaultError("Der Schlüsselbund gibt den Schlüssel gerade nicht heraus. Ist der Mac entsperrt?")
    return found.stdout.strip() or None


def saved(env: str) -> str | None:
    """Der abgelegte Wert, ohne Blick auf Umgebungsvariablen. Merkt sich die Antwort eine halbe Minute."""
    with _lock:
        now = time.monotonic()
        if env not in _known or now - _known[env][0] > REMEMBER:
            _known[env] = (now, _stored(env))
        return _known[env][1]


def lookup(env: str) -> str:
    """Umgebungsvariable, sonst der abgelegte Wert, sonst leer. Der Handel darf an einem gesperrten Schlüsselbund nie scheitern."""
    global _blocked
    if not env:
        return ""
    if value := os.environ.get(env):
        return value
    if time.monotonic() < _blocked:
        return ""
    try:
        return saved(env) or ""
    except VaultError:
        _blocked = time.monotonic() + 300
        return ""


def store(access: Access, value: str) -> None:
    value = clean(access, value)
    with _lock:
        _known.pop(access.env, None)
        if _keychain():
            # Über die Standardeingabe, damit der Schlüssel nie in der Prozessliste steht. `clean` lässt nur Zeichen
            # durch, die security ohne Anführungszeichen versteht.
            _security(["-i"], f"add-generic-password -U -s {SERVICE} -a {access.env} -w {value}\n")
        else:
            _write_file(_read_file() | {access.env: value})
        if _stored(access.env) != value:  # security -i meldet Fehler nicht zuverlässig, deshalb nachlesen
            raise VaultError("Der Schlüssel ließ sich nicht ablegen")


def remove(access: Access) -> bool:
    with _lock:
        _known.pop(access.env, None)
        if _stored(access.env) is None:
            return False
        if _keychain():
            _security(["delete-generic-password", "-s", SERVICE, "-a", access.env])
            if _stored(access.env) is not None:
                raise VaultError("Der Schlüssel ließ sich nicht löschen")
        else:
            _write_file({k: v for k, v in _read_file().items() if k != access.env})
        return True


def clean(access: Access, value: str) -> str:
    """Prüft die Eingabe, bevor sie irgendwo landet. Fehlermeldungen wiederholen sie nie."""
    value = value.strip()
    if not value:
        raise ValueError("Es fehlt der Schlüssel")
    if access.pattern and not re.match(access.pattern, value):
        raise ValueError(access.wrong)
    if not _ALLOWED.fullmatch(value):
        raise ValueError("Der Schlüssel enthält Zeichen, die dort nicht vorkommen, oder ist zu kurz. Bitte noch einmal kopieren.")
    return value


def test(access: Access, value: str) -> bool | None:
    """Fragt den Anbieter, ob er den Schlüssel annimmt. Kostenlos. None: nicht erreichbar, also unbekannt."""
    request = urllib.request.Request(access.check, headers={"user-agent": net.API, **{k: v.format(value) for k, v in access.headers}})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            body = json.loads(response.read(2_000_000))
    except urllib.error.HTTPError as exc:
        return False if exc.code in (401, 403) else None
    except (OSError, ValueError):
        return None
    return not (isinstance(body, dict) and body.get("code") in (401, 403))  # Twelve Data meldet Fehler im Inhalt


def contains_secret(text: str) -> bool:
    """Sieht der Text aus, als stünde ein Schlüssel darin?"""
    return bool(_SECRET.search(text))
