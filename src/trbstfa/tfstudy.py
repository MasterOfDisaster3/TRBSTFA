"""Timeframe-Studie: Auf welchem Zeitraster und in welchem Prüfintervall arbeitet der Bot am besten?

Teil A – Strategie-Timeframe: alle Kandidaten aus dem Baukasten auf 5-Minuten-, 15-Minuten-,
Stunden- und Tageskerzen, je 70 % Training / 30 % Test, netto nach Gebühren, Spread und Slippage.

Teil B – Prüfintervall: die Tagesstrategien aus dem Repertoire werden in den letzten Wochen
mit Intraday-Kursen nachgespielt. Variante "Tagesschluss" entscheidet einmal am Tag, die anderen
prüfen alle 60, 15 oder 5 Minuten mit dem aktuellen Kurs als vorläufigem Tagesschluss.
Stop-Loss wird in jeder Variante in der jeweiligen Kerzenauflösung geprüft.

Ergebnisse sind Forschungsbefunde, kein Gewinnversprechen.
"""

from __future__ import annotations

import math
from datetime import date
from statistics import median

from .backtest import buy_hold_sharpe, run
from .fees import FeeModel
from .models import Bar
from .regime import classify
from .strategies import FAMILIES, StrategySpec, candidate_grid

PERIODS = {"1d": 252, "60m": 252 * 7, "15m": 252 * 26, "5m": 252 * 78}
WARMUP = 220
EDGE = 0.05


def strategy_timeframes(data: dict[str, dict[str, list[Bar]]], fees: FeeModel) -> list[str]:
    lines = ["## A. Auf welchem Zeitraster funktionieren die Strategien?", "",
             "Je Zeitraster alle Kandidaten auf jeder Aktie, bestanden = im unbekannten Testzeitraum netto im Plus "
             "und Sharpe mindestens 0,05 über Kaufen-und-Halten.", "",
             "| Zeitraster | Testzeitraum | Tests | bestanden | Anteil | Median Test netto % | Median Sharpe Strategie / K&H | Ø Trades im Test | Ø Kosten im Test % |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for tf in PERIODS:
        rows = []
        span = []
        for sym, by_tf in data.items():
            bars = by_tf.get(tf) or []
            if len(bars) < WARMUP + 200:
                continue
            closes = [b.close for b in bars]
            split = WARMUP + int((len(closes) - WARMUP) * 0.7)
            span.append((bars[split].time.date(), bars[-1].time.date()))
            bh = buy_hold_sharpe(closes, split, len(closes), PERIODS[tf])
            for spec in candidate_grid():
                pos = spec.build()(closes)
                test = run(closes, pos, split, len(closes), fees, periods_per_year=PERIODS[tf])
                if test.trades == 0:
                    continue
                rows.append((test, bh, test.net_return_pct > 0 and test.sharpe >= bh + EDGE))
        if not rows:
            lines.append(f"| {tf} | – | 0 | – | – | – | – | – | – |")
            continue
        passed = sum(r[2] for r in rows)
        days = median((b - a).days for a, b in span)
        lines.append(
            f"| {tf} | ca. {days:.0f} Tage | {len(rows)} | {passed} | {passed / len(rows) * 100:.0f} % | "
            f"{median(r[0].net_return_pct for r in rows):+.2f} | {median(r[0].sharpe for r in rows):.2f} / "
            f"{median(r[1] for r in rows):.2f} | {sum(r[0].trades for r in rows) / len(rows):.1f} | "
            f"{sum(r[0].fees_paid for r in rows) / len(rows) / 100:.2f} |")
    return lines


def _check_interval(daily: list[Bar], intraday: list[Bar], spec_by_regime: dict[str, StrategySpec],
                    every: int | None, fees: FeeModel, stop_pct: float, capital: float = 10_000.0) -> dict:
    """Spielt die Intraday-Kurse durch. every=None: nur am Tagesschluss entscheiden; sonst alle `every` Kerzen."""
    by_day: dict[date, float] = {b.time.date(): b.close for b in daily}
    days_sorted = sorted(by_day)
    impact = (fees.spread_bps + fees.slippage_bps) / 10_000
    cash, shares, entry, trades, paid = capital, 0.0, 0.0, 0, 0.0
    peak, max_dd = capital, 0.0
    pending: int | None = None
    for i, bar in enumerate(intraday):
        price = bar.close
        if pending is not None:  # Entscheidung der Vorkerze zum aktuellen Kurs ausführen
            if pending == 1 and shares == 0:
                qty = math.floor(cash / (price * (1 + impact)) - 1)
                if qty > 0:
                    c = fees.commission(qty, price)
                    cash -= qty * price * (1 + impact) + c
                    shares, entry, trades, paid = qty, price, trades + 1, paid + c + qty * price * impact
            elif pending == 0 and shares > 0:
                c = fees.commission(shares, price)
                cash += shares * price * (1 - impact) - c
                shares, trades, paid = 0.0, trades + 1, paid + c + shares * price * impact
            pending = None
        if shares > 0 and bar.low <= entry * (1 - stop_pct):  # Stop-Loss innerhalb der Kerze
            px = entry * (1 - stop_pct)
            c = fees.commission(shares, px)
            cash += shares * px * (1 - impact) - c
            shares, trades, paid = 0.0, trades + 1, paid + c + shares * px * impact
        day = bar.time.date()
        last_of_day = i + 1 == len(intraday) or intraday[i + 1].time.date() != day
        if (every is None and last_of_day) or (every is not None and (i % every == 0 or last_of_day)):
            hist = [by_day[d] for d in days_sorted if d < day][-400:] + [price]
            regime = classify(hist)[-1]
            spec = spec_by_regime.get(regime or "")
            pending = int(bool(spec and spec.build()(hist)[-1] == 1))
        eq = cash + shares * price
        peak = max(peak, eq)
        max_dd = max(max_dd, (peak - eq) / peak)
    final = cash + shares * intraday[-1].close
    return {"ret": (final / capital - 1) * 100, "trades": trades, "fees": paid, "dd": max_dd * 100}


def check_intervals(data: dict[str, dict[str, list[Bar]]], repertoire: dict, fees: FeeModel,
                    stop_pct: float = 0.08) -> list[str]:
    variants = [("Einmal täglich (Tagesschluss)", "60m", None), ("Stündlich", "60m", 1),
                ("Alle 15 Minuten", "15m", 1), ("Alle 5 Minuten", "5m", 1)]
    results: dict[str, list[dict]] = {v[0]: [] for v in variants}
    used = []
    for sym, by_tf in data.items():
        specs = {r: StrategySpec.of(e) for r, e in repertoire.get(sym, {}).items() if e["family"] in FAMILIES}
        if not specs or not by_tf.get("1d") or not by_tf.get("5m"):
            continue
        start = by_tf["5m"][0].time  # gleicher Zeitraum für alle Varianten
        used.append(sym)
        for name, tf, every in variants:
            bars = [b for b in by_tf.get(tf, []) if b.time >= start]
            if bars:
                results[name].append(_check_interval(by_tf["1d"], bars, specs, every, fees, stop_pct))
    lines = ["", "## B. Wie oft soll der Bot seine Strategie prüfen?", "",
             f"Repertoire-Strategien auf {len(used)} Aktien ({', '.join(used)}), gleicher Zeitraum der letzten ca. 60 Tage, "
             f"Stop-Loss {stop_pct * 100:.0f} %, netto nach Gebühren, Spread und Slippage.", "",
             "| Prüfintervall | Ø Ergebnis netto % | Median % | Ø Trades je Aktie | Ø Kosten $ je Aktie | Ø max. Rückgang % |",
             "| --- | --- | --- | --- | --- | --- |"]
    for name, rs in results.items():
        if not rs:
            lines.append(f"| {name} | – | – | – | – | – |")
            continue
        lines.append(f"| {name} | {sum(r['ret'] for r in rs) / len(rs):+.2f} | {median(r['ret'] for r in rs):+.2f} | "
                     f"{sum(r['trades'] for r in rs) / len(rs):.1f} | {sum(r['fees'] for r in rs) / len(rs):.2f} | "
                     f"{sum(r['dd'] for r in rs) / len(rs):.2f} |")
    return lines


def run_tf_study(data: dict[str, dict[str, list[Bar]]], repertoire: dict, fees: FeeModel | None = None) -> str:
    fees = fees or FeeModel()
    lines = ["# Timeframe-Studie", "",
             "Frage: Auf welchem Zeitraster und wie oft soll der Bot entscheiden, damit nach Gebühren am meisten bleibt?",
             "Intraday-Kurse gibt es kostenlos nur begrenzt rückwirkend (5 und 15 Minuten: ca. 60 Tage, Stunde: ca. 2 Jahre).", ""]
    lines += strategy_timeframes(data, fees)
    lines += check_intervals(data, repertoire, fees)
    return "\n".join(lines) + "\n"
