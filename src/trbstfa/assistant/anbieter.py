"""Welche KI welche Aufgabe übernimmt: einschalten, Reihenfolge, Modell, Anmeldung, automatischer Wechsel.

Zwei Aufgaben: das Gespräch samt Strategieentwicklung und die schnellen Entscheidungen des Bots. Je Aufgabe gilt eine
Reihenfolge. Ist ein Anbieter aufgebraucht oder nicht erreichbar, übernimmt der nächste eingeschaltete.

Voreinstellung: zuerst die Abos auf diesem Rechner, dann das lokale Modell. Was nach Verbrauch Geld kostet, ist aus, bis
der Anwender es einschaltet. Seine Wahl steht unter [ki] in config.toml, Pausen und Prüfzeiten in data/ki.json.
"""

from __future__ import annotations

import json
import os
import re
import threading
import tomllib
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone

from .. import decider, settings, tuning, vault, view
from . import present, programs
from .home import Home
from .providers import CLAUDE_MODEL, ChatConfig, create, read_config
from .session import Done, Provider, ProviderError, Text, ToolCall, ToolFinished

PAUSE = timedelta(minutes=30)     # wenn der Anbieter nicht sagt, ab wann es weitergeht
UNREACHABLE = timedelta(minutes=2)
UPKEEP = timedelta(days=1)
HANDOVER_CHARS = 24_000
KNOB = "entscheider.modell"
ROLES = {"gespraech": "Gespräch und Strategie", "entscheider": "Schnelle Entscheidungen"}
DECISION_MODELS = tuple({name.split(":")[0] for name in decider.MIN_EVENT} | {"tev1", "autotrust-jev"})


@dataclass(frozen=True)
class Kind:
    id: str
    name: str
    role: str
    billing: str
    provider: str = ""     # so heißt er in ChatConfig
    paid: bool = False     # kostet je Anfrage, deshalb erst nach dem Einschalten
    access: str = ""       # Zugang aus vault.ACCESS


KINDS = {k.id: k for k in (
    Kind("claude", "Claude Code", "gespraech", "Zählt auf dein Claude-Abo", "claude"),
    Kind("codex", "Codex", "gespraech", "Zählt auf dein ChatGPT-Abo", "codex"),
    Kind("chatgpt", "ChatGPT", "gespraech", "Zählt auf dein ChatGPT-Abo", "chatgpt"),
    Kind("lokal", "Lokales Modell", "gespraech", "Kostenlos auf diesem Rechner", "openai_compatible"),
    Kind("anthropic", "Claude API", "gespraech", "Kostet nach Verbrauch", "anthropic", True, "anthropic"),
    Kind("openai", "OpenAI API", "gespraech", "Kostet nach Verbrauch", "openai", True, "openai"),
    Kind("entscheider-lokal", "Lokales Entscheidungsmodell", "entscheider", "Kostenlos auf diesem Rechner"),
    Kind("openrouter", "OpenRouter", "entscheider", "Kostet nach Verbrauch", "", True, "openrouter"),
)}
CLAUDE_CODE = [["", "Wie dort eingestellt"], ["opus", "Opus"], ["sonnet", "Sonnet"], ["haiku", "Haiku"], ["fable", "Fable"]]
CLAUDE_API = [[CLAUDE_MODEL, "Opus 5.6"], ["claude-sonnet-5-6", "Sonnet 5.6"]]
OPENROUTER = [["google/gemini-decision-2", "Gemini Decision 2"], ["liquid/d1.3-ultra", "D1.3 Ultra"]]

_lock = threading.RLock()
_unreachable: dict[str, datetime] = {}
_sign_in: dict[str, str] = {}   # Anmeldung bei ChatGPT: "läuft" oder die Fehlermeldung


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _ok(text: str, hint: str = "") -> dict:
    return {"ok": True, "text": text, "hinweis": hint}


def _no(text: str, hint: str = "") -> dict:
    return {"ok": False, "text": text, "hinweis": hint}


def _clock(at: datetime) -> str:
    local = at.astimezone(view.VIENNA)
    return f"{local:%H:%M} Uhr" if local.date() == datetime.now(view.VIENNA).date() else f"{local:%d.%m., %H:%M} Uhr"


class Anbieter:
    def __init__(self, home: Home):
        self.home = home

    # Gespeichertes

    @property
    def _file(self):
        return self.home.data / "ki.json"

    def _facts(self) -> dict:
        found = view.load(self._file, {})
        return found if isinstance(found, dict) else {}

    def _remember(self, section: str, id: str, at: datetime | None) -> None:
        with _lock:
            facts = self._facts()
            rows = facts.setdefault(section, {})
            rows.pop(id, None)
            if at:
                rows[id] = at.isoformat(timespec="seconds")
            self._file.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._file.with_suffix(".neu")
            tmp.write_text(json.dumps(facts), encoding="utf-8")
            tmp.chmod(0o600)
            os.replace(tmp, self._file)

    def _recorded(self, section: str, id: str) -> datetime | None:
        try:
            return datetime.fromisoformat((self._facts().get(section) or {})[id])
        except (KeyError, TypeError, ValueError):
            return None

    def _config(self) -> dict:
        try:
            raw = tomllib.loads(self.home.config.read_text(encoding="utf-8")) if self.home.config.exists() else {}
        except (OSError, ValueError):
            return {}
        return raw

    def _chat_config(self) -> ChatConfig:
        """[chat] oder [brain] aus config.toml: die Wahl von früher und ein eigener Dienst auf diesem Rechner."""
        try:
            return read_config(self.home.config)
        except (OSError, ValueError):
            return ChatConfig("")

    # Was gilt

    def _order(self, role: str) -> list[str]:
        ids = [k.id for k in KINDS.values() if k.role == role]
        if role == "entscheider":
            first = [i for i, _ in self._decision_names()]
        else:
            raw = self._config()
            first = [i for i in (raw.get("ki") or {}).get("reihenfolge", []) if i in ids]
            chosen = (raw.get("chat") or {}).get("provider")  # so stand die Wahl, bevor es die Verwaltung gab
            if not first and chosen:
                first = [k.id for k in KINDS.values() if k.provider == chosen]
        return list(dict.fromkeys([*first, *ids]))

    def _on(self, id: str) -> bool:
        if KINDS[id].role == "entscheider":
            return id in [i for i, _ in self._decision_names()]
        raw = self._config()
        section = raw.get("ki") or {}
        if id in section.get("aus", []):
            return False
        return id in section.get("an", []) or not KINDS[id].paid or (raw.get("chat") or {}).get("provider") == KINDS[id].provider

    def _decision_names(self) -> list[tuple[str, str]]:
        """[(Anbieter, Modell)] aus der Stellschraube des Entscheiders, in ihrer Reihenfolge."""
        value = str(tuning.value_of(tuning.default_path(self.home.state), KNOB) or "")
        names = [n.strip() for n in value.split(",") if n.strip()]
        return [("openrouter", n.partition(":")[2]) if n.startswith("openrouter:") else ("entscheider-lokal", n) for n in names]

    def _models(self, id: str) -> list[list[str]]:
        if id == "claude":
            return CLAUDE_CODE
        if id == "codex":
            return [["", "Wie von Codex vorgegeben"]]
        if id == "chatgpt":
            return [["", "Vom Abo vorgegeben"]]
        if id == "anthropic":
            return CLAUDE_API
        if id == "openrouter":
            return OPENROUTER
        if id == "openai":
            names = present.openai_models()
        elif id == "lokal":
            own = self._chat_config()
            elsewhere = own.provider == "openai_compatible" and own.base_url not in ("", present.LOCAL_URL)  # etwa LM Studio
            names = [own.model] if elsewhere else [m for m in present.local_models() if not m.startswith(DECISION_MODELS)]
        else:
            names = [m for m in present.local_models() if m.startswith(DECISION_MODELS)]
            names += [m for i, m in self._decision_names() if i == id and m not in names and f"{m}:latest" not in names]
        return [[m, m.removesuffix(":latest")] for m in names if m]

    def _model(self, id: str, models: list[list[str]] | None = None) -> str:
        models = self._models(id) if models is None else models
        known = [m for m, _ in models]
        if KINDS[id].role == "entscheider":
            wanted = next((m for i, m in self._decision_names() if i == id), "")
            wanted = next((m for m in known if m in (wanted, f"{wanted}:latest")), wanted)
        else:
            raw = self._config()
            wanted = str((raw.get("ki") or {}).get(f"modell_{id}", ""))
            if not wanted and (cfg := self._chat_config()).provider == KINDS[id].provider:
                wanted = cfg.model
        return wanted if wanted in known or not known else known[0]

    def config(self, id: str) -> ChatConfig:
        kind, model = KINDS[id], self._model(id)
        if id != "lokal":
            return ChatConfig(kind.provider, model)
        own = self._chat_config()
        base = own if own.provider == kind.provider else ChatConfig(kind.provider)
        return replace(base, model=model, base_url=base.base_url or present.LOCAL_URL)

    def stamp(self) -> list:
        """Ändert sich nur, wenn der Anwender etwas umstellt."""
        return [(i, self._model(i)) for i in self._order("gespraech") if self._on(i)]

    def _pause(self, id: str) -> datetime | None:
        until = self._recorded("pause", id)
        return until if until and until > _now() else None

    def _state(self, id: str) -> tuple[str, str, str | None]:
        """(Zustand, Text, Aktion)"""
        kind = KINDS[id]
        if id in programs.PROGRAMS:
            busy, failed, p, s = programs.job(id), programs.failure(id), programs.PROGRAMS[id], programs.state(id)
            if busy == "anmelden":
                return "arbeitet", "Melde dich im Browser an", "abbrechen"
            if busy == "installieren":
                return "arbeitet", "Wird installiert", "abbrechen"
            if failed and failed[0] != "aktualisieren":
                return "fehler", failed[1], failed[0]
            if s.path is None:
                inside = p.embedded and os.path.isdir(os.path.expanduser(p.embedded))
                return "fehlt", f"Steckt bisher nur in der App von {p.maker}. Zum Mitbenutzen einmal installieren" if inside else "Noch nicht installiert", "installieren"
            if not s.signed_in:
                return "anmelden", "Noch nicht angemeldet", "anmelden"
        elif id == "chatgpt":
            from .chatgpt_login import Login
            now = _sign_in.get(id, "")
            if now == "läuft":
                return "arbeitet", "Melde dich im Browser an", None
            if not Login().signed_in:
                return ("fehler", now, "anmelden") if now else ("anmelden", "Noch nicht angemeldet", "anmelden")
        elif kind.access:
            try:
                there = bool(vault.lookup(vault.ACCESS[kind.access].env))
            except vault.VaultError:
                there = False
            there = there or id == "anthropic" and os.path.isdir(os.path.expanduser("~/.config/anthropic"))  # angemeldet mit: ant auth login
            if not there:
                return "anmelden", "Der Schlüssel fehlt", None
        elif not self._models(id):
            return "fehlt", "Auf diesem Rechner liegt noch kein passendes Modell", None
        if until := self._pause(id):
            return "aufgebraucht", f"Aufgebraucht, wieder ab {_clock(until)}", None
        if id in programs.PROGRAMS and programs.job(id) == "aktualisieren":
            return "bereit", "Wird gerade aktualisiert", None
        if id in programs.PROGRAMS and programs.failure(id):
            return "bereit", programs.failure(id)[1], "aktualisieren"
        return "bereit", "", None

    # Anzeige

    def lesen(self) -> dict:
        programs.states()  # beide zugleich fragen, danach steht die Antwort bereit
        rows = []
        for id, kind in KINDS.items():
            models = self._models(id)
            state, text, action = self._state(id)
            program = programs.state(id) if id in programs.PROGRAMS else None
            until = self._pause(id)
            billing = kind.billing if not program or program.plan or not program.signed_in else "Zählt auf deinen API-Zugang"
            rows.append({"id": id, "name": kind.name, "rollen": [kind.role], "an": self._on(id), "zustand": state, "text": text,
                         "abrechnung": billing, "version": program.version if program else "",
                         "aktuell": not (program and programs.failure(id) and action == "aktualisieren"), "aktion": action, "modelle": models,
                         "modell": self._model(id, models), "wieder_ab": until.isoformat() if until else None, "zugang": kind.access or None})
        return {"rollen": [{"id": r, "name": n, "reihenfolge": self._order(r)} for r, n in ROLES.items()], "anbieter": rows}

    def bereit(self, automatic: bool = False) -> list[tuple[str, ChatConfig]]:
        """Wer das Gespräch gerade führen kann, in der Reihenfolge des Anwenders. Der tägliche Rundgang (`automatic`) geht nie über das
        Claude-Abo, das bleibt dem Gespräch und der Forschung."""
        ids = [i for i in self._order("gespraech") if self._on(i) and not (automatic and i == "claude")]
        return [(i, self.config(i)) for i in ids if self._state(i)[0] == "bereit" and _unreachable.get(i, _now()) <= _now()]

    def name(self, id: str, cfg: ChatConfig) -> str:
        return cfg.model if id in ("lokal", "openai") else dict(CLAUDE_API).get(cfg.model, KINDS[id].name) if id == "anthropic" else KINDS[id].name

    def aktuell(self, automatic: bool = False) -> tuple[str, str]:
        """(Name, Abrechnung) dessen, der als Nächstes antwortet. Leer, wenn keiner bereit ist."""
        ready = self.bereit(automatic)
        return (self.name(*ready[0]), KINDS[ready[0][0]].billing) if ready else ("", "")

    def auswahl(self) -> list[tuple[str, str, str]]:
        """(Kennung, Name, Hinweis) für die Auswahl im Gespräch."""
        out = []
        for id in self._order("gespraech"):
            state, text, _ = self._state(id)
            many = self._models(id) if id in ("lokal", "openai") else [["", KINDS[id].name]]
            if state != "bereit" and id in ("lokal", "openai", "anthropic"):
                continue
            out += [(f"{id}:{m}" if m else id, n, KINDS[id].billing if state == "bereit" else text) for m, n in many[:6]]
        return out

    # Ändern

    def _save(self, order: list[str], on: dict[str, bool], models: dict[str, str] | None = None) -> None:
        ids = [k.id for k in KINDS.values() if k.role == "gespraech"]
        lists = {"reihenfolge": order, "an": [i for i in ids if on[i]], "aus": [i for i in ids if not on[i]]}
        rows = [("ki", k, json.dumps(v)) for k, v in lists.items()]
        settings.set_values(self.home.config, rows + [("ki", f"modell_{i}", json.dumps(m, ensure_ascii=False)) for i, m in (models or {}).items()])

    def _save_decision(self, rows: list[tuple[str, str]]) -> None:
        value = ", ".join(f"openrouter:{m}" if i == "openrouter" else m for i, m in rows if m)
        tuning.set_value(tuning.default_path(self.home.state), KNOB, value, "Vom Anwender unter Einstellungen, KI gewählt", by="Anwender")

    def _try(self, change) -> dict:
        with _lock:
            try:
                return change()
            except (OSError, ValueError, vault.VaultError, ProviderError) as exc:
                return _no(f"{exc}".rstrip(".") + ".", getattr(exc, "hint", ""))

    @staticmethod
    def _known(id: str) -> Kind:
        if id not in KINDS:
            raise ValueError("Diesen Anbieter gibt es nicht")
        return KINDS[id]

    def schalten(self, id: str, an: bool) -> dict:
        def change() -> dict:
            kind = self._known(id)
            if kind.role == "entscheider":
                rows = [r for r in self._decision_names() if r[0] != id]
                model = self._model(id)
                if an and not model:
                    raise ValueError("Auf diesem Rechner liegt noch kein passendes Modell")
                self._save_decision(rows + [(id, model)] if an else rows)
            else:
                self._save(self._order(kind.role), {i: self._on(i) for i in self._order(kind.role)} | {id: an})
            return _ok(f"{kind.name} ist {'an' if an else 'aus'}.", kind.billing + "." if an and kind.paid else "")
        return self._try(change)

    def modell(self, id: str, modell: str) -> dict:
        def change() -> dict:
            kind = self._known(id)
            names = dict(self._models(id))
            if modell not in names:
                raise ValueError("Dieses Modell gibt es hier nicht")
            if kind.role == "entscheider":
                rows = self._decision_names()
                if id not in [i for i, _ in rows]:
                    rows.append((id, modell))
                self._save_decision([(i, modell if i == id else m) for i, m in rows])
            else:
                order = self._order(kind.role)
                self._save(order, {i: self._on(i) for i in order}, {id: modell})
            return _ok(f"{kind.name}: {names[modell]}.")
        return self._try(change)

    def reihenfolge(self, rolle: str, ids: list[str]) -> dict:
        def change() -> dict:
            if rolle not in ROLES or not ids or any(KINDS.get(i) is None or KINDS[i].role != rolle for i in ids):
                raise ValueError("Diese Reihenfolge passt nicht zur Aufgabe")
            if rolle == "entscheider":
                self._save_decision(sorted(self._decision_names(), key=lambda r: ids.index(r[0]) if r[0] in ids else len(ids)))
            else:
                order = list(dict.fromkeys([*ids, *self._order(rolle)]))
                self._save(order, {i: self._on(i) for i in order})
            return _ok("Gespeichert.")
        return self._try(change)

    def waehlen(self, wahl: str) -> dict:
        """Dieser Anbieter soll ab jetzt zuerst antworten. `wahl` ist eine Kennung aus auswahl()."""
        def change() -> dict:
            id, _, model = wahl.partition(":")
            kind = self._known(id)
            if kind.role != "gespraech" or model and model not in dict(self._models(id)):
                raise ValueError("Dieses Modell gibt es hier nicht")
            state, text, _ = self._state(id)
            if state not in ("bereit", "aufgebraucht"):
                return _no(f"{kind.name}: {text}.", "Einrichten unter Einstellungen, KI.")
            order = [id, *(i for i in self._order("gespraech") if i != id)]
            self._save(order, {i: self._on(i) for i in order} | {id: True}, {id: model} if model else None)
            _unreachable.pop(id, None)
            if state == "aufgebraucht":
                return _ok(f"{kind.name} antwortet, sobald es wieder geht.", f"{text}.")
            return _ok(f"Jetzt antwortet {self.name(id, self.config(id))}.")
        return self._try(change)

    def aktion(self, id: str, aktion: str) -> dict:
        """Installieren, anmelden, aktualisieren und abbrechen. Läuft im Hintergrund, lesen() zeigt den Stand."""
        def change() -> dict:
            kind = self._known(id)
            if id == "chatgpt" and aktion == "anmelden":
                self._chatgpt_sign_in()
                return _ok("Melde dich im Browser an.")
            if id not in programs.PROGRAMS or aktion not in ("installieren", "anmelden", "aktualisieren", "abbrechen"):
                raise ValueError("Das geht bei diesem Anbieter nicht")
            if aktion == "abbrechen":
                programs.cancel(id)
                return _ok("Abgebrochen.")
            if aktion != "installieren" and programs.find(id) is None:
                raise ValueError(f"{kind.name} ist noch nicht installiert")
            programs.start(id, aktion)
            return _ok({"installieren": f"{kind.name} wird installiert.", "anmelden": "Melde dich im Browser an."}.get(aktion, f"{kind.name} wird aktualisiert."),
                       "Danach öffnet sich der Browser zum Anmelden." if aktion == "installieren" else "")
        return self._try(change)

    def _chatgpt_sign_in(self) -> None:
        from .chatgpt_login import Login
        if _sign_in.get("chatgpt") == "läuft":
            raise ValueError("Die Anmeldung läuft schon im Browser")
        _sign_in["chatgpt"] = "läuft"

        def run() -> None:
            result = "Die Anmeldung hat nicht geklappt"
            try:
                Login().sign_in(show=lambda url: None)
                result = ""
            except ProviderError as exc:
                result = f"{exc}"
            finally:
                _sign_in["chatgpt"] = result
        threading.Thread(target=run, daemon=True, name="trbstfa-chatgpt").start()

    # Betrieb

    def melden(self, id: str, exc: ProviderError) -> None:
        """Ein Anbieter konnte nicht antworten. Bis es wieder geht, wird er übersprungen."""
        if exc.kind == "aufgebraucht":
            self._remember("pause", id, exc.until or _now() + PAUSE)
        elif exc.kind == "weg":
            _unreachable[id] = _now() + UNREACHABLE
        elif id in programs.PROGRAMS:
            programs.refresh(id)

    def pflegen(self) -> None:
        """Hält eingeschaltete Programme einmal am Tag aktuell. Was in einer anderen App steckt, aktualisiert die selbst."""
        for id in programs.PROGRAMS:
            last, s = self._recorded("geprueft", id), programs.state(id)
            if s.path and not s.bundled and self._on(id) and not programs.job(id) and (last is None or _now() - last > UPKEEP):
                self._remember("geprueft", id, _now())
                programs.start(id, "aktualisieren")

    def verbinden(self, automatic: bool = False, zuerst: str = "") -> "Kette":
        return Kette(self, automatic, zuerst)


class Kette(Provider):
    """Führt ein Gespräch mit dem ersten Anbieter, der bereit ist, und wechselt, wenn er ausfällt oder der Anwender einen
    anderen wählt. Der nächste bekommt eine Übergabe: die Lage, das bisher Gesagte und was in dieser Runde schon geschah.

    `history` ist deshalb neutral: Einträge {"von": "mensch" | "ki" | "werkzeug", "text": …}."""

    def __init__(self, anbieter: Anbieter, automatic: bool = False, zuerst: str = ""):
        super().__init__()
        self._all, self._automatic, self._zuerst = anbieter, automatic, zuerst
        self._inner: Provider | None = None
        self._id, self._cfg, self._stamp = "", None, anbieter.stamp()
        self._mark, self._open = 0, False
        self._notes: list[str] = []
        self._connect(self._bereit())

    def _bereit(self) -> list[tuple[str, ChatConfig]]:
        return sorted(self._all.bereit(self._automatic), key=lambda r: r[0] != self._zuerst)

    @property
    def ki(self) -> str:
        return self._id

    @property
    def label(self) -> str:
        return self._inner.label

    @property
    def billing(self) -> str:
        return self._inner.billing

    def _connect(self, ready: list[tuple[str, ChatConfig]]) -> None:
        """Nimmt den ersten, der sich verbinden lässt."""
        problem = None
        for id, cfg in ready:
            try:
                self._inner = create(cfg, self._all.home)
                self._id, self._cfg = id, cfg
                return
            except ProviderError as exc:
                self._all.melden(id, exc)
                problem = problem or exc
        raise problem or ProviderError("Gerade ist keine KI bereit", "Unter Einstellungen, KI eine einschalten oder anmelden", "fehlt")

    def _hand_in(self) -> None:
        """Gibt dem Anbieter die aktuelle Nachricht. Kennt er das Gespräch noch nicht, mit Übergabe."""
        at = max(i for i, row in enumerate(self.history) if row["von"] == "mensch")
        text, inner = self.history[at]["text"], self._inner
        if not inner.history and (at or len(self.history) > 1):
            text = f"{self._handover(at)}\n\n{text}"
        inner.system, inner.tools, inner.situation = self.system, self.tools, self.situation
        self._mark = len(inner.history)
        inner.add_user(text)

    def _handover(self, at: int) -> str:
        who = {"mensch": "Anwender", "ki": "Ich", "werkzeug": "Werkzeug"}
        lines = [f"{who[r['von']]}: {re.sub(r'<lage>.*?</lage>', '', r['text'], flags=re.S).strip()}" for r in self.history[:at] if r["von"] != "werkzeug"]
        done = [r["text"] for r in self.history[at + 1:]]
        talk = "\n\n".join(lines)
        talk = f"[…] {talk[-HANDOVER_CHARS:]}" if len(talk) > HANDOVER_CHARS else talk
        parts = ["Bis hierher hat ein anderes Modell dieses Gespräch geführt. Ich mache nahtlos weiter.", f"Stand jetzt:\n{self.situation}"]
        parts += [f"Bisher gesagt:\n{talk}"] if talk else []
        parts += ["In dieser Runde ist schon geschehen, das wiederhole ich nicht:\n" + "\n".join(done)] if done else []
        return "<uebergabe>\n" + "\n\n".join(parts) + "\n</uebergabe>"

    def add_user(self, text: str) -> None:
        if self._open:  # die letzte Runde wurde abgebrochen, der Anbieter vergisst sie auch
            del self._inner.history[self._mark:]
        self.history.append({"von": "mensch", "text": text})
        self._notes, self._open = [], True
        ready = self._bereit()
        if ready and self._changed(ready):
            self._connect(ready)
        self._hand_in()

    def _changed(self, ready: list[tuple[str, ChatConfig]]) -> bool:
        """Mitten im Gespräch wechselt nur, wer muss oder soll: Der Anwender hat umgestellt, oder der Anbieter ist nicht mehr bereit."""
        stamp = self._all.stamp()
        switched, self._stamp = stamp != self._stamp, stamp
        return dict(ready).get(self._id) != self._cfg or (switched and ready[0][0] != self._id)

    def add_results(self, results) -> None:
        self.history += [{"von": "werkzeug", "text": f"{c.name} {json.dumps(c.args, ensure_ascii=False, default=str)}: {t[:1500]}"} for c, t, _ in results]
        self._inner.add_results(results)

    def stream(self):
        while True:
            text, calls, note = "", False, ""
            try:
                for event in self._inner.stream():
                    if isinstance(event, Done):
                        note = event.note
                        continue
                    if isinstance(event, Text):
                        text += event.text
                    elif isinstance(event, ToolCall):
                        calls = True
                    elif isinstance(event, ToolFinished):
                        args = json.dumps(event.call.args, ensure_ascii=False, default=str)
                        self.history.append({"von": "werkzeug", "text": f"{event.call.name} {args}: {event.result[:1500]}"})
                    yield event
            except ProviderError as exc:
                if not exc.kind:
                    raise
                before = self._inner.label
                self._all.melden(self._id, exc)
                ready = [r for r in self._bereit() if r[0] != self._id]
                if not ready:
                    raise
                if text.strip():
                    self.history.append({"von": "ki", "text": text})
                    yield Text("\n\n")
                self._connect(ready)
                self._notes.append(f"{exc}. Statt {before} antwortet jetzt {self._inner.label}.")
                self._hand_in()
                continue
            if text.strip():
                self.history.append({"von": "ki", "text": text})
            self._open = calls
            yield Done(" ".join([*self._notes, note]).strip())
            return
