"""Prüft, ob Stop-Abstand und Ordergröße nach erwarteter Schwankung besser sind als feste Werte (Prüfplan: README.md).

Aufruf: python stops.py ORDNER
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import modell as md
from berater import PER, Volatility, cluster_t, years
from modell import COST, HORIZON, SPLIT_YEAR, num, pct

FIXED = 0.08  # Trailing-Stop des Bots
HOLD = 60


def forecasts(panel: md.Panel) -> tuple[np.ndarray, float]:
    """(erwartete Tagesschwankung je Woche und Aktie aus Formeln, die das Jahr nicht kannten; Vielfaches für im Mittel 8 % Abstand)."""
    vola, out = Volatility(panel), np.full(panel.fwd.shape, np.nan)
    factor = None
    for _, train, test in years(panel):
        if factor is None:
            factor = FIXED / float(np.nanmedian(np.exp(vola.predict(train, train & vola.ok))))
        out[panel.row_week[test], panel.row_stock[test]] = np.exp(vola.predict(train, test))
    return out, factor


def trail(o, h, l, c, entry: int, end: int, dist: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Kauf zum Schluss von Tag entry, Verkauf am Schluss von end oder vorher am Trailing-Stop. Spalten sind Aktien.

    Gibt (Rendite vor Kosten, Stop ausgelöst, gehaltene Tage) zurück. dist = inf heißt: kein Stop."""
    start = c[entry]
    peak = np.fmax.accumulate(np.vstack([start, h[entry + 1:end]]), axis=0)  # Höchstkurs bis zum Vortag
    level = peak * (1 - dist)
    hit = l[entry + 1:end + 1] <= level
    out, day = hit.any(axis=0), hit.argmax(axis=0)
    k = np.arange(len(start))
    fill = np.fmin(o[entry + 1:end + 1][day, k], level[day, k])
    return np.where(out, fill, c[end]) / start - 1, out, np.where(out, day + 1, end - entry)


def prices(panel: md.Panel) -> tuple[np.ndarray, ...]:
    return (*(f.to_numpy() for f in (panel.open, panel.high, panel.low)), panel.close.ffill().to_numpy())


def regular_trades(panel: md.Panel, vol: np.ndarray, factor: float) -> pd.DataFrame:
    """Jede Indexaktie alle 20 Handelstage gekauft, 60 Tage gehalten, mit jeder Stop-Art."""
    p, rows = prices(panel), []
    for i in range(0, len(panel.weeks), PER):
        entry = panel.weeks[i] + 1
        j = np.nonzero(np.isfinite(vol[i]))[0]
        if not len(j) or entry + HOLD >= len(panel.days):
            continue
        part, v = [x[:, j] for x in p], vol[i, j]
        row = {"gruppe": i, "kauf": panel.days[entry], "schwankung": v}
        for name, dist in distances(v, factor).items():
            r, out, days = trail(*part, entry, entry + HOLD, dist)
            row |= {name: r - 2 * COST, f"{name}_aus": out, f"{name}_tage": days}
        rows.append(pd.DataFrame(row))
    return pd.concat(rows, ignore_index=True)


def distances(v: np.ndarray, factor: float) -> dict[str, np.ndarray]:
    return {"fest": np.full(len(v), FIXED), "schwankung_stop": np.minimum(factor * v, 0.95), "ohne": np.full(len(v), np.inf)}


def rule_trades(panel: md.Panel, vol: np.ndarray, factor: float) -> pd.DataFrame:
    """Käufe der Bot-Regel mit ihrem eigenen Verkaufssignal, zusätzlich mit jeder Stop-Art."""
    first = panel.days[panel.weeks[np.isfinite(vol).any(axis=1).argmax()]]
    t = md.rsi_trades(panel, np.where(np.isfinite(vol), 0.0, np.nan), pd.Series(0.0, panel.days[panel.days >= first]))
    p, col, rows = prices(panel), {s: j for j, s in enumerate(panel.close.columns)}, []
    entries = panel.days.get_indexer(t["kauf"])
    for entry, stock, days, when in zip(entries, t["aktie"], t["tage"], t["kauf"]):
        j = col[stock]
        v = vol[np.searchsorted(panel.weeks, entry - 1, side="right") - 1, j]
        part = [x[:, j:j + 1] for x in p]
        row = {"kauf": when, "schwankung": v}
        for name, dist in distances(np.array([v]), factor).items():
            r, out, held = trail(*part, entry, entry + days, dist)
            row |= {name: r[0] - 2 * COST, f"{name}_aus": out[0], f"{name}_tage": held[0]}
        rows.append(row)
    return pd.DataFrame(rows)


def worst(x: pd.Series) -> float:
    return float(x[x <= x.quantile(0.05)].mean())


def weighted(panel: md.Panel, weight: np.ndarray) -> pd.Series:
    """Tägliche Nettorendite eines Depots mit allen Aktien, alle 20 Handelstage auf weight gestellt."""
    c = panel.close.ffill().to_numpy()
    start = {panel.weeks[i] + 1: i for i in range(0, len(panel.weeks), PER) if np.isfinite(weight[i]).any() and panel.weeks[i] + 1 < len(c)}
    first, w, rets = min(start), np.zeros(c.shape[1]), np.zeros(len(c))
    for d in range(first, len(c)):
        if w.any():
            with np.errstate(invalid="ignore", divide="ignore"):
                r = np.nan_to_num(c[d] / c[d - 1] - 1)
            rets[d] = w @ r
            w = w * (1 + r) / (1 + rets[d])
        if d in start:
            new = np.nan_to_num(weight[start[d]])
            new = new / new.sum()
            rets[d] = (1 + rets[d]) * (1 - np.abs(new - w).sum() * COST) - 1
            w = new
    return pd.Series(rets[first + 1:], panel.days[first + 1:])


def evaluate(panel: md.Panel) -> tuple[str, dict]:
    md.say("Schwankung schätzen")
    vol, factor = forecasts(panel)
    md.say("60-Tage-Trades")
    a = regular_trades(panel, vol, factor)
    md.say("Käufe der Bot-Regel")
    b = rule_trades(panel, vol, factor)
    group = a.groupby("gruppe")
    diff = group["schwankung_stop"].mean() - group["fest"].mean()
    year = group["kauf"].first().dt.year
    gain, t = float(diff.mean()), md.nw_t(diff.to_numpy(), HOLD // HORIZON)
    halves = [float(diff[m].mean()) for m in (year < SPLIT_YEAR, year >= SPLIT_YEAR)]
    tail = worst(a["schwankung_stop"]) - worst(a["fest"])
    ok1 = gain > 0 and t >= 2 and min(halves) > 0 and tail >= -0.01
    md.say("Ordergrößen")
    even, scaled = weighted(panel, np.where(np.isfinite(vol), 1.0, np.nan)), weighted(panel, 1 / vol)
    al, tal, beta = md.alpha(scaled.to_numpy(), even.to_numpy())
    al2 = [md.alpha(scaled[m].to_numpy(), even[m].to_numpy())[0] for m in (even.index.year < SPLIT_YEAR, even.index.year >= SPLIT_YEAR)]
    se, ss = md.stats(even), md.stats(scaled)
    ok2 = al > 0 and tal >= 2 and min(al2) > 0 and ss["rueckgang"] < se["rueckgang"]
    label = {"fest": "fest 8 %", "schwankung_stop": f"{num(factor, 1)}-mal übliche Tagesschwankung", "ohne": "ohne Stop"}
    yes = lambda x: "ja" if x else "nein"
    out = ["# Stops und Ordergrößen nach Schwankung", "", "| Prüfung | Ergebnis | Bestanden |", "| --- | --- | --- |",
           f"| 1. Stop-Abstand nach Schwankung | {pct(gain, 2)} je Trade gegenüber festen 8 %, t = {num(t)}, Hälften {pct(halves[0], 2)} und {pct(halves[1], 2)}, "
           f"schlechteste 5 % der Trades {pct(tail, 1)} | {yes(ok1)} |",
           f"| 2. Ordergröße nach Schwankung | Alpha {pct(al)} pro Jahr, t = {num(tal)}, Beta {num(beta)}, Hälften {pct(al2[0])} und {pct(al2[1])}, größter Rückgang "
           f"{pct(-ss['rueckgang'])} statt {pct(-se['rueckgang'])} | {yes(ok2)} |", ""]
    for title, d in ((f"{len(a)} Trades: jede Indexaktie, 60 Handelstage", a), (f"{len(b)} Käufe der Bot-Regel trend_rsi(2, 10, 50, 200)", b)):
        out += [f"## {title}", "", "| Stop | Netto je Trade | Mittlerer Trade | Schlechteste 5 % | Gewinner | Stop ausgelöst | Tage gehalten |",
                "| --- | --- | --- | --- | --- | --- | --- |"]
        out += [f"| {label[k]} | {pct(d[k].mean(), 2)} | {pct(d[k].median(), 2)} | {pct(worst(d[k]))} | {num((d[k] > 0).mean() * 100, 0)} % | "
                f"{num(d[f'{k}_aus'].mean() * 100, 0)} % | {num(d[f'{k}_tage'].mean(), 1)} |" for k in label]
        out.append("")
    x = (b["schwankung_stop"] - b["fest"]).to_numpy()
    out += [f"Bot-Regel, Stop nach Schwankung gegen feste 8 %: {pct(x.mean(), 2)} je Trade, t = {num(cluster_t(x, b['kauf'].dt.to_period('M').astype(str).to_numpy()))}.", "",
            "## 60-Tage-Trades nach Unruhe der Aktie", "",
            "| Aktien | Übliche Tagesschwankung | Stop fest: ausgelöst | Stop fest: netto | Stop nach Schwankung: ausgelöst | Stop nach Schwankung: netto | Ohne Stop: netto |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    third = np.ceil(a.groupby("gruppe")["schwankung"].rank(pct=True) * 3).clip(1, 3).map({1: "ruhigstes Drittel", 2: "mittleres Drittel", 3: "unruhigstes Drittel"})
    for k in ("ruhigstes Drittel", "mittleres Drittel", "unruhigstes Drittel"):
        g = a[third == k]
        out.append(f"| {k} | {num(g['schwankung'].median() * 100, 1)} % | {num(g['fest_aus'].mean() * 100, 0)} % | {pct(g['fest'].mean(), 2)} | "
                   f"{num(g['schwankung_stop_aus'].mean() * 100, 0)} % | {pct(g['schwankung_stop'].mean(), 2)} | {pct(g['ohne'].mean(), 2)} |")
    out += ["", "## Alle Indexaktien, Ordergröße", "", "| Beträge | Rendite pro Jahr | Schwankung | Sharpe Ratio | Größter Rückgang |", "| --- | --- | --- | --- | --- |"]
    out += [f"| {k} | {pct(s['rendite'])} | {num(s['schwankung'] * 100, 1)} % | {num(s['sharpe'])} | {pct(-s['rueckgang'])} |"
            for k, s in (("gleich", se), ("nach Schwankung", ss))]
    return "\n".join(out) + "\n", {"stop": bool(ok1), "ordergroesse": bool(ok2), "vielfaches": factor}


def main(folder: Path) -> None:
    panel, _ = md.load_panel(folder)
    text, result = evaluate(panel)
    (folder / "stops.md").write_text(text)
    (folder / "stops.json").write_text(json.dumps(result, indent=1))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
