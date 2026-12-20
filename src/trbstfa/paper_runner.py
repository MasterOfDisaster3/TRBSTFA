"""Täglicher Paper-Trading-Lauf und wöchentlicher Laborlauf mit gespeichertem Zustand.

Zustand liegt in einem Ordner (Standard: state/):
- repertoire.json  Strategien je Aktie und Marktlage, mit Historie
- broker.json      Cash und Positionen des Paper-Kontos
- runner.json      zuletzt verarbeiteter Handelstag, offene Trades, Ergebnisse je Marktlage
- journal.sqlite   alle Ausführungen (Grundlage für den Steuerbericht)
- lab_report.md / paper_report.md  lesbare Berichte
"""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .brain.base import Brain
from .broker import PaperBroker
from .broker.paper import _Position
from .data import fetch_bars
from .engine import Engine, StepResult
from .fees import FeeModel
from .journal import Journal
from .lab import pooled_ranking, research_symbol, update_repertoire
from .models import Bar, MarketSnapshot, Mode, Proposal, Side
from .regime import classify
from .risk import RiskConfig, RiskManager
from .strategies import StrategySpec

DEFAULT_WATCHLIST = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "JPM", "XOM", "KO", "SPY"]
STOP_PCT = 0.08
TARGET_PCT = 0.30
BENCHMARK = "SPY"


def _summary(broker: PaperBroker, runner: dict, benchmark_pct: float | None) -> list[str]:
    """Kopf jedes Berichts: Startkapital, Positionen, Cash, Gesamtwert und Rendite."""
    start = runner["start_capital"]
    positions = broker.equity() - broker.cash
    total = broker.equity()
    ret = (total / start - 1) * 100
    fx = broker.fx_rate_to_eur
    rows = [
        f"# Paper-Trading {datetime.now(timezone.utc):%Y-%m-%d} (Spielgeld, keine echten Orders)",
        "",
        f"Depot eröffnet am {runner['start_date']}.",
        "",
        "| Kennzahl | USD | EUR |",
        "| --- | --- | --- |",
        f"| Startkapital | {start:,.2f} | {start * fx:,.2f} |",
        f"| Marktwert Portfolio | {positions:,.2f} | {positions * fx:,.2f} |",
        f"| Liquidität (Cash) | {broker.cash:,.2f} | {broker.cash * fx:,.2f} |",
        f"| **Depotwert gesamt** | **{total:,.2f}** | **{total * fx:,.2f}** |",
        f"| **Performance seit Start** | **{total - start:+,.2f} ({ret:+.2f} %)** | |",
    ]
    if benchmark_pct is not None:
        rows.append(f"| Vergleich S&P 500 (SPY) seit Start | {benchmark_pct:+.2f} % | |")
    rows.append(f"\nEUR umgerechnet zum aktuellen Kurs 1 USD = {fx:.4f} EUR.")
    return rows


def _load(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def _save(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str))


class RepertoireBrain(Brain):
    """Gehirn ohne KI: wählt aus dem Repertoire die Strategie für die aktuelle Marktlage."""

    def __init__(self, repertoire: dict, holdings: dict[str, float]):
        self.repertoire, self.holdings = repertoire, holdings
        self.last_regime: dict[str, str | None] = {}
        self.last_strategy: dict[str, str | None] = {}

    def propose(self, snapshot: MarketSnapshot, mode: Mode):  # type: ignore[override]
        closes = [b.close for b in snapshot.bars["1d"]]
        regime = classify(closes)[-1]
        entry = self.repertoire.get(snapshot.symbol, {}).get(regime) if regime else None
        self.last_regime[snapshot.symbol] = regime
        spec = StrategySpec(entry["family"], tuple(entry["params"])) if entry else None
        self.last_strategy[snapshot.symbol] = spec.label() if spec else None
        wants_in = bool(spec and spec.build()(closes)[-1] == 1)
        held = self.holdings.get(snapshot.symbol, 0) > 0
        price = snapshot.price
        if held and not wants_in:
            why = f"{regime}: {spec.label()} steigt aus" if spec else f"{regime}: keine Strategie für diese Marktlage"
            return Proposal(snapshot.symbol, Side.SELL, 1.0, price, None, None, why)
        if not held and wants_in:
            return Proposal(snapshot.symbol, Side.BUY, 0.8, price, price * (1 - STOP_PCT),
                            price * (1 + TARGET_PCT), f"{regime}: {spec.label()}")
        return None

    def _complete(self, system: str, user: str) -> str:  # pragma: no cover
        raise NotImplementedError


def _broker_from_state(data: dict, fees: FeeModel, starting_cash: float) -> PaperBroker:
    broker = PaperBroker(cash=data.get("cash", starting_cash), fees=fees)
    broker.positions = {s: _Position(**p) for s, p in data.get("positions", {}).items()}
    broker.last_prices = data.get("last_prices", {})
    return broker


def _broker_to_state(broker: PaperBroker) -> dict:
    return {"cash": broker.cash, "positions": {s: asdict(p) for s, p in broker.positions.items()},
            "last_prices": broker.last_prices}


def run_lab(state_dir: Path, watchlist: list[str], fetch=fetch_bars, fees: FeeModel | None = None) -> str:
    fees = fees or FeeModel()
    state_dir.mkdir(parents=True, exist_ok=True)
    rep_path = state_dir / "repertoire.json"
    repertoire = _load(rep_path, {})
    runner = _load(state_dir / "runner.json", {})
    lines = [f"# Laborbericht {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC", "",
             "| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Hinweis |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    series: dict[str, list[float]] = {}
    for symbol in watchlist:
        try:
            series[symbol] = [b.close for b in fetch(symbol)]
        except Exception as exc:  # Datenquelle ausgefallen: Aktie diesmal überspringen
            lines.append(f"| {symbol} | – | Fehler | – | – | – | – | {exc} |")
    ranking = pooled_ranking(series, fees)
    for symbol, closes in series.items():
        report = research_symbol(symbol, closes, fees, repertoire.get(symbol, {}),
                                 runner.get("regime_stats", {}).get(symbol, {}), ranking=ranking)
        update_repertoire(repertoire, report)
        for o in report.outcomes:
            ev = o.evaluation
            if ev:
                lines.append(f"| {symbol} | {o.regime} | {o.action} | {ev.spec.label()} | {ev.test.net_return_pct:.1f} | "
                             f"{ev.test_bh.net_return_pct:.1f} | {ev.test.sharpe:.2f} / {ev.test_bh.sharpe:.2f} | {o.note} |")
            else:
                lines.append(f"| {symbol} | {o.regime} | {o.action} | – | – | – | – | {o.note} |")
    _save(rep_path, repertoire)
    from .pine import to_pine
    pine_dir = state_dir / "pine"
    pine_dir.mkdir(exist_ok=True)
    for symbol, entries in repertoire.items():
        if symbol != "_history" and entries:
            (pine_dir / f"{symbol}.pine").write_text(to_pine(symbol, entries))
    text = "\n".join(lines) + "\n"
    (state_dir / "lab_report.md").write_text(text)
    return text


def run_paper_step(state_dir: Path, watchlist: list[str], fetch=fetch_bars, fees: FeeModel | None = None,
                   starting_cash: float = 10_000.0, fx_symbol: str = "EURUSD=X", intraday: bool = False) -> str:
    """Tageslauf (nach Börsenschluss): Strategien entscheiden über Käufe und Verkäufe.
    Intraday-Lauf (alle 15 Minuten während der Handelszeit): nur Kurse aktualisieren und
    offene Orders (Stop-Loss, Take-Profit) prüfen; keine neuen Strategie-Entscheidungen."""
    fees = fees or FeeModel()
    state_dir.mkdir(parents=True, exist_ok=True)
    repertoire = _load(state_dir / "repertoire.json", {})
    runner = _load(state_dir / "runner.json", {"processed": {}, "open": {}, "regime_stats": {}, "closed": []})
    broker = _broker_from_state(_load(state_dir / "broker.json", {}), fees, starting_cash)
    journal = Journal(state_dir / "journal.sqlite")

    try:
        broker.fx_rate_to_eur = 1 / fetch(fx_symbol)[-1].close
    except Exception:
        broker.fx_rate_to_eur = runner.get("fx_rate_to_eur", 0.92)
    runner["fx_rate_to_eur"] = broker.fx_rate_to_eur

    brain = RepertoireBrain(repertoire, broker.open_positions())
    engine = Engine(brain, RiskManager(RiskConfig(max_position_pct=10.0), fees), broker, journal, Mode.SINGLE_STOCK)
    engine.day_start_equity = runner.get("last_equity", broker.equity())

    log = [f"# Paper-Trading {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC (Spielgeld, keine echten Orders)", ""]
    for symbol in watchlist:
        try:
            bars: list[Bar] = fetch(symbol)
        except Exception as exc:
            log.append(f"- {symbol}: keine Kursdaten ({exc})")
            continue
        last_day = bars[-1].time.date().isoformat()
        held_before = broker.open_positions().get(symbol, 0)
        if intraday:
            stamp = datetime.now(timezone.utc).replace(microsecond=0)
            fills = broker.update_price(symbol, bars[-1].close, stamp)
            for fill in fills:
                journal.record_fill(fill)
            regime = classify([b.close for b in bars])[-1]
            result = StepResult(symbol, "executed" if fills else "hold",
                                fills[0].order_reason + "-Order ausgeführt" if fills else f"Kurs {bars[-1].close:,.2f}")
        else:
            if runner["processed"].get(symbol) == last_day:
                continue  # diesen Handelstag schon verarbeitet
            stamp = bars[-1].time
            brain.holdings = broker.open_positions()
            snapshot = MarketSnapshot(symbol, "USD", bars[-1].close, {"1d": bars}, time=stamp)
            result = engine.step(snapshot)
            runner["processed"][symbol] = last_day
            regime = brain.last_regime.get(symbol)

        for fill in journal.fills()[-3:]:
            if fill.symbol != symbol or fill.time != stamp:
                continue
            if fill.side is Side.BUY:
                runner["open"][symbol] = {"regime": regime, "cost": fill.quantity * fill.price + fill.fees,
                                          "strategy": brain.last_strategy.get(symbol)}
            elif symbol in runner["open"]:
                opened = runner["open"].pop(symbol)
                pnl = fill.quantity * fill.price - fill.fees - opened["cost"]
                stats = runner["regime_stats"].setdefault(symbol, {}).setdefault(opened["regime"], {"pnl": 0.0, "trades": 0})
                stats["pnl"] += pnl
                stats["trades"] += 1
                stats["return_pct"] = stats["pnl"] / (starting_cash * 0.10) * 100
                runner["closed"].append({"symbol": symbol, "day": last_day, "pnl": round(pnl, 2), **opened})

        if result.action == "executed" or held_before != broker.open_positions().get(symbol, 0):
            log.append(f"- **{symbol}** ({regime}): {result.action} – {result.detail}")
        else:
            log.append(f"- {symbol} ({regime}): {result.action} – {result.detail}")

    equity = broker.equity()
    runner["last_equity"] = equity
    runner.setdefault("start_capital", starting_cash)
    runner.setdefault("start_date", datetime.now(timezone.utc).date().isoformat())
    runner.setdefault("equity_curve", []).append({"time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                                  "equity": round(equity, 2)})
    benchmark = None
    try:
        spy = fetch(BENCHMARK)[-1].close
        runner.setdefault("benchmark_start", spy)
        benchmark = (spy / runner["benchmark_start"] - 1) * 100
    except Exception:
        pass
    log = _summary(broker, runner, benchmark) + log[1:] + [
        "", "## Portfolio (gehaltene Wertpapiere)", "",
        "| Wertpapier | Stück | Einstandskurs USD | Aktueller Kurs USD | Marktwert USD | Unrealisierter G/V % |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for sym, pos in sorted(broker.positions.items()):
        price = broker.last_prices.get(sym, pos.avg_price)
        log.append(f"| {sym} | {pos.quantity:g} | {pos.avg_price:,.2f} | {price:,.2f} | {pos.quantity * price:,.2f} | "
                   f"{(price / pos.avg_price - 1) * 100:+.2f} |")
    if not broker.positions:
        log.append("| – | – | – | – | – | – |")
    log += ["", "## Offene Orders (erteilt, noch nicht ausgeführt)", "",
            "| Wertpapier | Ordertyp | Stück | Auslösekurs |", "| --- | --- | --- | --- |"]
    for sym, pos in sorted(broker.positions.items()):
        if pos.stop_loss:
            log.append(f"| {sym} | Stop-Loss-Order (Verkauf) | {pos.quantity:g} | bei {pos.stop_loss:,.2f} USD oder tiefer |")
        if pos.take_profit:
            log.append(f"| {sym} | Take-Profit-Order (Limit-Verkauf) | {pos.quantity:g} | bei {pos.take_profit:,.2f} USD oder höher |")
    if not broker.positions:
        log.append("| – | – | – | – |")
    all_fills = journal.fills()
    buys = sum(f.side is Side.BUY for f in all_fills)
    log += ["", "## Transaktionen (Trades: ausgeführte Käufe und Verkäufe)", "",
            f"Bisher {len(all_fills)} Transaktionen: {buys} Käufe, {len(all_fills) - buys} Verkäufe.", "",
            "| Datum | Wertpapier | Art | Stück | Ausführungskurs USD | Kurswert USD | Gebühr USD | Grund |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for f in reversed(all_fills[-30:]):
        log.append(f"| {f.time.date()} | {f.symbol} | {'Kauf' if f.side is Side.BUY else 'Verkauf'} | {f.quantity:g} | "
                   f"{f.price:,.2f} | {f.quantity * f.price:,.2f} | {f.fees:,.2f} | {f.order_reason or '–'} |")
    if not all_fills:
        log.append("| – | – | – | – | – | – | – | – |")
    log += ["", f"Geschlossene Positionen mit realisiertem G/V: {len(runner['closed'])}"]
    _save(state_dir / "broker.json", _broker_to_state(broker))
    _save(state_dir / "runner.json", runner)
    text = "\n".join(log) + "\n"
    (state_dir / "paper_report.md").write_text(text)
    return text
