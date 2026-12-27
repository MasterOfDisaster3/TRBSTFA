"""Ein Gespräch mit dem Agenten, unabhängig von Oberfläche und Anbieter.

`Session.send` liefert Ereignisse, die Terminal, Befehlszeile und spätere App gleich anzeigen können. Der Anbieter führt
seinen Verlauf selbst und ergänzt ihn nur am Ende. Bricht eine Antwort ab, wird auf den Stand davor zurückgesetzt.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

from .. import settings, vault
from .home import Home
from .prompt import GONE, situation_parts, system_prompt
from .tools import Tool, Toolbox

MAX_ROUNDS = 25


class ProviderError(RuntimeError):
    """Verständliche Fehlermeldung für den Anwender. `hint` sagt, was er tun kann.

    `kind` steht nur da, wenn ein anderer Anbieter dieselbe Frage beantworten könnte: "aufgebraucht" (bis `until`),
    "anmelden", "fehlt" oder "weg" (nicht erreichbar)."""

    def __init__(self, message: str, hint: str = "", kind: str = "", until: datetime | None = None):
        super().__init__(message)
        self.hint, self.kind, self.until = hint, kind, until


@dataclass(frozen=True)
class Text:
    text: str


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    args: object


@dataclass(frozen=True)
class ToolStarted:
    call: ToolCall
    label: str


@dataclass(frozen=True)
class ToolFinished:
    call: ToolCall
    label: str
    result: str
    ok: bool


@dataclass(frozen=True)
class ProposalReady:
    proposal: settings.Proposal


@dataclass(frozen=True)
class Done:
    note: str = ""   # Hinweis, falls die Antwort unvollständig ist


@dataclass(frozen=True)
class Failure:
    message: str
    hint: str = ""


class Provider(ABC):
    """Ein Sprachmodell. Hält den Verlauf in seinem eigenen Format in `history`."""

    label = ""       # z. B. "qwen2.5:7b (lokal)"
    billing = ""     # wer bezahlt, z. B. "ChatGPT-Abo"

    def __init__(self) -> None:
        self.history: list = []
        self.system = ""
        self.situation = ""  # vollständige Lage, falls der Anfang des Verlaufs nicht mehr mitgeschickt wird
        self.tools: list[Tool] = []
        self.spoken = False  # Der Anwender spricht und wartet auf die Stimme: lieber schnell als gründlich

    @abstractmethod
    def add_user(self, text: str) -> None: ...

    @abstractmethod
    def add_results(self, results: list[tuple[ToolCall, str, bool]]) -> None: ...

    @abstractmethod
    def stream(self) -> Iterator[Text | ToolCall | Done]:
        """Eine Antwort des Modells. Ergänzt `history` erst, wenn sie vollständig ist."""


class Session:
    def __init__(self, provider: Provider, toolbox: Toolbox, extra: str = ""):
        self.provider, self.toolbox = provider, toolbox
        provider.system = system_prompt() + (f"\n\n{extra}" if extra else "")
        provider.tools = list(toolbox.tools.values())
        self._notes: list[str] = []
        self._sent: dict[str, str] = {}  # Abschnitte der Lage, die das Modell schon kennt

    @property
    def home(self) -> Home:
        return self.toolbox.home

    def note(self, text: str) -> None:
        """Etwas, das das Modell mit der nächsten Nachricht erfahren soll, etwa ob ein Vorschlag bestätigt wurde."""
        self._notes.append(text)

    def _news(self, parts: dict[str, str]) -> list[str]:
        """Am Anfang die ganze Lage, danach nur, was seit der letzten Nachricht anders ist: Der Bot handelt weiter,
        der Anwender stellt um, und ein Rundgang merkt sich etwas."""
        return [v for k, v in parts.items() if self._sent.get(k) != v] + [GONE[k] for k in self._sent if k not in parts and k in GONE]

    def send(self, text: str) -> Iterator[Text | ToolStarted | ToolFinished | ProposalReady | Done | Failure]:
        if vault.contains_secret(text):  # vor allem anderen: Er darf weder an das Modell noch in den Verlauf
            yield Failure("Das sieht nach einem Schlüssel aus, deshalb habe ich es nicht abgeschickt", "Trag ihn unter Einstellungen bei den Zugängen ein.")
            return
        parts = situation_parts(self.home)
        facts = self._news(parts) + list(dict.fromkeys(self._notes))
        prefix = "<lage>\n" + "\n".join(facts) + "\n</lage>\n\n" if facts else ""
        provider, mark = self.provider, len(self.provider.history)
        provider.situation = "\n".join(parts.values())
        complete, said, used = False, "", []
        try:
            provider.add_user(prefix + text)
            for _ in range(MAX_ROUNDS):
                calls, note = [], ""
                for event in provider.stream():
                    if isinstance(event, ToolCall):
                        calls.append(event)
                    elif isinstance(event, Done):
                        note = event.note
                    else:
                        if isinstance(event, Text):
                            said += event.text
                        elif isinstance(event, ToolFinished):
                            used.append(event.label)
                        yield event
                if not calls:
                    complete = True
                    self._sent, self._notes = parts, []
                    yield Done(note)
                    return
                results = []
                for call in calls:
                    tool = self.toolbox.tools.get(call.name)
                    label = tool.label if tool else call.name
                    yield ToolStarted(call, label)
                    self.toolbox.proposal = None
                    result, ok = self.toolbox.call(call.name, call.args)
                    results.append((call, result, ok))
                    used.append(label)
                    yield ToolFinished(call, label, result, ok)
                    if self.toolbox.proposal is not None:
                        yield ProposalReady(self.toolbox.proposal)
                provider.add_results(results)
            yield Failure(f"Nach {MAX_ROUNDS} Schritten ohne Antwort abgebrochen", "Stell die Frage enger, zum Beispiel für eine Aktie.")
        except ProviderError as exc:
            yield Failure(str(exc), exc.hint)
        except GeneratorExit:  # Der Anwender fällt mir ins Wort. Worum es ging, weiß ich beim nächsten Satz noch
            if not complete:
                got = f"Ich war bis hierher gekommen: „{said.strip()[-500:]}“" if said.strip() else "Ich hatte noch nichts geantwortet."
                self.note(" ".join([f"Der Anwender hat meine letzte Antwort unterbrochen. Er hatte gesagt: „{text[:500]}“", got,
                                    *([f"Schon erledigt: {', '.join(dict.fromkeys(used))}."] if used else [])]))
            raise
        finally:
            if not complete:  # Fehler oder Abbruch: Verlauf auf den letzten vollständigen Stand zurücksetzen
                del provider.history[mark:]
