"""Was taugen die Strategien wirklich? Vorwissen aus der Vergangenheit und Beobachtung seit dem Start.

Eigene Trades sind zu selten, um daraus zu lernen. Deshalb laufen alle Strategien des Baukastens auf dem Papier mit, auf jeder überwachten
Aktie, mit demselben Stop, demselben Ziel und denselben Kosten wie ein echter Kauf. Gezählt wird nur, was nach dem Start geschah, denn auf
älteren Kursen hat das Labor die Strategien ja ausgesucht.

Maßstab ist immer der Vorsprung: Ergebnis des Trades nach Kosten minus Markt in genau denselben Tagen. Sonst sieht im steigenden Markt jede
Strategie gut aus. wissen.json fasst dieselbe Rechnung für 2003 bis 2026 zusammen (forschung/lernen).
"""

from __future__ import annotations

import json
import math
from bisect import bisect_right
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from .levels import Planner
from .models import Bar
from .regime import classify
from .strategies import StrategySpec, candidate_grid

COST_PCT = 0.34        # Kauf und Verkauf zusammen, wie in forschung/lernen
MIN_TRADES = 100       # für „bewährt“, dazu mindestens vier Quartale: weniger beweist nichts
MIN_QUARTERS = 4
REFUTED_T = -2.0       # aussortieren kostet nichts, dafür reicht weniger
# „bewährt“ heißt: Zufall unter 1 zu 1.000 (t-Verteilung, Quartale - 1). Bei 250 beobachteten Kombinationen wären mit der üblichen
# Grenze von 2 immer einige Glückstreffer dabei.
PROVEN_T = {4: 10.2, 5: 7.2, 6: 5.9, 7: 5.2, 8: 4.8, 10: 4.3, 12: 4.0, 16: 3.7, 24: 3.5}
MAX_IDEAS = 300


@lru_cache(maxsize=1)
def wissen() -> dict:
    return json.loads((Path(__file__).parent / "wissen.json").read_text(encoding="utf-8"))


def frueher(spec: StrategySpec, regime: str) -> dict | None:
    """Ergebnis auf rund 600 Aktien seit 2003. Kennt die Tabelle genau diese Parameter nicht, gilt der Schnitt des Bausteins."""
    table = wissen()["strategien"]
    for key, exact in ((f"{spec.label()}|{regime}", True), (f"{spec.family}|{regime}", False)):
        if key in table:
            n, net, edge, t = table[key]
            return {"trades": n, "netto_pct": net, "vorsprung_pct": edge, "t": t, "genau": exact}
    return None


def shadow_trades(spec: StrategySpec, planner: Planner, regimes: list, since: str) -> list[tuple[str, str, int, float, str, bool]]:
    """Trades einer Strategie auf einer Aktie seit `since`: (Marktlage, Kauftag, Kerze des Verkaufs, Ergebnis in %, Verkaufstag, noch offen).
    Offene Trades zählen mit dem letzten Kurs. Ließe man sie weg, sähe man anfangs fast nur schnelle Stops."""
    bars, signal, out, free = planner.bars, planner.signal(spec), [], {}
    first = next((i for i, b in enumerate(bars) if b.time.date().isoformat() >= since), len(bars))
    for t in range(max(first, 1), len(bars) - 1):
        regime = regimes[t]
        new = signal[t] == 1 and regime and not (signal[t - 1] == 1 and regimes[t - 1] == regime)
        trade = planner._trade(t) if new and t >= free.get(regime, 0) else None
        if not trade:
            continue
        free[regime] = trade[0]
        running = trade[0] >= len(bars)
        sold, price = (len(bars) - 1, bars[-1].close) if running else trade
        out.append((regime, bars[t + 1].time.date().isoformat(), sold, (price / bars[t + 1].close - 1) * 100 - COST_PCT,
                    bars[sold].time.date().isoformat(), running))
    return out


def observe(series: dict[str, list[Bar]], market: list[Bar], since: dict[StrategySpec, str], max_stop: float,
            later: dict[str, str] | None = None) -> dict[str, dict]:
    """Vorsprung jeder Strategie je Marktlage, über alle Aktien zusammen. later: Kennung mit Marktlage, die erst ab diesem Tag zählt."""
    days, closes = [b.time.date().isoformat() for b in market], [b.close for b in market]

    def level(day: str) -> float:
        return closes[max(bisect_right(days, day) - 1, 0)]

    rows = defaultdict(list)
    for bars in series.values():
        planner, regimes = Planner.of(bars, max_stop), classify([b.close for b in bars])
        for spec, start in since.items():
            for regime, bought, _, net, sold, running in shadow_trades(spec, planner, regimes, start):
                key = f"{spec.label()}|{regime}"
                if bought > (later or {}).get(key, ""):
                    rows[key].append((bought, net, net - (level(sold) / level(bought) - 1) * 100, running))
    return {key: summary(found) for key, found in rows.items()}


def summary(rows: list[tuple[str, float, float, bool]]) -> dict:
    n = len(rows)
    edges = [r[2] for r in rows]
    mean = sum(edges) / n
    quarters = defaultdict(float)  # Trades desselben Quartals hängen zusammen und zählen gemeinsam
    for (day, _, edge, _) in rows:
        quarters[f"{day[:4]}-{(int(day[5:7]) - 1) // 3}"] += edge - mean
    q = len(quarters)
    spread = math.sqrt(sum(v * v for v in quarters.values()) * q / (q - 1)) / n if q >= MIN_QUARTERS else 0.0
    return {"trades": n, "laufend": sum(r[3] for r in rows), "netto_pct": round(sum(r[1] for r in rows) / n, 2),
            "vorsprung_pct": round(mean, 2), "t": round(mean / spread, 1) if spread else None, "quartale": q}


def needed_t(quarters: int) -> float:
    return PROVEN_T[max(q for q in PROVEN_T if q <= quarters)]


def verdict(spec: StrategySpec, regime: str, seen: dict | None) -> tuple[str, str, int]:
    """(Stand, Beleg, Zahl der Trades dahinter). Eigene Beobachtung geht vor, sobald sie reicht, sonst zählt das Vorwissen."""
    if seen and seen["t"] is not None:
        proof = f"{seen['trades']} beobachtete Trades, {pct(seen['vorsprung_pct'])} je Trade gegen den Markt"
        if seen["trades"] >= MIN_TRADES and seen["t"] >= needed_t(seen["quartale"]):
            return "bewaehrt", proof, seen["trades"]
        if seen["t"] <= REFUTED_T:
            return "pausiert", proof, seen["trades"]
    past = frueher(spec, regime)
    if past:
        proof = f"{_count(past['trades'])} Trades seit {wissen()['von'][:4]}, {pct(past['vorsprung_pct'])} je Trade gegen den Markt"
        return ("pausiert" if past["t"] <= REFUTED_T else "erprobung"), proof + ("" if past["genau"] else " (Schnitt des Bausteins)"), past["trades"]
    return "erprobung", "noch zu wenig beobachtet", seen["trades"] if seen else 0


def pct(value: float) -> str:
    return f"{value:+.2f} %".replace(".", ",")


def spec_title(key: str) -> str:
    """„Rücksetzer 5/20/70“ zu "rsi_reversion(5, 20, 70)|aufwaerts"."""
    from .assistant.present import strategy_name
    return strategy_name(key.rpartition("|")[0])


def _count(n: int) -> str:
    return f"{n:,}".replace(",", "\u202f")  # schmales Leerzeichen, ein Punkt sähe aus wie ein Komma


def rejects(book: dict):
    """Für das Labor: Grund gegen eine Strategie in dieser Marktlage, sonst None."""
    seen = book.get("beobachtet", {})

    def reason(spec: StrategySpec, regime: str) -> str | None:
        stand, proof, _ = verdict(spec, regime, seen.get(f"{spec.label()}|{regime}"))
        return f"schlechter als der Markt, {proof}" if stand == "pausiert" else None
    return reason


def remember(book: dict, specs: list[StrategySpec], today: str) -> None:
    """Neue Ideen laufen ab heute mit, auch wenn das Labor sie nicht übernimmt. Nur so kann eine Idee das Gegenteil beweisen."""
    ideas, grid = book.setdefault("ideen", {}), {s.label() for s in candidate_grid()}
    for spec in specs:
        if spec.label() not in grid:
            ideas.setdefault(spec.label(), {"family": spec.family, "params": list(spec.params), "seit": today})
    for label in list(ideas)[:-MAX_IDEAS]:
        del ideas[label]


def watch(book: dict, series: dict[str, list[Bar]], market: list[Bar], start: str, max_stop: float,
          also: dict[tuple[StrategySpec, str], str] | None = None) -> None:
    since = {spec: start for spec in candidate_grid()}
    for idea in book.get("ideen", {}).values():
        since.setdefault(StrategySpec.of(idea), idea["seit"])
    grid, later = set(since), {}
    for (spec, regime), begin in (also or {}).items():
        since[spec] = min(since.get(spec, begin), begin)
        if spec not in grid:
            later[f"{spec.label()}|{regime}"] = begin
    book |= {"seit": start, "beobachtet": observe(series, market, since, max_stop, later)}


def grade(book: dict, repertoire: dict, now: str) -> None:
    """Ordnet jeden Eintrag im Repertoire ein und hält fest, was sich geändert hat."""
    before, book["stand"], seen = book.get("stand", {}), {}, book.get("beobachtet", {})
    for symbol, entries in repertoire.items():
        if symbol.startswith("_"):
            continue
        for regime, e in entries.items():
            spec = StrategySpec.of(e)
            key = f"{spec.label()}|{regime}"
            found = seen.get(key) or {"trades": 0, "netto_pct": None, "vorsprung_pct": None}
            e["stand"], proof, count = verdict(spec, regime, seen.get(key))
            e["beobachtet"] = {**{k: found[k] for k in ("trades", "netto_pct", "vorsprung_pct")},
                               "seit": book.get("ideen", {}).get(spec.label(), {}).get("seit", book.get("seit"))}
            book["stand"].setdefault(key, {"stand": e["stand"], "beleg": proof, "anzahl": count, "symbole": []})["symbole"].append(symbol)
    for key, row in book["stand"].items():
        if row["stand"] != before.get(key, {}).get("stand", "erprobung"):
            note_change(book, now, key, row)


def note_change(book: dict, now: str, key: str, row: dict) -> None:
    changes = book.setdefault("aenderungen", [])
    changes.append({"zeit": now, "strategie": key, **row})
    del changes[:-200]


def note_dropped(book: dict, before: dict, repertoire: dict, now: str) -> None:
    """Was das Labor aussortiert hat, weil es nachweislich schlechter war als der Markt. before: Einträge vor dem Labor."""
    dropped: dict[str, dict] = {}
    for symbol, entries in before.items():
        for regime, spec in entries.items():
            left = repertoire.get(symbol, {}).get(regime)
            key = f"{spec.label()}|{regime}"
            stand, proof, count = verdict(spec, regime, book.get("beobachtet", {}).get(key))
            if stand == "pausiert" and not (left and StrategySpec.of(left) == spec):
                dropped.setdefault(key, {"stand": stand, "beleg": proof, "anzahl": count, "symbole": []})["symbole"].append(symbol)
    for key, row in dropped.items():
        note_change(book, now, key, row)


def overview(book: dict, now: str) -> None:
    """Die eine Erkenntnis, die über allen steht: Schlägt irgendeine Strategie den Markt?"""
    rows = [(k, v) for k, v in wissen()["strategien"].items() if "(" in k]
    weak, better = sum(v[3] <= REFUTED_T for _, v in rows), sum(v[2] > 0 and v[3] >= -REFUTED_T for _, v in rows)
    text = (f"Von {len(rows)} geprüften Kombinationen aus Strategie und Marktlage war {'keine' if not better else better} nachweislich besser als "
            f"der Markt, {weak} waren nachweislich schlechter.")
    if text != book.get("ueberblick", {}).get("text"):
        trades = sum(v[0] for k, v in wissen()["strategien"].items() if "(" not in k)
        book["ueberblick"] = {"zeit": now, "text": text, "anzahl": trades, "folge": "Die schlechteren kommen nicht mehr ins Repertoire.",
                              "beleg": f"{_count(trades)} nachgerechnete Trades auf {wissen()['aktien']} Aktien seit {wissen()['von'][:4]}, nach Kosten"}
