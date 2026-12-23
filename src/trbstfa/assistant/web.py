"""Das Gespräch für die App. Kein HTTP und keine Darstellung, nur Daten: Die App ruft diese Klasse aus mehreren Fäden auf.

Es läuft immer nur eine Antwort. Notizen aus dem Chart beantwortet ein eigener Faden mit eigenem Gespräch, damit sie
eine Unterhaltung weder aufhalten noch durcheinanderbringen.
"""

from __future__ import annotations

import hashlib
import json
import shlex
import subprocess
import sys
import threading
from collections.abc import Iterator

from .. import notes, view
from . import present
from .home import Home
from .providers import create
from .session import Done, Failure, ProposalReady, Provider, ProviderError, Session, Text, ToolFinished, ToolStarted
from .tools import Toolbox, confirm, load_pending, save_pending

NOTES_EVERY = 5.0  # Sekunden


def proposal_dict(p) -> dict:
    """Vorschlag für die Anzeige. `id` ändert sich mit dem Inhalt: Bestätigt wird genau das, was zu sehen war."""
    row = {"aenderungen": [list(c) for c in p.changes()], "grund": p.reason, "warnungen": list(p.warnings), "chancen": present.chances(p),
           "doppelt": p.needs_risk_ack, "warnung": present.risk_warning(p.new.risk_level) if p.needs_risk_ack else ""}
    return {"id": hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:12], **row}


class Chat:
    def __init__(self, home: Home, bars: view.Bars | None = None, provider=None):
        """`provider` ist nur für Tests: eine Funktion, die ein Sprachmodell liefert."""
        self.home, self.bars = home, bars or view.Bars(home.state)
        self._make = provider
        self._session: Session | None = None
        self._log: list[dict] = []
        self._answering = threading.Lock()   # hält, wer gerade eine Antwort holt
        self._state = threading.RLock()      # schützt Verlauf, Sitzung und Vorschlag
        self._cancel = threading.Event()
        self._end = threading.Event()
        self._thread: threading.Thread | None = None

    # Zustand

    def status(self) -> dict:
        cfg = present.chat_config(self.home)
        provider = self._session.provider if self._session else None
        names = {"chatgpt": "ChatGPT", "anthropic": "Claude Opus 5.6"}
        waiting = self._waiting()
        return {"verbunden": bool(provider or self._make or cfg.provider),
                "modell": provider.label if provider else cfg.model or names.get(cfg.provider, ""),
                "abrechnung": provider.billing if provider else "",
                "auswahl": [{"id": i, "name": n, "hinweis": h} for i, n, h in present.model_choices()],
                "vorschlag": proposal_dict(waiting) if waiting else None,
                "antwortet": self._answering.locked(),
                "notizen_offen": len(notes.open_notes(self.home.notes))}

    def verlauf(self) -> list[dict]:
        with self._state:
            return json.loads(json.dumps(self._log))

    def befehle(self) -> list[dict]:
        return [{"id": key, "name": name} for key, (name, _) in present.JOBS.items()]

    def _waiting(self):
        try:
            return load_pending(self.home)
        except (OSError, ValueError, KeyError, TypeError):
            return None

    # Gespräch

    def send(self, text: str, sichtbar: str = "") -> Iterator[dict]:
        """Schickt eine Nachricht oder die Kennung eines Auftrags aus befehle() und liefert die Antwort Stück für Stück."""
        shown, text = present.JOBS.get(text.strip(), ("", text.strip()))
        if not text:
            yield {"art": "fehler", "text": "Die Nachricht ist leer.", "hinweis": ""}
            return
        if not self._answering.acquire(blocking=False):
            yield {"art": "fehler", "text": "Ich bin noch bei der letzten Frage.", "hinweis": "Du kannst sie abbrechen."}
            return
        run = None
        try:
            self._cancel.clear()
            try:
                with self._state:
                    session = self._session = self._session or self._open()
            except ProviderError as exc:
                yield {"art": "fehler", "text": f"{exc}.", "hinweis": f"{exc.hint}." if exc.hint else ""}
                return
            if sichtbar.strip():
                session.note(f"Der Anwender sieht gerade: {sichtbar.strip()[:300]}")
            reply = {"von": "ki", "text": "", "schritte": []}
            with self._state:
                self._log += [{"von": "du", "text": shown or text}, reply]
            run = session.send(text)
            for event in run:
                if self._cancel.is_set():
                    run.close()
                    reply["hinweis"] = "Abgebrochen. Frage und Antwort sind aus dem Gedächtnis des Gesprächs gestrichen."
                    yield {"art": "fertig", "hinweis": reply["hinweis"]}
                    return
                if row := self._event(event, reply):
                    yield row
        finally:
            if run is not None:
                run.close()  # auch wenn das Fenster mitten in der Antwort zugeht
            self._answering.release()

    def _event(self, event, reply: dict) -> dict | None:
        with self._state:
            if isinstance(event, Text):
                reply["text"] += event.text
                return {"art": "text", "text": event.text}
            if isinstance(event, (ToolStarted, ToolFinished)):
                extra = present.tool_summary(event.call.name, event.call.args)
                ok = event.ok if isinstance(event, ToolFinished) else None
                label = event.label + (f": {event.result[:140]}" if ok is False else f": {extra}" if extra else "")
                if ok is None:
                    if reply["text"] and not reply["text"].endswith("\n"):
                        reply["text"] += "\n\n"
                    reply["schritte"].append({"id": event.call.id, "label": label, "ok": None})
                else:
                    next(s for s in reversed(reply["schritte"]) if s["id"] == event.call.id).update(label=label, ok=ok)
                return {"art": "schritt", "id": event.call.id, "label": label, "ok": ok}
            if isinstance(event, ProposalReady):
                save_pending(self.home, event.proposal)
                return {"art": "vorschlag", **proposal_dict(self._waiting() or event.proposal)}
            if isinstance(event, Failure):
                reply["fehler"] = f"{event.message}. {event.hint}".strip()
                return {"art": "fehler", "text": f"{event.message}.", "hinweis": event.hint}
            if isinstance(event, Done):
                if event.note:
                    reply["hinweis"] = event.note
                return {"art": "fertig", "hinweis": event.note}
        return None

    def stop(self) -> None:
        """Bricht die laufende Antwort beim nächsten Lebenszeichen des Modells ab."""
        self._cancel.set()

    def neu(self) -> None:
        self.stop()
        with self._state:
            self._session, self._log = None, []

    def _open(self) -> Session:
        return Session(self._provider(), Toolbox(self.home, self.bars))

    def _provider(self) -> Provider:
        return self._make() if self._make else create(present.chat_config(self.home))

    # Entscheidungen des Menschen

    def entscheide(self, ja: bool, risiko_bestaetigt: bool = False, id: str = "") -> dict:
        """Übernimmt oder verwirft den wartenden Vorschlag. `id` muss zu dem passen, was gerade wartet."""
        with self._state:
            waiting = self._waiting()
            if waiting is None:
                return {"ok": False, "text": "Es wartet kein Vorschlag mehr.", "hinweis": ""}
            if proposal_dict(waiting)["id"] != id:
                return {"ok": False, "text": "Der Vorschlag hat sich inzwischen geändert.", "hinweis": "Bitte sieh dir den neuen an."}
            if ja:
                if waiting.needs_risk_ack and not risiko_bestaetigt:
                    return {"ok": False, "text": present.risk_warning(waiting.new.risk_level), "hinweis": "Bitte noch einmal bestätigen."}
                try:
                    confirm(self.home, waiting, risiko_bestaetigt)
                except (OSError, ValueError) as exc:
                    return {"ok": False, "text": f"Nicht übernommen: {exc}", "hinweis": ""}
            self.home.pending.unlink(missing_ok=True)
            if self._session:
                self._session.note(f"Der Anwender hat den Vorschlag {'bestätigt, er gilt jetzt' if ja else 'verworfen, es hat sich nichts geändert'}.")
        return {"ok": True, "text": "Übernommen." if ja else "Verworfen.", "hinweis": "Gilt ab dem nächsten Durchlauf des Bots." if ja else ""}

    def waehle(self, id: str) -> dict:
        """Wählt das Sprachmodell. Bei ChatGPT wartet der Aufruf, bis die Anmeldung im Browser fertig ist (höchstens fünf Minuten)."""
        try:
            if id in ("claude", "codex"):
                return self._open_program(id)
            cfg = present.chosen(id)
            if cfg.provider == "chatgpt":
                from .chatgpt_login import Login
                login = Login()
                if not login.signed_in:
                    login.sign_in(show=lambda url: None)
            provider = create(cfg)
            present.save_choice(self.home, cfg)
        except ProviderError as exc:
            return {"ok": False, "text": f"{exc}.", "hinweis": f"{exc.hint}." if exc.hint else ""}
        except (OSError, ValueError) as exc:
            return {"ok": False, "text": str(exc), "hinweis": ""}
        self.stop()
        with self._state:
            self._session = None
            if self._log:
                self._log.append({"von": "hinweis", "text": f"Ab hier antwortet {provider.label}. Das Gespräch davor kennt es nicht."})
        return {"ok": True, "text": f"Verbunden mit {provider.label}.", "hinweis": ""}

    def _open_program(self, program: str) -> dict:
        """Claude Code oder Codex in einem eigenen Terminalfenster, mit der Anmeldung, die der Anwender dort schon hat."""
        from .launch import PROGRAMS, prepare
        prepare(program, self.home, [])  # meldet, falls etwas fehlt
        line = shlex.join([sys.executable, "-m", "trbstfa", "agent", program, "--config", str(self.home.config), "--state", str(self.home.state)])
        if sys.platform != "darwin":
            return {"ok": False, "text": "Das Terminalfenster öffnet sich nur auf dem Mac von selbst.", "hinweis": f"Im Terminal eingeben: {line}"}
        script = self.home.data / "agent" / f"{program}.command"
        script.write_text(f"#!/bin/sh\nexec {line}\n", encoding="utf-8")
        script.chmod(0o700)
        subprocess.run(["open", "-a", "Terminal", str(script)], check=True, timeout=20)
        return {"ok": True, "text": f"{PROGRAMS[program][0]} ist in einem Terminalfenster offen.", "hinweis": ""}

    # Notizen aus dem Chart

    def start(self) -> "Chat":
        """Beantwortet ab jetzt neue Notizen aus dem Chart. Ältere beantwortet der Auftrag „notizen“."""
        known = {n["id"] for n in notes.open_notes(self.home.notes)}

        def loop() -> None:
            while not self._end.wait(NOTES_EVERY):
                if not (self._make or present.chat_config(self.home).provider):
                    continue
                for note in notes.open_notes(self.home.notes):
                    if note["id"] not in known and not self._end.is_set():
                        known.add(note["id"])
                        self._answer_note(note)
        self._thread = threading.Thread(target=loop, daemon=True, name="trbstfa-notizen")
        self._thread.start()
        return self

    def stop_all(self) -> None:
        self.stop()
        self._end.set()

    def _answer_note(self, note: dict) -> None:
        if not notes.claim(self.home.notes, note["id"]):
            return  # die Oberfläche im Terminal war schneller
        text = failure = ""
        try:
            for event in self._open().send(note_task(note)):
                if isinstance(event, Text):
                    text += event.text
                elif isinstance(event, ToolStarted):
                    text = ""
                elif isinstance(event, ProposalReady):
                    save_pending(self.home, event.proposal)
                elif isinstance(event, Failure):
                    failure = f"{event.message}. {event.hint}".strip()
            still_open = any(n["id"] == note["id"] for n in notes.open_notes(self.home.notes))
            if still_open and not failure and text.strip():  # kleine Modelle antworten manchmal, ohne das Werkzeug zu benutzen
                notes.answer(self.home.notes, note["id"], text)
            elif still_open:
                failure = failure or "Das Modell hat nichts geantwortet."
        except (ProviderError, OSError, ValueError) as exc:
            failure = f"{exc}. {getattr(exc, 'hint', '')}".strip()
        if failure:
            with self._state:
                self._log.append({"von": "hinweis", "text": f"Deine Notiz im Chart{_about(note)} ist noch offen. {failure}"})


def _about(note: dict) -> str:
    return f" zu {note['symbol']}" if note.get("symbol") else ""


def note_hint(note: dict) -> str:
    return (f"Diese Nachricht ist eine Notiz, die der Anwender gerade im Chart{_about(note)} hinterlassen hat (id {note['id']}). "
            "Mit notizen_lesen siehst du, was dort zu sehen war. Antworte mit notiz_beantworten direkt an der Notiz und hier in einem Satz.")


def note_task(note: dict) -> str:
    return f"{note_hint(note)}\n\n{note['text']}"
