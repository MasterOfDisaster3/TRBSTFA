"""Sprachmodelle für das Gespräch.

- LocalProvider: alles mit OpenAI-kompatibler Schnittstelle, vor allem Ollama auf dem eigenen Rechner. Braucht kein Zusatzpaket.
- ClaudeProvider: Claude über das offizielle SDK mit API-Schlüssel (vault.py) oder `ant auth login`.
- ChatGPTProvider: das ChatGPT-Abo des Anwenders über „Sign in with ChatGPT“ (chatgpt_login.py).
- OpenAIProvider: dieselbe Schnittstelle von OpenAI mit API-Schlüssel, nach Verbrauch abgerechnet.

Claude mit einem claude.ai-Abo läuft nicht hier, sondern im unveränderten Claude Code (`trbstfa agent claude`):
Anthropic erlaubt fremden Programmen keinen Claude-Login.
"""

from __future__ import annotations

import json
import tomllib
import urllib.error
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from .. import net, vault
from .home import Home
from .session import Done, Provider, ProviderError, Text, ToolCall
from .tools import Tool

CLAUDE_MODEL = "claude-opus-5-6"
KEEP_CHARS = 60_000   # so viel Verlauf bekommt ein lokales Modell höchstens


@dataclass(frozen=True)
class ChatConfig:
    provider: str          # "claude", "codex", "chatgpt", "anthropic", "openai", "openai_compatible" oder "" (noch nicht gewählt)
    model: str = ""
    base_url: str = ""
    api_key_env: str = ""


def read_config(path: Path) -> ChatConfig:
    """[chat] aus config.toml, sonst das Modell aus [brain], sonst nichts."""
    raw = tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    section = raw.get("chat")
    if section is None:
        section = raw.get("brain", {})
        if section.get("provider") != "openai_compatible":
            return ChatConfig("")  # nie ungefragt einen bezahlten Dienst für das Gespräch benutzen
    return ChatConfig(section.get("provider", ""), section.get("model", ""), section.get("base_url", ""), section.get("api_key_env", ""))


def create(cfg: ChatConfig, home: Home | None = None) -> Provider:
    if cfg.provider in ("claude", "codex") and home:
        from .program_provider import ProgramProvider
        return ProgramProvider(cfg.provider, home, cfg.model)
    if cfg.provider == "openai_compatible":
        return LocalProvider(cfg.model, cfg.base_url or "http://127.0.0.1:11434/v1", cfg.api_key_env)
    if cfg.provider == "anthropic":
        return ClaudeProvider(cfg.model or CLAUDE_MODEL, cfg.api_key_env)
    if cfg.provider == "chatgpt":
        return ChatGPTProvider(cfg.model)
    if cfg.provider == "openai":
        return OpenAIProvider(cfg.model, cfg.api_key_env)
    raise ProviderError("Es ist noch kein Sprachmodell ausgewählt", "Auswählen unter Einstellungen, KI")


def _args(raw: str) -> object:
    try:
        return json.loads(raw or "{}")
    except ValueError:
        return raw  # die Prüfung in tools.check meldet dem Modell, dass es kein JSON-Objekt war


def sse(url: str, headers: dict, payload: dict, timeout: float = 300.0) -> Iterator[dict]:
    """Server-Sent Events als dicts. HTTP-Fehler kommen als urllib.error.HTTPError nach oben."""
    request = urllib.request.Request(url, json.dumps(payload).encode(), {"content-type": "application/json", "accept": "text/event-stream",
                                                                       "user-agent": net.API, **headers}, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data: list[str] = []
        for raw in response:
            line = raw.decode("utf-8", "replace").rstrip("\r\n")
            if line.startswith("data:"):
                data.append(line[5:].lstrip())
            elif not line and data:
                text, data = "\n".join(data), []
                if text != "[DONE]":
                    yield json.loads(text)


def _error_body(exc: urllib.error.HTTPError) -> dict:
    try:
        body = json.loads(exc.read(20_000))
    except ValueError:
        return {}
    error = body.get("error", body) if isinstance(body, dict) else {}
    return error if isinstance(error, dict) else {"message": str(error)}


class LocalProvider(Provider):
    """Chat Completions mit Werkzeugen, wie Ollama, LM Studio und viele andere sie anbieten."""

    def __init__(self, model: str, base_url: str, api_key_env: str = ""):
        super().__init__()
        self.model, self.base_url, self.api_key_env = model, base_url.rstrip("/"), api_key_env
        local = any(h in self.base_url for h in ("127.0.0.1", "localhost", "[::1]"))
        self.label = f"{model} (lokal)" if local else model
        self.billing = "kostenlos auf deinem Rechner" if local else "API-Schlüssel"
        self.options: dict = {}   # weitere Angaben für den Anbieter, etwa {"reasoning_effort": "low"}

    def add_user(self, text: str) -> None:
        self.history.append({"role": "user", "content": text})

    def add_results(self, results) -> None:
        self.history += [{"role": "tool", "tool_call_id": call.id, "content": text} for call, text, _ in results]

    def _window(self) -> list[dict]:
        """Ältere Runden weglassen, wenn der Verlauf für ein kleines Modell zu lang wird. Beginnt immer bei einer Nutzernachricht.
        Mit den alten Runden verschwände auch, was sich die KI gemerkt hat. Deshalb steht dann die ganze Lage voran."""
        starts = [i for i, m in enumerate(self.history) if m["role"] == "user"]
        if not starts:
            return self.history
        start = next((i for i in starts if len(json.dumps(self.history[i:], ensure_ascii=False)) <= KEEP_CHARS), starts[-1])
        if start == starts[0] or not self.situation:
            return self.history[start:]
        first = self.history[start]
        intro = f"<lage>\nÄltere Teile des Gesprächs fehlen hier. Stand jetzt:\n{self.situation}\n</lage>\n\n"
        return [{**first, "content": intro + first["content"]}, *self.history[start + 1:]]

    def stream(self):
        payload = {"model": self.model, "stream": True, "messages": [{"role": "system", "content": self.system}, *self._window()],
                   "tools": [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.parameters}}
                             for t in self.tools], **self.options}
        key = vault.lookup(self.api_key_env)
        text, calls, finish = "", {}, None
        try:
            for event in sse(f"{self.base_url}/chat/completions", {"authorization": f"Bearer {key}"} if key else {}, payload):
                if event.get("error"):
                    raise ProviderError(f"{self.label} meldet einen Fehler: {event['error']}")
                for choice in event.get("choices", []):
                    delta = choice.get("delta") or {}
                    if delta.get("content"):
                        text += delta["content"]
                        yield Text(delta["content"])
                    for part in delta.get("tool_calls") or []:
                        slot = calls.setdefault(part.get("index", len(calls)), {"id": "", "name": "", "arguments": ""})
                        fn = part.get("function") or {}
                        slot["id"] = part.get("id") or slot["id"]
                        slot["name"] = fn.get("name") or slot["name"]
                        slot["arguments"] += fn.get("arguments") or ""
                    finish = choice.get("finish_reason") or finish
        except urllib.error.HTTPError as exc:
            detail = _error_body(exc).get("message", "")
            hint = f"Modell laden: ollama pull {self.model}" if exc.code == 404 else ""
            kind = {404: "fehlt", 401: "anmelden", 402: "aufgebraucht", 429: "aufgebraucht"}.get(exc.code, "weg" if exc.code >= 500 else "")
            raise ProviderError(f"{self.label} antwortet mit Fehler {exc.code}. {detail}".strip(), hint, kind) from exc
        except (OSError, ValueError) as exc:
            raise ProviderError(f"{self.label} ist nicht erreichbar", f"Läuft der Dienst unter {self.base_url}?", "weg") from exc
        message: dict = {"role": "assistant", "content": text}
        found = [calls[i] for i in sorted(calls) if calls[i]["name"]]
        for i, c in enumerate(found):
            c["id"] = c["id"] or f"call_{len(self.history)}_{i}"
        if found:
            message["tool_calls"] = [{"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": c["arguments"] or "{}"}}
                                     for c in found]
        self.history.append(message)
        yield from (ToolCall(c["id"], c["name"], _args(c["arguments"])) for c in found)
        yield Done("Die Antwort wurde abgeschnitten, weil sie zu lang war." if finish == "length" else "")


class ClaudeProvider(Provider):
    """Claude über die Messages API. Zugang: API-Schlüssel aus den Einstellungen oder `ant auth login`."""

    def __init__(self, model: str = CLAUDE_MODEL, api_key_env: str = "", client=None):
        super().__init__()
        try:
            import anthropic
        except ImportError as exc:
            raise ProviderError("Für Claude fehlt das Paket anthropic", 'Installieren: pip install -e ".[cli]"') from exc
        self._sdk, self.model, self._env = anthropic, model, api_key_env or "ANTHROPIC_API_KEY"
        self.label, self.billing = model, "Claude API"
        self._key: str | None = None
        self.client, self._fixed = client, client is not None
        self._connect()

    def _connect(self) -> None:
        """Vor jeder Anfrage: Ein neuer Schlüssel aus den Einstellungen gilt sofort, auch mitten im Gespräch."""
        key = vault.lookup(self._env)
        if self._fixed or (self.client is not None and key == self._key):
            return
        try:
            self.client, self._key = self._sdk.Anthropic(api_key=key) if key else self._sdk.Anthropic(), key
        except self._sdk.AnthropicError as exc:
            raise ProviderError("Kein Zugang zur Claude API gefunden", "Schlüssel unter Einstellungen eintragen oder anmelden mit: ant auth login", "anmelden") from exc

    def add_user(self, text: str) -> None:
        self.history.append({"role": "user", "content": text})

    def add_results(self, results) -> None:
        self.history.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": call.id, "content": text, "is_error": not ok} for call, text, ok in results]})

    def _tool(self, t: Tool) -> dict:
        return {"name": t.name, "description": t.description, "input_schema": t.parameters, "eager_input_streaming": True}

    def stream(self):
        a = self._sdk
        self._connect()
        try:
            with self.client.beta.messages.stream(
                    model=self.model, max_tokens=32_000, system=self.system, tools=[self._tool(t) for t in self.tools],
                    messages=self.history, output_config={"effort": "medium"}, cache_control={"type": "ephemeral"},
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default") as stream:
                for event in stream:
                    if event.type == "text":
                        yield Text(event.text)
                message = stream.get_final_message()
        except a.AuthenticationError as exc:
            raise ProviderError("Die Claude API lehnt den Zugang ab", "Schlüssel unter Einstellungen prüfen oder neu anmelden mit: ant auth login", "anmelden") from exc
        except a.RateLimitError as exc:
            raise ProviderError("Das Limit der Claude API ist erreicht", "Kurz warten oder ein anderes Modell wählen", "aufgebraucht") from exc
        except a.APIStatusError as exc:
            kind = "aufgebraucht" if "credit balance" in str(exc.message).lower() else "weg" if exc.status_code >= 500 else ""
            raise ProviderError(f"Die Claude API antwortet mit Fehler {exc.status_code}: {exc.message}", "", kind) from exc
        except a.APIConnectionError as exc:
            raise ProviderError("Die Claude API ist nicht erreichbar", "Internetverbindung prüfen", "weg") from exc
        except ValueError as exc:  # unvollständige Werkzeug-Angaben: nicht ausführen, sondern neu fragen lassen
            raise ProviderError("Die Antwort kam unvollständig an", "Bitte noch einmal senden") from exc
        if message.stop_reason == "refusal":
            raise ProviderError("Das Modell hat diese Anfrage abgelehnt", "Anders formulieren oder ein anderes Modell wählen")
        self.history.append({"role": "assistant", "content": message.content})  # unverändert, samt Denkblöcken
        if message.stop_reason == "tool_use":
            yield from (ToolCall(b.id, b.name, b.input) for b in message.content if b.type == "tool_use")
        yield Done("Die Antwort wurde abgeschnitten, weil sie zu lang war." if message.stop_reason == "max_tokens" else "")


class ChatGPTProvider(Provider):
    """Responses API auf Rechnung des ChatGPT-Abos. Regeln: developers.openai.com/siwc/token-sharing-open-source"""

    API = "https://api.openai.com/v1"
    SERVICE = "ChatGPT"
    NAMESPACE = "trbstfa"
    ERRORS = {
        "subscription_sharing_usage_limit_exceeded": ("Dein ChatGPT-Kontingent ist gerade aufgebraucht",
                                                      "Verbrauch ansehen: ChatGPT, Einstellungen, Nutzung", "aufgebraucht"),
        "subscription_sharing_user_not_eligible": ("Dein ChatGPT-Abo erlaubt diese Nutzung nicht", "Nötig ist Plus oder Pro", "anmelden"),
        "subscription_sharing_usage_unavailable": ("ChatGPT kann dein Kontingent gerade nicht prüfen", "In ein paar Minuten noch einmal versuchen", "weg"),
        "subscription_sharing_unsupported_capability": ("ChatGPT unterstützt diese Anfrage über das Abo nicht", "Ein anderes Modell wählen", "fehlt"),
        "subscription_sharing_invalid_user": ("Die Anmeldung bei ChatGPT gilt nicht mehr", "Neu anmelden unter Einstellungen, KI", "anmelden"),
    }

    def __init__(self, model: str = "", login=None):
        super().__init__()
        from .chatgpt_login import Login
        self.login = login or Login()
        if not self.login.signed_in:
            raise ProviderError("Du bist nicht bei ChatGPT angemeldet", "Anmelden unter Einstellungen, KI oder mit: trbstfa login chatgpt", "anmelden")
        self.model = model
        self.label, self.billing = model or "ChatGPT", "ChatGPT-Abo"

    def models(self) -> list[tuple[str, str]]:
        """(Kennung, Anzeigename) der Modelle, die das Abo anbietet."""
        request = urllib.request.Request(f"{self.API}/models", headers={"authorization": f"Bearer {self.login.token()}", "user-agent": net.API})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                rows = json.loads(response.read()).get("models", [])
        except urllib.error.HTTPError as exc:
            raise self._translate(exc.code, _error_body(exc)) from exc
        except (OSError, ValueError) as exc:
            raise ProviderError("ChatGPT ist nicht erreichbar", "Internetverbindung prüfen", "weg") from exc
        return [(m["slug"], m.get("display_name") or m["slug"]) for m in rows if m.get("visibility") == "list"]

    def _translate(self, status: int | None, error: dict) -> ProviderError:
        known = self.ERRORS.get(str(error.get("code") or ""))
        if known:
            return ProviderError(*known)
        if status == 401:
            return ProviderError(*self.ERRORS["subscription_sharing_invalid_user"])
        return ProviderError(f"ChatGPT meldet einen Fehler{f' ({status})' if status else ''}: {error.get('message') or 'ohne Angabe'}")

    def _token(self) -> str:
        return self.login.token()

    def _tools(self) -> list[dict]:
        tools = [{"type": "function", "name": t.name, "description": t.description, "parameters": t.parameters, "strict": False} for t in self.tools]
        return [{"type": "namespace", "name": self.NAMESPACE, "description": "Werkzeuge des Handelssystems TRB-STFA", "tools": tools}]

    def add_user(self, text: str) -> None:
        self.history.append({"type": "message", "role": "user", "content": [{"type": "input_text", "text": text}]})

    def add_results(self, results) -> None:
        self.history += [{"type": "function_call_output", "call_id": call.id, "output": text} for call, text, _ in results]

    def stream(self):
        if not self.model:
            available = self.models()
            if not available:
                raise ProviderError("Dein ChatGPT-Abo bietet hier gerade kein Modell an", "Ein anderes Modell wählen", "fehlt")
            self.model, self.label = available[0]
        payload = {"model": self.model, "instructions": self.system, "input": self.history, "store": False, "stream": True,
                   "include": ["reasoning.encrypted_content"],
                   "tools": self._tools()}
        output, status = [], None
        try:
            for event in sse(f"{self.API}/responses", {"authorization": f"Bearer {self._token()}"}, payload):
                kind = event.get("type")
                if kind == "response.output_text.delta":
                    yield Text(event.get("delta", ""))
                elif kind == "response.output_item.done":
                    output.append(event["item"])
                elif kind in ("response.completed", "response.incomplete"):
                    status = kind
                    output = event["response"].get("output") or output
                    break
                elif kind in ("response.failed", "error"):
                    raise self._translate(None, (event.get("response") or event).get("error") or event)
        except urllib.error.HTTPError as exc:
            raise self._translate(exc.code, _error_body(exc)) from exc
        except (OSError, ValueError) as exc:
            raise ProviderError(f"Die Verbindung zu {self.SERVICE} ist abgerissen", "Bitte noch einmal senden", "weg") from exc
        if status is None:
            raise ProviderError(f"Die Antwort von {self.SERVICE} kam unvollständig an", "Bitte noch einmal senden")
        # Ohne Speicherung beim Anbieter braucht der nächste Aufruf alles selbst. Abgebrochene Werkzeugaufrufe bleiben ohne
        # Ergebnis und Denkschritte ohne verschlüsselten Inhalt wären ungültig, beides kommt nicht in den Verlauf.
        self.history += [i for i in output if (i.get("type") != "function_call" or status == "response.completed")
                         and (i.get("type") != "reasoning" or i.get("encrypted_content"))]
        if status == "response.completed":
            yield from (ToolCall(i["call_id"], i["name"], _args(i.get("arguments", ""))) for i in output if i.get("type") == "function_call")
        yield Done("Die Antwort wurde abgeschnitten." if status == "response.incomplete" else "")


class OpenAIProvider(ChatGPTProvider):
    """Dieselbe Schnittstelle mit API-Schlüssel statt Abo."""

    SERVICE = "OpenAI"

    def __init__(self, model: str, api_key_env: str = ""):
        Provider.__init__(self)
        self.model, self._env = model, api_key_env or "OPENAI_API_KEY"
        if not model:
            raise ProviderError("Für OpenAI ist noch kein Modell gewählt", "Unter Einstellungen ein Modell auswählen", "fehlt")
        self._token()
        self.label, self.billing = model, "OpenAI-Guthaben"

    def _token(self) -> str:
        if key := vault.lookup(self._env):
            return key
        raise ProviderError("Der Schlüssel für OpenAI fehlt", "Unter Einstellungen eintragen", "anmelden")

    def _tools(self) -> list[dict]:
        return super()._tools()[0]["tools"]

    def _translate(self, status: int | None, error: dict) -> ProviderError:
        if error.get("code") == "insufficient_quota":
            return ProviderError("Dein Guthaben bei OpenAI ist aufgebraucht", "Aufladen bei OpenAI oder ein anderes Modell wählen", "aufgebraucht")
        if status == 401:
            return ProviderError("OpenAI lehnt den Schlüssel ab", "Unter Einstellungen prüfen", "anmelden")
        return ProviderError(f"OpenAI meldet einen Fehler{f' ({status})' if status else ''}: {error.get('message') or 'ohne Angabe'}")
