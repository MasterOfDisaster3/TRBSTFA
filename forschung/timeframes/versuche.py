"""Strategien auf kleinen Timeframes: Kauf am Boden des Trendkanals, Gewinnziel mindestens 2:1. Prüfplan in README.md."""

from __future__ import annotations

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, fields, replace
from datetime import datetime, timezone
from itertools import product
from pathlib import Path

import numpy as np

import kanal

# Je Kursquelle und Timeframe: In "entwicklung" wird angepasst, "schluss" prüft die beste Variante und wird nur einmal geöffnet
LONG, SHORT = ("1h", "1d"), ("5m", "15m")
SECTIONS = {
    ("twelve", LONG): {"entwicklung": ("2020-09-01", "2024-01-01"), "schluss": ("2024-01-01", "2100-01-01")},
    ("twelve", SHORT): {"entwicklung": ("2022-07-11", "2023-07-01"), "schluss": ("2025-01-13", "2026-01-01")},
    ("alpaca", LONG + SHORT): {"bestaetigung": ("2016-04-01", "2020-07-01")},
}
FRAMES = {"5m": 300, "15m": 900, "1h": 3600, "1d": 86400}
PER_DAY = {"5m": 78, "15m": 26, "1h": 7, "1d": 1}
CONTROLS = 10  # Zufallskäufe je Trade
SLOTS, DRAWS, MIN_TRADES = 10, 20, 300
WORKERS = 8


@dataclass(frozen=True)
class Variante:
    tf: str
    kanal: str = "mittel"  # Größe des Hauptkanals, siehe kanal.py
    kauf: str = "boden"
    verkauf: str = "ziel"
    crv: float = 2.0  # verlangtes Verhältnis Gewinn zu Risiko nach Kosten
    stop: float = 1.0  # Abstand des Stops unter der unteren Kanallinie in ATR
    bruch: float = 0.5  # ab so vielen ATR außerhalb gilt der Kanal als gebrochen
    unten: int = 2  # Berührungen der unteren Linie, bevor gekauft wird
    oben: int = 1  # Berührungen der oberen Linie, bevor gekauft wird
    klein: int = 0  # 1: nur wenn ein kleiner Abwärtskanal zum Boden führt
    trend: int = 0  # 1: nur über dem Durchschnitt der letzten 200 Handelstage
    markt: int = 0  # 1: nur wenn auch der Durchschnitt aller Aktien darüber liegt
    halten: int = 240  # nach so vielen Kerzen wird spätestens verkauft
    kosten: float = 0.0017
    gruppe: str = "alle"  # "alle" oder "liquide" (nur Aktien mit Minutenkerzen)

    def name(self) -> str:
        standard = Variante(self.tf)
        extra = [f"{f.name}={getattr(self, f.name)}" for f in fields(self)[4:] if getattr(self, f.name) != getattr(standard, f.name)]
        return " ".join([self.tf, self.kanal, self.kauf, self.verkauf, *extra])


FREE = ("rueckgang", "hoch", "sturz")  # Käufe ohne Bezug zum Kanal, siehe setups()
SMALLER = {"gross": "mittel", "mittel": "klein"}


def section_of(folder: Path, tf: str, section: str) -> tuple[int, int]:
    """Beginn und Ende eines Abschnitts. Die Quelle steht in quelle.txt neben den Kursen."""
    source = (folder / "quelle.txt").read_text().strip()
    dates = next(x for (name, frames), x in SECTIONS.items() if name == source and tf in frames)[section]
    return stamp(dates[0]), stamp(dates[1])


def file_of(folder: Path, v: "Variante", symbol: str) -> Path:
    small = v.tf in SHORT or v.gruppe == "liquide"
    sub = "tag" if v.tf == "1d" and (folder / "tag").exists() else "minute" if small else "stunde"
    return folder / sub / f"{symbol}.npz"


def stamp(day: str) -> int:
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())


# ---------------------------------------------------------------- Kerzen und Kennzahlen

def resample(bars: dict, seconds: int) -> dict:
    """Fasst Kerzen zusammen. Die Börse öffnet zur halben Stunde, deshalb beginnen auch Stundenkerzen dort. Tage nach Datum in UTC."""
    shift = 1800 if seconds == 3600 else 0
    key = (bars["ts"] - shift) // seconds
    first = np.flatnonzero(np.concatenate(([True], key[1:] != key[:-1])))
    last = np.concatenate((first[1:], [len(key)])) - 1
    return {"ts": key[first] * seconds + shift, "o": bars["o"][first], "h": np.maximum.reduceat(bars["h"], first),
            "l": np.minimum.reduceat(bars["l"], first), "c": bars["c"][last]}


def lines(b: dict, size: str, tolerance: float) -> dict:
    """Kanal einer Größe je Kerze, so wie er nach ihrem Schluss bekannt war. Die Linien gelten für die nächste Kerze."""
    h, l, c = (b[k].tolist() for k in "hlc")
    t = kanal.Tracker(h, l, c, b["atr"].tolist(), kanal.SIZES[size], tolerance)
    nan = float("nan")
    rows = [(nan, nan, 0.0, 0, 0, 0, 0, 0)]
    for i in range(1, len(c)):
        before = t.now
        t.step(i)
        ch = t.now
        # Der kleine Kanal endet nach oben: Das ist das Signal, dass die Gegenbewegung vorbei ist
        left_up = before.start if before and before.end == i and before.why == "oben" and before.direction < 0 else 0
        rows.append((ch.lower(i + 1), ch.upper(i + 1), ch.slope, ch.direction, ch.start, len(ch.touch_low), len(ch.touch_high), left_up) if ch
                    else (nan, nan, 0.0, 0, 0, 0, 0, left_up))
    out = dict(zip(("low", "high", "slope", "dir", "start", "n_low", "n_high", "left_up"), np.array(rows, float).T))
    return {k: v if k in ("low", "high", "slope") else v.astype(int) for k, v in out.items()}


def rsi(c: np.ndarray, n: int = 5) -> np.ndarray:
    """RSI nach Wilder, wie im Bot."""
    change = np.diff(c)
    gain, loss = np.maximum(change, 0).tolist(), np.maximum(-change, 0).tolist()
    out = np.full(len(c), np.nan)
    if len(c) <= n:
        return out
    g, l = sum(gain[:n]) / n, sum(loss[:n]) / n
    values = [100.0 if l == 0 else 100 - 100 / (1 + g / l)]
    for a, b in zip(gain[n:], loss[n:]):
        g, l = (g * (n - 1) + a) / n, (l * (n - 1) + b) / n
        values.append(100.0 if l == 0 else 100 - 100 / (1 + g / l))
    out[n:] = values
    return out


def sma(c: np.ndarray, n: int) -> np.ndarray:
    s = np.concatenate(([0], np.cumsum(c)))
    out = np.full(len(c), np.nan)
    if len(c) >= n:
        out[n - 1:] = (s[n:] - s[:-n]) / n
    return out


def day_before(ts: np.ndarray, day_ts: np.ndarray, values: np.ndarray, missing=np.nan) -> np.ndarray:
    """Je Kerze der Tageswert des Vortags."""
    i = np.searchsorted(day_ts, ts // 86400 * 86400) - 1  # letzter Tag vor dem Tag der Kerze
    return np.where(i >= 0, values[np.maximum(i, 0)], missing)


def daily_filter(ts: np.ndarray, day_ts: np.ndarray, day_close: np.ndarray, n: int = 200) -> np.ndarray:
    """Je Kerze: Lag der Schluss des Vortags über dem Durchschnitt der letzten n Handelstage?"""
    return day_before(ts, day_ts, day_close > sma(day_close, n), False)


def setups(b: dict, day: dict, seconds: int) -> dict:
    """Signale aus der Fachliteratur, je Kerze mit ihrem Schluss bekannt.

    rueckgang: RSI(2) unter 10. hoch: erster Schluss über dem höchsten Tagesschluss der letzten 252 Handelstage.
    sturz: Der Kurs fällt innerhalb einer Stunde um mehr als eine übliche Tagesspanne (ATR über 14 Tage)."""
    c = b["c"]
    top = np.full(len(day["c"]), np.nan)
    if len(top) >= 252:
        top[251:] = np.lib.stride_tricks.sliding_window_view(day["c"], 252).max(axis=1)
    span = np.array(kanal.atr_series(day["h"].tolist(), day["l"].tolist(), day["c"].tolist()))
    top, span = day_before(b["ts"], day["ts"], top), day_before(b["ts"], day["ts"], span)
    today = b["ts"] // 86400
    opened = np.searchsorted(today, today)  # erste Kerze des Tages
    back = np.arange(len(c)) - max(3600 // seconds, 1)
    before = np.where(back >= opened, c[np.maximum(back, 0)], b["o"][opened])
    with np.errstate(invalid="ignore"):
        return {"rueckgang": rsi(c, 2) < 10, "hoch": (c > top) & (np.concatenate(([np.inf], c[:-1])) <= top), "sturz": c < before - span}


# ---------------------------------------------------------------- Käufe und Verkäufe

def signals(b: dict, v: Variante):
    """Käufe als (Kerze, Kurs, Stop, Ziel, Anstieg des Kanals). Entschieden wird mit Kerze t, gekauft in Kerze t+1."""
    o, h, l, c = b["o"], b["h"], b["l"], b["c"]
    if v.kauf == "bot":
        with np.errstate(invalid="ignore"):
            t = np.flatnonzero(b["rsi"][:-1] < 20)
        fill = o[t + 1]
        return t + 1, fill, fill * 0.92, fill * 1.3, np.zeros(len(t))
    if v.kauf in FREE:
        t = np.flatnonzero(b[v.kauf][:-1])
        fill = o[t + 1]
        stop = fill - v.stop * b["atr"][t]
        cost = 2 * v.kosten * fill
        return t + 1, fill, stop, fill + v.crv * (fill - stop + cost) + cost, np.zeros(len(t))
    k = b["lines"][v.kanal, v.bruch]
    ok = (k["dir"] > 0) & (k["n_low"] >= v.unten) & (k["n_high"] >= v.oben)
    small = b["lines"].get((SMALLER.get(v.kanal), v.bruch))
    if v.klein:
        ok = ok & (small["dir"] < 0)
    with np.errstate(invalid="ignore"):
        zone = l <= k["low"] - k["slope"] + 0.15 * (k["high"] - k["low"])  # Kerze reicht in das unterste Stück des Kanals
        middle = (k["low"] + k["high"]) / 2 - k["slope"]
    seen = np.concatenate(([0], np.cumsum(zone)))
    now = np.arange(len(c))
    if v.kauf == "boden":  # Limit-Order auf der unteren Linie
        with np.errstate(invalid="ignore"):
            t = np.flatnonzero(ok[:-1] & (c[:-1] > k["low"][:-1]) & (l[1:] < k["low"][:-1]))
        fill, plan = np.minimum(o[t + 1], k["low"][t]), k["low"][t]
    else:
        turn = np.zeros(len(c), bool)
        with np.errstate(invalid="ignore"):
            if v.kauf == "dreh":  # Boden in den letzten drei Kerzen, Schluss über dem Hoch der Vorkerze
                turn[1:] = (c[1:] > h[:-1]) & (c[1:] < middle[1:])
                since = np.maximum(now - 2, 0)
            elif v.kauf == "ausbruch":  # kleiner Abwärtskanal führte zum Boden und ist nach oben gebrochen
                turn = (small["left_up"] > 0) & (c < middle)
                since = small["left_up"]
            else:  # spaet: erst über der Mitte des Kanals
                turn[1:] = (c[1:] > middle[1:]) & (c[:-1] <= middle[:-1])
                since = np.maximum(k["start"], now - 60)
        ok = ok & turn & (seen[now + 1] - seen[np.minimum(since, now)] > 0)
        t = np.flatnonzero(ok[:-1])
        fill = plan = o[t + 1]
    stop, goal = k["low"][t] - v.stop * b["atr"][t], k["high"][t].copy()
    # Entschieden wird mit dem Limit (boden) oder dem Eröffnungskurs. Eröffnet der Kurs unter dem Stop, wird die Limit-Order trotzdem
    # ausgeführt und sofort wieder verkauft. Ein Kauf zur Eröffnung unterbleibt dann.
    cost = 2 * v.kosten * plan
    fits = (plan > stop) & (goal - plan - cost >= v.crv * (plan - stop + cost))
    if v.verkauf in ("ziel", "laufen", "frueh"):  # Ziel ohne Bezug zur oberen Linie
        goal = plan + v.crv * (plan - stop + cost) + cost
        fits = plan > stop
    return t[fits] + 1, fill[fits], stop[fits], goal[fits], k["slope"][t][fits]


def follow(k: dict, atr: np.ndarray, v: Variante, e: int, size: int, stop: float, goal: float):
    """Stop und Ziel je Kerze ab dem Kauf, nach dem jeweils letzten Stand des Kanals. Dazu die Kerze, zu deren Eröffnung nach einem Bruch
    verkauft wird. Der Stop steigt nur, nach dem Ende des Kanals bleiben beide Marken stehen."""
    seen = slice(e - 1, e - 1 + size)  # Stand nach dem Schluss der Vorkerze
    gone = np.flatnonzero((k["start"][seen] != k["start"][e - 1]) | (k["dir"][seen] <= 0))
    alive = int(gone[0]) if gone.size else size
    low, high = k["low"][seen][:alive] - v.stop * atr[seen][:alive], k["high"][seen][:alive]
    stops = np.maximum.accumulate(np.concatenate(([stop], low[1:], np.full(size - alive, -np.inf))))[:size]
    goals = np.concatenate(([goal], high[1:], np.full(size - alive, high[-1] if alive > 1 else goal)))[:size]
    return stops, goals, alive if gone.size else None


def sell(b: dict, v: Variante, e: int, fill: float, stop: float, goal: float, slope: float, lines_now: dict | None = None):
    """Verkauf als (Kerze, Kurs, Grund). Limit-Käufe erreichen ihr Ziel erst ab der nächsten Kerze.

    Mit lines_now folgen Stop und Ziel dem Kanal. Zufallskäufe haben keinen Kanal, dort steigen sie mit dem Anstieg beim Kauf."""
    end = min(e + v.halten, len(b["c"]) - 1)
    o, h, l, c = (b[k][e:end + 1] for k in "ohlc")
    size = end - e + 1
    bot, inside = v.kauf == "bot", v.kauf == "boden"
    broken = None
    if lines_now is not None and v.verkauf in ("kanal", "oberkante"):
        rising, goals, broken = follow(lines_now, b["atr"], v, e, size, stop, goal)
    else:
        rising, goals = stop + slope * np.arange(size), goal + slope * np.arange(size)
    if v.verkauf != "oberkante":
        goals = np.full(size, goal)
    if bot:
        stops = np.maximum.accumulate(np.concatenate(([fill], h[:-1]))) * 0.92
    elif v.verkauf == "laufen":
        high = np.concatenate(([fill], h[:-1]))
        if inside and size > 1:  # das Hoch der Kaufkerze kann vor dem Kauf liegen
            high[1] = fill
        peak = np.maximum.accumulate(high)
        stops = np.where(peak >= goal, np.maximum(peak - (fill - stop), stop), stop)
    elif v.verkauf == "kanal":
        stops = rising
    else:
        stops = np.full(size, stop)
    hit = np.flatnonzero(l <= stops)
    first, price, why = size, c[-1], "zeit"
    if hit.size:
        first, why = int(hit[0]), "stop"
        price = min(fill, stops[0]) if first == 0 else min(o[first], stops[first])
    if bot or v.verkauf in ("oberkante", "ziel"):
        wins = np.flatnonzero(h >= goals)
        if inside:
            wins = wins[wins > 0]
        if wins.size and wins[0] < first:
            first, why = int(wins[0]), "ziel"
            price = goals[0] if first == 0 else max(o[first], goals[first])
    if v.verkauf == "kanal" and broken is not None and broken <= first and broken < size:  # Bruch mit dem Schluss davor
        first, why, price = broken, "bruch", o[broken]
    if bot or v.verkauf == "frueh":
        off = np.flatnonzero(b["rsi"][e:end] > 70)  # Schluss von Kerze k, Verkauf zur Eröffnung von k+1
        if off.size and off[0] + 1 <= first:
            first, why = int(off[0]) + 1, "signal"
            price = o[first]
    return e + min(first, size - 1), float(price), why


def random_buys(b: dict, v: Variante, trades: np.ndarray, rng) -> np.ndarray:
    """Zufallskäufe zur Eröffnung einer Kerze in den 63 Handelstagen ab dem Kauf, Stop und Ziel gleich weit entfernt.

    Frühere Kerzen scheiden aus: Dass danach ein Kanal entstand, wüsste man dort noch nicht. Gibt je Trade die mittlere Nettorendite zurück."""
    out = np.empty(len(trades))
    w = replace(v, kauf="dreh") if v.kauf != "bot" else v
    ahead = 63 * PER_DAY[v.tf]
    for i, (e, fill, stop, goal, slope) in enumerate(trades):
        e = int(e)
        stop = min(stop, fill * (1 - 1e-9))
        got = []
        for r in rng.integers(e, min(e + ahead, len(b["c"])), CONTROLS).tolist():
            price = b["o"][r]
            got.append(sell(b, w, r, price, price * stop / fill, price * goal / fill, price * slope / fill)[1] / price)
        out[i] = np.mean(got) * (1 - v.kosten) / (1 + v.kosten) - 1
    return out


def run_stock(b: dict, v: Variante, seed: int = 0) -> np.ndarray:
    """Alle Trades einer Aktie. Spalten: Kaufzeit, Verkaufszeit, netto, Risiko, netto in Risiken, Zufall netto, Grund, Kaufkurs."""
    e, fill, stop, goal, slope = signals(b, v)
    ok = b["use"][e - 1] if e.size else np.zeros(0, bool)
    if v.trend:
        ok = ok & b["trend"][e - 1]
    if v.markt:
        ok = ok & b["markt"][e - 1]
    e, fill, stop, goal, slope = e[ok], fill[ok], stop[ok], goal[ok], slope[ok]
    lines_now = b["lines"].get((v.kanal, v.bruch)) if v.kauf not in FREE else None
    rows, taken, free, i = [], [], 0, 0
    while True:
        i = i + int(np.searchsorted(e[i:], free))
        if i >= len(e):
            break
        k = int(e[i])
        x, price, why = sell(b, v, k, fill[i], stop[i], goal[i], slope[i], lines_now)
        net = price / fill[i] * (1 - v.kosten) / (1 + v.kosten) - 1
        risk = max(fill[i] - stop[i], 0) / fill[i] + 2 * v.kosten
        rows.append((b["ts"][k], b["ts"][x], net, risk, net / risk, 0.0, {"stop": 0, "ziel": 1, "signal": 2, "zeit": 3, "bruch": 4}[why], fill[i]))
        taken.append((k, fill[i], stop[i], goal[i], slope[i]))
        free = x + 1
        i += 1
    out = np.array(rows, float).reshape(-1, 8)
    if len(out):
        out[:, 5] = random_buys(b, v, np.array(taken), np.random.default_rng(seed))
    return out


# ---------------------------------------------------------------- Auswertung

def tested(x: np.ndarray, begin: np.ndarray, end: np.ndarray) -> tuple[float, float]:
    """Mittelwert je Trade und t-Wert (Newey-West). Trades mit überlappender Haltedauer teilen sich dieselbe Marktbewegung.

    Deshalb reicht die Bündelung über das Doppelte der längeren Haltedauern. Bleiben weniger als acht solcher Zeiträume, ist der
    t-Wert nicht berechenbar und zählt als 0."""
    if len(x) < 30:
        return float(x.mean()) if len(x) else 0.0, 0.0
    m = x.mean()
    days, idx = np.unique(begin // 86400, return_inverse=True)
    span = np.arange(days[0], days[-1] + 1)
    span = span[(span + 3) % 7 < 5]  # Montag bis Freitag
    s = np.bincount(np.searchsorted(span, days)[idx], x - m, len(span))
    hold = np.quantile((end - begin) / 86400, 0.75) * 5 / 7
    lag = int(np.ceil(2 * hold)) + 1
    if len(span) < 8 * lag:
        return float(m), 0.0
    var = s @ s + 2 * sum((1 - k / (lag + 1)) * (s[k:] @ s[:-k]) for k in range(1, lag + 1))
    se = np.sqrt(max(var, s @ s) * len(span) / (len(span) - lag)) / len(x)
    return float(m), float(m / se) if se > 0 else 0.0


def summary(t: np.ndarray) -> dict:
    """Kennzahlen aller Trades einer Variante."""
    if not len(t):
        return {"trades": 0}
    net, r = t[:, 2], t[:, 4]
    mean, tv = tested(net, t[:, 0], t[:, 1])
    diff, td = tested(net - t[:, 5], t[:, 0], t[:, 1])
    win = net > 0
    years = np.array([datetime.fromtimestamp(int(s), timezone.utc).year for s in t[:, 0]])
    return {"trades": len(t), "netto": mean, "t": tv, "in_r": float(r.mean()), "treffer": float(win.mean()),
            "gewinn_r": float(r[win].mean()) if win.any() else 0.0, "verlust_r": float(r[~win].mean()) if (~win).any() else 0.0,
            "risiko": float(np.median(t[:, 3])), "zufall": float(t[:, 5].mean()), "vorsprung": diff, "t_zufall": td,
            "tage": float(np.median(t[:, 1] - t[:, 0]) / 86400), "ziel": float((t[:, 6] == 1).mean()),
            "jahre": {int(y): round(float(net[years == y].mean()) * 100, 3) for y in np.unique(years)}}


# ---------------------------------------------------------------- Daten

def load_bars(path: Path) -> dict:
    z = np.load(path)
    return {k: z[k].astype(np.int64 if k == "ts" else np.float64) for k in ("ts", "o", "h", "l", "c")}


def market(folder: Path) -> tuple[np.ndarray, np.ndarray]:
    """Durchschnitt aller Aktien als Tagesreihe, gleich gewichtet."""
    file = folder / "markt.npz"
    if not file.exists():
        logs: dict[int, list] = {}
        sub = "tag" if (folder / "tag").exists() else "stunde"  # Tageskerzen reichen weiter zurück
        for p in sorted((folder / sub).glob("*.npz")):
            d = resample(load_bars(p), 86400)
            for ts, r in zip(d["ts"][1:].tolist(), np.diff(np.log(d["c"])).tolist()):
                logs.setdefault(ts, []).append(r)
        ts = np.array(sorted(logs))
        np.savez(file, ts=ts, c=np.exp(np.cumsum([np.mean(logs[t]) for t in ts.tolist()])))
    z = np.load(file)
    return z["ts"], z["c"]


def prepare(folder: Path, symbol: str, v: Variante, wanted: set[tuple[str, float]], section: str) -> dict | None:
    path = file_of(folder, v, symbol)
    if not path.exists():
        return None
    raw = load_bars(path)
    first, last = section_of(folder, v.tf, section)
    raw = {k: x[raw["ts"] < last] for k, x in raw.items()}  # spätere Kurse gelangen gar nicht erst in die Rechnung
    b = resample(raw, FRAMES[v.tf])
    if len(b["ts"]) < 300:
        return None
    long = folder / "tag" / f"{symbol}.npz"  # für den Durchschnitt über 200 Tage, wenn die kleinen Kerzen nicht so weit zurückreichen
    day = resample(load_bars(long) if long.exists() else raw, 86400)
    b["trend"] = daily_filter(b["ts"], day["ts"], day["c"])
    b["markt"] = daily_filter(b["ts"], *market(folder))
    b["rsi"] = rsi(b["c"])
    b["atr"] = np.array(kanal.atr_series(b["h"].tolist(), b["l"].tolist(), b["c"].tolist()))
    b["lines"] = {(size, tol): lines(b, size, tol) for size, tol in wanted}
    b["use"] = b["ts"] >= first
    return b | setups(b, day, FRAMES[v.tf])


def _job(args):
    folder, symbol, seed, variants, section = args
    out, cache = {}, {}
    for v in variants:
        key = (v.tf, v.gruppe)
        if key not in cache:
            same = [w for w in variants if (w.tf, w.gruppe) == key and w.kauf not in ("bot", *FREE)]
            wanted = {(size, w.bruch) for w in same for size in (w.kanal, SMALLER.get(w.kanal)) if size}
            cache[key] = prepare(folder, symbol, v, wanted, section)
        if cache[key] is not None:
            out[v] = run_stock(cache[key], v, seed)
    return symbol, out


def evaluate(folder: Path, variants: list[Variante], section: str) -> dict[Variante, dict[str, np.ndarray]]:
    symbols = sorted({p.stem for sub in ("stunde", "minute") for p in (folder / sub).glob("*.npz")})
    market(folder)
    found: dict[Variante, dict[str, np.ndarray]] = {v: {} for v in variants}
    with ProcessPoolExecutor(WORKERS) as pool:
        for symbol, out in pool.map(_job, [(folder, s, i, variants, section) for i, s in enumerate(symbols)]):
            for v, rows in out.items():
                found[v][symbol] = rows
    return found


# ---------------------------------------------------------------- Depot

def depot(folder: Path, trades: dict[str, np.ndarray], v: Variante, section: str) -> dict:
    """Zehn Plätze, Tageswerte zu Schlusskursen, Vergleich mit dem Durchschnitt derselben Aktien."""
    closes, first, last = {}, *section_of(folder, v.tf, section)
    for s in trades:
        d = resample(load_bars(file_of(folder, v, s)), 86400)
        keep = (d["ts"] >= first - 40 * 86400) & (d["ts"] < last)
        closes[s] = (d["ts"][keep], d["c"][keep])
    days = np.unique(np.concatenate([d for d, _ in closes.values()]))
    price = {}
    for s, (d, c) in closes.items():
        i = np.searchsorted(d, days, "right") - 1
        price[s] = np.where((i >= 0) & (days <= d[-1]), c[np.maximum(i, 0)], np.nan)  # nach dem letzten Kurs fällt die Aktie heraus
    grid = np.array([np.diff(np.log(p)) for p in price.values()])
    start = int(np.searchsorted(days, first))
    average = np.expm1(grid[:, max(start - 1, 0):]).copy()
    average = np.nanmean(average, axis=0)
    events = sorted((r[0], r[1], s, r[7], r[2]) for s, rows in trades.items() for r in rows)
    curves = []
    for draw in range(DRAWS):
        rng = np.random.default_rng(draw)
        order = rng.random(len(events))
        queue = sorted(range(len(events)), key=lambda i: (events[i][0], order[i]))
        cash, held, value, k = 1.0, [], [], 0
        total = 1.0
        for d in range(max(start, 0), len(days)):
            close_of_day = days[d] + 86400
            while True:  # Käufe und Verkäufe des Tages in zeitlicher Reihenfolge
                nxt = events[queue[k]][0] if k < len(queue) else np.inf
                out = min((p[0] for p in held), default=np.inf)
                if min(nxt, out) >= close_of_day:
                    break
                if out < nxt:
                    p = min(held)
                    held.remove(p)
                    cash += p[1]
                    continue
                _, sold, s, fill, net = events[queue[k]]
                k += 1
                size = min(total / SLOTS, cash)
                if len(held) < SLOTS and size > 1e-9:
                    cash -= size
                    held.append((sold, size * (1 + net), s, size / fill))
            total = cash + sum(p[3] * price[p[2]][d] for p in held)
            value.append(total)
        curves.append(np.diff(np.log([1.0, *value])))
    r = np.expm1(np.mean(curves, axis=0))
    average = average[-len(r):]
    X = np.column_stack((np.ones(len(r)), average))
    coef, *_ = np.linalg.lstsq(X, r, rcond=None)
    u = X * (r - X @ coef)[:, None]
    inv = np.linalg.inv(X.T @ X)
    S = u.T @ u
    for lag in range(1, 11):
        g = u[lag:].T @ u[:-lag]
        S += (1 - lag / 11) * (g + g.T)
    se = np.sqrt((inv @ S @ inv)[0, 0])
    curve = np.cumsum(np.log1p(r))

    def numbers(x):
        return {"rendite": float(np.expm1(np.log1p(x).mean() * 252)), "sharpe": float(x.mean() / x.std() * 252 ** 0.5) if x.std() > 0 else 0.0,
                "rueckgang": float(np.expm1((np.cumsum(np.log1p(x)) - np.maximum.accumulate(np.concatenate(([0], np.cumsum(np.log1p(x)))))[1:]).min()))}
    return {"depot": numbers(r), "durchschnitt": numbers(average), "alpha": float(coef[0] * 252), "t_alpha": float(coef[0] / se) if se > 0 else 0.0,
            "beta": float(coef[1]), "tage": len(curve)}


# ---------------------------------------------------------------- Runden

def round_one() -> list[Variante]:
    out = [Variante(tf, size, k, x) for tf, size, k, x in product(FRAMES, kanal.SIZES, ("boden", "dreh", "ausbruch", "spaet"),
                                                                  ("oberkante", "ziel", "laufen", "kanal", "frueh"))
           if k != "ausbruch" or size in SMALLER]
    return out + [Variante(tf, kauf="bot", verkauf="frueh") for tf in FRAMES]


def round_literature() -> list[Variante]:
    """Regeln aus veröffentlichten Studien. Den Sturz innerhalb einer Stunde gibt es auf Tageskerzen nicht."""
    out = [Variante(tf, kauf=k, verkauf=x, stop=s, trend=1) for tf, k, x, s in product(FRAMES, FREE, ("ziel", "laufen"), (1.0, 2.0, 4.0, 8.0))
           if (tf, k) != ("1d", "sturz")]
    return out + [replace(v, trend=0) for v in out if v.kauf == "sturz"]


CHANGES = [{"stop": 0.5}, {"stop": 2.0}, {"stop": 4.0}, {"bruch": 1.0}, {"crv": 1.5}, {"crv": 3.0}, {"trend": 1}, {"trend": 1, "markt": 1}, {"klein": 1},
           {"halten": 960}, {"unten": 3}, {"kosten": 0.0005}]


def round_two() -> list[Variante]:
    """Je eine Eigenschaft der Kanalstrategien ändern, damit man sieht, was sie bringt. kosten: große Orders in sehr liquiden Aktien."""
    base = [Variante(tf, size, k, x) for tf, size, k, x in product(FRAMES, ("klein", "mittel"), ("boden", "dreh", "spaet"), ("ziel", "laufen", "oberkante"))]
    return base + [replace(v, **c) for c in CHANGES for v in base if "klein" not in c or v.kanal in SMALLER]


def effects(rows: list[tuple[Variante, dict]]) -> str:
    """Was ändert sich gegenüber derselben Variante ohne die Änderung? Mittel über alle Paare mit genügend Trades."""
    by, lines = dict(rows), ["| Timeframe | Änderung | Paare | Ø netto vorher | nachher | Vorsprung vor Zufall vorher | nachher | besser |", "|" + " --- |" * 8]
    for tf in FRAMES:
        for c in CHANGES:
            pairs = [(by[v], by[w]) for v in by if v.tf == tf for w in [replace(v, **c)] if w != v and w in by
                     and all(getattr(v, k) == getattr(Variante(tf), k) for k in ("stop", "bruch", "crv", "trend", "markt", "klein", "halten", "unten", "kosten"))
                     and min(by[v]["trades"], by[w]["trades"]) >= 100]
            if pairs:
                m = [np.mean([p[i][k] for p in pairs]) for k in ("netto", "vorsprung") for i in (0, 1)]
                lines.append(f"| {tf} | {' '.join(f'{k}={x}' for k, x in c.items())} | {len(pairs)} | " + " | ".join(f"{x:+.2%}" for x in m)
                             + f" | {np.mean([b['netto'] > a['netto'] for a, b in pairs]):.0%} |")
    return "\n".join(lines)


def table(rows: list[tuple[Variante, dict]]) -> str:
    head = ("| Variante | Trades | Ø netto | t | in Risiken | Gewinner | Ø Gewinn | Ø Verlust | Risiko | Zufall | Vorsprung | t | Tage |\n" + "|" + " --- |" * 13)
    lines = [head]
    for v, s in rows:
        if s["trades"]:
            lines.append(f"| {v.name()} | {s['trades']} | {s['netto']:+.2%} | {s['t']:.1f} | {s['in_r']:+.2f} | {s['treffer']:.0%} | {s['gewinn_r']:+.1f} | "
                         f"{s['verlust_r']:+.1f} | {s['risiko']:.2%} | {s['zufall']:+.2%} | {s['vorsprung']:+.2%} | {s['t_zufall']:.1f} | {s['tage']:.1f} |")
    return "\n".join(lines)


def overview(rows: list[tuple[Variante, dict]]) -> str:
    """Was bringt welche Eigenschaft? Mittel über alle Varianten mit genügend Trades, damit nicht ein Zufallstreffer das Bild bestimmt."""
    lines = ["| Timeframe | Eigenschaft | Varianten | Ø netto | in Risiken | Vorsprung vor Zufall | im Plus |", "|" + " --- |" * 7]
    good = [(v, s) for v, s in rows if s["trades"] >= 100]
    for tf in FRAMES:
        for field in ("kanal", "kauf", "verkauf"):
            for value in dict.fromkeys(getattr(v, field) for v, _ in good):
                x = [s for v, s in good if v.tf == tf and getattr(v, field) == value]
                if x:
                    lines.append(f"| {tf} | {field} {value} | {len(x)} | {np.mean([s['netto'] for s in x]):+.2%} | {np.mean([s['in_r'] for s in x]):+.2f} | "
                                 f"{np.mean([s['vorsprung'] for s in x]):+.2%} | {np.mean([s['netto'] > 0 for s in x]):.0%} |")
    return "\n".join(lines)


def log(folder: Path, label: str, rows: list[tuple[Variante, dict]]) -> None:
    """Jeder Versuch wird festgehalten, auch die schlechten."""
    file = folder / "versuche.csv"
    new = not file.exists()
    with file.open("a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["runde", "abschnitt", *(f.name for f in fields(Variante)), "trades", "netto", "t", "in_r", "treffer", "vorsprung", "t_zufall"])
        for (runde, abschnitt), (v, s) in ((label.split("/"), r) for r in rows):
            w.writerow([runde, abschnitt, *asdict(v).values(), *(round(s.get(k, 0), 5) for k in ("trades", "netto", "t", "in_r", "treffer", "vorsprung", "t_zufall"))])


def read_log(folder: Path, section: str) -> dict[Variante, dict]:
    kinds = {f.name: type(getattr(Variante("1h"), f.name)) for f in fields(Variante)}
    out = {}
    with (folder / "versuche.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["abschnitt"] == section:
                out[Variante(**{k: t(r[k]) for k, t in kinds.items()})] = {"trades": int(float(r["trades"])), "t": float(r["t"]), "netto": float(r["netto"])}
    return out


def best(folder: Path) -> list[Variante]:
    """Je Timeframe die Variante mit dem höchsten t-Wert in den Entwicklungsjahren, Kosten wie im Plan, ab 300 Trades und im Plus."""
    tried = {v: s for v, s in read_log(folder, "entwicklung").items() if v.kosten == 0.0017 and v.kauf != "bot" and v.verkauf != "frueh"
             and v.gruppe == "alle" and s["trades"] >= MIN_TRADES and s["netto"] > 0}
    return [max((v for v in tried if v.tf == tf), key=lambda v: tried[v]["t"]) for tf in FRAMES if any(v.tf == tf for v in tried)]


def run(folder: Path, name: str, variants: list[Variante], section: str, with_depot: bool = False) -> None:
    found = evaluate(folder, variants, section)
    rows = [(v, summary(np.concatenate(list(t.values())) if t else np.zeros((0, 8)))) for v, t in found.items()]
    rows.sort(key=lambda r: (list(FRAMES).index(r[0].tf), -r[1].get("t", 0)))
    log(folder, f"{name}/{section}", rows)
    text = f"# {name}, Abschnitt {section}\n\n{table(rows)}\n"
    if len(rows) > 30:
        text += f"\n## Mittel je Eigenschaft\n\n{overview(rows)}\n"
    if name == "runde2":
        text += f"\n## Wirkung jeder Änderung\n\n{effects(rows)}\n"
    if with_depot:
        for v, s in rows:
            if s["trades"]:
                text += f"\n{v.name()}: je Jahr in % {json.dumps(s['jahre'])}\nDepot: {json.dumps(depot(folder, found[v], v, section))}\n"
    (folder / f"{name}-{section}.md").write_text(text, encoding="utf-8")
    print(text)


def main() -> None:
    folder, step = Path(sys.argv[1]).expanduser(), sys.argv[2]
    if step == "runde1":
        run(folder, "runde1", round_one(), "entwicklung")
    elif step == "schluss":
        if (folder / f"beste-{step}.md").exists():
            raise SystemExit(f"Der Abschnitt {step} wurde schon geprüft. Er wird nicht noch einmal geöffnet.")
        run(folder, "beste", best(folder), step, with_depot=True)
    elif step in ("literatur", "runde2"):
        run(folder, step, round_literature() if step == "literatur" else round_two(), "entwicklung")
    else:  # weitere Runden: JSON-Datei mit einer Liste von Varianten
        plan = json.loads(Path(step).read_text())
        run(folder, Path(step).stem, [Variante(**p) for p in plan], "entwicklung")


if __name__ == "__main__":
    main()
