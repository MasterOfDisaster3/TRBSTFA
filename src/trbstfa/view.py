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

from .explain import REGIME_TEXT, reason_text, strategy_text
from .models import Bar
from .regime import REGIMES, classify

VIENNA = ZoneInfo("Europe/Vienna")
REGIME_SHORT = {"aufwaerts": "aufwärts", "abwaerts": "abwärts", "seitwaerts": "seitwärts", "volatil": "volatil",
                "ipo": "Börsengang"}
STALE_MINUTES = 20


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
    if not runner and not broker:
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
    return Snapshot(True, start, runner.get("start_date"), broker.get("cash", start), positions, trades, closed, equity,
                    _events(runner), runner.get("risk_level", 5), runner.get("horizon_end"), runner.get("loss_halt"),
                    equity[-1][0] if equity else None, runner.get("fx_rate_to_eur", 0.92),
                    list(dict.fromkeys([*runner.get("processed", {}), *broker.get("positions", {})])))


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
                buy, sell = strategy_text(e["family"], e["params"])
                out.append(Strategy(sym, regime, f"{e['family']}({', '.join(f'{p:g}' for p in e['params'])})", e["family"], tuple(e["params"]),
                                    buy, sell, e["test"], e["test_buy_hold"], _rule_text(e), e.get("since", "")[:10],
                                    e.get("quelle", "Labor"), stats.get(sym, {}).get(regime)))
    return out


@dataclass(frozen=True)
class Outlook:
    """Was der Bot bei der nächsten Strategieprüfung mit einer Aktie vorhat, nach heutigem Stand."""
    symbol: str
    action: str           # "kaufen", "verkaufen", "halten", "abwarten", "gesperrt"
    why: str
    regime: str | None
    strategy: str | None
    held: bool
    price: float | None
    day_pct: float | None
    trigger_price: float | None = None   # Kurs, ab dem sich die Entscheidung ändert (falls berechenbar)


def outlook(state: Path, symbol: str, bars: list[Bar]) -> Outlook:
    runner, broker = load(state / "runner.json", {}), load(state / "broker.json", {})
    held = symbol in broker.get("positions", {})
    closes = [b.close for b in bars]
    price = closes[-1] if closes else None
    day_pct = (closes[-1] / closes[-2] - 1) * 100 if len(closes) > 1 else None
    regime = classify(closes)[-1] if closes else None
    ipo = runner.get("ipo", {}).get(symbol)
    if ipo:
        return Outlook(symbol, {"kaufen": "kaufen", "verkaufen": "verkaufen"}.get(ipo.get("action"), "halten" if held else "abwarten"),
                       ipo.get("why", ""), "ipo", "Regeln für Börsengänge", held, price, day_pct)
    entry = load(state / "repertoire.json", {}).get(symbol, {}).get(regime) if regime else None
    phase = REGIME_TEXT.get(regime, "Marktlage unbekannt")
    if entry is None:
        why = f"{phase}. Dafür hat noch keine Strategie den Test bestanden"
        return Outlook(symbol, "verkaufen" if held else "abwarten", why + (", deshalb Verkauf" if held else ", deshalb kein Kauf"),
                       regime, None, held, price, day_pct)
    from .strategies import StrategySpec
    spec = StrategySpec(entry["family"], tuple(entry["params"]))
    signal = spec.build()(closes)[-1]
    buy, sell = strategy_text(entry["family"], entry["params"])
    blocked = _blocked(state, runner, symbol)
    if held:
        action, why = ("halten", f"Verkauf, sobald: {sell}") if signal == 1 else ("verkaufen", f"Verkaufssignal: {sell}")
    elif signal != 1:
        action, why = "abwarten", f"Kauf, sobald: {buy}"
    elif blocked:
        action, why = "gesperrt", f"Kaufsignal, aber {blocked}"
    else:
        action, why = "kaufen", f"Kaufsignal: {buy}"
    return Outlook(symbol, action, why, regime, spec.label(), held, price, day_pct, _trigger(spec, closes, signal))


def _blocked(state: Path, runner: dict, symbol: str) -> str | None:
    today = datetime.now(timezone.utc).date().isoformat()
    if runner.get("loss_halt"):
        return "die Verlustgrenze des Depots ist erreicht"
    if runner.get("news_block", {}).get(symbol, "") >= today:
        return f"Käufe sind wegen einer Nachricht bis {runner['news_block'][symbol]} pausiert"
    if runner.get("sold_on", {}).get(symbol) == today:
        return "heute wurde schon verkauft"
    if load(state / "research.json", {}).get(symbol, {}).get("bias") == "negativ":
        return "das Lagebild ist negativ"
    return None


def _trigger(spec, closes: list[float], signal: int) -> float | None:
    """Kurs, bei dem das Signal kippt, gesucht zwischen -15 % und +15 %. Nächstgelegene Stelle, auf 0,1 % genau."""
    price, build = closes[-1], spec.build()
    history = closes[-420:]
    at = lambda f: build(history[:-1] + [price * f])[-1]
    if at(1.0) != signal:  # gekürzte Historie ergibt ein anderes Signal: lieber nichts anzeigen
        history = closes
    for step in range(1, 31):
        for sign in (-1, 1):
            far = 1 + sign * step * 0.005
            if at(far) != signal:
                near = 1 + sign * (step - 1) * 0.005
                for _ in range(4):
                    mid = (near + far) / 2
                    near, far = (near, mid) if at(mid) != signal else (mid, far)
                return price * far
    return None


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
