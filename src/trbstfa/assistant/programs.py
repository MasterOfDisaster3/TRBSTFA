"""Claude Code und Codex auf diesem Rechner: finden, installieren, aktuell halten, anmelden.

Beide bleiben unverändert und melden sich selbst an, mit der Anmeldeseite ihres Herstellers. Ihre Zugangsdaten liest
dieses Programm nie. Ob jemand angemeldet ist, sagt das Programm selbst (`claude auth status`, `codex login status`).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from .session import ProviderError

REMEMBER = 60.0          # Sekunden, bis ein Programm neu nach seinem Stand gefragt wird
SIGN_IN_TIME = 300.0     # so lange wartet eine Anmeldung auf den Browser
# In diesen Ordnern legen die Hersteller und die üblichen Paketverwaltungen Programme ab. Eine App hat sie oft nicht im PATH.
FOLDERS = ("~/.local/bin", "/opt/homebrew/bin", "/usr/local/bin", "~/.claude/local", "~/.npm-global/bin", "~/.volta/bin", "~/.bun/bin")
# Mit einem Schlüssel aus der Umgebung rechnen beide Programme über die API ab statt über das Abo. CLAUDECODE steht
# da, wenn die App selbst aus Claude Code heraus gestartet wurde.
NOT_PASSED = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "OPENAI_API_KEY", "CODEX_API_KEY", "CLAUDECODE")


@dataclass(frozen=True)
class Program:
    id: str
    name: str
    maker: str
    page: str
    installer: str
    shell: str
    status: tuple[str, ...]
    login: tuple[str, ...]
    bundled: tuple[str, ...] = ()   # mitgeliefert in einer anderen App
    embedded: str = ""              # hier liegt es nur für die App des Herstellers, von außen nicht nutzbar


PROGRAMS = {p.id: p for p in (
    Program("claude", "Claude Code", "Anthropic", "https://code.claude.com/docs/en/setup", "https://claude.ai/install.sh", "bash",
            ("auth", "status"), ("auth", "login"), embedded="~/Library/Application Support/Claude/claude-code"),
    Program("codex", "Codex", "OpenAI", "https://learn.chatgpt.com/docs/codex/cli", "https://chatgpt.com/codex/install.sh", "sh",
            ("login", "status"), ("login",), bundled=("/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex",
                                                      "~/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex")),
)}


@dataclass(frozen=True)
class State:
    path: Path | None = None
    version: str = ""
    signed_in: bool = False
    plan: bool = False      # rechnet über ein Abo ab, nicht über einen API-Schlüssel
    bundled: bool = False


@dataclass
class Job:
    what: str               # "installieren", "anmelden" oder "aktualisieren"
    process: subprocess.Popen | None = None
    cancelled: bool = False


_lock = threading.RLock()
_known: dict[str, tuple[float, State]] = {}
_asking: set[str] = set()
_jobs: dict[str, Job] = {}
_failed: dict[str, tuple[str, str]] = {}   # Programm -> (Vorgang, Meldung)


def _runnable(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def find(program: str) -> Path | None:
    p = PROGRAMS[program]
    if on_path := shutil.which(p.id):
        return Path(on_path)
    places = [Path(f).expanduser() / p.id for f in FOLDERS] + [Path(b).expanduser() for b in p.bundled]
    return next((place for place in places if _runnable(place)), None)


def environment(program: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in NOT_PASSED}
    found = find(program)
    folders = [str(found.parent)] if found else []
    env["PATH"] = os.pathsep.join(dict.fromkeys([*folders, str(Path("~/.local/bin").expanduser()), *env.get("PATH", "").split(os.pathsep), "/usr/bin", "/bin"]))
    return env


def _run(program: str, args: tuple[str, ...], timeout: float = 20) -> subprocess.CompletedProcess:
    return subprocess.run([str(find(program)), *args], env=environment(program), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          timeout=timeout)


def _ask(program: str) -> State:
    path = find(program)
    if path is None:
        return State()
    bundled = str(path) in {str(Path(b).expanduser()) for b in PROGRAMS[program].bundled}
    try:
        version = re.search(r"\d+\.\d+\.\d+\S*", _run(program, ("--version",)).stdout)
        answer = _run(program, PROGRAMS[program].status)
    except (OSError, subprocess.TimeoutExpired):
        return State(path, bundled=bundled)
    text = answer.stdout + answer.stderr
    if program == "claude":
        try:
            row = json.loads(answer.stdout)
        except ValueError:
            row = {}
        signed_in, plan = row.get("loggedIn") is True, row.get("authMethod") in ("claude.ai", "oauth_token")
    else:
        signed_in, plan = answer.returncode == 0, "chatgpt" in text.lower()
    return State(path, version[0] if version else "", signed_in, plan, bundled)


def state(program: str) -> State:
    """Merkt sich die Antwort. Ist sie alt, gilt sie noch einmal, und die neue kommt im Hintergrund nach."""
    with _lock:
        known = _known.get(program)
        if known and (time.monotonic() - known[0] < REMEMBER or program in _asking):
            return known[1]
        if known:
            _asking.add(program)
    if known:
        threading.Thread(target=refresh, args=(program,), daemon=True, name=f"trbstfa-{program}").start()
        return known[1]
    return refresh(program)


def states() -> dict[str, State]:
    with ThreadPoolExecutor(len(PROGRAMS)) as pool:
        return dict(zip(PROGRAMS, pool.map(state, PROGRAMS)))


def refresh(program: str) -> State:
    try:
        now = _ask(program)
        with _lock:
            _known[program] = (time.monotonic(), now)
        return now
    finally:
        _asking.discard(program)


def job(program: str) -> str:
    """Was gerade läuft, leer wenn nichts."""
    running = _jobs.get(program)
    return running.what if running else ""


def failure(program: str) -> tuple[str, str] | None:
    return _failed.get(program)


def start(program: str, what: str, after: Callable[[], None] | None = None) -> None:
    """Installieren, anmelden oder aktualisieren im Hintergrund. Nach dem Installieren folgt gleich die Anmeldung."""
    work = {"installieren": install, "anmelden": sign_in, "aktualisieren": update}[what]
    with _lock:
        if program in _jobs:
            raise ValueError(f"{PROGRAMS[program].name} ist noch beschäftigt")
        running = _jobs[program] = Job(what)
        _failed.pop(program, None)

    def run() -> None:
        try:
            work(program, running)
            if what == "installieren" and not refresh(program).signed_in:
                running.what = "anmelden"
                sign_in(program, running)
            if after:
                after()
        except (ProviderError, OSError, subprocess.SubprocessError) as exc:
            if not running.cancelled:
                _failed[program] = (running.what, f"{exc}" if isinstance(exc, ProviderError) else "Der Vorgang ist fehlgeschlagen")
        finally:
            refresh(program)
            _jobs.pop(program, None)
    threading.Thread(target=run, daemon=True, name=f"trbstfa-{program}-{what}").start()


def cancel(program: str) -> None:
    running = _jobs.get(program)
    if running:
        running.cancelled = True
        if running.process:
            stop(running.process)


def stop(process: subprocess.Popen) -> None:
    """Beendet ein selbst gestartetes Programm samt allem, was es gestartet hat."""
    for number in (15, 9):
        try:
            os.killpg(process.pid, number)
        except (ProcessLookupError, PermissionError):
            break
        try:
            process.wait(3)
            break
        except subprocess.TimeoutExpired:
            continue


def _work(running: Job, args: list[str], env: dict[str, str], timeout: float) -> tuple[int, str]:
    """(Rückgabewert, Ende der Ausgabe). Die Eingabe bleibt offen, sonst brechen manche Anmeldungen gleich ab."""
    with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as out:
        running.process = process = subprocess.Popen(args, env=env, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = process.wait(timeout)
        finally:
            stop(process)
            process.stdin.close()
            running.process = None
        out.seek(0)
        return code, out.read()[-2000:]


def install(program: str, running: Job) -> None:
    """Lädt das Installationsprogramm des Herstellers und führt es aus, genau wie in dessen Anleitung."""
    p, env = PROGRAMS[program], {**environment(program), "CODEX_NON_INTERACTIVE": "1"}
    with tempfile.TemporaryDirectory(prefix="trbstfa-") as folder:
        script = Path(folder) / "install.sh"
        code, _ = _work(running, ["curl", "-fsSL", "--proto", "=https", "--max-time", "60", "-o", str(script), p.installer], env, 90)
        if code or not script.is_file() or not script.read_bytes().startswith(b"#!"):
            raise ProviderError(f"{p.name} lässt sich gerade nicht von {p.maker} laden")
        code, _ = _work(running, [p.shell, str(script)], env, 900)
    if code or find(program) is None:
        raise ProviderError(f"Die Installation von {p.name} ist fehlgeschlagen")


def update(program: str, running: Job) -> None:
    code, _ = _work(running, [str(find(program)), "update"], environment(program), 900)
    if code:
        raise ProviderError(f"{PROGRAMS[program].name} ließ sich nicht aktualisieren")


def sign_in(program: str, running: Job) -> None:
    """Startet die Anmeldung des Programms. Es öffnet selbst den Browser und behält die Zugangsdaten für sich."""
    p = PROGRAMS[program]
    try:
        code, _ = _work(running, [str(find(program)), *p.login], environment(program), SIGN_IN_TIME)
    except subprocess.TimeoutExpired as exc:
        raise ProviderError("Die Anmeldung im Browser wurde nicht abgeschlossen") from exc
    if code or not refresh(program).signed_in:
        raise ProviderError("Die Anmeldung hat nicht geklappt")
