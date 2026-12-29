"""Wo Privates liegt. Der Ordner state ist öffentlich, data daneben nicht."""

from __future__ import annotations

from pathlib import Path

ACCOUNTS = "konten"  # data/konten/<Broker>: Buch, Journal und Verlauf eines echten Brokerkontos


def data_dir(state: Path | str) -> Path:
    """Der private Ordner zum Zustand des Bots, auch wenn dieser Zustand selbst schon in data/konten/<Broker> liegt."""
    state = Path(state).resolve()
    if broker_of(state) != "paper":
        return state.parent.parent
    return state.parent / "data"


def broker_of(state: Path | str) -> str:
    """Zu welchem Broker ein Zustandsordner gehört. So landen Kontodaten nie im öffentlichen Ordner."""
    state = Path(state).resolve()
    return state.name if state.parent.name == ACCOUNTS and state.parent.parent.name == "data" else "paper"


def account_dir(state: Path | str, broker: str) -> Path:
    """Der Ordner eines Brokers. Paper Trading bleibt in state, jeder andere bekommt seinen eigenen unter data."""
    state = Path(state).resolve()
    if broker == broker_of(state):
        return state
    return data_dir(state).parent / "state" if broker == "paper" else data_dir(state) / ACCOUNTS / broker
