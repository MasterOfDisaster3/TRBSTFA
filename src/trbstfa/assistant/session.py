"""Ein Gespräch mit dem Agenten, unabhängig von Oberfläche und Anbieter.

`Session.send` liefert Ereignisse, die Terminal, Befehlszeile und spätere App gleich anzeigen können. Der Anbieter führt
seinen Verlauf selbst und ergänzt ihn nur am Ende. Bricht eine Antwort ab, wird auf den Stand davor zurückgesetzt.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass

from .. import settings, vault
from .home import Home
from .prompt import situation, system_prompt
from .tools import Tool, Toolbox

MAX_ROUNDS = 25


class ProviderError(RuntimeError):
    """Verständliche Fehlermeldung für den Anwender. `hint` sagt, was er tun kann."""

    def __init__(self, message: str, hint: str = ""):
        super().__init__(message)
        self.hint = hint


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
        self.tools: list[Tool] = []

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
        self._first = True
        self._settings = settings.read(toolbox.home.config)

    @property
    def home(self) -> Home:
        return self.toolbox.home

    def note(self, text: str) -> None:
        """Etwas, das das Modell mit der nächsten Nachricht erfahren soll, etwa ob ein Vorschlag bestätigt wurde."""
        self._notes.append(text)

    def _changed(self) -> list[str]:
        """Was der Anwender seit der letzten Nachricht selbst umgestellt hat."""
        now = settings.read(self.home.config)
        if now == self._settings:
            return []
        self._settings = now
        return [f"Die Einstellungen haben sich geändert. Jetzt: {settings.summary(now)}."]

    def send(self, text: str) -> Iterator[Text | ToolStarted | ToolFinished | ProposalReady | Done | Failure]:
        if vault.contains_secret(text):  # vor allem anderen: Er darf weder an das Modell noch in den Verlauf
            yield Failure("Das sieht nach einem Schlüssel aus, deshalb habe ich es nicht abgeschickt", "Trag ihn unter Einstellungen bei den Zugängen ein.")
            return
        facts = ([situation(self.home)] if self._first else self._changed()) + self._notes
        prefix = "<lage>\n" + "\n".join(facts) + "\n</lage>\n\n" if facts else ""
        provider, mark = self.provider, len(self.provider.history)
        complete = False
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
                        yield event
                if not calls:
                    complete = True
                    self._first, self._notes = False, []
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
                    yield ToolFinished(call, label, result, ok)
                    if self.toolbox.proposal is not None:
                        yield ProposalReady(self.toolbox.proposal)
                provider.add_results(results)
            yield Failure(f"Nach {MAX_ROUNDS} Schritten ohne Antwort abgebrochen", "Stell die Frage enger, zum Beispiel für eine Aktie.")
        except ProviderError as exc:
            yield Failure(str(exc), exc.hint)
        finally:
            if not complete:  # Fehler oder Abbruch: Verlauf auf den letzten vollständigen Stand zurücksetzen
                del provider.history[mark:]
