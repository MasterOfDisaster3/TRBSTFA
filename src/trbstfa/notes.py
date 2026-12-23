"""Notizen zwischen Anwender und KI.

Der Anwender hinterlässt im Chart oder im Chat eine Notiz ("Warum hast du hier verkauft?"), der Agent liest
offene Notizen samt Zeitpunkt, Kurs und Zusammenhang und antwortet an derselben Stelle.

Die Datei liegt lokal (Standard: data/notizen.jsonl) und nie im state-Ordner: Der wird öffentlich hochgeladen.
Es wird nur angehängt, eine Zeile je Notiz und eine je Antwort. Chart-Server und Agent schreiben aus zwei
Prozessen; beim Umschreiben derselben Datei ginge sonst eine Notiz verloren.

anchor:  time (ISO), price, timeframe, kind ("trade", "decision", "point"), ref (z. B. Trade-Kennung), alles freiwillig.
context: freies dict mit dem, was an der Stelle zu sehen war (Kerze, RSI, Zonen, Grund des Trades …).
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .paths import data_dir

MAX_TEXT = 4000
MAX_CONTEXT = 20000


def default_path(state: Path | str) -> Path:
    """data/notizen.jsonl neben dem state-Ordner. TRBSTFA_NOTES überschreibt."""
    override = os.environ.get("TRBSTFA_NOTES")
    return Path(override) if override else data_dir(state) / "notizen.jsonl"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _append(path: Path, row: dict) -> None:
    path = Path(path)
    if (path.parent / "runner.json").exists():
        raise ValueError("Notizen dürfen nicht im state-Ordner liegen, der wird öffentlich hochgeladen")
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(row, ensure_ascii=False, default=str) + "\n"
    # O_APPEND und ein einziger write: Zeilen aus zwei Prozessen vermischen sich nicht
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, line.encode("utf-8"))
    finally:
        os.close(fd)


def _text(value: str) -> str:
    value = str(value).strip()
    if not value:
        raise ValueError("Die Notiz ist leer")
    return value[:MAX_TEXT]


def add(path: Path | str, symbol: str | None, text: str, anchor: dict | None = None, context: dict | None = None,
        source: str = "chart") -> dict:
    """Legt eine Notiz an und gibt sie zurück."""
    row = {"type": "note", "id": uuid.uuid4().hex[:12], "time": _now(), "symbol": symbol, "text": _text(text),
           "anchor": dict(anchor or {}), "context": dict(context or {}), "source": source}
    if len(json.dumps(row["context"], default=str)) > MAX_CONTEXT:
        raise ValueError("Der mitgegebene Zusammenhang ist zu groß")
    _append(Path(path), row)
    return _merge([row])[0]


def _merge(rows: list[dict]) -> list[dict]:
    notes: dict[str, dict] = {}
    answers: list[dict] = []
    for row in rows:
        if row.get("type") == "note" and row.get("id"):
            notes[row["id"]] = {**{k: v for k, v in row.items() if k != "type"}, "status": "offen", "answers": []}
        elif row.get("type") == "answer":
            answers.append(row)
    for row in answers:  # erst alle Notizen, dann die Antworten: die Reihenfolge in der Datei ist egal
        note = notes.get(row.get("id"))
        if note is not None:
            note["answers"].append({k: row.get(k) for k in ("time", "text", "by")})
            note["status"] = "beantwortet"
    return list(notes.values())


def all_notes(path: Path | str, symbol: str | None = None) -> list[dict]:
    """Alle Notizen mit status ("offen" oder "beantwortet") und answers, älteste zuerst."""
    path, rows = Path(path), []
    if path.exists():
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue  # abgebrochene Zeile, z. B. nach Stromausfall
                if isinstance(row, dict):
                    rows.append(row)
    return [n for n in _merge(rows) if symbol is None or n.get("symbol") == symbol]


def open_notes(path: Path | str, symbol: str | None = None) -> list[dict]:
    return [n for n in all_notes(path, symbol) if n["status"] == "offen"]


def answer(path: Path | str, note_id: str, text: str, by: str = "KI") -> dict:
    """Hängt eine Antwort an. Mehrere Antworten auf dieselbe Notiz bleiben alle erhalten."""
    if not any(n["id"] == note_id for n in all_notes(path)):
        raise ValueError(f"Notiz {note_id} gibt es nicht")
    _append(Path(path), {"type": "answer", "id": note_id, "time": _now(), "text": _text(text), "by": by})
    return next(n for n in all_notes(path) if n["id"] == note_id)


def claim(path: Path | str, note_id: str) -> bool:
    """True für das erste Programm, das eine Notiz beantworten will. So antworten App und Terminal nicht doppelt."""
    folder = Path(path).parent / "notizen-in-arbeit"
    folder.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(folder / note_id, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        return True
    except FileExistsError:
        return False
