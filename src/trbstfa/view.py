"""Blick auf den Bot, ohne Oberfläche: Depot, Verlauf, Strategien, nächste Entscheidungen, Kerzen.

Liest nur. Terminal, Werkzeuge des Agenten und die spätere App zeigen dadurch dieselben Zahlen.
"""

from __future__ import annotations

import json
import sqlite3
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import universe
from .explain import reason_text, strategy_text
from .models import Bar
from .regime import REGIMES
from .strategies import StrategySpec

VIENNA = ZoneInfo("Europe/Vienna")
REGIME_SHORT = {"aufwaerts": "aufwärts", "abwaerts": "abwärts", "seitwaerts": "seitwärts", "volatil": "volatil",
                "ipo": "Börsengang"}
STALE_MINUTES = 20
SELL_RULE = "am Stop oder am Ziel, beide beim Kauf aus dem Chart bestimmt"


def load(path: Path, default):
    """JSON lesen. Der Bot schreibt nebenher, deshalb bei halb geschriebener Datei kurz warten."""
    for attempt in range(4):
        if not path.exists():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            time.sleep(0.05 * (attempt + 1))
    return default


@dataclass(frozen=True)
class Position:
    symbol: str
    quantity: float
    avg_price: float
    price: float
    stop: float | None
    target: float | None
    trailing_pct: float | None
    why: str
    regime: str | None
    strategy: str | None

    @property
    def value(self) -> float:
        return self.quantity * self.price

    @property
    def pnl(self) -> float:
        return self.quantity * (self.price - self.avg_price)

    @property
    def pnl_pct(self) -> float:
        return (self.price / self.avg_price - 1) * 100


@dataclass(frozen=True)
class Trade:
    time: datetime
    symbol: str
    side: str        # "Kauf" oder "Verkauf"
    quantity: float
    price: float
    fees: float
    reason: str      # Klartext


@dataclass(frozen=True)
class Closed:
    day: str
    symbol: str
    pnl: float
    pnl_pct: float | None
    strategy: str | None
    regime: str | None


@dataclass
class Snapshot:
    exists: bool
    start: float = 10_000.0
    start_date: str | None = None
    cash: float = 0.0
    positions: list[Position] = field(default_factory=list)
    trades: list[Trade] = field(default_factory=list)      # neueste zuerst
    closed: list[Closed] = field(default_factory=list)     # neueste zuerst
    equity: list[tuple[datetime, float]] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)       # neueste zuerst
    risk_level: int = 5
    horizon_end: str | None = None
    loss_halt: dict | None = None
    updated: datetime | None = None
    fx_to_eur: float = 0.92
    watchlist: list[str] = field(default_factory=list)
    checked: datetime | None = None   # wann zuletzt jemand die Kurse geprüft hat, der Rechner oder GitHub
    late: bool = False                # zu lange her, siehe pruefung()

    @property
    def late_text(self) -> str:
        return (f"Die Kurse wurden zuletzt am {self.checked.astimezone(VIENNA):%d.%m. um %H:%M} Uhr geprüft. Stops und Ziele wirken erst "
                "beim nächsten Lauf.") if self.late and self.checked else ""

    @property
    def total(self) -> float:
        return self.cash + sum(p.value for p in self.positions)

    @property
    def pnl(self) -> float:
        return self.total - self.start

    @property
    def return_pct(self) -> float:
        return (self.total / self.start - 1) * 100

    @property
    def day_change(self) -> float | None:
        """Veränderung gegenüber dem letzten Stand vor heute (Wiener Zeit)."""
        today = datetime.now(VIENNA).date()
        before = [v for t, v in self.equity if t.astimezone(VIENNA).date() < today]
        return self.total - before[-1] if before else None

    @property
    def max_drawdown_pct(self) -> float:
        peak, worst = self.start, 0.0
        for _, value in self.equity:
            peak = max(peak, value)
            worst = max(worst, (1 - value / peak) * 100)
        return worst

    @property
    def stale(self) -> bool:
        """Der Dauerbetrieb schreibt alle paar Minuten. Bleibt das aus, läuft er vermutlich nicht."""
        return self.updated is None or datetime.now(timezone.utc) - self.updated > timedelta(minutes=STALE_MINUTES)


def fills(state: Path) -> list[Trade]:
    """Alle Ausführungen, neueste zuerst. Öffnet das Journal nur lesend."""
    path = state / "journal.sqlite"
    if not path.exists():
        return []
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)
    try:
        rows = conn.execute("SELECT time, symbol, side, quantity, price, fees, order_reason FROM fills ORDER BY time DESC, id DESC").fetchall()
    finally:
        conn.close()
    return [Trade(datetime.fromisoformat(t), s, "Kauf" if side == "buy" else "Verkauf", q, p, f, reason_text(r))
            for t, s, side, q, p, f, r in rows]


def snapshot(state: Path) -> Snapshot:
    runner, broker = load(state / "runner.json", {}), load(state / "broker.json", {})
    if not broker and not {"start_capital", "checked"} & set(runner):  # vor dem ersten Lauf, etwa gleich nach einem Brokerwechsel
        return Snapshot(False)
    from .dashboard import _events
    trades, prices, opened = fills(state), broker.get("last_prices", {}), runner.get("open", {})
    start = runner.get("start_capital", 10_000.0)
    positions = []
    for symbol, p in sorted(broker.get("positions", {}).items()):
        buy = next((t for t in trades if t.symbol == symbol and t.side == "Kauf"), None)
        info = opened.get(symbol, {})
        positions.append(Position(symbol, p["quantity"], p["avg_price"], prices.get(symbol, p["avg_price"]), p.get("stop_loss"),
                                  p.get("take_profit"), p["trail_pct"] * 100 if p.get("trail_pct") else None,
                                  buy.reason if buy else "–", info.get("regime"), info.get("strategy")))
    closed = [Closed(c.get("day", ""), c["symbol"], c["pnl"], c["pnl"] / c["cost"] * 100 if c.get("cost") else None,
                     c.get("strategy"), c.get("regime")) for c in reversed(runner.get("closed", []))]
    equity = [(datetime.fromisoformat(e["time"]), e["equity"]) for e in runner.get("equity_curve", [])]
    check = pruefung(state, datetime.now(timezone.utc)) or {"zuletzt": None, "warnung": False}
    return Snapshot(True, start, runner.get("start_date"), broker.get("cash", start), positions, trades, closed, equity,
                    _events(runner), runner.get("risk_level", 5), runner.get("horizon_end"), runner.get("loss_halt"),
                    equity[-1][0] if equity else None, runner.get("fx_rate_to_eur", 0.92),
                    list(dict.fromkeys([*((runner.get("auswahl") or {}).get("aktien") or runner.get("processed", {})),
                                        *broker.get("positions", {})])),
                    datetime.fromisoformat(check["zuletzt"]) if check["zuletzt"] else None, check["warnung"])


def ago(minutes: int) -> str:
    days, hours, rest = minutes // 1440, minutes // 60 % 24, minutes % 60
    return f"{days} T. {hours} Std." if days else f"{hours} Std. {rest} Min." if hours else f"{rest} Min."


def pruefung(state: Path, now: datetime) -> dict | None:
    """Wann zuletzt Kurse für das ganze Portfolio da waren und ob das zu lange her ist. None, bevor der Bot einmal lief."""
    from .monitor import trading
    from .twelve import last_close
    runner = load(state / "runner.json", {})
    last = runner.get("checked") or next(({"time": e["time"], "by": ""} for e in reversed(runner.get("equity_curve", []))), None)
    if not last:
        return None
    seen = datetime.fromisoformat(last["time"])
    minutes = max(0, int((now - seen).total_seconds() // 60))
    # Nachts und am Wochenende zählt nur, ob der letzte Börsentag bis zum Schluss geprüft ist
    warn = minutes > (30 if trading(now) else 90) and (trading(now) or seen < last_close(now))
    return {"zuletzt": last["time"], "minuten": minutes, "wer": last["by"], "warnung": warn,
            "text": f"Seit {ago(minutes)} hat niemand die Kurse geprüft. Stops und Ziele wirken erst beim nächsten Lauf." if warn else ""}


SELECTION_TITLES = {"aufnehmen": "Aktie aufgenommen", "ausschliessen": "Aktie ausgeschlossen", "zuruecksetzen": "Auswahl zurückgesetzt"}


def selection_history(state: Path) -> list[dict]:
    """Änderungen an der Aktienliste für den Verlauf, neueste zuerst. Privat: enthält die Gründe."""
    return [{"time": datetime.fromisoformat(r["time"]), "title": SELECTION_TITLES[r["action"]], "symbol": r["symbol"],
             "text": r.get("grund", "") + ("\nPosition wird verkauft" if r.get("aussteigen") else "")}
            for r in reversed(universe.history(universe.default_path(state)))]


@dataclass(frozen=True)
class Strategy:
    symbol: str
    regime: str
    label: str
    family: str
    params: tuple
    buy_when: str
    sell_when: str
    test: dict
    test_buy_hold: dict
    refuted_when: str
    since: str
    source: str
    paper: dict | None


def strategies(state: Path, symbol: str | None = None) -> list[Strategy]:
    from .dashboard import _rule_text
    repertoire = load(state / "repertoire.json", {})
    stats = load(state / "runner.json", {}).get("regime_stats", {})
    out = []
    for sym, entries in repertoire.items():
        if sym.startswith("_") or symbol not in (None, sym):
            continue
        for regime in REGIMES:
            e = entries.get(regime)
            if e:
                buy, _ = strategy_text(e["family"], e["params"])
                out.append(Strategy(sym, regime, StrategySpec.of(e).title(), e["family"], tuple(e["params"]),
                                    buy, SELL_RULE, e["test"], e["test_buy_hold"], _rule_text(e), e.get("since", "")[:10],
                                    e.get("quelle", "Labor"), stats.get(sym, {}).get(regime)))
    return out


def next_actions(state: Path, symbol: str, bars: list[Bar], now: datetime | None = None) -> list[dict]:
    """Was der Bot mit einer Aktie vorhat (siehe plan.next_actions). Der erste Eintrag gilt beim heutigen Kurs."""
    from .plan import next_actions as compute
    rows = compute(state, symbol, bars, now)
    if load(state / "runner.json", {}).get("loss_halt"):
        for row in rows:
            if row["action"] == "kaufen":
                row["blocked"] = "Die Verlustgrenze des Depots ist erreicht, der Bot kauft nichts"
    return rows


class Bars:
    """Tageskerzen mit kurzem Zwischenspeicher. Ohne Netz: die lokal mitgeschriebenen Kerzen des Bots."""

    def __init__(self, state: Path, fetch=None, max_age: float = 300.0):
        self.state, self.fetch, self.max_age = state, fetch, max_age
        self._cache: dict[str, tuple[float, list[Bar], str]] = {}

    def get(self, symbol: str) -> list[Bar]:
        return self.with_source(symbol)[0]

    def with_source(self, symbol: str) -> tuple[list[Bar], str]:
        """(Kerzen, Herkunft). Wirft den Abruffehler, wenn auch lokal nichts liegt."""
        cached = self._cache.get(symbol)
        if cached and time.monotonic() - cached[0] < self.max_age:
            return cached[1], cached[2]
        fetch = self.fetch
        if fetch is None:
            from .data import fetch_bars as fetch
        try:
            bars, source = fetch(symbol), "Yahoo Finance"
        except Exception:
            bars, source = self._recorded(symbol), "lokal mitgeschrieben"
            if not bars:
                raise
        self._cache[symbol] = (time.monotonic(), bars, source)
        return bars, source

    def _recorded(self, symbol: str) -> list[Bar]:
        from .record import default_dir
        path, rows = default_dir(self.state) / "bars-1d.jsonl", {}
        if path.exists():
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    if r.get("s") == symbol:
                        rows[r["t"]] = Bar(datetime.fromisoformat(r["t"]), r["o"], r["h"], r["l"], r["c"], r.get("v") or 0.0)
        return [rows[k] for k in sorted(rows)]
