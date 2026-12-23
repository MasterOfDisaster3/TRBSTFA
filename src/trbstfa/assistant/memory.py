"""Was sich der Denker über Gespräche und Rundgänge hinweg merkt: Vorlieben des Anwenders, Beobachtungen, Lehren.

Liegt privat neben dem state-Ordner und wird nur angehängt. Vergessenes bleibt in der Datei, gilt aber nicht mehr.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

MAX_ENTRIES, MAX_TEXT = 40, 400


def _rows(path: Path) -> list[dict]:
    rows = []
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    return rows


def append(path: Path, row: dict) -> dict:
    """Eine Zeile anhängen, nur für den eigenen Benutzer lesbar."""
    row = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), **row}
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, (json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
    finally:
        os.close(fd)
    return row


def entries(path: Path) -> list[dict]:
    """Alles, was gerade gilt, älteste zuerst."""
    kept: dict[str, dict] = {}
    for row in _rows(path):
        if row.get("text") and row.get("id"):
            kept[row["id"]] = row
        else:
            kept.pop(row.get("vergessen"), None)
    return list(kept.values())


def remember(path: Path, text: str, said: str = "", replaces: str | None = None) -> dict:
    """said: die eigenen Worte des Anwenders zu einem Wunsch. replaces: überholter Eintrag, der dafür wegfällt."""
    text, said = " ".join(str(text).split()), " ".join(str(said).split())
    if not text:
        raise ValueError("Es fehlt der Text")
    if len(text) > MAX_TEXT:
        raise ValueError(f"Höchstens {MAX_TEXT} Zeichen, das sind {len(text)}")
    if replaces:
        forget(path, replaces)
    elif len(entries(path)) >= MAX_ENTRIES:
        raise ValueError(f"Es sind schon {MAX_ENTRIES} Einträge. Erst etwas Überholtes vergessen")
    return append(path, {"id": uuid.uuid4().hex[:6], "text": text, **({"wortlaut": said[:MAX_TEXT]} if said else {})})


def forget(path: Path, entry_id: str) -> str:
    found = next((e for e in entries(path) if e["id"] == entry_id), None)
    if found is None:
        raise ValueError(f"Den Eintrag {entry_id} gibt es nicht")
    append(path, {"vergessen": entry_id})
    return found["text"]


def reports(path: Path) -> list[dict]:
    """Berichte der Rundgänge, älteste zuerst."""
    return [r for r in _rows(path) if "bericht" in r]
