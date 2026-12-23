"""Ein Konto je Broker, und der Wechsel zwischen ihnen.

Jedes Konto hat seinen eigenen Ordner mit Buch, Journal und Verlauf, immer gleich aufgebaut. Der Broker ergibt sich aus dem Ordner
(paths.broker_of). Deshalb ist ein Wechsel jederzeit möglich, und kein Konto überschreibt ein anderes. Getrennte Journale passen auch zur
Steuer: Der gleitende Durchschnittspreis gilt in Österreich je Depot.
"""

from __future__ import annotations

import importlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from ..config import Config, load_config
from ..fees import FeeModel
from ..paths import account_dir, broker_of
from . import profiles
from .base import Broker
from .paper import PaperBroker

# Was der Bot gelernt hat, zieht beim Wechsel mit um. Geld, Bestand und Trades bleiben beim alten Konto.
KNOWLEDGE = ("repertoire.json", "research.json", "ipo.json", "learnings.json", "ideas.json")


def empty_runner() -> dict:
    return {"processed": {}, "open": {}, "regime_stats": {}, "closed": []}


def _read(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def _write(path: Path, data) -> None:
    """Ersetzt die Datei in einem Schritt: Ein Abbruch darf kein halbes Buch hinterlassen."""
    tmp = path.with_name(path.name + ".neu")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    os.replace(tmp, path)


def config(path: str | Path | None) -> Config:
    return load_config(path) if path and Path(path).exists() else Config()


def fees_for(broker: str, cfg: Config) -> FeeModel:
    """Paper Trading rechnet mit den eingestellten Gebühren, ein echter Broker mit seinen eigenen."""
    model = profiles.get(broker).gebuehren
    return FeeModel(model, cfg.fees.spread_bps, cfg.fees.slippage_bps) if model else cfg.fees


def open_broker(folder: Path, fees: FeeModel, starting_cash: float, port: int = 4002) -> Broker:
    """Der Broker zum Ordner, mit dem gespeicherten Buch. Bei einem echten Broker entsteht hier die Verbindung."""
    data, broker = _read(folder / "broker.json", {}), broker_of(folder)
    if broker == "paper":
        paper = PaperBroker(cash=starting_cash, fees=fees)  # feste Stops, Trailing-Stop nur bei Börsengängen
        paper.load_state(data)
        return paper
    if broker == "ibkr":
        from .ibkr import IBKRBroker
        return IBKRBroker(data, fees, starting_cash, port=port, refuse=profiles.get(broker).refusal,
                          save=lambda book: _write(folder / "broker.json", book))
    raise ValueError(f"{profiles.get(broker).name} ist noch nicht angebunden")


def check(broker: str, cfg: Config) -> float | None:
    """Prüft die Verbindung und gibt das Dollarguthaben zurück, None beim Paper Trading. Wirft BrokerError, wenn etwas fehlt.
    Leeres Buch und eigene Nummer: Das stört den laufenden Bot nicht und fasst keine Order an."""
    if broker == "paper":
        return None
    from .ibkr import IBKRBroker
    account = IBKRBroker({}, fees_for(broker, cfg), 0.0, port=cfg.broker_port, client_id=18, wait=10.0)
    try:
        return account.dollars()
    finally:
        account.close()


def install(broker: str) -> None:
    """Installiert das Zusatzpaket des Brokers in die Umgebung des Bots. Nur fertige Pakete, dabei läuft kein fremder Code."""
    if broker != "ibkr":
        raise ValueError("Dafür ist kein Zusatzpaket nötig")
    from .ibkr import REQUIREMENT
    try:
        done = subprocess.run([sys.executable, "-m", "pip", "install", "--only-binary", ":all:", "--disable-pip-version-check", REQUIREMENT],
                              capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        raise ValueError("Die Installation dauert zu lange. Bitte die Internetverbindung prüfen und noch einmal versuchen") from None
    if done.returncode:
        lines = (done.stderr or done.stdout).strip().splitlines()
        raise ValueError(f"Das Zusatzpaket ließ sich nicht installieren: {lines[-1][:200] if lines else 'unbekannter Grund'}")
    importlib.invalidate_caches()


def held(folder: Path) -> list[str]:
    return sorted(_read(folder / "broker.json", {}).get("positions", {}))


def notice(state: Path, now: str, to: str, sell: bool) -> str:
    """Was ein Wechsel bedeutet, für die Rückfrage an den Menschen."""
    old, new, stocks = profiles.get(now).name, profiles.get(to).name, held(account_dir(state, now))
    text = f"Bei {old} kauft der Bot nichts mehr. "
    if stocks:
        names = " und ".join(filter(None, [", ".join(stocks[:-1]), stocks[-1]]))
        text += f"{names} " + ("verkauft er dort, sobald die Börse offen ist. " if sell else "hält er dort bis zum Stop oder Ziel. ")
    return text + f"Bei {new} kauft er erst, wenn alle Strategien mit den neuen Gebühren neu berechnet sind."


def winding_down(state: Path, active: str) -> list[Path]:
    """Frühere Konten, in denen noch Aktien liegen. Dort kauft der Bot nichts mehr, Stop und Ziel gelten weiter."""
    folders = (account_dir(state, b) for b in profiles.ready() if b != active)
    return [f for f in folders if _holds(f)]


def _holds(folder: Path) -> bool:
    book = _read(folder / "broker.json", {})
    return bool(book.get("positions") or book.get("auftraege"))


def switch(config_path: Path, state: Path, to: str, sell: bool = False) -> dict:
    """Wechselt den Broker. Hier ändert sich nur config.toml und der Ordner des neuen Kontos, alles Weitere macht der Bot in `follow`.
    So kann der Wechsel nicht verloren gehen, auch wenn der Bot gerade mitten in einem Durchlauf ist."""
    from ..settings import set_values
    profile, now = profiles.get(to), config(config_path).broker
    if profile.status != "bereit":
        raise ValueError(f"{profile.name} ist noch nicht angebunden")
    if to == now:
        raise ValueError(f"{profile.name} ist schon ausgewählt")
    old, new = account_dir(state, now), account_dir(state, to)
    _private(new)
    symbols = _move_knowledge(old, new)
    if not (new / "runner.json").exists():
        _write(new / "runner.json", empty_runner() | {"auslauf": {"verkaufen": False}})
    set_values(config_path, [("broker", "name", json.dumps(to)), ("broker", "altes_konto_verkaufen", json.dumps(sell))])
    return {"von": now, "nach": to, "im_alten_konto": held(old), "neu_rechnen": symbols}


def follow(state: Path, cfg: Config) -> None:
    """Bringt die Konten auf den Stand von config.toml: Nur beim ausgewählten Broker wird gekauft, alle anderen sind im Auslauf.
    Wird ein Konto wieder das ausgewählte, rechnet der Bot dort zuerst alle Strategien mit dessen Gebühren neu."""
    for broker in profiles.ready():
        folder = account_dir(state, broker)
        if not (folder / "runner.json").exists():
            continue
        runner = _read(folder / "runner.json", {})
        was, want = runner.get("auslauf"), None if broker == cfg.broker else {"verkaufen": cfg.sell_old}
        if was == want:
            continue
        runner["auslauf"] = want
        if want is None:
            del runner["auslauf"]
            runner["relab"] = _known(folder)
        _write(folder / "runner.json", runner)


def _private(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    if broker_of(folder) != "paper":
        for path in (folder, folder.parent):
            path.chmod(0o700)


def _move_knowledge(old: Path, new: Path) -> list[str]:
    for name in KNOWLEDGE:
        if (old / name).exists():
            shutil.copyfile(old / name, new / name)
    return _known(new)


def _known(folder: Path) -> list[str]:
    return sorted(s for s in _read(folder / "repertoire.json", {}) if not s.startswith("_"))
