"""Trainiert das Ranglisten-Modell Jahr für Jahr, testet es auf dem jeweils folgenden Jahr und schreibt den Bericht.

Aufruf: python modell.py ORDNER     (Prüfplan: README.md)
"""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
from pathlib import Path

import numpy as np
import pandas as pd

import merkmale as mk
from laden import SECTOR_ETFS

HORIZON, STEP, TOP = 20, 5, 20       # Handelstage Haltedauer, Abstand der Ranglisten, Aktien im Depot
FIRST_TEST, SPLIT_YEAR = 2012, 2019
COST = 0.0017                         # je Kauf und je Verkauf
PARAMETER = {"trees": 300, "leaves": 31, "rate": 0.03, "min_rows": 500, "features": 0.5, "l2": 10.0}
SEEDS = 5
# Yahoo liefert unter diesen Kürzeln für die Indexzeit eine andere Firma oder kaputte Kurse. Wert: ab wann die Kurse stimmen.
FALSE_FIRMS = {**dict.fromkeys(("CPWR", "PARA", "SII", "EP", "GR", "GENZ", "CCU", "WEN", "KG", "BBT", "ET", "SUN")), "IR": "2020-03-02",
               "WM": "2009-08-05", "MNST": "2012-06-29", "TT": "2020-03-03", "T": "2005-12-01"}  # diese vier erst seit 30.12.2026


# ---------- Daten ----------

def read_prices(folder: Path):
    frames, extra = {}, {}
    for p in sorted((folder / "kurse").glob("*.csv.gz")):
        name = urllib.parse.unquote(p.name[:-7])
        d = pd.read_csv(p, index_col="date", parse_dates=["date"])
        d = d[~d.index.duplicated(keep="last")]
        (extra if name in {"SPY", "RSP", "^VIX", *SECTOR_ETFS} else frames)[name] = d
    days = extra["SPY"].index
    frames = {s: d for s, d in frames.items() if d.index.isin(days).any()}
    ratio = {s: d["adj"] / d["close"] for s, d in frames.items()}
    wide = {k: pd.DataFrame({s: d[k] * ratio[s] for s, d in frames.items()}).reindex(days) for k in ("open", "high", "low", "close")}
    wide["volume"] = pd.DataFrame({s: d["volume"] for s, d in frames.items()}).reindex(days)
    # Höchstens drei fehlende Tage auffüllen, auch am Ende: Ob eine Aktie dort aufhört, weiß am selben Tag niemand
    wide = {k: v.ffill(limit=3).astype(float) for k, v in wide.items()}
    adj = pd.DataFrame({s: d["adj"] for s, d in extra.items()}).reindex(days).ffill()
    return wide, adj


def member_table(members, days, symbols) -> tuple[pd.DataFrame, pd.Series]:
    """Wer war an welchem Tag im Index, und wie viele der Mitglieder haben Kurse."""
    dates = pd.to_datetime([m[0] for m in members])
    pos = np.searchsorted(dates.to_numpy(), days.to_numpy(), side="right") - 1
    col = {s: j for j, s in enumerate(symbols)}
    table, total = np.zeros((len(days), len(symbols)), bool), np.zeros(len(days))
    for k in np.unique(pos[pos >= 0]):
        rows = pos == k
        idx = [col[s] for s in members[k][1] if s in col]
        table[np.ix_(rows, idx)] = True
        total[rows] = len(members[k][1])
    return pd.DataFrame(table, days, symbols), pd.Series(total, days)


def trusted(member: pd.DataFrame, close: pd.DataFrame) -> pd.DataFrame:
    """Streicht ab 2005 Tage, an denen die Kurse nicht zur Firma gehören oder die Indexzeit bis dahin zu große Lücken hat."""
    out = member.copy()
    for s, start in FALSE_FIRMS.items():
        if s in out:
            out.loc[out.index < pd.Timestamp(start or "2100-01-01"), s] = False
    m, has = out.to_numpy(copy=True), close.notna().to_numpy()
    since = int(np.searchsorted(out.index, pd.Timestamp("2005-01-01")))
    for j in range(m.shape[1]):
        edge = np.flatnonzero(np.diff(np.concatenate([[False], m[:, j], [False]]).astype(int)))
        for a, b in zip(edge[::2], edge[1::2]):
            a = max(a, since)
            if a < b:  # nur die Abdeckung bis zum jeweiligen Tag zählt, spätere Lücken kennt an ihm niemand
                m[a:b, j] &= np.cumsum(has[a:b, j]) >= 0.95 * np.arange(1, b - a + 1)
    return pd.DataFrame(m, out.index, out.columns)


def clean(wide) -> int:
    """Sprung um mehr als das Dreifache: Der Tag bleibt leer, weil erst der nächste zeigt, ob der Kurs stimmt. Ein echter Sprung zählt so einen Tag später."""
    log = np.log(wide["close"])
    bad = (log.diff().abs() > np.log(3)) & ~(log.diff(2).abs() < 0.3)  # die Rückkehr nach einem falschen Kurs ist kein neuer Fehler
    for k in ("open", "high", "low", "close"):
        wide[k][bad] = np.nan
        wide[k] = wide[k].ffill(limit=1)
    return int(bad.sum().sum())


# ---------- Modell ----------

def fit_predict(x, y, x_test, seed: int) -> np.ndarray:
    p = PARAMETER
    try:
        import lightgbm as lgb
        m = lgb.LGBMRegressor(n_estimators=p["trees"], num_leaves=p["leaves"], learning_rate=p["rate"],
                              min_child_samples=p["min_rows"], colsample_bytree=p["features"], subsample=0.7,
                              subsample_freq=1, reg_lambda=p["l2"], random_state=seed, verbose=-1)
    except (ImportError, OSError):  # LightGBM braucht auf dem Mac libomp; scikit-learn bringt dasselbe Verfahren mit
        from sklearn.ensemble import HistGradientBoostingRegressor
        m = HistGradientBoostingRegressor(max_iter=p["trees"], max_leaf_nodes=p["leaves"], learning_rate=p["rate"],
                                          min_samples_leaf=p["min_rows"], max_features=p["features"],
                                          l2_regularization=p["l2"], early_stopping=False, random_state=seed)
    return m.fit(x, y).predict(x_test)


def engine() -> str:
    try:
        import lightgbm
        return f"LightGBM {lightgbm.__version__}"
    except (ImportError, OSError):
        import sklearn
        return f"scikit-learn {sklearn.__version__} (HistGradientBoosting)"


class Panel:
    """Eine Zeile je Aktie und Woche."""

    def __init__(self, wide, adj, member, first_year: int = 2005):
        o, h, l, c, v = (wide[k] for k in ("open", "high", "low", "close", "volume"))
        self.open, self.high, self.low, self.close, self.volume, self.days, self.adj = o, h, l, c, v, c.index, adj
        self.member = member & c.notna() & c.shift(252).notna()
        spy = adj["SPY"].pct_change(fill_method=None)
        feats, market, group, extra = mk.build(o, h, l, c, v, self.member, spy, adj["^VIX"], adj[SECTOR_ETFS])
        self.raw = feats
        start = int(np.searchsorted(self.days, pd.Timestamp(f"{first_year}-01-01")))
        # Vom Anfang her gezählt, damit neue Tage keine alte Rangliste verschieben. Der letzte Tag ist immer dabei.
        grid = np.arange(max(start, 260), len(self.days), STEP)
        self.weeks = np.union1d(grid, [len(self.days) - 1])
        m = self.member.to_numpy()[self.weeks]
        self.row_week, self.row_stock = np.nonzero(m)
        pick = lambda f: mk.rank_row(f.to_numpy()[self.weeks], m)[self.row_week, self.row_stock]
        self.names = list(feats) + list(market) + [f"branche_{e}" for e in SECTOR_ETFS]
        g = group.to_numpy()[self.weeks][self.row_week, self.row_stock]
        mark = market.to_numpy()[self.weeks][self.row_week].astype(np.float32)
        self.x = np.column_stack([pick(f) for f in feats.values()] + [mark]
                                 + [(g == k).astype(np.float32) for k in range(len(SECTOR_ETFS))])
        self.extra = {k: np.column_stack([pick(f) for f in d.values()]) for k, d in extra.items()}
        # Ergebnis: Kauf am Schluss von t+1, Verkauf am Schluss von t+1+HORIZON. Endet eine Aktie vorher,
        # zählt ihr letzter Kurs (meist eine Übernahme).
        cf = c.ffill().to_numpy()
        self.known = self.weeks + 1 + HORIZON < len(self.days)
        fwd = np.full((len(self.weeks), cf.shape[1]), np.nan)
        w = self.weeks[self.known]
        fwd[self.known] = cf[w + 1 + HORIZON] / cf[w + 1] - 1
        self.fwd = fwd
        self.y = mk.rank_row(fwd, m & np.isfinite(fwd))[self.row_week, self.row_stock]
        self.year = np.array([self.days[i].year for i in self.weeks])
        self.use = np.ones(len(self.row_week), bool)  # Zeilen, die ein Modell verwenden darf

    def walk_forward(self, extra: str | None = None, seeds: int = SEEDS, shuffle: int | None = None, log=None) -> np.ndarray:
        """Wertung je Woche und Aktie, nur aus Modellen, die das Testjahr nicht kannten."""
        x = np.column_stack([self.x, self.extra[extra]]) if extra else self.x
        y = self.y.copy()
        if shuffle is not None:  # Gegenprobe: Ergebnisse innerhalb jeder Woche vertauschen
            rng = np.random.default_rng(shuffle)
            order = np.lexsort((rng.random(len(y)), self.row_week))
            base = np.argsort(self.row_week, kind="stable")
            y[base] = self.y[order]
        score = np.full(self.fwd.shape, np.nan)
        for year in range(FIRST_TEST, int(self.year.max()) + 1):
            first_day = int(np.searchsorted(self.days, pd.Timestamp(f"{year}-01-01")))
            train = (self.weeks + 1 + HORIZON < first_day)[self.row_week] & self.use
            test = (self.year == year)[self.row_week] & self.use
            if not test.any() or train.sum() < 5000:
                continue
            pred = np.mean([fit_predict(x[train], y[train], x[test], s) for s in range(seeds)], axis=0)
            score[self.row_week[test], self.row_stock[test]] = pred
            if log:
                log(f"  {year}: gelernt aus {train.sum()} Zeilen")
        return score

    def on_weeks(self, frame: pd.DataFrame) -> np.ndarray:
        return np.where(self.member.to_numpy(), frame.to_numpy(), np.nan)[self.weeks]


# ---------- Auswertung ----------

def luck(score: np.ndarray, fwd: np.ndarray, draws: int = 500) -> float:
    """Anteil der zufälligen Ranglisten, die vor Kosten schlechter sind als score."""
    rng, good = np.random.default_rng(1), np.isfinite(score) & np.isfinite(fwd)
    use = np.nonzero(good.sum(axis=1) >= 50)[0]
    ex = fwd - (np.where(good, fwd, 0).sum(axis=1) / np.maximum(good.sum(axis=1), 1))[:, None]
    top = lambda s: np.mean([ex[i][np.argsort(-np.where(good[i], s[i], -np.inf), kind="stable")[:TOP]].mean() for i in use])
    mine = top(score)
    return float(np.mean([top(rng.random(score.shape)) < mine for _ in range(draws)]))


def nw_t(x: np.ndarray, lag: int) -> float:
    """t-Wert des Mittelwerts nach Newey-West (berücksichtigt, dass sich Zeiträume überlappen)."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n, e = len(x), x - x.mean()
    s = e @ e / n + 2 * sum((1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n for k in range(1, lag + 1))
    return float(x.mean() / np.sqrt(s / n)) if s > 0 else 0.0


def alpha(r: np.ndarray, bench: np.ndarray, lag: int = 20) -> tuple[float, float, float]:
    """(Alpha pro Jahr, t-Wert, Beta) aus täglichen Renditen, Fehler nach Newey-West."""
    x = np.column_stack([np.ones(len(r)), bench])
    coef = np.linalg.lstsq(x, r, rcond=None)[0]
    u = (r - x @ coef)[:, None] * x
    s = u.T @ u
    for k in range(1, lag + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lag + 1)) * (g + g.T)
    inv = np.linalg.inv(x.T @ x)
    se = np.sqrt((inv @ s @ inv)[0, 0])
    return coef[0] * 252, float(coef[0] / se), float(coef[1])


def ic_series(score: np.ndarray, fwd: np.ndarray) -> np.ndarray:
    out = np.full(len(score), np.nan)
    for i, (a, b) in enumerate(zip(score, fwd)):
        ok = np.isfinite(a) & np.isfinite(b)
        if ok.sum() >= 30:
            out[i] = np.corrcoef(pd.Series(a[ok]).rank(), pd.Series(b[ok]).rank())[0, 1]
    return out


def portfolio(panel: Panel, score: np.ndarray, top: int | None = TOP, cost: float = COST, keep: int | None = None) -> pd.DataFrame:
    """Tägliche Nettorendite: vier zeitversetzte Depots, je 20 Handelstage gehalten, gleich gewichtet, gemittelt.

    top=None kauft alle bewerteten Aktien. keep: Gehaltene Aktien bleiben, solange sie unter den besten keep sind."""
    cf = panel.close.ffill().to_numpy()
    usable = [i for i in range(len(panel.weeks)) if np.isfinite(score[i]).sum() >= 50 and panel.weeks[i] + 1 < len(cf) - 1]
    first = panel.weeks[usable[0]] + 1
    per = HORIZON // STEP
    first_all = panel.weeks[usable[per - 1]] + 1
    curves, turnover = [], []
    for k in range(per):
        rets, w = np.zeros(len(cf)), np.zeros(cf.shape[1])
        mine = {panel.weeks[i] + 1: i for i in usable[k::per]}
        for d in range(first, len(cf)):
            if d > first and w.any():
                with np.errstate(invalid="ignore", divide="ignore"):
                    r = np.nan_to_num(cf[d] / cf[d - 1] - 1)
                day = float(w @ r)
                w = w * (1 + r) / (1 + day)
                rets[d] = day
            if d in mine:
                s = score[mine[d]]
                order = np.argsort(-np.where(np.isfinite(s), s, -np.inf), kind="stable")[:np.isfinite(s).sum()]
                if top is None:
                    chosen = order
                elif keep:
                    held = [j for j in order[:keep] if w[j] > 0][:top]
                    chosen = np.array(held + [j for j in order if w[j] == 0][:top - len(held)])
                else:
                    chosen = order[:top]
                new = np.zeros_like(w)
                new[chosen] = 1 / len(chosen)
                traded = np.abs(new - w).sum()
                rets[d] = (1 + rets[d]) * (1 - traded * cost) - 1
                if w.any():
                    turnover.append(traded / 2)
                w = new
        curves.append(rets[first_all + 1:])
    eq = np.mean([np.cumprod(1 + c) for c in curves], axis=0)
    out = pd.Series(np.diff(np.concatenate([[1.0], eq])) / np.concatenate([[1.0], eq[:-1]]), panel.days[first_all + 1:])
    out.attrs["umschlag"] = float(np.mean(turnover)) if turnover else 0.0
    return out


def stats(r: pd.Series) -> dict:
    eq = (1 + r).cumprod()
    return {"rendite": eq.iloc[-1] ** (252 / len(r)) - 1, "schwankung": r.std() * 252 ** 0.5,
            "sharpe": r.mean() / r.std() * 252 ** 0.5, "rueckgang": float((1 - eq / eq.cummax()).max())}


def rsi_trades(panel: Panel, score: np.ndarray, market: pd.Series, cost: float = COST) -> pd.DataFrame:
    """Alle Käufe der Bot-Regel trend_rsi(2, 10, 50, 200) mit dem Rang der Aktie am Signaltag (0 bis 1)."""
    c = panel.close
    r2, ok = mk.rsi(c, 2).to_numpy(), (c > c.rolling(200).mean()).to_numpy()
    cf, mem = c.ffill().to_numpy(), panel.member.to_numpy()
    pct = pd.DataFrame(score).rank(axis=1, pct=True).to_numpy()
    week = np.searchsorted(panel.weeks, np.arange(len(c)), side="right") - 1
    level = (1 + market.reindex(c.index).fillna(0)).cumprod().to_numpy()
    start = c.index.get_loc(market.index[0])
    rows = []
    for j in range(c.shape[1]):
        base, entry, rank = False, None, np.nan  # base: Zustand der RSI-Regel, entry: Kauftag
        for d in range(200, len(c) - 1):
            if np.isfinite(r2[d, j]):
                if not base and r2[d, j] < 10:
                    base = True
                elif base and r2[d, j] > 50:
                    base = False
            want = base and ok[d, j]
            if entry is None and want and d >= start and mem[d, j] and week[d] >= 0 and np.isfinite(pct[week[d], j]):
                entry, rank = d + 1, pct[week[d], j]
            elif entry is not None and not want:
                rows.append((c.index[entry], c.columns[j], cf[d + 1, j] / cf[entry, j] - 1 - 2 * cost,
                             level[d + 1] / level[entry] - 1, d + 1 - entry, rank))
                entry = None
    return pd.DataFrame(rows, columns=["kauf", "aktie", "netto", "markt", "tage", "rang"])


def clustered_diff(t: pd.DataFrame) -> tuple[float, float]:
    """Überrendite oberes Drittel minus Rest, t-Wert nach Monaten gebündelt."""
    x = np.column_stack([np.ones(len(t)), (t["rang"] > 2 / 3).to_numpy(float)])
    y = (t["netto"] - t["markt"]).to_numpy()
    coef = np.linalg.lstsq(x, y, rcond=None)[0]
    u = pd.DataFrame((y - x @ coef)[:, None] * x).groupby(t["kauf"].dt.to_period("M").to_numpy()).sum().to_numpy()
    inv = np.linalg.inv(x.T @ x)
    return float(coef[1]), float(coef[1] / np.sqrt((inv @ (u.T @ u) @ inv)[1, 1]))


# ---------- Bericht ----------

def pct(x: float, digits: int = 1) -> str:
    return f"{x * 100:+.{digits}f} %".replace(".", ",")


def num(x: float, digits: int = 2) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def evaluate(panel: Panel, total: pd.Series, log=print, draws: int = 500) -> tuple[str, dict, np.ndarray]:
    t0 = time.time()
    log("Hauptmodell")
    score = panel.walk_forward(log=log)
    ic = ic_series(score, panel.fwd)
    ew = portfolio(panel, np.where(np.isfinite(score), 0.0, np.nan), top=None)
    model = portfolio(panel, score)
    has = np.isfinite(score)
    mom = portfolio(panel, np.where(has, panel.on_weeks(panel.raw["rendite_12m_ohne_1m"]), np.nan))
    rev = portfolio(panel, np.where(has, -panel.on_weeks(panel.raw["rendite_5"]), np.nan))
    calm = portfolio(panel, score, keep=60)
    double = portfolio(panel, score, cost=2 * COST)
    etf = panel.adj.pct_change(fill_method=None)
    lines = {"Modell, 20 Aktien": model, "Modell, ruhigere Variante": calm, "Durchschnitt aller Aktien": ew,
             "Einfache Rangliste nach Kursanstieg": mom, "Verlierer der letzten Woche": rev,
             "SPY (S&P 500)": etf["SPY"].reindex(model.index), "RSP (S&P 500 gleichgewichtet)": etf["RSP"].reindex(model.index)}
    a, ta, beta = alpha(model.to_numpy(), ew.to_numpy())
    a2, ta2, _ = alpha(double.to_numpy(), ew.to_numpy())
    st = {k: stats(v) for k, v in lines.items()}
    yearly = lambda r: (1 + r).groupby(r.index.year).prod() - 1
    diff = yearly(model) - yearly(ew)
    halves = [alpha(model[m].to_numpy(), ew[m].to_numpy())[0]
              for m in (model.index.year < SPLIT_YEAR, model.index.year >= SPLIT_YEAR)]
    checks = {
        "1. Alpha nach Kosten > 0 mit t ≥ 2": (a > 0 and ta >= 2, f"{pct(a)} pro Jahr, t = {num(ta)}, Beta {num(beta)}"),
        "2. Sharpe Ratio höher als SPY und einfache Rangliste": (
            st["Modell, 20 Aktien"]["sharpe"] > max(st["SPY (S&P 500)"]["sharpe"], st["Einfache Rangliste nach Kursanstieg"]["sharpe"]),
            f"{num(st['Modell, 20 Aktien']['sharpe'])} gegen {num(st['SPY (S&P 500)']['sharpe'])} und "
            f"{num(st['Einfache Rangliste nach Kursanstieg']['sharpe'])}"),
        "3. Beide Hälften und mindestens 60 % der Jahre positiv": (
            min(halves) > 0 and (diff > 0).mean() >= 0.6,
            f"Alpha {pct(halves[0])} und {pct(halves[1])}, {int((diff > 0).sum())} von {len(diff)} Jahren"),
        "4. Alpha auch bei doppelten Kosten > 0": (a2 > 0, f"{pct(a2)} pro Jahr, t = {num(ta2)}"),
    }
    log("Regel des Bots mit und ohne Filter")
    trades = rsi_trades(panel, score, ew)
    gap, tgap = clustered_diff(trades)
    log("Gegenproben")
    beaten = luck(score, panel.fwd, draws)
    fib = {}
    for name, key in (("ohne Marken", None), ("echte Marken", "echt"), ("erfundene Marken", "erfunden")):
        s = panel.walk_forward(key, seeds=2)
        i = ic_series(s, panel.fwd)
        fib[name] = i
    shuffled = [float(np.nanmean(ic_series(panel.walk_forward(seeds=1, shuffle=k), panel.fwd))) for k in range(5)]
    lag = HORIZON // STEP
    single = {k: ic_series(np.where(has, panel.on_weeks(panel.raw[k]), np.nan), panel.fwd) for k in panel.raw}
    cover = (panel.close.notna() & panel.member).sum(axis=1) / total.where(total > 0)
    result = {
        "bestanden": all(ok for ok, _ in checks.values()), "alpha": a, "t": ta, "beta": beta, "ic": float(np.nanmean(ic)),
        "ic_t": nw_t(ic, lag), "ic_vermischt": shuffled,
        "filter": gap, "filter_t": tgap, "zufall_geschlagen": beaten, "stats": st,
        "fib": {k: float(np.nanmean(v)) for k, v in fib.items()},
    }
    md = [f"# Ranglisten-Modell: Ergebnis {pd.Timestamp.now():%d.%m.%Y}", "",
          f"**{'Bestanden' if result['bestanden'] else 'Nicht bestanden'}.** Test {model.index[0]:%d.%m.%Y} bis {model.index[-1]:%d.%m.%Y}, "
          f"{int(has.any(axis=0).sum())} Aktien, {panel.x.shape[1]} Kennzahlen, {len(panel.y)} Zeilen, {engine()}, "
          f"Laufzeit {(time.time() - t0) / 60:.0f} Min.", "",
          "| Prüfung | Ergebnis | Bestanden |", "| --- | --- | --- |"]
    md += [f"| {k} | {text} | {'ja' if ok else 'nein'} |" for k, (ok, text) in checks.items()]
    md += ["", "## Depots nach Kosten", "", "| Depot | Rendite pro Jahr | Schwankung | Sharpe Ratio | Größter Rückgang | Umschlag je 20 Tage |",
           "| --- | --- | --- | --- | --- | --- |"]
    md += [f"| {k} | {pct(s['rendite'])} | {pct(s['schwankung'])} | {num(s['sharpe'])} | {pct(-s['rueckgang'])} | "
           f"{num(lines[k].attrs.get('umschlag', 0) * 100, 0)} % |" for k, s in st.items()]
    md += ["", f"Rückenwind durch fehlende Aktien: Der Durchschnitt aller Aktien liegt "
           f"{pct(st['Durchschnitt aller Aktien']['rendite'] - st['RSP (S&P 500 gleichgewichtet)']['rendite'])} pro Jahr über dem Fonds RSP.", "",
           "| Jahr | Modell | Durchschnitt | Differenz | Mitglieder mit Kursen |", "| --- | --- | --- | --- | --- |"]
    ym, ye = yearly(model), yearly(ew)
    md += [f"| {y} | {pct(ym[y])} | {pct(ye[y])} | {pct(diff[y])} | {num(cover[cover.index.year == y].mean() * 100, 0)} % |" for y in diff.index]
    md += ["", "## Treffsicherheit", "",
           f"Zusammenhang zwischen Rang und späterer Rendite (Rangkorrelation, 0 = keiner): {num(result['ic'], 3)}, t = {num(result['ic_t'])}. "
           f"Mit vermischten Ergebnissen, fünf Läufe: {num(min(shuffled), 3)} bis {num(max(shuffled), 3)}. "
           f"Vor Kosten schlägt das Modell {num(beaten * 100, 1)} % von {draws} zufälligen Ranglisten.", "",
           "| Einzelne Kennzahl | Zusammenhang | t-Wert |", "| --- | --- | --- |"]
    ranked = sorted(single, key=lambda k: -abs(nw_t(single[k], lag)))
    md += [f"| {k} | {num(np.nanmean(single[k]), 3)} | {num(nw_t(single[k], lag))} |" for k in ranked]
    md += ["", "## Fibonacci", "", "| Modell | Zusammenhang | Unterschied zu „ohne Marken“, t-Wert |", "| --- | --- | --- |"]
    md += [f"| {k} | {num(np.nanmean(v), 4)} | {'' if k == 'ohne Marken' else num(nw_t(v - fib['ohne Marken'], lag))} |" for k, v in fib.items()]
    third = pd.cut(trades["rang"], [0, 1 / 3, 2 / 3, 1.0001], labels=["unteres Drittel", "mittleres Drittel", "oberes Drittel"])
    md += ["", "## Regel des Bots: trend_rsi(2, 10, 50, 200)", "",
           "| Rang der Aktie beim Kauf | Trades | Netto je Trade | Durchschnitt der Aktien im selben Zeitraum | Überrendite | Gewinner |",
           "| --- | --- | --- | --- | --- | --- |"]
    for k, g in [("alle", trades), *trades.groupby(third, observed=True)]:
        md.append(f"| {k} | {len(g)} | {pct(g['netto'].mean(), 2)} | {pct(g['markt'].mean(), 2)} | "
                  f"{pct((g['netto'] - g['markt']).mean(), 2)} | {num((g['netto'] > 0).mean() * 100, 0)} % |")
    md += ["", f"Oberes Drittel gegen den Rest: {pct(gap, 2)} je Trade, t = {num(tgap)}. Filter {'hilft' if gap > 0 and tgap >= 2 else 'nicht belegt'}.", ""]
    return "\n".join(md), result, score


def say(s: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {s}", flush=True)


def load_panel(folder: Path, day: str | None = None, log=say) -> tuple[Panel, pd.Series]:
    """day: tut so, als wäre es dieser Tag. Spätere Kurse werden weggeworfen."""
    log("Kurse lesen")
    wide, adj = read_prices(folder)
    if day:
        wide, adj = {k: v.loc[:day] for k, v in wide.items()}, adj.loc[:day]
    log(f"{wide['close'].shape[1]} Aktien, {len(adj)} Tage bis {adj.index[-1]:%d.%m.%Y}, {clean(wide)} Datenfehler entfernt")
    member, total = member_table(json.loads((folder / "mitglieder.json").read_text()), wide["close"].index, list(wide["close"].columns))
    good = trusted(member, wide["close"])
    log(f"{int((member.any() & ~good.any()).sum())} Aktien wegen falscher oder lückenhafter Kurse gestrichen, {int(good.any().sum())} übrig")
    log("Kennzahlen berechnen")
    return Panel(wide, adj, good), total


def main(folder: Path) -> None:
    panel, total = load_panel(folder)
    text, result, score = evaluate(panel, total, say)
    np.savez_compressed(folder / "wertung.npz", score=score, tage=panel.days[panel.weeks].to_numpy(), aktien=np.array(panel.close.columns, str))
    (folder / "bericht.md").write_text(text)
    (folder / "ergebnis.json").write_text(json.dumps(result, indent=1, default=float))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
