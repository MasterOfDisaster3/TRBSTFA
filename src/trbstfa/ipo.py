"""IPO-Modus: frisch gelistete, stark schwankende Aktien (Lernfall, z. B. Anthropic, ANT).

Für normale Strategien fehlt die Historie (Marktlage braucht 200 Tage, das Labor 500+). Deshalb gelten
hier eigene, feste Regeln, die der Bot stur ausführt:

- Ankerpunkt: volumengewichteter Durchschnittskurs seit dem Börsengang (Anchored VWAP). Darüber gilt der
  IPO-Trend als intakt, darunter als gebrochen.
- Einstieg nur bei einem Rücksetzer in die Kaufzone (zwischen 10-Tage- und 5-Tage-Schnitt, mindestens
  über dem Anker) oder bei einem Ausbruch über das Allzeithoch mit hohem Volumen.
- Keine neuen Käufe rund um Termine, an denen viele Aktien den Besitzer wechseln (Indexaufnahme,
  Ende von Haltefristen/Lock-ups, Quartalszahlen): 1 Handelstag davor bis 2 Tage danach.
- Größe nach Risiko: Stop 2 x ATR unter dem Einstieg, je Trade höchstens 1 % des Depots Verlust,
  insgesamt höchstens die halbe normale Positionsgrenze (IPO-Topf).
- Ausstieg: Trailing-Stop 2 x ATR, oder Schlusskurs unter dem Anker.
- Nullhypothese: "Der IPO-Aufwärtstrend ist intakt." Widerlegt bei Schluss unter dem Anker oder nach
  zwei Verlusttrades in Folge; danach keine neuen IPO-Käufe dieser Aktie, bis das Labor genug Daten hat.

Zusätzlich testet der Bot kurze Strategien auf Stundenkerzen, um zu lernen; wegen der kurzen Historie
sind diese Ergebnisse nur Hinweise.
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from statistics import pstdev

from .backtest import run
from .fees import FeeModel
from .models import Bar
from .strategies import StrategySpec

SHORT_SPECS = [StrategySpec("sma_cross", (5, 20)), StrategySpec("sma_cross", (8, 35)),
               StrategySpec("rsi_reversion", (2, 10, 60)), StrategySpec("rsi_reversion", (5, 25, 70)),
               StrategySpec("breakout", (20, 10)), StrategySpec("breakout", (35, 14))]


def atr(daily: list[Bar], n: int = 14) -> float:
    tr = [max(daily[i].high - daily[i].low, abs(daily[i].high - daily[i - 1].close), abs(daily[i].low - daily[i - 1].close))
          for i in range(1, len(daily))]
    tr = tr[-n:]
    return sum(tr) / len(tr) if tr else 0.0


def anchored_vwap(bars: list[Bar]) -> float:
    vol = sum(b.volume for b in bars)
    return sum((b.high + b.low + b.close) / 3 * b.volume for b in bars) / vol if vol else bars[-1].close


def in_event_window(day: date, events: list[dict]) -> dict | None:
    for e in events:
        d = date.fromisoformat(e["date"])
        if d - timedelta(days=1) <= day <= d + timedelta(days=2):
            return e
    return None


def plan(daily: list[Bar], info: dict) -> dict:
    closes = [b.close for b in daily]
    a = atr(daily)
    anchor = anchored_vwap(daily)
    sma5 = sum(closes[-5:]) / min(5, len(closes))
    sma10 = sum(closes[-10:]) / min(10, len(closes))
    ath = max(b.high for b in daily)
    rets = [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))]
    zone_low, zone_high = max(anchor, min(sma5, sma10)), max(sma5, sma10)
    avg_vol = sum(b.volume for b in daily[-10:]) / min(10, len(daily))
    return {
        "days": len(daily), "last": closes[-1], "ipo_price": info.get("ipo_price"),
        "since_ipo_pct": (closes[-1] / info["ipo_price"] - 1) * 100 if info.get("ipo_price") else None,
        "atr": a, "volatility_pct": pstdev(rets) * math.sqrt(252) * 100 if len(rets) > 2 else None,
        "anchor": anchor, "sma5": sma5, "sma10": sma10, "ath": ath, "avg_volume": avg_vol,
        "zone": (zone_low, zone_high), "stop_distance": 2 * a,
        "trend_intact": closes[-1] > anchor,
    }


def decide(p: dict, price: float, today: date, info: dict, last_volume: float) -> tuple[str, str]:
    """Rückgabe (Aktion, Begründung). Aktion: kaufen | abwarten | verkaufen_wenn_gehalten."""
    if price < p["anchor"]:
        return "verkaufen_wenn_gehalten", f"Kurs {price:.2f} unter dem Anker {p['anchor']:.2f}: IPO-Trend gebrochen"
    if info.get("refuted"):
        return "abwarten", "Nullhypothese widerlegt, keine neuen IPO-Käufe"
    event = in_event_window(today, info.get("events", []))
    if event:
        return "abwarten", f"Terminfenster: {event['what']} am {event['date']}, keine neuen Käufe"
    lo, hi = p["zone"]
    if lo <= price <= hi:
        return "kaufen", f"Rücksetzer in die Kaufzone {lo:.2f}–{hi:.2f} bei intaktem IPO-Trend (Anker {p['anchor']:.2f})"
    if price > p["ath"] and last_volume > 1.5 * p["avg_volume"]:
        return "kaufen", f"Ausbruch über das Allzeithoch {p['ath']:.2f} mit hohem Volumen"
    return "abwarten", f"Kurs {price:.2f} außerhalb der Kaufzone {lo:.2f}–{hi:.2f}, kein Ausbruch"


def position_size(equity: float, price: float, stop_distance: float, max_position_pct: float) -> int:
    by_risk = 0.01 * equity / stop_distance if stop_distance > 0 else 0
    by_pot = equity * max_position_pct / 2 / 100 / price
    return int(min(by_risk, by_pot))


def strategy_lab(hourly: list[Bar], fees: FeeModel, warmup: int = 40) -> list[dict]:
    closes = [b.close for b in hourly]
    if len(closes) < warmup + 40:
        return []
    split = warmup + int((len(closes) - warmup) * 0.7)
    out = []
    bh = run(closes, [1] * len(closes), split, len(closes), fees, periods_per_year=252 * 7)
    for spec in SHORT_SPECS:
        pos = spec.build()(closes)
        tr = run(closes, pos, warmup, split, fees, periods_per_year=252 * 7)
        te = run(closes, pos, split, len(closes), fees, periods_per_year=252 * 7)
        out.append({"strategy": spec.label(), "train_pct": tr.net_return_pct, "test_pct": te.net_return_pct,
                    "test_trades": te.trades, "test_dd": te.max_drawdown_pct, "buy_hold_test_pct": bh.net_return_pct})
    return out


def report(symbol: str, p: dict, action: tuple[str, str], lab: list[dict], info: dict) -> str:
    lo, hi = p["zone"]
    lines = [f"# IPO-Analyse {symbol}", "",
             f"Seit Börsengang {info.get('ipo_date')} ({p['days']} Handelstage): Kurs {p['last']:.2f} USD, "
             f"Ausgabepreis {info.get('ipo_price')} USD ({p['since_ipo_pct']:+.1f} %).",
             f"Schwankung (annualisiert) {p['volatility_pct']:.0f} %, durchschnittliche Tagesspanne (ATR) {p['atr']:.2f} USD.",
             "", "| Marke | USD |", "| --- | --- |",
             f"| Allzeithoch | {p['ath']:.2f} |", f"| 5-Tage-Schnitt | {p['sma5']:.2f} |", f"| 10-Tage-Schnitt | {p['sma10']:.2f} |",
             f"| Anker (VWAP seit IPO) | {p['anchor']:.2f} |", f"| Kaufzone | {lo:.2f}–{hi:.2f} |",
             f"| Stop-Abstand (2 x ATR) | {p['stop_distance']:.2f} |",
             "", f"**Entscheidung jetzt:** {action[0]} – {action[1]}", "", "**Termine:**"]
    lines += [f"- {e['date']}: {e['what']}" for e in info.get("events", [])] or ["- keine hinterlegt"]
    if lab:
        lines += ["", "**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):", "",
                  "| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |",
                  "| --- | --- | --- | --- | --- | --- |"]
        lines += [f"| {r['strategy']} | {r['train_pct']:+.1f} | {r['test_pct']:+.1f} | {r['test_trades']} | "
                  f"{r['test_dd']:.1f} | {r['buy_hold_test_pct']:+.1f} |" for r in lab]
    lines += ["", "Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge."]
    return "\n".join(lines) + "\n"
