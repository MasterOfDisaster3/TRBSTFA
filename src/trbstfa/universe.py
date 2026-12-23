"""Welche Aktien der Bot beobachtet und handelt: die Grundliste, angepasst durch den Denker.

Es gibt bewusst keine Branchenfilter und keine Listen. Wünsche des Anwenders setzt die KI Aktie für Aktie um, jede mit
Grund. Gespeichert wird privat neben dem state-Ordner und nur angehängt. In den öffentlichen state-Ordner kommen nur
Kürzel (`auswahl` in runner.json), nie ein Grund.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from .paths import data_dir
from .risk_profile import watchlist_for

ACTIONS = ("ausschliessen", "zuruecksetzen", "aufnehmen")  # in dieser Reihenfolge: erst Platz schaffen, dann aufnehmen
MAX_SYMBOLS = 40
TRADABLE = ("EQUITY", "ETF")
_SYMBOL = re.compile(r"^[A-Z0-9][A-Z0-9.\-]{0,14}$")

Check = Callable[[str], dict]


def default_path(state: Path | str) -> Path:
    return data_dir(state) / "universum.jsonl"


def history(path: Path | str) -> list[dict]:
    """Alle Änderungen, älteste zuerst. Kaputte Zeilen werden übersprungen."""
    path, rows = Path(path), []
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if (isinstance(row, dict) and row.get("action") in ACTIONS and isinstance(row.get("time"), str)
                    and _SYMBOL.match(str(row.get("symbol")))):
                rows.append(row)
    return rows


def _replay(rows: list[dict]) -> dict:
    added, excluded = {}, {}
    for row in rows:
        symbol, action = row["symbol"], row["action"]
        if action == "aufnehmen":
            excluded.pop(symbol, None)
            added[symbol] = row
        else:
            added.pop(symbol, None)
            excluded.pop(symbol, None)
            if action == "ausschliessen":
                excluded[symbol] = row
    return {"aufgenommen": added, "ausgeschlossen": excluded,
            "aussteigen": {s for s, row in excluded.items() if row.get("aussteigen")}}


def current(path: Path | str) -> dict:
    """Aktueller Stand: aufgenommen und ausgeschlossen (je Kürzel die gültige Zeile) und die Kürzel zum Aussteigen."""
    return _replay(history(path))


def _select(base, now: dict) -> list[str]:
    return [s for s in dict.fromkeys([*base, *now["aufgenommen"]]) if s not in now["ausgeschlossen"]]


def selection(base: list[str], path: Path | str) -> list[str]:
    """Grundliste plus aufgenommene, ohne ausgeschlossene Aktien."""
    return _select(base, current(path))


def watched(base: list[str], level: int, now: dict) -> list[str]:
    """Was die Risikostufe aus der Auswahl macht. Sie ergänzt selbst Titel, deshalb wird danach noch einmal ausgeschlossen."""
    return [s for s in watchlist_for(_select(base, now), level) if s not in now["ausgeschlossen"]]


def stored(state: Path | str) -> dict:
    """Die zuletzt vom Dauerbetrieb in runner.json geschriebenen Kürzel, für Läufe ohne den privaten Ordner."""
    try:
        saved = json.loads((Path(state) / "runner.json").read_text(encoding="utf-8")).get("auswahl") or {}
    except (OSError, ValueError):
        saved = {}
    return {"aktien": saved.get("aktien") or [], "gesperrt": saved.get("gesperrt") or []}


def check_symbol(symbol: str) -> dict:
    """Darf die Aktie neu dazu? Gibt ihren Namen zurück oder sagt in einem Satz, warum nicht."""
    from .data import fetch_bars, fetch_meta
    from .lab import WARMUP
    try:
        meta = fetch_meta(symbol)
        if meta["currency"] != "USD":
            raise ValueError(f"{symbol} notiert in {meta['currency'] or 'unbekannter Währung'}. Der Bot rechnet nur in USD. "
                             "Eventuell gibt es eine in USD notierte Fassung (ADR), diese prüfen.")
        if meta["type"] and meta["type"] not in TRADABLE:
            raise ValueError(f"{symbol} ist keine Aktie und kein ETF ({meta['type']}).")
        count = len(fetch_bars(symbol))
    except ValueError:
        raise
    except Exception:
        raise ValueError(f"{symbol}: keine Kursdaten abrufbar. Kürzel prüfen oder später noch einmal versuchen.") from None
    if count < WARMUP + 300:
        raise ValueError(f"{symbol}: nur {count} Handelstage Kursdaten. Das Labor braucht mindestens {WARMUP + 300}.")
    return {"name": meta["name"]}


def _clean(symbols) -> list[str]:
    out = list(dict.fromkeys(str(s).strip().upper() for s in symbols or []))
    if bad := [s for s in out if not _SYMBOL.match(s)]:
        raise ValueError(f"Kein gültiges Kürzel: {', '.join(bad) or '(leer)'}")
    return out


def _is_noop(action: str, symbol: str, aussteigen: bool, base, now: dict) -> bool:
    excluded = now["ausgeschlossen"].get(symbol)
    if action == "aufnehmen":
        return excluded is None and symbol in _select(base, now)
    if action == "ausschliessen":
        return excluded is not None and bool(excluded.get("aussteigen")) == aussteigen
    return excluded is None and symbol not in now["aufgenommen"]


def _rows(rows: list[dict], wanted: dict, fields: dict, base, check: Check) -> list[dict]:
    """Prüft alle Aktien, bevor irgendetwas geschrieben wird."""
    new = []
    for action in ACTIONS:
        for symbol in wanted.get(action, []):
            now = _replay(rows + new)
            aussteigen = action == "ausschliessen" and fields["aussteigen"]
            if _is_noop(action, symbol, aussteigen, base, now):
                continue
            name = (now["aufgenommen"].get(symbol) or {}).get("name", "")
            if action == "aufnehmen" and symbol not in base:
                name = check(symbol).get("name", "")
            new.append({**fields, "id": f"u{len(rows) + len(new) + 1}", "action": action, "symbol": symbol, "name": name,
                        "aussteigen": aussteigen})
    before, after = len(_select(base, _replay(rows))), len(_select(base, _replay(rows + new)))
    if after > MAX_SYMBOLS and after > before:
        raise ValueError(f"Höchstens {MAX_SYMBOLS} Aktien, es wären {after}. Zuerst andere ausschließen.")
    return new


def _append(path: Path, rows: list[dict]) -> None:
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size and not path.read_bytes().endswith(b"\n"):
        text = "\n" + text  # eine abgebrochene Zeile darf die neue nicht mitreißen
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, text.encode("utf-8"))
    finally:
        os.close(fd)


def change_many(path: Path | str, wanted: dict, grund: str, aussteigen: bool = False, by: str = "Denker",
                base: list[str] = (), check: Check = check_symbol) -> list[dict]:
    """Mehrere Änderungen auf einmal, ganz oder gar nicht. Gibt die geschriebenen Zeilen zurück."""
    if unknown := set(wanted) - set(ACTIONS):
        raise ValueError(f"Unbekannte Änderung: {', '.join(unknown)}")
    wanted = {action: _clean(symbols) for action, symbols in wanted.items()}
    all_symbols = [s for symbols in wanted.values() for s in symbols]
    if not all_symbols:
        raise ValueError("Keine Aktie genannt")
    if len(all_symbols) != len(set(all_symbols)):
        raise ValueError("Jede Aktie darf nur einmal vorkommen: aufnehmen oder ausschließen")
    if not str(grund).strip():
        raise ValueError("Ohne Begründung keine Änderung")
    fields = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "grund": str(grund).strip()[:600],
              "aussteigen": bool(aussteigen), "von": by}
    new = _rows(history(path), wanted, fields, list(base), check)
    if new:
        _append(Path(path), new)
    return new


def change(path: Path | str, action: str, symbols: list[str], grund: str, **options) -> list[dict]:
    return change_many(path, {action: symbols}, grund, **options)
