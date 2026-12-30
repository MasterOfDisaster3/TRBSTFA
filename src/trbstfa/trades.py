"""Alle Trades mit Stop, Ziel und Chance-Risiko-Verhältnis zum Zeitpunkt des Kaufs.

Grundregel von Fabian: Auf 1 Teil möglichen Verlust kommen mindestens 2 Teile möglicher Gewinn, unterste Toleranz 1,5.
Deshalb steht bei jedem Kauf, womit gerechnet wurde, und bei jedem Verkauf, was davon übrig blieb.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .explain import reason_text
from .fees import FeeModel
from .journal import Journal
from .models import Side
from .risk_profile import profile
from .view import load

NEW_YORK = ZoneInfo("America/New_York")
MIN_RATIO, TOLERANCE = 2.0, 1.5
_STRATEGY = re.compile(r"^\w+: \w+\(")  # Käufe des Repertoires, nicht Börsengänge oder Nachkäufe


def ratio(entry: float, stop: float | None, target: float | None) -> float | None:
    """Möglicher Gewinn je 1 möglichem Verlust."""
    if not stop or not target or stop >= entry or target <= entry:
        return None
    return round((target - entry) / (entry - stop), 2)


def trade_rows(state: Path, fees: FeeModel | None = None) -> list[dict]:
    """Älteste zuerst. Die Kennung trade-n zählt je Aktie und ist in Chart, Verlauf und Notizen dieselbe."""
    if not (state / "journal.sqlite").exists():
        return []
    fees, runner = fees or FeeModel(), load(state / "runner.json", {})
    prof = profile(runner.get("risk_level", 5))
    closed: dict[str, list[dict]] = {}
    for c in runner.get("closed", []):
        closed.setdefault(c["symbol"], []).append(c)
    journal = Journal(state / "journal.sqlite")
    fills = journal.fills()
    sells_left = {s: sum(f.side is Side.SELL for f in fills if f.symbol == s) for s in {f.symbol for f in fills}}
    count: dict[str, int] = {}
    entry: dict[str, dict] = {}
    bought: dict[str, datetime] = {}
    out = []
    for f in fills:
        n = count[f.symbol] = count.get(f.symbol, 0) + 1
        buy, slip = f.side is Side.BUY, fees.slippage_bps / 10_000
        trigger = f.price / (1 + slip if buy else 1 - slip)
        local = f.time.astimezone(NEW_YORK)
        row = {"id": f"trade-{n}", "symbol": f.symbol, "t": int(f.time.timestamp()), "day": local.date().isoformat(),
               "side": "kauf" if buy else "verkauf", "qty": f.quantity, "price": round(f.price, 4), "trigger": round(trigger, 4),
               "slippage": round(abs(f.price - trigger), 4), "fees": round(f.fees, 2), "amount": round(f.quantity * f.price, 2),
               "currency": f.currency, "code": f.order_reason, "reason": reason_text(f.order_reason),
               # Läufe nach Börsenschluss tragen die Startzeit der Tageskerze, gehandelt wurde zum Schlusskurs
               "at_close": (local.hour, local.minute, local.second) == (9, 30, 0)}
        # Zu welchem Geschäft gehört der Trade? closed hat je Verkauf einen Eintrag, das laufende Geschäft steht in open.
        done, left = closed.get(f.symbol, []), sells_left[f.symbol]
        deal = done[-left] if 0 < left <= len(done) else runner.get("open", {}).get(f.symbol, {}) if left == 0 else {}
        if buy:
            stop, target, known = deal.get("stop"), deal.get("target"), bool(deal.get("stop"))
            if known:  # nach einem Split stehen sie umgerechnet da, der Kauf nicht
                sold = next((x.time for x in fills if x.symbol == f.symbol and x.side is Side.SELL and x.time > f.time), None)
                factor = journal.split_factor(f.symbol, f.time, sold)
                stop, target = stop * factor, target * factor if target else None
            if not known and _STRATEGY.match(f.order_reason):  # früher nicht mitgeschrieben: aus der Risikostufe zurückgerechnet
                stop, target = trigger * (1 - prof.stop_pct), trigger * (1 + prof.target_pct)
            if stop:
                row |= {"stop": round(stop, 4), "target": round(target, 4) if target else None,
                        "ratio": ratio(f.price, stop, target), "assumed": not known}
            if f.symbol not in entry:
                entry[f.symbol], bought[f.symbol] = row, f.time
        else:
            sells_left[f.symbol] -= 1
            first = entry.pop(f.symbol, None)
            row["entry"] = first["id"] if first else None
            if first and first.get("stop") and first["stop"] < first["price"]:
                price = f.price * journal.split_factor(f.symbol, bought[f.symbol], f.time)
                row["reached"] = round((price - first["price"]) / (first["price"] - first["stop"]), 2)  # erreicht je 1 Risiko
            if deal:
                row["pnl"] = round(deal["pnl"], 2)
                row["pnl_pct"] = round(deal["pnl"] / deal["cost"] * 100, 2) if deal.get("cost") else None
        if deal.get("versuch"):  # aus dem Testbetrieb, nicht aus dem Repertoire
            row["versuch"] = True
        out.append(row)
    return out


def summary(rows: list[dict]) -> dict:
    """Kennzahlen der abgeschlossenen Geschäfte."""
    done = [r for r in rows if r.get("pnl") is not None]
    wins, losses = [r["pnl"] for r in done if r["pnl"] > 0], [-r["pnl"] for r in done if r["pnl"] < 0]
    reached = [r["reached"] for r in done if "reached" in r]
    return {"realized": round(sum(r["pnl"] for r in done), 2), "closed": len(done), "wins": len(wins),
            "fees": round(sum(r["fees"] for r in rows), 2), "avg_reached": round(sum(reached) / len(reached), 2) if reached else None,
            "profit_factor": round(sum(wins) / sum(losses), 2) if losses else None}
