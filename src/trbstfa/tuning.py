"""Stellschrauben, die der Denker selbst drehen darf.

Aufbau in vier Ebenen: Mensch oder KI (Claude Code, Codex) redet mit dem Denker, einem starken Sprachmodell, das ab und
zu läuft. Der Denker stellt das schnelle Entscheidungsmodell und die Mathematik ein, der Bot führt aus.

Jede Stellschraube ist hier angemeldet, mit erlaubtem Bereich und Standardwert. Werte lassen sich allgemein oder für
eine einzelne Aktie setzen. Gespeichert wird privat neben dem state-Ordner und nur angehängt: Jede Änderung bleibt mit
Grund und Urheber nachlesbar und lässt sich zurücknehmen.

Nicht hier: Risikostufe, Anlagehorizont, Verlustgrenze, Echtgeld-Freigabe und Zugangsdaten. Die ändert nur der Mensch.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path

MAX_TEXT = 1500


@dataclass(frozen=True)
class Knob:
    key: str
    description: str
    kind: str = "number"      # "number", "integer", "choice" oder "text"
    default: object = None
    low: float | None = None
    high: float | None = None
    choices: tuple = ()
    per_symbol: bool = True

    def parse(self, value: object) -> object:
        if self.kind == "text":
            return str(value).strip()[:MAX_TEXT]
        if self.kind == "choice":
            if value not in self.choices:
                raise ValueError(f"{self.key}: erlaubt sind {', '.join(map(str, self.choices))}")
            return value
        try:
            number = float(str(value).replace(",", "."))
        except ValueError:
            raise ValueError(f"{self.key} muss eine Zahl sein") from None
        if not (self.low is None or number >= self.low) or not (self.high is None or number <= self.high):  # fängt auch NaN ab
            raise ValueError(f"{self.key} muss zwischen {self.low:g} und {self.high:g} liegen")
        if self.kind == "integer":
            if number != int(number):
                raise ValueError(f"{self.key} muss eine ganze Zahl sein")
            return int(number)
        return number


KNOBS: dict[str, Knob] = {}


def register(*knobs: Knob) -> None:
    """Meldet Stellschrauben an. Wer ein neues Modul baut, ruft das beim Laden des Moduls auf."""
    for k in knobs:
        if k.kind in ("number", "integer") and (k.low is None or k.high is None):
            raise ValueError(f"{k.key}: Zahlen brauchen einen erlaubten Bereich")
        KNOBS[k.key] = k


register(
    Knob("mathe.gewicht", "Anteil der normalen Positionsgröße: 1 = voll, 0 = keine neuen Käufe", "number", 1.0, 0.0, 1.0),
    Knob("mathe.stop_faktor", "Abstand von Stop-Loss und Trailing-Stop im Verhältnis zur Risikostufe. Enger geht, weiter nicht",
         "number", 1.0, 0.4, 1.0),
    Knob("mathe.ziel_faktor", "Abstand des Kursziels im Verhältnis zur Risikostufe", "number", 1.0, 0.5, 3.0),
    Knob("anweisung.nachrichten", "Zusätzliche Anweisung an das Modell, das Schlagzeilen bewertet", "text", ""),
    Knob("anweisung.widerlegung", "Zusätzliche Anweisung an das Modell, das prüft, ob eine Strategie widerlegt ist", "text", ""),
    Knob("anweisung.lagebild", "Zusätzliche Anweisung für das Lagebild je Aktie (Makro, Geopolitik, Abhängigkeiten)", "text", ""),
    Knob("anweisung.ideen", "Zusätzliche Anweisung an das Modell, das im Labor neue Strategien vorschlägt", "text", "", per_symbol=False),
    Knob("anweisung.nachbetrachtung", "Zusätzliche Anweisung für die Nachbetrachtung geschlossener Trades", "text", "", per_symbol=False),
)


def default_path(state: Path | str) -> Path:
    return Path(state).resolve().parent / "data" / "stellschrauben.jsonl"


def history(path: Path | str) -> list[dict]:
    """Alle Änderungen, älteste zuerst."""
    path, rows = Path(path), []
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and "key" in row:
                rows.append(row)
    return rows


def set_value(path: Path | str, key: str, value: object, reason: str, by: str = "Denker", symbol: str | None = None) -> dict:
    """value=None nimmt die Änderung zurück. Gibt die gespeicherte Zeile samt vorherigem Wert zurück."""
    knob = KNOBS.get(key)
    if knob is None:
        raise ValueError(f"Die Stellschraube {key} gibt es nicht. Vorhanden: {', '.join(KNOBS)}")
    if symbol and not knob.per_symbol:
        raise ValueError(f"{key} gilt für alle Aktien gemeinsam")
    if not str(reason).strip():
        raise ValueError("Ohne Begründung keine Änderung")
    row = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "key": key, "symbol": symbol,
           "value": None if value is None else knob.parse(value), "before": value_of(path, key, symbol),
           "reason": str(reason).strip()[:600], "by": by}
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, (json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
    finally:
        os.close(fd)
    return row


def value_of(path: Path | str, key: str, symbol: str | None = None) -> object:
    """Gültiger Wert: der für die Aktie, sonst der allgemeine, sonst der Standard. Unzulässige Altwerte zählen nicht."""
    knob, found = KNOBS[key], {}
    for row in history(path):
        if row["key"] == key and row.get("symbol") in (None, symbol):
            found[row.get("symbol")] = row.get("value")
    for scope in ([symbol] if symbol else []) + [None]:
        if found.get(scope) is not None:
            try:
                return knob.parse(found[scope])
            except ValueError:
                continue
    return knob.default


def tuned_profile(prof, path: Path | str, symbol: str):
    """Die Risikostufe des Anwenders, abgestimmt auf eine Aktie. Position und Stop können nur kleiner werden als erlaubt."""
    try:
        weight, stop, target = (value_of(path, f"mathe.{k}", symbol) for k in ("gewicht", "stop_faktor", "ziel_faktor"))
    except OSError:
        return prof
    return replace(prof, max_position_pct=prof.max_position_pct * weight, stop_pct=prof.stop_pct * stop, target_pct=prof.target_pct * target)


def overview(path: Path | str) -> list[dict]:
    """Alle Stellschrauben mit Bereich, Standard und den heute gesetzten Werten."""
    rows = history(path)
    out = []
    for k in KNOBS.values():
        scopes = dict.fromkeys(r.get("symbol") for r in rows if r["key"] == k.key and r.get("symbol"))
        out.append({"key": k.key, "beschreibung": k.description, "art": k.kind, "standard": k.default,
                    **({"von": k.low, "bis": k.high} if k.low is not None else {}),
                    **({"auswahl": list(k.choices)} if k.choices else {}),
                    "gilt": value_of(path, k.key),
                    "je_aktie": {s: v for s in scopes if (v := value_of(path, k.key, s)) != value_of(path, k.key)}})
    return out


class BriefedBrain:
    """Gibt dem kleinen Sprachmodell die Anweisungen des Denkers mit.

    Der feste Systemtext samt Antwortformat bleibt unverändert. Die Anweisung steht in der Frage, und die Antwort
    durchläuft danach dieselbe strenge Prüfung wie immer.
    """

    def __init__(self, inner, path: Path | str):
        self._inner, self._path = inner, Path(path)

    def __getattr__(self, name):
        return getattr(self._inner, name)

    @staticmethod
    def _topics() -> dict[str, str]:
        from .ideas import IDEAS_PROMPT
        from .learn import REVIEW_PROMPT
        from .news import NEWS_PROMPT
        from .paper_runner import FALSIFY_PROMPT
        from .research import ASSESS_PROMPT
        return {NEWS_PROMPT: "anweisung.nachrichten", FALSIFY_PROMPT: "anweisung.widerlegung", ASSESS_PROMPT: "anweisung.lagebild",
                IDEAS_PROMPT: "anweisung.ideen", REVIEW_PROMPT: "anweisung.nachbetrachtung"}

    def _complete(self, system: str, user: str) -> str:
        try:
            key = self._topics().get(system)
            rows = history(self._path) if key else []
            symbols = [r["symbol"] for r in rows if r["key"] == key and r.get("symbol")]
            named = lambda s: any(text in user for text in (f"Aktie: {s}\n", f"Aktie {s},", f'"aktie": "{s}"'))
            symbol = next((s for s in dict.fromkeys(symbols) if named(s)), None)
            text = value_of(self._path, key, symbol) if key else ""
        except (OSError, ValueError):
            text = ""  # ohne Anweisung weiterarbeiten ist besser als gar nicht
        return self._inner._complete(system, f"{user}\n\nAnweisung des Denkers, zusätzlich zu beachten:\n{text}" if text else user)
