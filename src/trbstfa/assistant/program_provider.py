"""Claude Code und Codex als Sprachmodell des Gesprächs: je Nachricht ein Aufruf des unveränderten Programms.

Das Programm benutzt die Anmeldung, die der Anwender dort selbst gemacht hat, und zählt auf sein Abo. Unsere Werkzeuge
bekommt es über den eigenen Werkzeugserver (mcp_server.py) und führt sie selbst aus, deshalb kommen hier schon fertige
Schritte an. Dokumentation: code.claude.com/docs/en/headless und learn.chatgpt.com/docs/non-interactive-mode
"""

from __future__ import annotations

import json
import queue
import re
import subprocess
import tempfile
import threading
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone

from . import programs
from .home import Home
from .launch import PRIVATE_OFF, prepare
from .mcp_server import NAME
from .session import Done, ProposalReady, Provider, ProviderError, Text, ToolCall, ToolFinished, ToolStarted
from .tools import load_pending

SILENCE = 900   # Sekunden ohne Lebenszeichen, dann gilt das Programm als hängengeblieben
MAX_STEPS = 50
# Codex versteckt fremde Werkzeuge sonst hinter einem eigenen und sucht sie erst. Direkt sind es zwei statt fünf Runden, etwa 8 statt 17 Sekunden.
DIRECT = ["-c", f'features.code_mode.direct_only_tool_namespaces=["mcp__{NAME}"]']
_LIMIT = re.compile(r"hit your .*limit|usage limit|out of (?:usage )?credits|credits? (?:ran|balance|required)|spend limit|quota|rate.?limit", re.I)
_SIGN_IN = re.compile(r"not logged in|please run /login|log ?in again|sign ?in again|unauthorized|\b401\b|authentication", re.I)
_CLOCK = re.compile(r"(?:resets|again at)\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)", re.I)


def reset_time(text: str, now: datetime | None = None) -> datetime | None:
    """Uhrzeit aus Meldungen wie "resets 3pm" oder "try again at 5:17 PM", immer die nächste, die kommt."""
    found = _CLOCK.search(text)
    if not found:
        return None
    now = now or datetime.now().astimezone()
    hour = int(found[1]) % 12 + (12 if found[3].lower() == "pm" else 0)
    at = now.replace(hour=hour, minute=int(found[2] or 0), second=0, microsecond=0)
    return (at if at > now else at + timedelta(days=1)).astimezone(timezone.utc)


def _moment(value: object) -> datetime | None:
    if not isinstance(value, (int, float)) or value <= 0:
        return None
    return datetime.fromtimestamp(value / 1000 if value > 1e11 else value, timezone.utc)


def _plain(content: object) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(str(part.get("text", "")) for part in content or [] if isinstance(part, dict))


class ProgramProvider(Provider):
    """`history` enthält abwechselnd die Nachricht und die Kennung des Gesprächs danach. Wird nach einem Abbruch der
    letzte Eintrag gestrichen, geht es am Stand davor weiter: Jeder Aufruf zweigt vom letzten vollständigen Stand ab."""

    def __init__(self, program: str, home: Home, model: str = ""):
        super().__init__()
        self.program, self.home, self.model = program, home, model
        self.name = programs.PROGRAMS[program].name
        prepare(program, home, [])  # meldet, falls etwas fehlt
        self.label = f"{self.name} ({model})" if model else self.name
        self.billing = f"{'Claude' if program == 'claude' else 'ChatGPT'}-Abo" if programs.state(program).plan else f"Zugang in {self.name}"
        self._calls: dict[str, ToolCall] = {}
        self._until: datetime | None = None
        self._id = self._problem = ""
        self._direct = True

    def add_user(self, text: str) -> None:
        self.history.append(("frage", text))

    def add_results(self, results) -> None:
        raise NotImplementedError("Das Programm führt die Werkzeuge selbst aus")

    # Aufruf

    def _command(self) -> tuple[list[str], str]:
        earlier = next((v for kind, v in reversed(self.history) if kind == "gespräch"), "")
        if self.program == "claude":
            extra = ["--output-format", "stream-json", "--verbose", "--include-partial-messages", "--max-turns", str(MAX_STEPS)]
            extra += (["--resume", earlier, "--fork-session"] if earlier else []) + (["--model", self.model] if self.model else [])
            return prepare("claude", self.home, extra, ("-p",), in_app=True)
        extra = ["--json", "--skip-git-repo-check", "--ignore-user-config", "--web-search", "disabled"]
        extra += (["-m", self.model] if self.model else []) + (DIRECT if self._direct else [])
        extra += ["fork", earlier, "-"] if earlier else ["--no-read-memories", "-"]  # den Schalter nimmt Codex nur beim Beginn eines Gesprächs an
        return prepare("codex", self.home, extra, ("exec",), in_app=True)

    def _rows(self, text: str) -> Iterator[dict | None]:
        """Zeilen des Programms. None heißt: eine Sekunde Stille, in der sich die Antwort abbrechen lässt."""
        args, folder = self._command()
        with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as errors:
            process = subprocess.Popen(args, cwd=folder, env=programs.environment(self.program) | PRIVATE_OFF, stdin=subprocess.PIPE,
                                       stdout=subprocess.PIPE, stderr=errors, text=True, encoding="utf-8", errors="replace", start_new_session=True)
            lines: queue.Queue[str | None] = queue.Queue()

            def read() -> None:
                for line in process.stdout:
                    lines.put(line)
                lines.put(None)
            reader = threading.Thread(target=read, daemon=True)
            reader.start()
            try:
                try:
                    process.stdin.write(text)
                    process.stdin.close()
                except BrokenPipeError:
                    pass  # beendet sich gleich mit einer Meldung
                silent = 0
                while silent < SILENCE:
                    try:
                        line = lines.get(timeout=1)
                    except queue.Empty:
                        silent += 1
                        yield None
                        continue
                    silent = 0
                    if line is None:
                        break
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(row, dict):
                        yield row
                else:
                    raise ProviderError(f"{self.name} antwortet nicht mehr", "Bitte noch einmal senden", "weg")
                errors.seek(0)
                self._problem = self._problem or errors.read()[-600:].strip()
            finally:
                programs.stop(process)
                reader.join(3)
                process.stdout.close()

    # Antwort

    def stream(self):
        self._calls, self._until, self._id, self._problem = {}, None, "", ""
        read, note = self._claude if self.program == "claude" else self._codex, None
        rows = self._rows(self.history[-1][1])
        try:
            for row in rows:
                if row is None:
                    yield Text("")
                    continue
                for event in read(row):
                    if isinstance(event, Done):
                        note = event
                    else:
                        yield event
        except OSError as exc:
            raise ProviderError(f"{self.name} lässt sich nicht starten", "", "fehlt") from exc
        finally:
            rows.close()
        if note is None and self._direct and "code_mode" in self._problem:
            self._direct = False  # Diese Fassung von Codex kennt die Einstellung nicht und startet damit gar nicht erst
            yield from self.stream()
            return
        if note is None:
            raise self._error(self._problem)
        if self._id:
            self.history.append(("gespräch", self._id))
        yield note

    def _label(self, name: str) -> str:
        return next((t.label for t in self.tools if t.name == name), name)

    def _started(self, id: str, name: str, args: object) -> Iterator:
        if id not in self._calls:
            self._calls[id] = ToolCall(id, name.removeprefix(f"mcp__{NAME}__"), args if isinstance(args, dict) else {})
            yield ToolStarted(self._calls[id], self._label(self._calls[id].name))

    def _finished(self, id: str, result: str, ok: bool) -> Iterator:
        call = self._calls.get(id)
        if call is None:
            return
        yield ToolFinished(call, self._label(call.name), result, ok)
        if ok and call.name == "einstellungen_vorschlagen" and (waiting := load_pending(self.home)):
            yield ProposalReady(waiting)

    def _claude(self, row: dict) -> Iterator:
        kind = row.get("type")
        if row.get("parent_tool_use_id"):
            return
        if kind == "system" and row.get("subtype") == "init":
            if any(s.get("name") == NAME and s.get("status") == "failed" for s in row.get("mcp_servers") or []):
                raise ProviderError("Claude Code erreicht die Werkzeuge des Bots nicht", "Bitte noch einmal senden", "weg")
        elif kind == "stream_event":
            delta = (row.get("event") or {}).get("delta") or {}
            if delta.get("type") == "text_delta":
                yield Text(delta.get("text", ""))
        elif kind == "assistant":
            if row.get("error"):
                self._problem = str(row["error"])
            for part in (row.get("message") or {}).get("content") or []:
                if part.get("type") == "tool_use":
                    yield from self._started(part["id"], part["name"], part.get("input"))
        elif kind == "user":
            content = (row.get("message") or {}).get("content")
            for part in content if isinstance(content, list) else []:
                if part.get("type") == "tool_result":
                    yield from self._finished(part["tool_use_id"], _plain(part.get("content")), not part.get("is_error"))
        elif kind == "rate_limit_event" and (row.get("rate_limit_info") or {}).get("status") == "rejected":
            self._until = _moment(row["rate_limit_info"].get("resetsAt"))
        elif kind == "result":
            if row.get("subtype") == "error_max_turns":
                raise ProviderError(f"Nach {MAX_STEPS} Schritten ohne Antwort abgebrochen", "Stell die Frage enger, zum Beispiel für eine Aktie")
            if row.get("is_error"):
                raise self._error(f"{self._problem} {row.get('result') or ''}")
            self._id = row.get("session_id") or ""
            yield Done()

    def _codex(self, row: dict) -> Iterator:
        kind, item = row.get("type"), row.get("item") or {}
        if kind == "thread.started":
            self._id = row.get("thread_id") or ""
        elif kind in ("item.started", "item.completed") and item.get("type") == "mcp_tool_call":
            yield from self._started(item["id"], item.get("tool", ""), item.get("arguments"))
            if kind == "item.completed":
                failed = item.get("error") or {}
                text = failed.get("message") or _plain((item.get("result") or {}).get("content"))
                yield from self._finished(item["id"], text, not failed and item.get("status") != "failed")
        elif kind == "item.completed" and item.get("type") == "agent_message":
            yield Text(f"{item.get('text', '')}\n\n")
        elif kind == "error":
            self._problem = str(row.get("message") or "")  # oft nur ein neuer Verbindungsversuch
        elif kind == "turn.failed":
            raise self._error(str((row.get("error") or {}).get("message") or self._problem))
        elif kind == "turn.completed":
            yield Done()

    def _error(self, text: str) -> ProviderError:
        busy = "temporarily" in text.lower()  # der Dienst ist überlastet, das Kontingent ist noch da
        if not busy and (_LIMIT.search(text) or "billing_error" in text):
            return ProviderError(f"Dein Kontingent in {self.name} ist gerade aufgebraucht", "Unter Einstellungen, KI einen weiteren Anbieter einschalten",
                                 "aufgebraucht", self._until or reset_time(text))
        if _SIGN_IN.search(text):
            return ProviderError(f"Du bist in {self.name} nicht angemeldet", "Anmelden unter Einstellungen, KI", "anmelden")
        if busy or re.search(r"overloaded|server_error|\b5\d\d\b|connection|network|stream disconnected", text, re.I):
            return ProviderError(f"{self.name} erreicht seinen Dienst gerade nicht", "In ein paar Minuten noch einmal versuchen", "weg")
        return ProviderError(f"{self.name} meldet einen Fehler: {' '.join(text.split())[-300:] or 'ohne Angabe'}")
