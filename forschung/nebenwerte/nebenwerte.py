"""Kauft die stärksten unter den kleinen europäischen Firmen. (Prüfplan: README.md)

Aufruf: python nebenwerte.py ORDNER anderswo      Teil A, liest ORDNER/french
        python nebenwerte.py ORDNER abdeckung     Teil B, zählt nur, zeigt keine Rendite
        python nebenwerte.py ORDNER aktien        Teil B, liest ORDNER/europa und ORDNER/french
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "landkarte"))
from landkarte import alpha, num, pct  # noqa: E402

GROUPS = {"deutschsprachig": ["DE", "AT", "CH"], "Norden": ["SE", "NO", "DK", "FI"], "Großbritannien und Irland": ["GB", "IE"],
          "Süden und Westen": ["FR", "NL", "BE", "IT", "ES", "PT"]}
SIZES = {"klein": (5e4, 1e6, 0.010), "mittel": (1e6, 1e7, 0.004), "groß": (1e7, np.inf, 0.002)}  # Tagesumsatz von, bis, Kosten je Order
TAXES = {"GB": [("2000-01-01", 0.005)], "IE": [("2000-01-01", 0.010)],  # Steuer beim Kauf, die übrigen drei nur für Firmen ab 0,5 bis 1 Mrd. Euro
         "FR": [("2012-08-01", 0.002), ("2017-01-01", 0.003), ("2025-04-01", 0.004)], "IT": [("2013-03-01", 0.001), ("2026-01-01", 0.002)],
         "ES": [("2021-01-16", 0.002)]}
ALWAYS = ("GB", "IE")
FIRST, SPLIT, LISTED, FEWEST = "2006-01", 2016, 2019, 40  # erst ab 2019 kennt die Aktienliste auch die meisten Pleiten
PROVEN, TRACE = 3.5, 2.0
WINDOW, TRADED = 126, 0.9


# Teil A

def tables(text: str) -> dict[str, pd.DataFrame]:
    """Alle Monatstabellen einer French-Datei nach Überschrift, 25 Spalten (Größe 1 bis 5, Kursanstieg 1 bis 5)."""
    out, title, rows = {}, "", []
    for l in [*text.splitlines(), ""]:
        cells = [c.strip() for c in l.split(",")]
        if re.fullmatch(r"\d{6}", cells[0]) and len(cells) == 26:
            rows.append(cells)
            continue
        if rows:
            d = pd.DataFrame(rows).astype(float)
            days = pd.to_datetime(d[0].astype(int).astype(str), format="%Y%m") + pd.offsets.MonthEnd(0)
            v = d.drop(columns=0).to_numpy()
            columns = pd.MultiIndex.from_product([range(1, 6), range(1, 6)])
            out.setdefault(title, pd.DataFrame(np.where(v <= -99, np.nan, v), pd.DatetimeIndex(days), columns))
            rows = []
        if l.strip() and cells[0]:
            title = l.strip().strip(",")
    return out


def elsewhere(files: dict[str, dict[str, pd.DataFrame]], free: pd.Series) -> list[dict]:
    """Käufe der stärksten 20 % gegen den Durchschnitt gleich großer Firmen, vor Kosten."""
    out = []
    for area, until in (("Europa", "2005-12"), ("Japan", None), ("Asien-Pazifik ohne Japan", None)):
        t = files[area]
        d = next(v for k, v in t.items() if "value weighted" in k.lower() and "return" in k.lower())[:until] / 100
        rf = free.reindex(d.index).fillna(0.0)
        for size, label in ((1, "kleinste"), (2, "klein")):
            row = d[[(size, k) for k in range(1, 6)]]
            r, m = row[(size, 5)] - rf, row.mean(axis=1) - rf
            half = np.arange(len(r)) < len(r) // 2
            a, tt, beta = alpha(r.to_numpy(), m.to_numpy())
            parts = [alpha(r[k].to_numpy(), m[k].to_numpy())[0] for k in (half, ~half)]
            steady = min(parts) > 0
            out.append({"region": area, "firmen": label, "von": f"{d.index[0]:%m.%Y}", "bis": f"{d.index[-1]:%m.%Y}", "alpha": a, "t": tt, "beta": beta, "haelften": parts,
                        "grenze": a / 8,  # vierfacher Umschlag im Jahr, Kauf und Verkauf
                        "urteil": "belegt" if steady and tt >= PROVEN else "Spur" if steady and tt >= TRACE else "nein"})
    return out


def firm_sizes(t: dict[str, pd.DataFrame]) -> list[str]:
    n = next(v for k, v in t.items() if "number of firms" in k.lower())
    cap = next(v for k, v in t.items() if "market cap" in k.lower() or "firm size" in k.lower())
    out = []
    for year in ("2006", "2016", "2026"):
        for size, label in ((1, "kleinste"), (2, "klein")):
            count, value = (x.loc[year, [(size, k) for k in range(1, 6)]].iloc[-1] for x in (n, cap))
            out.append(f"{year} {label}: {count.sum():.0f} Firmen, im Schnitt {(count * value).sum() / count.sum():.0f} Mio. Dollar")
    return out


# Teil B: ein Datensatz je Aktie und Monat

def in_pence(close: np.ndarray, adj: np.ndarray) -> np.ndarray:
    """Yahoo verrechnet bei Londoner Kursen in Pence die Dividende in Pfund, also hundertmal zu klein. Betroffene Reihen werden neu verrechnet."""
    ratio = adj / close
    paid = np.append(0.0, 1 - ratio[:-1] / ratio[1:])
    real = paid > 1e-5  # darunter ist es Rundung
    if not real.any() or np.median(paid[real]) >= 0.003:
        return adj
    paid = np.where(real, np.where(paid < 0.003, 100 * paid, paid), 0.0)
    keep = np.append((1 - paid[1:])[::-1].cumprod()[::-1], 1.0)
    return close * ratio[-1] * keep


def dividends(close: np.ndarray, adj: np.ndarray) -> tuple[np.ndarray, int]:
    """(Kurse, falsche Ausschüttungen). Nach Abspaltungen rechnet Yahoo alte Kurse herunter, alte Dividenden aber nicht.

    Fällt der Kurs bei einer Ausschüttung über 8 % nicht einmal halb so stark wie nötig, zählt an dem Tag nur die Bewegung des Kurses."""
    paid = (adj[1:] / close[1:]) / (adj[:-1] / close[:-1])
    wrong = (paid > 1.08) & (close[1:] / close[:-1] - 1 > (1 / paid - 1) / 2)
    lift = np.where(wrong, paid, 1.0)
    return adj * np.append(np.cumprod(lift[::-1])[::-1], 1.0), int(wrong.sum())


def exact(close: np.ndarray) -> np.ndarray:
    """Wahr, wenn der Kurs auf einer Handelsstufe liegt, also so an der Börse stand. Umgerechnete Kurse sind krumm."""
    digits = np.select([close < 5, close < 50, close < 500], [4, 3, 2], 1)
    scaled = close * 10.0 ** digits
    return np.abs(scaled - np.rint(scaled)) <= np.maximum(2e-7 * scaled, 1e-6)


def too_early(day: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray, adj: np.ndarray) -> tuple[np.ndarray, int]:
    """(Kurse, überbrückte Tage). Seit 2024 rechnet Yahoo Kapitalerhöhungen und Abspaltungen einige Tage zu früh ein und lässt die Kurse davor stehen.

    So entsteht ein Sturz, den es nie gab. Zu erkennen an 20 Tagen mit echten Kursen, dann 2 bis 12 mit krummen. Nach einer Zusammenlegung sind alte
    Kurse mal rund, mal krumm, deshalb zählen Hoch, Tief und Schluss gemeinsam. Der falsche Tag zählt null."""
    exacts = np.column_stack([exact(v) for v in (high, low, close)])
    real, odd = exacts.all(axis=1), exacts.sum(axis=1) <= 1
    adj, found = adj.copy(), 0
    for t in np.flatnonzero(odd[1:] & real[:-1] & (day[1:] >= np.datetime64("2024-01-01"))) + 1:
        length = int(np.argmin(np.append(odd[t:], False)))
        if t >= 20 and real[t - 20:t].sum() >= 18 and 2 <= length <= 12:
            adj[:t] *= adj[t] / adj[t - 1]
            found += 1
    return adj, found


def clean(adj: np.ndarray, volume: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray, int, int]:
    """(Kurse, brauchbare Tage, entfernte Ausreißer, überbrückte Sprünge).

    Ein bleibender Sprung um mehr als das Vierfache oder um mehr als -95 % ist fast immer eine vergessene Umrechnung. Er zählt als Rendite null.
    Mit volume bleibt ein Sprung nach oben stehen, wenn an dem Tag mindestens zehnmal so viel gehandelt wurde wie sonst, dann war er echt."""
    adj, ok, bridged, fell = adj.copy(), np.ones(len(adj), bool), 0, -99
    move = adj[1:] / adj[:-1]
    for i in np.flatnonzero((move > 2.5) | (move < 0.25)) + 1:
        if not ok[i]:
            continue
        before = adj[:i][ok[:i]][-1]
        back = np.flatnonzero(np.abs(adj[i:i + 6] / before - 1) < 0.3)
        if len(back) and back[0] > 0:
            ok[i:i + back[0]] = False
        elif not 0.05 < adj[i] / before < 4 and not (volume is not None and adj[i] > before and i - fell > 10 and lively(volume, i)):
            fell = i if adj[i] < before else fell  # der Rücksprung nach einem falschen Sturz ist nicht echt
            adj[:i] *= adj[i] / before
            bridged += 1
    return adj, ok, int((~ok).sum()), bridged


def lively(volume: np.ndarray, i: int) -> bool:
    usual = np.median(volume[max(0, i - 60):i])
    return bool(usual > 0 and volume[i] >= 10 * usual)  # ohne üblichen Handel sagt ein einzelner Tag nichts


def half_spread(high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
    """Halbe Spanne je Tag nach Abdi und Ranaldo (2017), aus Schluss und Tagesmitte."""
    c, mid = np.log(close), (np.log(high) + np.log(low)) / 2
    return np.concatenate((np.sqrt(np.maximum(4 * (c[:-1] - mid[:-1]) * (c[:-1] - mid[1:]), 0)) / 2, [np.nan]))


def features(d: pd.DataFrame, fx: pd.Series, months: pd.PeriodIndex) -> tuple[dict[str, np.ndarray], tuple[int, int, int, int]]:
    """Je Monat, was am Monatsende bekannt war, und die Kurse der Ausführung danach. d: high, low, close, adj, volume."""
    paid, wrong = dividends(d["close"].to_numpy(), d["adj"].to_numpy())
    paid, early = too_early(d.index.to_numpy(), *(d[k].to_numpy() for k in ("high", "low", "close")), paid)
    fixed, ok, spikes, bridged = clean(paid, d["volume"].to_numpy())
    d = d.assign(adj=fixed)[ok]
    rate = fx.reindex(d.index, method="ffill").to_numpy()
    close, adj, vol = d["close"].to_numpy(), d["adj"].to_numpy() * rate, d["volume"].to_numpy()
    moved = np.concatenate(([False], close[1:] != close[:-1])) | (d["high"].to_numpy() > d["low"].to_numpy())  # Yahoo rundet kleine Umsätze auf null
    turnover, traded = pd.Series(close * rate * vol), pd.Series(((vol > 0) | moved).astype(float))
    median, share = turnover.rolling(WINDOW).median().to_numpy(), traded.rolling(WINDOW).mean().to_numpy()
    spread = pd.Series(half_spread(d["high"].to_numpy(), d["low"].to_numpy(), d["close"].to_numpy())).shift(1).rolling(WINDOW, min_periods=60).mean().to_numpy()
    day = d.index.to_numpy()
    starts = (months + 1).to_timestamp().to_numpy()  # erster Tag des Folgemonats
    out = {k: np.full(len(months), np.nan) for k in ("adj", "turnover", "share", "spread", "exec", "late", "alive", "alive_late")}
    live = np.flatnonzero((vol > 0) | moved)
    for i, s in enumerate(starts):
        last = np.searchsorted(day, s) - 1
        if last < 0:
            continue
        fresh = s - day[last] <= np.timedelta64(10, "D")
        if fresh:
            out["adj"][i], out["turnover"][i], out["share"][i], out["spread"][i] = adj[last], median[last], share[last], spread[last]
        for key, shift in (("exec", 0), ("late", 7)):
            a = s + np.timedelta64(shift, "D")
            hit = live[np.searchsorted(day[live], a):][:1]
            bought = len(hit) and day[hit[0]] < a + np.timedelta64(7, "D")
            out[key][i] = adj[hit[0]] if bought else adj[np.searchsorted(day, a) - 1]
            out["alive" if key == "exec" else "alive_late"][i] = 1.0 if bought else 0.0
    return out, (spikes, bridged, wrong, early)


def simulate(score: np.ndarray, buy: np.ndarray, keep: np.ndarray, can: np.ndarray, r: np.ndarray, cost: np.ndarray, extra: np.ndarray,
             limit: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(Rendite, gehandelter Anteil) je Monat. Kauft neue Aktien in Durchschnittsgröße, lässt Bestehendes laufen, kürzt über dem Dreifachen."""
    n = r.shape[1]
    w, out, traded = np.zeros(n), np.zeros(len(r)), np.zeros(len(r))
    for i in range(len(r)):
        held = (w > 0) & keep[i]
        new = buy[i] & (w == 0) & can[i]
        if limit:
            order = np.flatnonzero(new)[np.argsort(-score[i][new])][:max(0, limit - held.sum())]
            new = np.isin(np.arange(n), order)
        count = held.sum() + new.sum()
        if not count:
            out[i], traded[i], w = 0.0, w.sum(), np.zeros(n)
            continue
        target = np.where(held, np.minimum(w, 3 / count), 0.0)
        cash = 1 - target.sum()
        if new.any():
            size = min(1 / count, cash / new.sum())
            target[new] = size
            cash -= size * new.sum()
        if cash > 1e-12:
            target += cash * (target / target.sum() if target.sum() else 0)
        change = target - w
        fee = np.abs(change) @ np.broadcast_to(cost, n) + np.maximum(change, 0) @ extra
        traded[i] = np.abs(change).sum()
        ret = np.nan_to_num(r[i])
        grown = target * (1 + ret)
        out[i] = (1 - fee) * grown.sum() - 1
        w = grown / grown.sum()
    return out, traded


def judge(net: np.ndarray, gross: np.ndarray, base: np.ndarray, free: np.ndarray, traded: np.ndarray, years: np.ndarray) -> dict:
    a, t, beta = alpha(net - free, base - free)
    halves = [alpha((net - free)[k], (base - free)[k])[0] for k in (years < SPLIT, years >= SPLIT)]
    before = alpha(gross - free, base - free)[0]
    late = alpha((net - free)[years >= LISTED], (base - free)[years >= LISTED])[:2]
    turn = traded[1:].mean() * 12
    grow = lambda x: float(np.prod(1 + x) ** (12 / len(x)) - 1)
    curve = np.cumprod(1 + net)
    return {"alpha": a, "t": t, "beta": beta, "haelften": halves, "ab_2019": late, "vor_kosten": before, "handel": turn, "grenze": before / turn if turn else np.nan,
            "rendite": grow(net), "vergleich": grow(base), "rueckgang": float((curve / np.maximum.accumulate(curve) - 1).min())}


class Panel:
    """Monate mal Aktien. x: Felder aus features()."""

    def __init__(self, x: dict[str, np.ndarray], country: np.ndarray, months: pd.PeriodIndex, loss: float = 0.0, late: bool = False,
                 cap: float = np.inf):
        self.x, self.country, self.months = x, country, months
        p = x["late" if late else "exec"]
        with np.errstate(invalid="ignore", divide="ignore"):
            self.r = p[1:] / p[:-1] - 1
            past = np.full_like(p, np.nan)
            past[12:] = x["adj"][11:-1] / x["adj"][:-12] - 1
        self.score = past
        gone = ~np.isfinite(x["adj"]) & np.isfinite(p)  # letzter Kurs ist alt, Aktie verschwunden
        if loss:
            first = gone[1:] & ~gone[:-1]
            self.r = np.where(first, (1 + np.nan_to_num(self.r)) * (1 - loss) - 1, self.r)
        self.r = np.fmin(self.r, cap) if np.isfinite(cap) else self.r
        self.can = x["alive"] == 1
        self.stamp = np.array([TAXES[c][0][1] if c in ALWAYS else 0.0 for c in country])

    def eligible(self, size: str) -> np.ndarray:
        x, (low, high, _) = self.x, SIZES[size]
        with np.errstate(invalid="ignore"):
            return (x["turnover"] >= low) & (x["turnover"] < high) & (x["share"] >= TRADED) & np.isfinite(self.score)

    def run(self, size: str, free: pd.Series, countries: list[str] | None = None, limit: int | None = None, strict: bool = False, deduct: float = 0.0) -> dict | None:
        """strict: jeden Monat nur die besten 20 % halten, wie bei French. deduct: Abschlag pro Jahr für fehlende Pleiten."""
        member = self.eligible(size)
        if countries:
            member &= np.isin(self.country, countries)
        rows = np.flatnonzero((self.months[:-1] >= pd.Period(FIRST) - 1) & (member[:-1].sum(axis=1) >= FEWEST))
        if len(rows) < 60 or (np.diff(rows) > 1).any():
            breaks = np.flatnonzero(np.diff(rows) > 1)
            rows = rows[breaks[-1] + 1 if len(breaks) else 0:]  # letzter durchgehender Abschnitt
        if len(rows) < 60:
            return None
        s = np.where(member, self.score, np.nan)
        top, half = (np.nanquantile(s[rows], q, axis=1)[:, None] for q in (0.8, 0.5))
        m, score = member[rows], self.score[rows]
        with np.errstate(invalid="ignore"):
            buy, keep = m & (score >= top), (score >= (top if strict else half)) & (self.x["turnover"][rows] >= SIZES["klein"][0] / 2)
        r, can, cost, none = self.r[rows], self.can[rows], np.array(SIZES[size][2]), np.zeros(self.r.shape[1])
        net, traded = simulate(score, buy, keep, can, r, cost, self.stamp, limit)
        gross, _ = simulate(score, buy, keep, can, r, np.array(0.0), none, limit)
        base, _ = simulate(score, m, m, can, r, np.array(0.0), none)
        net, gross = net - deduct / 12, gross - deduct / 12
        when = self.months[rows] + 1  # Monat, in dem gehalten wird
        rf = free.reindex(when.to_timestamp("M").normalize()).ffill().fillna(0.0).to_numpy()
        out = judge(net, gross, base, rf, traded, when.year.to_numpy())
        with np.errstate(invalid="ignore"):
            spread = float(np.nanmedian(np.where(buy, self.x["spread"][rows], np.nan)))
        return out | {"spanne": spread, "aktien": float(m.sum(axis=1).mean()), "von": str(when[0]), "bis": str(when[-1]),
                      "netto": net.tolist(), "basis": base.tolist()}


def french_excess(t: dict[str, pd.DataFrame], free: pd.Series, first: str, last: str) -> float:
    """Dasselbe Muster bei French, wo auch verschwundene Firmen mitzählen: Mittel der kleinsten und der kleinen Firmen, vor Kosten."""
    d = next(v for k, v in t.items() if "value weighted" in k.lower() and "return" in k.lower())[first:last] / 100
    rf = free.reindex(d.index).ffill().fillna(0.0).to_numpy()
    return float(np.mean([alpha(d[(s, 5)].to_numpy() - rf, d[[(s, k) for k in range(1, 6)]].mean(axis=1).to_numpy() - rf)[0] for s in (1, 2)]))


def words(main: dict[str, dict], areas: dict[str, dict | None], twenty: dict) -> dict[str, str]:
    out = {}
    ahead = sum(1 for v in areas.values() if v and v["alpha"] > 0) >= 3
    for size, v in main.items():
        if v is None:
            out[size] = ""
            continue
        steady = min(v["haelften"]) > 0
        out[size] = "auffällig" if steady and v["t"] >= PROVEN else "nein"  # belegt geht hier nicht, dafür fehlen zu viele Pleiten
        if size == "klein" and steady and v["t"] >= TRACE and v["ab_2019"][0] > 0 and ahead and twenty and twenty["alpha"] > 0:
            out[size] = "reif für einen Versuch"
    return out


def row(name: str, v: dict | None, word: str = "") -> str:
    if v is None:
        return f"| {name} | zu wenige Aktien |" + " |" * 10
    return (f"| {name} | {pct(v['alpha'])} | {num(v['t'])} | {pct(v['haelften'][0])} und {pct(v['haelften'][1])} | "
            f"{pct(v['ab_2019'][0])} ({num(v['ab_2019'][1])}) | {pct(v['vor_kosten'])} | {num(v['handel'])} | "
            f"{pct(v['grenze'])} | {pct(v['rendite'])} | {pct(v['vergleich'])} | {pct(v['rueckgang'])} | {word} |")


HEAD = ["| | Alpha pro Jahr | t | bis 2015 und ab 2016 | ab 2019 (t) | vor Kosten | Handel im Jahr | Kosten je Order, die alles aufzehren | Rendite | Vergleich | größter Rückgang | Urteil |",
        "| --- " * 12 + "|"]


def read(path: Path) -> pd.DataFrame:
    with gzip.open(path, "rt", newline="") as fh:
        d = pd.DataFrame(list(csv.DictReader(fh)))
    d = d.set_index(pd.DatetimeIndex(d.pop("date"))).astype(float)
    return d[~d.index.duplicated(keep="last")].sort_index()


def european(path: Path, currency: str) -> pd.DataFrame:
    d = read(path)
    return d.assign(adj=in_pence(d["close"].to_numpy(), d["adj"].to_numpy())) if currency == "GBp" else d


def load(folder: Path) -> tuple[dict[str, np.ndarray], np.ndarray, pd.PeriodIndex, list[str]]:
    """europa/aktien-mit-kursen.json: Kürzel -> {land, waehrung}. europa/kurse/KÜRZEL.csv.gz. Währungen als EURSEK=X und so weiter in derselben Ablage."""
    info = json.loads((folder / "europa" / "aktien-mit-kursen.json").read_text())
    months = pd.period_range("2004-01", "2026-11", freq="M")
    days = pd.date_range("2003-01-01", "2026-12-31")
    rate = lambda cur: 1 / read(folder / "europa" / "kurse" / f"EUR{cur}=X.csv.gz")["close"].reindex(days, method="ffill").bfill()
    fx = {"EUR": pd.Series(1.0, days)}
    for cur in {v["waehrung"] for v in info.values()} - {"EUR", "GBp"}:
        fx[cur] = rate(cur)
    if "GBp" in {v["waehrung"] for v in info.values()}:
        fx["GBp"] = rate("GBP") / 100
    parts, country, errors, short = [], [], np.zeros(4, int), 0
    for s, v in info.items():
        path = folder / "europa" / "kurse" / f"{s}.csv.gz"
        d = european(path, v["waehrung"]) if path.exists() else pd.DataFrame()
        if len(d) < WINDOW + 60:
            short += 1
            continue
        f, found = features(d, fx[v["waehrung"]], months)
        parts.append(f)
        country.append(v["land"])
        errors += found
    x = {k: np.column_stack([p[k] for p in parts]) for k in parts[0]}
    return x, np.array(country), months, [f"{len(parts)} Aktien mit Kursen, {short} ohne oder mit zu kurzer Reihe",
                                          f"{errors[0]} Tage als Ausreißer entfernt, {errors[1]} bleibende Sprünge überbrückt, "
                                          f"{errors[2]} falsch verrechnete Ausschüttungen und {errors[3]} zu früh umgerechnete Tage berichtigt"]


def coverage(p: Panel) -> list[str]:
    out = []
    for size in SIZES:
        m = p.eligible(size)
        out.append(f"{size}: zulässig " + ", ".join(f"{y}: {m[p.months.year == y].sum(axis=1).mean():.0f}" for y in (2006, 2011, 2016, 2021, 2026)))
    m = p.eligible("klein")
    for name, c in GROUPS.items():
        out.append(f"klein, {name}: " + ", ".join(f"{y}: {m[p.months.year == y][:, np.isin(p.country, c)].sum(axis=1).mean():.0f}" for y in (2006, 2011, 2016, 2021, 2026)))
    gone = ~np.isfinite(p.x["adj"][-1]) & np.isfinite(p.x["adj"]).any(axis=0)
    return out + [f"{gone.sum()} Aktien enden vor November 2026"]


def riskless(folder: Path) -> pd.Series:
    """Geldmarktzins je Monat aus der Faktorendatei von French für Europa."""
    path = french_file(folder, r"europe_[35]_factors")
    rows = [[c.strip() for c in l.split(",")] for l in text_of(path).splitlines()]
    rows = [c for c in rows if re.fullmatch(r"\d{6}", c[0])]
    return pd.Series([float(c[-1]) / 100 for c in rows], pd.to_datetime([c[0] for c in rows], format="%Y%m") + pd.offsets.MonthEnd(0))


def french_file(folder: Path, name: str) -> Path:
    """Der Name muss so anfangen, sonst passt Asia_Pacific_ex_Japan auch auf Japan."""
    return next(p for p in sorted(folder.glob("french*/**/*")) if re.match(name, p.name.lower()) and "daily" not in p.name.lower() and p.is_file())


def text_of(path: Path) -> str:
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            return z.read(z.namelist()[0]).decode("latin-1")
    return path.read_text(encoding="latin-1")


def part_a(folder: Path) -> str:
    files = {}
    for area, key in (("Europa", "europe_25"), ("Japan", "japan_25"), ("Asien-Pazifik ohne Japan", "asia_pacific_ex_japan_25")):
        files[area] = tables(text_of(french_file(folder, key + r".*prior_12_2")))
    found = elsewhere(files, riskless(folder))
    out = ["# Kursanstieg bei kleinen Firmen: anderswo und früher (vor Kosten)", "",
           "| Region | Firmen | Zeitraum | Alpha pro Jahr | t | erste und zweite Hälfte | Beta | Kosten je Order, die alles aufzehren | Urteil |", "| --- " * 9 + "|"]
    out += [f"| {v['region']} | {v['firmen']} | {v['von']} bis {v['bis']} | {pct(v['alpha'])} | {num(v['t'])} | {pct(v['haelften'][0])} und "
            f"{pct(v['haelften'][1])} | "
            f"{num(v['beta'])} | {pct(v['grenze'])} | {v['urteil']} |" for v in found]
    return "\n".join([*out, "", "Größe in Europa:", "", *(f"- {l}" for l in firm_sizes(files["Europa"]))]) + "\n"


def part_b(folder: Path) -> tuple[str, dict]:
    x, country, months, notes = load(folder)
    p, free = Panel(x, country, months), riskless(folder)
    same = p.run("klein", free, strict=True)
    honest = french_excess(tables(text_of(french_file(folder, r"europe_25.*prior_12_2"))), free, same["von"], same["bis"])
    deduct = max(0.0, same["vor_kosten"] - honest)
    small = lambda panel=p, **more: panel.run("klein", free, deduct=deduct, **more)
    main = {s: p.run(s, free, deduct=deduct) for s in SIZES}
    areas = {g: small(countries=c) for g, c in GROUPS.items()}
    more = {"Depot aus 20 Aktien": small(limit=20), "Kauf eine Woche später": small(Panel(x, country, months, late=True)),
            "30 % Abschlag auf Verschwundene": small(Panel(x, country, months, loss=0.3)),
            "Monatsgewinne auf 100 % gekappt": small(Panel(x, country, months, cap=1.0))}
    word = words(main, areas, more["Depot aus 20 Aktien"])
    out = ["# Kleine europäische Firmen, einzelne Aktien, nach Kosten", "", f"{main['klein']['von']} bis {main['klein']['bis']}", "", *HEAD]
    out[3:3] = [f"Eichung: Kauf der stärksten 20 % jeden Monat, kleine Firmen, vor Kosten: {pct(same['vor_kosten'])} pro Jahr. Bei French mit allen Pleiten: "
                f"{pct(honest)}. Abschlag für fehlende Pleiten, unten überall schon abgezogen: {pct(-deduct)} pro Jahr.", ""]
    out += [row(s, v, word[s]) for s, v in main.items()] + ["", "## Kleine Firmen, nur gezeigt", "", *HEAD]
    out += [row(k, v) for k, v in {**areas, **more}.items()]
    out += ["", "Geschätzte Kosten je Order aus der Spanne, ohne Gebühren: " + ", ".join(f"{s} {pct(v['spanne'])}" for s, v in main.items() if v) + ".",
            "Aktien im Schnitt je Monat: " + ", ".join(f"{s} {v['aktien']:.0f}" for s, v in main.items() if v) + "."]
    fund = folder / "europa" / "kurse" / "EXSA.DE.csv.gz"
    if fund.exists():
        c = read(fund)["adj"].resample("ME").last()[FIRST:"2026-11"]
        yearly = (c.iloc[-1] / c.iloc[0]) ** (12 / (len(c) - 1)) - 1
        out.append(f"Fonds auf die 600 größten Firmen Europas, {c.index[0]:%m.%Y} bis {c.index[-1]:%m.%Y}: {pct(yearly)} pro Jahr.")
    return "\n".join([*out, "", *(f"- {n}" for n in [*notes, *coverage(p)])]) + "\n", {"groessen": main, "laender": areas, "weitere": more, "abschlag": deduct, "eichung": same}


def main(folder: Path, what: str) -> None:
    if what == "anderswo":
        text = part_a(folder)
        (folder / "nebenwerte-anderswo.md").write_text(text)
    elif what == "abdeckung":
        x, country, months, notes = load(folder)
        text = "\n".join([*notes, *coverage(Panel(x, country, months))])
    else:
        text, raw = part_b(folder)
        (folder / "nebenwerte.md").write_text(text)
        (folder / "nebenwerte.json").write_text(json.dumps(raw))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser(), sys.argv[2])
