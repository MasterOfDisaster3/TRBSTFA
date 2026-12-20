"""Strategie-Ideen vom Sprachmodell.

Das Modell sieht das aktuelle Repertoire mit Test- und Paper-Ergebnissen und schlägt neue Varianten
aus dem Strategie-Baukasten vor. Jede Idee wird streng geprüft (bekannte Familie, gültige Parameter)
und landet nur als Kandidat im Labor: ins Repertoire kommt sie erst, wenn sie wie jede andere
Strategie im Backtest auf unbekannten Daten und in der Gegenprobe besteht.
"""

from __future__ import annotations

import json
import re

from .strategies import StrategySpec

IDEAS_PROMPT = """Du bist Strategie-Berater eines regelbasierten Aktien-Bots. Du siehst sein Repertoire
(Strategie je Aktie und Marktlage) mit Ergebnissen im Test und im Paper-Trading.
Verfügbare Bausteine (nur diese!):
- rsi_reversion [periode 2-30, kaufen_unter 5-45, verkaufen_ueber 40-90]
- trend_rsi [periode 2-30, kaufen_unter 5-45, verkaufen_ueber 40-90, trend_tage 20-250]
- sma_cross [schnell 2-100, langsam 10-300, schnell < langsam]
- breakout [einstieg_tage 5-200, ausstieg_tage 3-100, ausstieg < einstieg]
Bewerte kurz, was schwach ist, und schlage bis zu 8 neue Parametervarianten vor.
Antworte ausschließlich mit JSON:
{"comment": "2-3 Sätze auf Deutsch", "ideas": [{"family": "...", "params": [..], "why": "ein Satz"}]}"""

LIMITS = {
    "rsi_reversion": [(2, 30), (5, 45), (40, 90)],
    "trend_rsi": [(2, 30), (5, 45), (40, 90), (20, 250)],
    "sma_cross": [(2, 100), (10, 300)],
    "breakout": [(5, 200), (3, 100)],
}


def validate(idea: dict) -> StrategySpec | None:
    family = idea.get("family")
    params = idea.get("params")
    if family not in LIMITS or not isinstance(params, list) or len(params) != len(LIMITS[family]):
        return None
    try:
        vals = [int(round(float(p))) for p in params]
    except (TypeError, ValueError):
        return None
    if any(not lo <= v <= hi for v, (lo, hi) in zip(vals, LIMITS[family])):
        return None
    if family == "sma_cross" and vals[0] >= vals[1]:
        return None
    if family == "breakout" and vals[1] >= vals[0]:
        return None
    if family in ("rsi_reversion", "trend_rsi") and vals[1] >= vals[2]:
        return None
    return StrategySpec(family, tuple(vals))


def summarize(repertoire: dict, regime_stats: dict) -> str:
    rows = []
    for sym, entries in repertoire.items():
        if sym.startswith("_"):
            continue
        for regime, e in entries.items():
            paper = regime_stats.get(sym, {}).get(regime, {})
            rows.append(f"{sym} {regime}: {e['family']}{tuple(e['params'])} Test netto {e['test']['net_return_pct']:+.1f} %, "
                        f"Sharpe {e['test']['sharpe']:.2f} vs Kaufen-und-Halten {e['test_buy_hold']['sharpe']:.2f}, "
                        f"früher {e.get('robust_windows')}, Paper {paper.get('return_pct', 0):+.1f} % in {paper.get('trades', 0)} Trades")
    return "\n".join(rows) or "Repertoire leer"


def ask_ideas(brain, repertoire: dict, regime_stats: dict) -> tuple[str, list[tuple[StrategySpec, str]]]:
    raw = brain._complete(IDEAS_PROMPT, summarize(repertoire, regime_stats))
    data = json.loads(re.search(r"\{.*\}", raw, re.DOTALL).group(0))
    ideas = []
    for idea in data.get("ideas", [])[:8]:
        spec = validate(idea) if isinstance(idea, dict) else None
        if spec:
            ideas.append((spec, str(idea.get("why", ""))[:200]))
    return str(data.get("comment", ""))[:600], ideas
