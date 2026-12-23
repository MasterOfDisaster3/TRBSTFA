"""„Mit ChatGPT anmelden“: das Gespräch läuft über das ChatGPT-Abo des Anwenders, ohne API-Schlüssel.

OpenAI erlaubt das für quelloffene und lokal laufende Programme (Vorschau, Stand Dezember 2026):
https://developers.openai.com/siwc/token-sharing-open-source

Ablauf: Der Browser öffnet die Anmeldeseite von OpenAI. Das Ergebnis kommt an einen kurzlebigen Server auf 127.0.0.1
zurück. Passwörter sieht dieses Programm nie. Die Tokens liegen nur in ~/.config/trbstfa/chatgpt.json (nur für den
eigenen Benutzer lesbar), nie im Projektordner.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .. import net
from .session import ProviderError

ISSUER = "https://auth.openai.com"
AUTHORIZE = f"{ISSUER}/api/accounts/authorize"
TOKEN = f"{ISSUER}/api/accounts/oauth/token"
DISCOVERY = f"{ISSUER}/.well-known/openid-configuration"
RESOURCE = "https://api.openai.com/v1"
SCOPE = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"
FIRST_CLIENT = "dynamic_agent_client"
APP_NAME = "TRB-STFA"
TERMINAL = {"invalid_grant", "invalid_refresh_token", "token_expired", "refresh_token_expired", "refresh_token_invalidated", "refresh_token_reused"}
REFRESH_EARLY = 300


def default_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base else Path.home() / ".config") / "trbstfa" / "chatgpt.json"


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _form(url: str, values: dict) -> dict:
    request = urllib.request.Request(url, urllib.parse.urlencode(values).encode(),
                                     {"content-type": "application/x-www-form-urlencoded", "accept": "application/json", "user-agent": net.API})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
    return json.loads(body) if body.strip() else {}


def _signing_key(token: str):
    """Öffentlicher Schlüssel von OpenAI, mit dem dieses Token unterschrieben sein muss."""
    import jwt
    with urllib.request.urlopen(urllib.request.Request(DISCOVERY, headers={"user-agent": net.API}), timeout=30) as response:
        address = json.loads(response.read())["jwks_uri"]
    if not address.startswith("https://"):
        raise ValueError("unsichere Adresse für die Signaturschlüssel")
    return jwt.PyJWKClient(address, headers={"user-agent": net.API}).get_signing_key_from_jwt(token).key


def _verify_id_token(token: str, client_id: str, nonce: str) -> dict:
    """Prüft Signatur, Aussteller, Empfänger, Ablauf und nonce."""
    import jwt
    try:
        claims = jwt.decode(token, _signing_key(token), algorithms=["RS256"], audience=client_id, issuer=ISSUER,
                            options={"require": ["exp", "iat", "sub"]})
    except (jwt.PyJWTError, OSError, KeyError, ValueError) as exc:
        raise ProviderError(f"Die Antwort von OpenAI ließ sich nicht prüfen: {exc}", "Bitte die Anmeldung wiederholen") from exc
    if not hmac.compare_digest(str(claims.get("nonce", "")), nonce):
        raise ProviderError("Die Antwort von OpenAI gehört nicht zu dieser Anmeldung", "Bitte die Anmeldung wiederholen")
    return claims


class _Callback(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 (Name von http.server vorgegeben)
        parts = urllib.parse.urlsplit(self.path)
        query = {k: v[0] for k, v in urllib.parse.parse_qs(parts.query).items()}
        # Nur die eine erwartete Rückmeldung annehmen. Alles andere (favicon, fremde Seiten) beendet die Anmeldung nicht.
        if parts.path != "/auth/callback" or not hmac.compare_digest(query.get("state", ""), self.server.state):  # type: ignore[attr-defined]
            self.send_error(404)
            return
        self.server.result = query  # type: ignore[attr-defined]
        ok = "code" in query
        page = ("<!DOCTYPE html><html lang=de><meta charset=utf-8><title>TRB-STFA</title><body style='font:18px/1.5 Georgia,serif;"
                "background:#f3d2b3;color:#22180f;display:grid;place-items:center;height:100vh;margin:0'><p>"
                + ("Angemeldet. Du kannst dieses Fenster schließen und im Terminal weitermachen." if ok else
                   "Die Anmeldung wurde abgebrochen. Du kannst dieses Fenster schließen.") + "</p>").encode()
        self.send_response(200)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("content-length", str(len(page)))
        self.send_header("referrer-policy", "no-referrer")
        self.end_headers()
        self.wfile.write(page)

    def log_message(self, *_: object) -> None:  # die Adresse enthält den Anmeldecode, nicht ausgeben
        pass


class Login:
    def __init__(self, path: Path | None = None):
        self.path = path or default_path()
        self._lock = threading.Lock()

    def _read(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _write(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        tmp = self.path.with_name(f"{self.path.name}.{os.getpid()}.neu")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        os.replace(tmp, self.path)

    @property
    def signed_in(self) -> bool:
        return bool(self._read().get("refresh_token"))

    @property
    def account(self) -> str:
        return self._read().get("email", "")

    def sign_in(self, show: Callable[[str], None] = print, open_browser: Callable[[str], object] = webbrowser.open, timeout: float = 300) -> str:
        """Öffnet den Browser und wartet auf die Rückmeldung. Gibt das angemeldete Konto zurück."""
        try:
            import jwt  # noqa: F401  (vorher prüfen, nicht erst nach der Anmeldung im Browser)
        except ImportError as exc:
            raise ProviderError("Für die Anmeldung fehlt das Paket pyjwt", 'Installieren: pip install -e ".[cli]"') from exc
        saved = self._read()
        saved.setdefault("host_id", f"urn:uuid:{uuid.uuid4()}")  # kennzeichnet diese Installation dauerhaft
        state, nonce, verifier = _b64(secrets.token_bytes(32)), _b64(secrets.token_bytes(32)), _b64(secrets.token_bytes(48))
        server = HTTPServer(("127.0.0.1", 0), _Callback)
        server.state, server.result, server.timeout = state, None, 1  # type: ignore[attr-defined]
        redirect = f"http://127.0.0.1:{server.server_port}/auth/callback"
        query = {"response_type": "code", "client_id": saved.get("client_id", FIRST_CLIENT), "ext_agent_host_id": saved["host_id"],
                 "redirect_uri": redirect, "scope": SCOPE, "resource": RESOURCE, "state": state, "nonce": nonce,
                 "code_challenge": _b64(hashlib.sha256(verifier.encode()).digest()), "code_challenge_method": "S256"}
        if "client_id" not in saved:
            query["agent_name_hint"] = APP_NAME
        url = f"{AUTHORIZE}?{urllib.parse.urlencode(query)}"
        try:
            show(url)
            open_browser(url)
            deadline = time.monotonic() + timeout
            while server.result is None and time.monotonic() < deadline:  # type: ignore[attr-defined]
                server.handle_request()
            result = server.result  # type: ignore[attr-defined]
        finally:
            server.server_close()
        if result is None:
            raise ProviderError("Es kam keine Rückmeldung vom Browser", "Bitte die Anmeldung wiederholen")
        if "code" not in result:
            raise ProviderError("Die Anmeldung wurde abgebrochen" if result.get("error") == "access_denied"
                                else f"OpenAI hat die Anmeldung abgelehnt: {result.get('error', 'ohne Angabe')[:80]}")
        client = result.get("client_id") or saved.get("client_id")
        if not client or (saved.get("client_id") and client != saved["client_id"]):
            raise ProviderError("OpenAI hat eine unerwartete Kennung geschickt", "Mit trbstfa logout chatgpt zurücksetzen und neu anmelden")
        saved["client_id"] = client
        self._write(saved)  # vor dem Einlösen sichern, die Kennung gilt auch bei einem Abbruch weiter
        try:
            tokens = _form(TOKEN, {"grant_type": "authorization_code", "client_id": client, "code": result["code"], "code_verifier": verifier,
                                   "redirect_uri": redirect, "resource": RESOURCE})
        except (OSError, ValueError) as exc:
            raise ProviderError("OpenAI hat den Anmeldecode nicht angenommen", "Bitte die Anmeldung wiederholen") from exc
        claims = _verify_id_token(tokens.get("id_token", ""), client, nonce)
        self._store(saved, tokens, email=claims.get("email", ""))
        return claims.get("email", "")

    def _store(self, saved: dict, tokens: dict, **extra: object) -> dict:
        saved = {**saved, **extra, "access_token": tokens["access_token"], "expires_at": time.time() + float(tokens.get("expires_in", 3600)),
                 "refresh_token": tokens.get("refresh_token") or saved.get("refresh_token")}
        self._write(saved)
        return saved

    def token(self) -> str:
        """Gültiges Zugriffstoken. Erneuert es rechtzeitig; das alte Erneuerungstoken gilt danach nicht mehr."""
        with self._lock, self._between_processes():
            saved = self._read()
            if not saved.get("refresh_token"):
                raise ProviderError("Du bist nicht bei ChatGPT angemeldet", "Anmelden mit: trbstfa login chatgpt")
            if saved.get("expires_at", 0) - time.time() > REFRESH_EARLY:
                return saved["access_token"]
            try:
                tokens = _form(TOKEN, {"grant_type": "refresh_token", "client_id": saved["client_id"], "refresh_token": saved["refresh_token"],
                                       "resource": RESOURCE})
                return self._store(saved, tokens)["access_token"]
            except urllib.error.HTTPError as exc:
                if self._reason(exc) in TERMINAL:
                    self._write({k: v for k, v in saved.items() if k in ("client_id", "host_id", "email")})
                    raise ProviderError("Die Anmeldung bei ChatGPT ist abgelaufen", "Neu anmelden: trbstfa login chatgpt") from exc
                raise ProviderError(f"ChatGPT konnte die Anmeldung nicht erneuern (Fehler {exc.code})", "Später noch einmal versuchen") from exc
            except (OSError, ValueError, KeyError) as exc:
                raise ProviderError("ChatGPT ist nicht erreichbar", "Internetverbindung prüfen") from exc

    @staticmethod
    def _reason(exc: urllib.error.HTTPError) -> str:
        try:
            body = json.loads(exc.read(20_000))
        except ValueError:
            return ""
        error = body.get("error", "") if isinstance(body, dict) else ""
        return str(error.get("code") or error.get("type") or "") if isinstance(error, dict) else str(error)

    def _between_processes(self):
        """Chat und Denker laufen getrennt. Ohne Sperre würden beide dasselbe Erneuerungstoken einlösen und es entwerten."""
        return _FileLock(self.path.with_name(self.path.name + ".sperre"))

    def sign_out(self) -> None:
        """Widerruft den Zugang bei OpenAI, soweit erreichbar, und löscht die Tokens hier in jedem Fall."""
        saved = self._read()
        try:
            if saved.get("refresh_token"):
                with urllib.request.urlopen(urllib.request.Request(DISCOVERY, headers={"user-agent": net.API}), timeout=15) as response:
                    endpoint = json.loads(response.read())["revocation_endpoint"]
                if endpoint.startswith("https://"):
                    _form(endpoint, {"token": saved["refresh_token"], "token_type_hint": "refresh_token", "client_id": saved["client_id"]})
        except (OSError, ValueError, KeyError):
            pass
        finally:
            self.path.unlink(missing_ok=True)


class _FileLock:
    def __init__(self, path: Path):
        self.path = path

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            import fcntl
            fcntl.flock(self._fd, fcntl.LOCK_EX)
        except ImportError:  # Windows: dort läuft kein Dauerbetrieb nebenher
            pass
        return self

    def __exit__(self, *_: object) -> None:
        os.close(self._fd)
