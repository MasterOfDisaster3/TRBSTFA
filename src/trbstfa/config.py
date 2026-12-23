"""Konfiguration aus config.toml. API-Schlüssel stehen dort nie, sie liegen in vault.py."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .broker import profiles
from .fees import FeeModel
from .models import Mode, Stage
from .risk import RiskConfig


@dataclass(frozen=True)
class BrainConfig:
    provider: str = "rule_based"
    model: str = ""
    api_key_env: str = "TRBSTFA_BRAIN_API_KEY"
    base_url: str | None = None


@dataclass(frozen=True)
class Config:
    mode: Mode = Mode.PORTFOLIO
    stage: Stage = Stage.PAPER
    base_currency: str = "EUR"
    brain: BrainConfig = field(default_factory=BrainConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    fees: FeeModel = field(default_factory=FeeModel)
    broker: str = "paper"
    broker_port: int = 4002  # IB Gateway auf diesem Rechner, Papierkonto
    sell_old: bool = False  # nach einem Brokerwechsel: Bestand im früheren Konto verkaufen statt auslaufen lassen
    starting_cash: float = 10_000.0
    risk_level: int = 5  # Risikoregler 1 (defensiv) bis 10 (spekulativ)
    horizon_days: int = 0  # Anlagehorizont in Tagen, 0 = unbefristet
    horizon_start: str | None = None  # ab wann der Horizont zählt (ISO-Datum), None = Depoteröffnung
    max_loss_pct: float = 0.0  # Verlustgrenze fürs ganze Depot in % des Startkapitals, 0 = aus
    notify_ntfy_topic_env: str = "TRBSTFA_NTFY_TOPIC"


def load_config(path: str | Path) -> Config:
    with open(path, "rb") as fh:
        raw = tomllib.load(fh)
    if any("api_key" == k or k.endswith("_secret") for k in raw.get("brain", {})):
        raise ValueError("API-Schlüssel gehören nicht in config.toml, sondern in die Einstellungen der App oder in eine Umgebungsvariable")
    stage = Stage(raw.get("trading_stage", "paper"))
    if stage is Stage.LIVE:
        raise ValueError("Live-Handel ist in dieser Version noch nicht freigegeben")
    broker = raw.get("broker", {})
    return Config(
        mode=Mode(raw.get("mode", "portfolio")),
        stage=stage,
        base_currency=raw.get("base_currency", "EUR"),
        brain=BrainConfig(**raw.get("brain", {})),
        risk=RiskConfig(**raw.get("risk", {})),
        fees=FeeModel(**raw.get("fees", {})),
        broker=_broker(broker.get("name", "paper")),
        broker_port=int(broker.get("port", 4002)),
        sell_old=broker.get("altes_konto_verkaufen", False) is True,
        starting_cash=float(broker.get("starting_cash", 10_000.0)),
        risk_level=_risk_level(raw.get("risk_level", 5)),
        horizon_days=max(0, int(raw.get("horizon_days", 0))),
        horizon_start=raw.get("horizon_start") or None,
        max_loss_pct=min(100.0, max(0.0, float(raw.get("max_loss_pct", 0)))),
    )


def _broker(name: str) -> str:
    profile = profiles.get(name)
    if profile.status != "bereit":
        raise ValueError(f"{profile.name} ist noch nicht angebunden. Möglich sind: {', '.join(profiles.ready())}")
    return name


def _risk_level(value) -> int:
    level = int(value)
    if not 1 <= level <= 10:
        raise ValueError("risk_level muss zwischen 1 und 10 liegen")
    return level
