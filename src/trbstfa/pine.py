"""Export des Repertoires als TradingView-Pine-Script (Version 5).

So lassen sich die Strategien des Bots auf TradingView-Charts ansehen und im Strategy Tester
nachprüfen: Script im Pine Editor einfügen, speichern, auf den Chart der Aktie legen (Tageschart).
Pine führt Orders zur Eröffnung der nächsten Kerze aus, der Bot zum nächsten Schlusskurs; die
Ergebnisse weichen daher leicht ab.
"""

from __future__ import annotations

from .regime import REGIMES
from .strategies import RULE, StrategySpec


def _signal(var: str, family: str, params: list) -> list[str]:
    if family == "sma_cross":
        f, s = params
        return [f"{var} = ta.sma(close, {f}) > ta.sma(close, {s})"]
    if family in ("rsi_reversion", "trend_rsi"):
        n, lo, hi = params[:3]
        lines = [
            f"var int {var}_p = 0",
            f"{var}_r = ta.rsi(close, {n})",
            f"{var}_p := {var}_p == 0 and {var}_r < {lo} ? 1 : {var}_p == 1 and {var}_r > {hi} ? 0 : {var}_p",
        ]
        cond = f"{var}_p == 1"
        if family == "trend_rsi":
            cond += f" and close > ta.sma(close, {params[3]})"
        return lines + [f"{var} = {cond}"]
    if family == "breakout":
        entry, exit_ = params
        return [
            f"var int {var}_p = 0",
            f"{var}_p := {var}_p == 0 and close > ta.highest(close, {entry})[1] ? 1 : "
            f"{var}_p == 1 and close < ta.lowest(close, {exit_})[1] ? 0 : {var}_p",
            f"{var} = {var}_p == 1",
        ]
    if family == "short_sma_cross":
        f, s = params
        return [f"{var} = ta.sma(close, {f}) < ta.sma(close, {s})"]
    if family == "short_rsi":
        n, hi, lo, trend = params
        return [
            f"var int {var}_p = 0",
            f"{var}_r = ta.rsi(close, {n})",
            f"{var}_m = ta.sma(close, {trend})",
            f"{var}_p := {var}_p == 0 and {var}_r > {hi} and close < {var}_m ? 1 : "
            f"{var}_p == 1 and ({var}_r < {lo} or close > {var}_m) ? 0 : {var}_p",
            f"{var} = {var}_p == 1",
        ]
    raise ValueError(family)


def to_pine(symbol: str, entries: dict) -> str:
    lines = [
        "// TRBSTFA – automatisch erzeugt aus dem Strategie-Repertoire des Bots",
        "// Lizenz: PolyForm Noncommercial 1.0.0 – Fabian (MasterOfDisaster3) und Stanislaus (Teydra)",
        "//@version=5",
        f'strategy("TRBSTFA {symbol}", overlay=true, initial_capital=10000, '
        "default_qty_type=strategy.percent_of_equity, default_qty_value=10, "
        "commission_type=strategy.commission.cash_per_order, commission_value=0.35, slippage=1)",
        "",
        "// Marktlage wie im Bot",
        "sma200 = ta.sma(close, 200)",
        "rising = sma200 > sma200[20]",
        "vol20 = ta.stdev(math.log(close / close[1]), 20)",
        "volavg = ta.sma(vol20, 252)",
        'regime = vol20 > 1.5 * volavg ? "volatil" : close > sma200 and rising ? "aufwaerts" : '
        'close < sma200 and not rising ? "abwaerts" : "seitwaerts"',
        "",
    ]
    conds, shorts = [], []
    for i, regime in enumerate(REGIMES):
        entry = entries.get(regime)
        if not entry:
            continue
        var = f"s{i}"
        lines.append(f"// {regime}: {StrategySpec.of(entry).title()}")
        if entry["family"] == RULE:
            lines.append("// Eigene Regeln übersetzt der Bot nicht nach Pine, hier fehlen ihre Signale")
            continue
        lines += _signal(var, entry["family"], entry["params"])
        (shorts if entry["family"].startswith("short_") else conds).append(f'(regime == "{regime}" and {var})')
    lines += [
        "",
        f"want = {' or '.join(conds) if conds else 'false'}",
        'if want and strategy.position_size == 0',
        '    strategy.entry("Long", strategy.long)',
        'if not want and strategy.position_size > 0',
        '    strategy.close("Long")',
        f"want_short = {' or '.join(shorts) if shorts else 'false'}",
        'if want_short and strategy.position_size == 0',
        '    strategy.entry("Short", strategy.short)',
        'if not want_short and strategy.position_size < 0',
        '    strategy.close("Short")',
        'bgcolor(regime == "aufwaerts" ? color.new(color.green, 92) : regime == "abwaerts" ? '
        'color.new(color.red, 92) : regime == "volatil" ? color.new(color.orange, 92) : na)',
    ]
    return "\n".join(lines) + "\n"
