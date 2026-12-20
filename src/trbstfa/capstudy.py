"""Depotgrößen-Studie: Ab welchem Kapital lohnt sich welche Strategie?

Für Startkapital von 50 bis 20.000 wird jede Strategie im unbekannten Testzeitraum (letzte 30 %)
nachgespielt, netto nach Gebühren, Spread und Slippage, einmal nur mit ganzen Stücken und einmal mit
Bruchstücken. Kleine Depots leiden unter Mindestgebühren und darunter, dass teure Aktien mit ganzen
Stücken gar nicht oder nur grob gekauft werden können.

Ergebnisse sind Forschungsbefunde, kein Gewinnversprechen.
"""

from __future__ import annotations

from statistics import median

from .backtest import run
from .fees import FeeModel
from .strategies import StrategySpec

CAPITALS = (50, 100, 250, 500, 1_000, 2_000, 5_000, 10_000, 20_000)
STRATEGIES = (StrategySpec("rsi_reversion", (5, 20, 70)), StrategySpec("rsi_reversion", (2, 10, 50)),
              StrategySpec("trend_rsi", (2, 10, 70, 200)), StrategySpec("sma_cross", (20, 100)))
WARMUP = 220


def _fees_for(symbol: str, model: str) -> FeeModel:
    if model == "ibkr":
        return FeeModel(model="ibkr_eu") if "." in symbol else FeeModel()
    return FeeModel(model=model)


def simulate(series: dict[str, list[float]], fee_model: str, fractional: bool) -> dict[int, dict]:
    out = {}
    for cap in CAPITALS:
        rets, fee_share, no_buy = [], [], 0
        for sym, closes in series.items():
            if len(closes) < WARMUP + 300:
                continue
            split = WARMUP + int((len(closes) - WARMUP) * 0.7)
            fees = _fees_for(sym, fee_model)
            for spec in STRATEGIES:
                r = run(closes, spec.build()(closes), split, len(closes), fees, capital=cap, fractional=fractional)
                if r.trades == 0:
                    no_buy += 1
                    continue
                rets.append(r.net_return_pct)
                fee_share.append(r.fees_paid / cap * 100)
        out[cap] = {"median": median(rets) if rets else None, "positive": sum(x > 0 for x in rets) / len(rets) * 100 if rets else 0,
                    "fees": median(fee_share) if fee_share else None, "no_buy": no_buy, "n": len(rets) + no_buy}
    return out


def per_symbol_minimum(series: dict[str, list[float]]) -> list[str]:
    """Je Aktie: kleinstes Kapital, ab dem ganze Stücke mindestens 90 % des Ergebnisses von 20.000 erreichen."""
    lines = ["| Aktie | Kurs zuletzt | Mindestkapital (ganze Stücke, IBKR) | Ergebnis bei 1.000 / 20.000 % |", "| --- | --- | --- | --- |"]
    for sym, closes in series.items():
        if len(closes) < WARMUP + 300:
            continue
        split = WARMUP + int((len(closes) - WARMUP) * 0.7)
        fees = _fees_for(sym, "ibkr")
        res = {cap: median(run(closes, s.build()(closes), split, len(closes), fees, capital=cap).net_return_pct
                           for s in STRATEGIES) for cap in CAPITALS}
        ref = res[20_000]
        minimum = next((cap for cap in CAPITALS if ref > 0 and res[cap] >= 0.9 * ref), None)
        lines.append(f"| {sym} | {closes[-1]:,.2f} | {f'{minimum:,}' if minimum else 'lohnt sich im Test nicht'} | "
                     f"{res[1_000]:+.1f} / {ref:+.1f} |")
    return lines


def run_cap_study(series: dict[str, list[float]]) -> str:
    lines = ["# Depotgrößen-Studie", "",
             "Frage: Ab welchem Kapital lohnt sich der Bot? Vier robuste Strategien je Aktie, unbekannter Testzeitraum "
             "(letzte ca. 1,3 Jahre), das ganze Kapital für jeweils eine Aktie. Gebühren: IBKR Tiered (US) bzw. IBKR Europa "
             "(0,05 %, mind. 1,25) für europäische Börsen; zum Vergleich eine Pauschale von 1,00 je Order.", ""]
    for title, model, frac in (("IBKR, nur ganze Stücke", "ibkr", False), ("IBKR, Bruchstücke erlaubt", "ibkr", True),
                               ("Pauschale 1,00 je Order, Bruchstücke", "flat_1", True)):
        res = simulate(series, model, frac)
        lines += [f"## {title}", "", "| Startkapital | Median netto % | Anteil im Plus | Median Gebühren in % des Kapitals | kein Kauf möglich |",
                  "| --- | --- | --- | --- | --- |"]
        for cap, r in res.items():
            med = "–" if r["median"] is None else f"{r['median']:+.2f}"
            fee = "–" if r["fees"] is None else f"{r['fees']:.2f}"
            lines.append(f"| {cap:,} | {med} | {r['positive']:.0f} % | {fee} | {r['no_buy']} von {r['n']} |")
        lines.append("")
    lines += ["## Mindestkapital je Aktie", "", *per_symbol_minimum(series), "",
              "Hinweis: Im Portfolio-Modus verteilt der Bot das Kapital auf mehrere Aktien (max. 10 % je Aktie). "
              "Das nötige Gesamtkapital ist dann etwa zehnmal so hoch wie das Mindestkapital je Aktie."]
    return "\n".join(lines) + "\n"
