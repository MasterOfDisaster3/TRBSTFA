"""Einstellungen des Anwenders: lesen, prüfen, in config.toml schreiben.

Einziger Schreibweg für Risikostufe, Anlagehorizont und Verlustgrenze. Chat, MCP-Werkzeuge und spätere
Oberflächen erzeugen nur einen Vorschlag (`Proposal`); geschrieben wird erst nach Bestätigung durch den Menschen.
Kommentare und alle übrigen Schlüssel der config.toml bleiben erhalten.
"""

from __future__ import annotations

import math
import os
import re
import tomllib
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from pathlib import Path

from .config import load_config

MAX_HORIZON_DAYS = 365 * 40


@dataclass(frozen=True)
class Settings:
    risk_level: int = 5
    horizon_days: int = 0            # 0 = unbefristet
    horizon_start: str | None = None  # Tag, ab dem der Horizont zählt (ISO); None = Depoteröffnung
    max_loss_pct: float = 0.0        # Verlustgrenze fürs ganze Depot in % des Startkapitals, 0 = aus
    starting_cash: float = 10_000.0  # gilt nur beim Eröffnen eines neuen Depots

    @property
    def horizon_end(self) -> str | None:
        if not self.horizon_days or not self.horizon_start:
            return None
        return (date.fromisoformat(self.horizon_start) + timedelta(days=self.horizon_days)).isoformat()


@dataclass(frozen=True)
class Proposal:
    """Vorschlag der KI. Wirkt erst nach `apply`."""
    old: Settings
    new: Settings
    reason: str = ""
    target: float | None = None      # gewünschter Endbetrag, nur zur Berechnung der Chancen
    capital: float | None = None     # Betrag, mit dem gerechnet wurde
    warnings: list[str] = field(default_factory=list)

    @property
    def needs_risk_ack(self) -> bool:
        return self.new.risk_level >= 7

    def changes(self) -> list[tuple[str, str, str]]:
        rows = [("Risikostufe", f"{self.old.risk_level} von 10", f"{self.new.risk_level} von 10"),
                ("Anlagehorizont", horizon_text(self.old), horizon_text(self.new)),
                ("Verlustgrenze", loss_text(self.old), loss_text(self.new))]
        if self.new.starting_cash != self.old.starting_cash:
            rows.append(("Startkapital", money(self.old.starting_cash), money(self.new.starting_cash)))
        return rows


def money(value: float) -> str:
    """12345.6 -> 12.346 (deutsche Schreibweise, ohne Nachkommastellen)."""
    return f"{value:,.0f}".replace(",", ".")


def number(value: float, digits: int = 1) -> str:
    return f"{value:,.{digits}f}".replace(",", "\0").replace(".", ",").replace("\0", ".")


def horizon_text(s: Settings) -> str:
    if not s.horizon_days:
        return "unbefristet"
    end = s.horizon_end
    return f"{s.horizon_days} Tage" + (f", bis {date.fromisoformat(end):%d.%m.%Y}" if end else "")


def summary(s: Settings) -> str:
    return f"Stufe {s.risk_level}, Horizont {horizon_text(s)}, Verlustgrenze {loss_text(s)}"


def loss_text(s: Settings) -> str:
    return f"{number(s.max_loss_pct, 0 if s.max_loss_pct == int(s.max_loss_pct) else 1)} %" if s.max_loss_pct else "keine"


def validate(s: Settings) -> Settings:
    if not 1 <= s.risk_level <= 10:
        raise ValueError("Die Risikostufe muss zwischen 1 und 10 liegen")
    if not 0 <= s.horizon_days <= MAX_HORIZON_DAYS:
        raise ValueError("Der Anlagehorizont muss zwischen 0 (unbefristet) und 40 Jahren liegen")
    if s.max_loss_pct and not 1 <= s.max_loss_pct <= 100:
        raise ValueError("Die Verlustgrenze muss zwischen 1 und 100 % liegen (0 = keine)")
    if not math.isfinite(s.starting_cash) or s.starting_cash <= 0:
        raise ValueError("Das Startkapital muss größer als 0 sein")
    if s.horizon_start:
        date.fromisoformat(s.horizon_start)
    return s


def read(path: str | Path) -> Settings:
    path = Path(path)
    if not path.exists():
        return Settings()
    cfg = load_config(path)
    return Settings(cfg.risk_level, cfg.horizon_days, cfg.horizon_start, cfg.max_loss_pct, cfg.starting_cash)


_NEW_FILE = """# Erzeugt von TRB-STFA. API-Schlüssel gehören nicht hierher, sondern in die Einstellungen der App.
mode = "portfolio"
trading_stage = "paper"
base_currency = "EUR"

[broker]
name = "paper"

[brain]
provider = "rule_based"
"""


def _set_key(text: str, section: str | None, key: str, literal: str) -> str:
    """Setzt key = literal in der Sektion (None = oberster Bereich); übrige Zeilen bleiben, wie sie sind."""
    lines = text.splitlines()
    header = re.compile(r"^\s*\[+\s*([^\]]+?)\s*\]+")
    start, end = 0, len(lines)
    if section is None:
        end = next((i for i, line in enumerate(lines) if header.match(line)), len(lines))
    else:
        found = next((i for i, line in enumerate(lines) if (m := header.match(line)) and m[1] == section), None)
        if found is None:
            return "\n".join(lines + ["", f"[{section}]", f"{key} = {literal}"]) + "\n"
        start = found + 1
        end = next((i for i in range(start, len(lines)) if header.match(lines[i])), len(lines))
    pattern = re.compile(rf"^(\s*){re.escape(key)}\s*=")
    for i in range(start, end):
        if pattern.match(lines[i]):
            comment = re.search(r"\s+#.*$", lines[i])
            lines[i] = f"{key} = {literal}" + (comment[0] if comment else "")
            return "\n".join(lines) + "\n"
    while end > start and not lines[end - 1].strip():
        end -= 1
    lines.insert(end, f"{key} = {literal}")
    return "\n".join(lines) + "\n"


def set_values(path: str | Path, values: list[tuple[str | None, str, str]]) -> Path:
    """Schreibt mehrere Schlüssel auf einmal. Die Datei wird erst ersetzt, wenn sie sich danach fehlerfrei laden lässt."""
    path = Path(path)
    text = path.read_text() if path.exists() else _NEW_FILE
    for section, key, literal in values:
        text = _set_key(text, section, key, literal)
    tomllib.loads(text)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".neu")
    tmp.write_text(text)
    try:
        load_config(tmp)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return path


def write(path: str | Path, s: Settings) -> Path:
    validate(s)
    return set_values(path, [
        (None, "risk_level", str(s.risk_level)),
        (None, "horizon_days", str(s.horizon_days)),
        (None, "horizon_start", f'"{s.horizon_start or ""}"'),
        (None, "max_loss_pct", f"{s.max_loss_pct:g}"),
        ("broker", "starting_cash", f"{s.starting_cash:.2f}"),
    ])


def propose(old: Settings, *, risk_level: int | None = None, horizon_days: int | None = None,
            max_loss_pct: float | None = None, starting_cash: float | None = None, target: float | None = None,
            capital: float | None = None, reason: str = "", today: date | None = None) -> Proposal:
    """Baut aus den Angaben der KI einen geprüften Vorschlag. Nicht genannte Werte bleiben unverändert."""
    new = old
    if risk_level is not None:
        new = replace(new, risk_level=int(risk_level))
    if horizon_days is not None and (int(horizon_days) != old.horizon_days or not old.horizon_start):
        days = int(horizon_days)
        new = replace(new, horizon_days=days,
                      horizon_start=(today or date.today()).isoformat() if days else None)
    if max_loss_pct is not None:
        new = replace(new, max_loss_pct=float(max_loss_pct))
    if starting_cash is not None:
        new = replace(new, starting_cash=float(starting_cash))
    validate(new)
    return Proposal(old, new, reason.strip()[:600], target, capital)


def apply(path: str | Path, proposal: Proposal, *, risk_ack: bool = False) -> Settings:
    if proposal.needs_risk_ack and not risk_ack:
        raise ValueError("Für Stufe 7 bis 10 muss der Risikohinweis bestätigt werden")
    write(path, proposal.new)
    return proposal.new
