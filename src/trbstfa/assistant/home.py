"""Findet Einstellungen und Zustand des Bots, egal aus welchem Ordner die CLI gestartet wird."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .. import notes
from ..config import load_config
from ..paths import account_dir, data_dir


@dataclass(frozen=True)
class Home:
    config: Path
    state: Path

    @property
    def data(self) -> Path:
        """Private Daten, nie im öffentlich hochgeladenen state-Ordner."""
        return data_dir(self.state)

    @property
    def notes(self) -> Path:
        return notes.default_path(self.state)

    @property
    def pending(self) -> Path:
        """Vorschlag, der auf `trbstfa confirm` wartet (für Programme, die nicht selbst nachfragen können)."""
        return self.data / "vorschlag.json"

    @property
    def ideas(self) -> Path:
        return self.data / "ideen.jsonl"

    @property
    def versuche(self) -> Path:
        return self.data / "versuche.jsonl"

    @property
    def memory(self) -> Path:
        return self.data / "gedaechtnis.jsonl"

    @property
    def thinker_log(self) -> Path:
        return self.data / "denker.jsonl"


def _ours(root: Path) -> bool:
    """config.toml heißen auch fremde Dateien, etwa die von Codex."""
    if (root / "state" / "runner.json").exists():
        return True
    try:
        return "risk_level" in (root / "config.toml").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False


def broker_name(config: Path, otherwise: str = "paper") -> str:
    """Der ausgewählte Broker. Eine unlesbare config.toml meldet der Aufrufer, wenn er sie wirklich braucht."""
    try:
        return load_config(config).broker
    except (OSError, ValueError):
        return otherwise


def find_home(config: str | Path | None = None, state: str | Path | None = None) -> Home:
    """Reihenfolge: ausdrückliche Angabe, TRBSTFA_HOME, aktueller Ordner, Ordner des installierten Programms.
    Ohne ausdrückliche Angabe zeigt der Zustand auf das Konto des ausgewählten Brokers."""
    roots = [Path(os.environ["TRBSTFA_HOME"]).expanduser()] if os.environ.get("TRBSTFA_HOME") else []
    roots += [Path.cwd(), Path(__file__).resolve().parents[3]]
    root = next((r for r in roots if _ours(r)), roots[0])
    path = Path(config).expanduser().resolve() if config else (root / "config.toml").resolve()
    return Home(path, Path(state).expanduser().resolve() if state else account_dir(root / "state", broker_name(path)))
