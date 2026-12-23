"""Test der Regel "Gewinnziel mindestens doppelt so hoch wie der mögliche Verlust". Prüfplan in README.md."""

from __future__ import annotations

import bisect
import csv
import gzip
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.parse import unquote

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from trbstfa.strategies import StrategySpec  # noqa: E402

COST, SLOTS, DRAWS, MAX_DAYS = 0.0017, 10, 20, 250
FIRST, SPLIT = "2006-01-01", "2016-01-01"
ENTRIES = {"rsi_reversion(5, 20, 70)": ("rsi_reversion", (5, 20, 70)), "trend_rsi(5, 20, 50, 80)": ("trend_rsi", (5, 20, 50, 80)),
           "trend_rsi(2, 10, 50, 200)": ("trend_rsi", (2, 10, 50, 200)), "sma_cross(20, 50)": ("sma_cross", (20, 50))}
# Ausstieg: Stop, Ziel, Stop zieht nach, Verkaufssignal zählt
EXITS = {"heute": (0.08, 0.30, True, True), "ziel_8_16": (0.08, 0.16, False, False),
         "ziel_4_8": (0.04, 0.08, False, False), "laufen": (0.08, None, True, False),
         "gegenprobe_16_8": (0.16, 0.08, False, False)}
# Yahoo-Reihen, die heute einer anderen Firma gehören oder kaputt sind (Befund aus forschung/rangliste/modell.py); IR erst ab dem Datum
FALSE_FIRMS = {"CPWR", "PARA", "SII", "EP", "GR", "GENZ", "CCU", "WEN", "KG", "BBT", "ET", "SUN"}
VALID_FROM = {"IR": "2020-03-02"}
CHANNEL = "Trendkanal-Boden"


def exit_trade(o, h, l, c, e, stop, target, trail, signal=None):
    """Kauf zum Schluss von Tag e. Gibt (Tag, Kurs, Grund) des Verkaufs zurück."""
    end = min(e + MAX_DAYS, len(c) - 1)
    if end <= e:
        return None
    seg = slice(e + 1, end + 1)
    if trail is None:
        stops = np.full(end - e, stop)
    else:  # Höchstkurs bis zum Vortag, sonst kennt der Stop die Zukunft des Tages
        peak = np.maximum.accumulate(np.concatenate(([c[e]], h[e + 1:end])))
        stops = peak * (1 - trail)
    hits = np.flatnonzero(l[seg] <= stops)
    first, price, why = end - e - 1, c[end], "ende"
    if hits.size:
        first, why = int(hits[0]), "stop"
        price = min(o[e + 1 + first], stops[first])
    if target is not None:
        wins = np.flatnonzero(h[seg] >= target)
        if wins.size and int(wins[0]) < first + (why == "ende"):
            first, why = int(wins[0]), "ziel"
            price = max(o[e + 1 + first], target)
    if signal is not None:
        off = np.flatnonzero(signal[e:end] == 0)  # Signal am Schluss von Tag e+k, Verkauf am Schluss danach
        if off.size and int(off[0]) < first + (why == "ende"):
            first, why = int(off[0]), "signal"
            price = c[e + 1 + first]
    return e + 1 + first, float(price), why


def channel(c, n=60):
    """Regressionskanal über n Tage auf logarithmierten Kursen: Steigung, Mitte am letzten Tag, Streuung."""
    y = np.lib.stride_tricks.sliding_window_view(np.log(c), n)
    x = np.arange(n) - (n - 1) / 2
    slope = y @ x / (x @ x)
    mean = y.mean(axis=1)
    sd = np.sqrt(np.maximum((y * y).mean(axis=1) - mean ** 2 - slope ** 2 * (x @ x) / n, 0))
    pad = np.full(n - 1, np.nan)
    return tuple(np.concatenate((pad, v)) for v in (slope, mean + slope * (n - 1) / 2, sd))


def channel_entries(c):
    slope, mid, sd = channel(c)
    with np.errstate(invalid="ignore", divide="ignore"):
        place = (np.log(c) - mid + 2 * sd) / (4 * sd)
        low = place <= 0.2
        recent = low | np.roll(low, 1) | np.roll(low, 2)
        up = c > np.roll(c, 1)
        ok = (slope > 0) & recent & up & (place <= 0.6)
    ok[:62] = False
    return ok, np.exp(mid - 2.5 * sd), np.exp(mid + 2 * sd)


def chart_levels(h, l, c, t, e, wing=5, back=120, low_days=10):
    """Stop und Ziel aus dem Chart, nur mit Kerzen bis Tag t: Stop unter dem Tief der letzten zehn Tage, Ziel am nächsten
    Zwischenhoch darüber (fünf niedrigere Hochs auf jeder Seite). Ohne Widerstand gilt das Doppelte des Risikos."""
    p, stop = c[e], l[max(t - low_days + 1, 0):t + 1].min() * 0.995
    a = max(t - back + 1, 0)
    if t - a < 2 * wing or p - stop < 0.01 * p:
        return None
    peaks = np.lib.stride_tricks.sliding_window_view(h[a:t + 1], 2 * wing + 1)
    tops = peaks[:, wing][peaks[:, wing] == peaks.max(axis=1)]
    tops = tops[tops > p * 1.002]
    return stop, float(tops.min()) if tops.size else p + 2 * (p - stop)


def stock_trades(args):
    """Alle Trades einer Aktie je Variante: (Kauftag, Verkaufstag, Verkaufskurs / Kaufkurs, Grund, Verhältnis)."""
    symbol, dates, o, h, l, c, member = args
    closes, out = c.tolist(), {}

    def walk(name, days, make):
        rows, free = [], 0
        for t in days:
            e = t + 1
            if e < free or e >= len(c) or not member[t] or dates[e] < FIRST:
                continue
            made = make(e, t)
            if made is None:
                continue
            (x, price, why), ratio = made
            rows.append((e, x, price / c[e], why, ratio))
            free = x + 1
        out[name] = rows

    for label, (family, params) in ENTRIES.items():
        s = np.array(StrategySpec(family, params).build()(closes))
        days = np.flatnonzero((s[1:] == 1) & (s[:-1] == 0)) + 1
        for ex, (st, tg, trail, use) in EXITS.items():
            def make(e, t, st=st, tg=tg, trail=trail, use=use):
                r = exit_trade(o, h, l, c, e, c[e] * (1 - st), c[e] * (1 + tg) if tg else None, st if trail else None, s if use else None)
                return r and (r, (tg or 0) / st)
            walk((label, ex), days, make)
        for name, low in (("chart_alle", 0.0), ("chart_ab_2_zu_1", 2 - 1e-9)):
            def make(e, t, low=low):
                levels = chart_levels(h, l, c, t, e)
                ratio = levels and (levels[1] - c[e]) / (c[e] - levels[0])
                if not levels or ratio < low:
                    return None
                r = exit_trade(o, h, l, c, e, *levels, None)
                return r and (r, ratio)
            walk((label, name), days, make)
    ok, bottom, top = channel_entries(c)
    days = np.flatnonzero(ok)
    for name, low, high in (("kanal_alle", 0, 1e9), ("kanal_ab_2_zu_1", 2, 1e9), ("kanal_unter_2_zu_1", 0, 2)):
        def make(e, t, low=low, high=high):
            risk, gain = c[e] - bottom[t], top[t] - c[e]
            if risk <= 0.005 * c[e] or gain <= 0 or not low <= gain / risk < high:
                return None
            r = exit_trade(o, h, l, c, e, bottom[t], top[t], None)
            return r and (r, gain / risk)
        walk((CHANNEL, name), days, make)
    for ex in ("ziel_8_16", "laufen"):
        st, tg, trail, _ = EXITS[ex]
        walk((CHANNEL, ex), days, lambda e, t: (lambda r: r and (r, (tg or 0) / st))(
            exit_trade(o, h, l, c, e, c[e] * (1 - st), c[e] * (1 + tg) if tg else None, st if trail else None)))
    return symbol, out


def load(folder: Path):
    history = json.loads((folder / "mitglieder.json").read_text())
    stamps, sets = [m[0] for m in history], [set(m[1]) for m in history]
    calendar = [r["date"] for r in read(folder / "kurse" / "SPY.csv.gz")]
    index = {d: i for i, d in enumerate(calendar)}
    stocks = []
    for path in sorted((folder / "kurse").glob("*.csv.gz")):
        symbol = unquote(path.name[:-7])
        if symbol in FALSE_FIRMS:
            continue
        rows = [r for r in read(path) if r["date"] in index and r["date"] >= VALID_FROM.get(symbol, "")]
        if len(rows) < 260 or not any(symbol in s for s in sets):
            continue
        dates = np.array([r["date"] for r in rows])
        raw = np.array([[float(r[k]) for k in ("open", "high", "low", "close", "adj")] for r in rows])
        f = raw[:, 4] / raw[:, 3]
        o, h, l, c = (raw[:, i] * f for i in range(4))
        jump = np.abs(np.diff(np.log(c)))
        if (jump > 1.0).any():  # offensichtlich falsche Kurse
            continue
        h, l = np.maximum.reduce([o, h, c]), np.minimum.reduce([o, l, c])
        member = np.array([symbol in sets[max(bisect.bisect_right(stamps, d) - 1, 0)] for d in dates])
        pos = np.array([index[d] for d in dates])
        if not member.any() or 1 - len(pos) / (pos[-1] - pos[0] + 1) > 0.05:  # nie im Index oder lückenhafte Kurse
            continue
        stocks.append((symbol, dates, o, h, l, c, member, pos))
    return calendar, stocks


def read(path):
    with gzip.open(path, "rt", newline="") as fh:
        return list(csv.DictReader(fh))


def depot(trades, prices, days, seed, cost=COST):
    """Zehn Plätze, je ein Zehntel des Depots. trades: je Kauftag (Aktie, Verkaufstag, Verhältnis der Kurse)."""
    rng = np.random.default_rng(seed)
    cash, open_, value = 1.0, {}, np.empty(days)
    for d in range(days):
        for s in [s for s, p in open_.items() if p[1] <= d]:
            amount, _, ratio, _ = open_.pop(s)
            cash += amount * ratio * (1 - cost)
        held = sum(p[0] * prices[s][d] / p[3] for s, p in open_.items())
        value[d] = cash + held
        todays = [t for t in trades.get(d, ()) if t[0] not in open_]
        free = SLOTS - len(open_)
        if free and todays:
            for i in rng.permutation(len(todays))[:free]:
                s, x, ratio = todays[i]
                amount = min(value[d] / SLOTS, cash)
                if amount <= 0:
                    break
                cash -= amount
                open_[s] = (amount * (1 - cost), x, ratio, prices[s][d])
    return value


def regress(y, x):
    """Alpha je Tag und t-Wert (Newey-West, 20 Tage), bereinigt um den Markt."""
    X = np.column_stack((np.ones(len(x)), x))
    inv = np.linalg.inv(X.T @ X)
    b = inv @ X.T @ y
    u = X * (y - X @ b)[:, None]
    S = u.T @ u
    for k in range(1, 21):
        g = u[k:].T @ u[:-k]
        S += (1 - k / 21) * (g + g.T)
    se = np.sqrt((inv @ S @ inv)[0, 0])
    return b[0], (b[0] / se if se > 0 else 0.0)


def _depot_job(args):
    trades, prices, days, cost = args
    return np.mean([np.diff(np.log(depot(trades, prices, days, s, cost))) for s in range(DRAWS)], axis=0)


def main(folder: Path) -> None:
    calendar, stocks = load(folder)
    start = bisect.bisect_left(calendar, FIRST)
    days = len(calendar)
    print(f"{len(stocks)} Aktien, {calendar[start]} bis {calendar[-1]}", flush=True)
    prices, returns = {}, []
    for s, dates, o, h, l, c, member, pos in stocks:
        line = np.full(days, np.nan)
        line[pos] = c
        r = np.full(days, np.nan)
        r[pos[1:]] = np.where(member[:-1], c[1:] / c[:-1] - 1, np.nan)
        returns.append(r)
        for i in range(1, days):  # Handelspausen: letzter Kurs gilt weiter
            if np.isnan(line[i]):
                line[i] = line[i - 1]
        prices[s] = line
    grid = np.array(returns)
    market = np.nansum(grid, axis=0) / np.maximum((~np.isnan(grid)).sum(axis=0), 1)
    variants: dict[tuple, dict[int, list]] = {}
    stats: dict[tuple, list] = {}
    with ProcessPoolExecutor() as pool:
        for (symbol, out), stock in zip(pool.map(stock_trades, [s[:7] for s in stocks], chunksize=8), stocks):
            pos = stock[7]
            for key, rows in out.items():
                book, st = variants.setdefault(key, {}), stats.setdefault(key, [])
                for e, x, ratio, why, crv in rows:
                    book.setdefault(int(pos[e]) - start, []).append((symbol, int(pos[x]) - start, ratio))
                    m = np.prod(1 + market[pos[e] + 1:pos[x] + 1]) - 1
                    net = ratio * (1 - COST) ** 2 - 1
                    st.append((net, net - m, x - e, why, crv))
        cut = {s: p[start:] for s, p in prices.items()}
        n = days - start
        # COST mitgeben: macOS startet Prozesse neu, dort gilt sonst wieder der Wert aus der Datei
        daily = dict(zip(variants, pool.map(_depot_job, [(variants[k], cut, n, COST) for k in variants])))
    mk = np.log1p(market[start + 1:])
    half = bisect.bisect_left(calendar, SPLIT) - start - 1
    lines = ["# Gewinnziel 2:1: Ergebnis", "", f"{len(stocks)} Aktien, {calendar[start]} bis {calendar[-1]}. Prüfplan in README.md.", ""]

    def table(entry, base):
        lines.extend([f"## {entry}", "",
                      "| Ausstieg | Trades | Gewinner | Ø Gewinn | Ø Verlust | netto je Trade | gegen Markt | Tage | Depot p. a. | Sharpe | größter Rückgang | "
                      "Vorsprung p. a. | t | Hälften | Urteil |", "|" + " --- |" * 15])
        for key in [k for k in variants if k[0] == entry]:
            rows, r = stats[key], daily[key]
            if not rows:
                continue
            net, ex, hold = (np.array([q[i] for q in rows], float) for i in range(3))
            win, eq = net > 0, np.concatenate(([0], np.cumsum(r)))
            text = "Vergleich"
            adv = tv = h1 = h2 = 0.0
            if key[1] != base:
                diff = r - daily[(entry, base)]
                adv, tv = regress(diff, mk)
                h1, h2 = regress(diff[:half], mk[:half])[0], regress(diff[half:], mk[half:])[0]
                text = "hilft" if tv >= 2 and h1 > 0 and h2 > 0 else "schadet" if tv <= -2 else "kein Unterschied belegt"
            lines.append(f"| {key[1]} | {len(rows)} | {win.mean():.0%} | {net[win].mean() if win.any() else 0:+.1%} | "
                         f"{net[~win].mean() if (~win).any() else 0:+.1%} | {net.mean():+.2%} | {ex.mean():+.2%} | {hold.mean():.0f} | "
                         f"{np.expm1(r.mean() * 252):+.1%} | {r.mean() / r.std() * 252 ** .5 if r.std() else 0:.2f} | "
                         f"{np.expm1((eq - np.maximum.accumulate(eq)).min()):.1%} | {adv * 252:+.1%} | {tv:.2f} | {h1 * 252:+.1%} / {h2 * 252:+.1%} | {text} |")
        for title, x, y in (("Verhältnis allein", "ziel_8_16", "gegenprobe_16_8"), ("Mindestverhältnis als Filter", "chart_ab_2_zu_1", "chart_alle")):
            if not {(entry, x), (entry, y)} <= variants.keys():
                continue
            diff = daily[(entry, x)] - daily[(entry, y)]
            a, t = regress(diff, mk)
            lines.extend(["", f"{title} ({x} gegen {y}): {a * 252:+.1%} p. a., t = {t:.2f}, Hälften "
                          f"{regress(diff[:half], mk[:half])[0] * 252:+.1%} / {regress(diff[half:], mk[half:])[0] * 252:+.1%}"])
        reasons = {k[1]: {w: round(sum(q[3] == w for q in stats[k]) / max(len(stats[k]), 1), 2) for w in ("signal", "stop", "ziel", "ende")}
                   for k in variants if k[0] == entry}
        lines.extend(["", "Verkaufsgründe: " + json.dumps(reasons, ensure_ascii=False), ""])
    for entry in ENTRIES:
        table(entry, "heute")
    table(CHANNEL, "kanal_alle")
    eq = np.concatenate(([0], np.cumsum(mk)))
    lines.append(f"Zum Vergleich alle Indexaktien gleich gewichtet: {np.expm1(mk.mean() * 252):+.1%} p. a., Sharpe {mk.mean() / mk.std() * 252 ** .5:.2f}, "
                 f"größter Rückgang {np.expm1((eq - np.maximum.accumulate(eq)).min()):.1%}.")
    text = "\n".join(lines) + "\n"
    (folder / "gewinnziel.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
