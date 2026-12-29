"""Jede Mitteilung, die der Bot verschickt hat, zum Nachlesen: wann, warum und wie das Depot da stand.

Aufgeschrieben werden sie beim Verschicken in runner.json (paper_runner.py). Meldet sich der Broker nicht, steht kein Depotwert dabei, dann
gilt der letzte bekannte.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .notify import GAIN_STEPS, LOSS_STEPS
from .view import load

CHANNELS = {"Mac": "am Mac", "ntfy": "aufs Handy"}


def overview(state: Path) -> dict:
    runner = load(state / "runner.json", {})
    return {"liste": [_row(n, runner) for n in reversed(runner.get("notifications", [])) if n.get("time")], "regel": rule()}


def rule() -> str:
    steps = lambda values: ", ".join(f"{v:+d}".replace("-", "−") for v in values[:3])
    return (f"Der Bot meldet sich, wenn dein Depot seit dem Start eine Schwelle erreicht: {steps(GAIN_STEPS)} % und weiter oder "
            f"{steps(LOSS_STEPS)} % und weiter, jede nur einmal. Außerdem, wenn ein Broker nicht erreichbar ist.")


def _row(n: dict, runner: dict) -> dict:
    at, value, start = datetime.fromisoformat(n["time"]), n.get("wert"), runner.get("start_capital")
    if value is None:
        value = next((e["equity"] for e in reversed(runner.get("equity_curve", [])) if datetime.fromisoformat(e["time"]) <= at), None)
    change = n.get("rendite_pct")
    if change is None and value is not None and start:
        change = (value / start - 1) * 100
    return {"t": int(at.timestamp()), "art": n.get("art", ""), "titel": n["title"], "text": n["body"], "wert": value,
            "rendite_pct": None if change is None else round(change, 2), "wohin": " und ".join(CHANNELS.get(c, c) for c in n.get("channels", []))}
