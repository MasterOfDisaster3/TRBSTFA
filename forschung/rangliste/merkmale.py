"""Kennzahlen je Aktie und Tag. Jede Zeile t verwendet nur Kurse bis einschließlich t.

Eingabe sind breite Tabellen (Zeilen = Handelstage, Spalten = Aktien), bereinigt um Splits und Dividenden.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

FIB_REAL = (0.236, 0.382, 0.5, 0.618, 0.786)
FIB_FAKE = (0.17, 0.30, 0.44, 0.56, 0.70)  # erfundene Marken für die Gegenprobe


def rsi(close: pd.DataFrame, n: int) -> pd.DataFrame:
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    down = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return (100 - 100 / (1 + up / down.where(down > 0))).where(down > 0, 100.0).where(up.notna())


def _swings_one(price: np.ndarray, threshold: np.ndarray) -> np.ndarray:
    """Auf- und Abschwünge statt Elliott-Zählung. Ein Wendepunkt gilt erst, wenn der Kurs um threshold gedreht hat.

    Spalten: letzter Schwung, vorletzter Schwung, Verhältnis der Längen, Verhältnis der Dauern,
    Bewegung seit dem letzten Wendepunkt, Tage seit dem letzten Wendepunkt."""
    n = len(price)
    out = np.full((n, 6), np.nan)
    pivots: list[tuple[int, float]] = []
    direction, ext_i, ext = 0, -1, np.nan
    for i in range(n):
        p, th = price[i], threshold[i]
        if not np.isfinite(p):
            continue
        if ext_i < 0:
            ext_i, ext = i, p
            pivots.append((i, p))
        elif np.isfinite(th):
            if direction == 0:
                if abs(p - ext) >= th:
                    direction, ext_i, ext = (1 if p > ext else -1), i, p
            elif (p - ext) * direction >= 0:
                ext_i, ext = i, p
            elif (ext - p) * direction >= th:
                pivots.append((ext_i, ext))
                direction, ext_i, ext = -direction, i, p
        if len(pivots) >= 3:
            (i0, p0), (i1, p1), (i2, p2) = pivots[-3:]
            last, prev = p2 - p1, p1 - p0
            out[i] = (last, prev, abs(last) / max(abs(prev), 1e-6), (i2 - i1) / max(i1 - i0, 1), p - p2, i - i2)
    return out


def swings(close: pd.DataFrame, vol: pd.DataFrame) -> dict[str, pd.DataFrame]:
    logp, th = np.log(close).to_numpy(), (3 * vol).to_numpy()  # drei übliche Tagesschwankungen
    cube = np.stack([_swings_one(logp[:, j], th[:, j]) for j in range(logp.shape[1])], axis=2)
    names = ("schwung_letzter", "schwung_vorletzter", "schwung_laenge", "schwung_dauer", "seit_wende", "tage_seit_wende")
    return {k: pd.DataFrame(cube[:, m, :], close.index, close.columns) for m, k in enumerate(names)}


def fib_distance(pos: pd.DataFrame, levels: tuple[float, ...], prefix: str) -> dict[str, pd.DataFrame]:
    dist = np.stack([np.abs(pos.to_numpy() - x) for x in levels])
    wrap = lambda a: pd.DataFrame(a, pos.index, pos.columns)
    return {f"{prefix}_naechste": wrap(dist.min(axis=0)), f"{prefix}_2": wrap(dist[1]), f"{prefix}_4": wrap(dist[3])}


def sector_groups(ret: pd.DataFrame, etf_ret: pd.DataFrame) -> pd.DataFrame:
    """Ordnet jede Aktie dem Branchenfonds zu, mit dem sie im letzten Jahr am engsten lief (Nummer 0 bis 8)."""
    corr = np.stack([ret.rolling(250, min_periods=200).corr(etf_ret[e]).to_numpy() for e in etf_ret.columns])
    known = np.isfinite(corr).all(axis=0)
    best = np.where(known, np.where(np.isfinite(corr), corr, -9).argmax(axis=0), -1)
    return pd.DataFrame(best, ret.index, ret.columns)


def group_mean(values: pd.DataFrame, group: pd.DataFrame, member: pd.DataFrame, n: int) -> pd.DataFrame:
    v, g = values.where(member).to_numpy(), group.to_numpy()
    out = np.full(v.shape, np.nan)
    for k in range(n):
        m = (g == k) & np.isfinite(v)
        cnt = m.sum(axis=1)
        mean = np.where(m, v, 0).sum(axis=1) / np.maximum(cnt, 1)
        out = np.where(g == k, np.where(cnt >= 3, mean, np.nan)[:, None], out)
    return pd.DataFrame(out, values.index, values.columns)


def build(o, h, l, c, v, member, spy: pd.Series, vix: pd.Series, etfs: pd.DataFrame):
    """Gibt (Aktien-Kennzahlen, Markt-Kennzahlen, Branchengruppe) zurück."""
    f: dict[str, pd.DataFrame] = {}
    ret = c.pct_change(fill_method=None)
    vol20, vol60 = ret.rolling(20).std(), ret.rolling(60).std()
    for n in (1, 5, 20, 60, 120):
        f[f"rendite_{n}"] = c / c.shift(n) - 1
    f["rendite_12m_ohne_1m"] = c.shift(21) / c.shift(252) - 1
    for n in (2, 5, 14):
        f[f"rsi_{n}"] = rsi(c, n)
    for n in (10, 20, 50, 200):
        f[f"abstand_sma{n}"] = c / c.rolling(n).mean() - 1
    f["schwankung_20"], f["schwankung_60"] = vol20, vol60
    f["schwankung_verhaeltnis"] = vol20 / vol60
    f["max_tag_20"] = ret.rolling(20).max()
    f["bollinger"] = (c - c.rolling(20).mean()) / c.rolling(20).std()
    f["macd"] = (c.ewm(span=12, adjust=False, min_periods=26).mean() - c.ewm(span=26, adjust=False, min_periods=26).mean()) / c
    prev = c.shift(1)
    tr = np.maximum(h, prev) - np.minimum(l, prev)
    f["atr_14"] = tr.rolling(14).mean() / c
    f["volumen_verhaeltnis"] = v.rolling(5).mean() / v.rolling(60).mean()
    f["umsatz"] = (c * v).rolling(20).mean()
    f["abstand_hoch_252"] = c / h.rolling(252).max() - 1
    f["abstand_tief_252"] = c / l.rolling(252).min() - 1
    f["schlusslage"] = ((c - l) / (h - l).where(h > l)).rolling(5).mean()
    beta = ret.rolling(120).cov(spy) .div(spy.rolling(120).var(), axis=0)
    f["beta_120"] = beta
    # Ichimoku mit Standardwerten 9, 26, 52. Die Wolke wird 26 Tage nach vorn gezeichnet, heute gilt also die von damals.
    mid = lambda n: (h.rolling(n).max() + l.rolling(n).min()) / 2
    tenkan, kijun = mid(9), mid(26)
    a, b = ((tenkan + kijun) / 2).shift(26), mid(52).shift(26)
    f["ichi_tenkan"], f["ichi_kijun"] = c / tenkan - 1, c / kijun - 1
    f["ichi_wolke_oben"], f["ichi_wolke_unten"] = c / np.maximum(a, b) - 1, c / np.minimum(a, b) - 1
    # Lage zwischen Hoch (0) und Tief (1) der letzten 60 Tage: Grundlage für Fibonacci, ohne die Marken selbst
    hi, lo = h.rolling(60).max(), l.rolling(60).min()
    pos = (hi - c) / (hi - lo).where(hi > lo)
    f["lage_60"] = pos
    f.update(swings(c, vol20))
    group = sector_groups(ret, etfs.pct_change(fill_method=None))
    n = etfs.shape[1]
    for k in ("rendite_5", "rendite_20", "rendite_60", "rsi_14"):
        m = group_mean(f[k], group, member, n)
        f[f"{k}_gegen_branche"] = f[k] - m
        if k in ("rendite_20", "rendite_60"):
            f[f"{k}_branche"] = m
    spy_price = (1 + spy.fillna(0)).cumprod()
    market = pd.DataFrame({
        "markt_vix": vix, "markt_abstand_200": spy_price / spy_price.rolling(200).mean() - 1,
        "markt_rendite_20": spy_price / spy_price.shift(20) - 1,
        "markt_breite": (f["abstand_sma200"].where(member) > 0).sum(axis=1) / f["abstand_sma200"].where(member).notna().sum(axis=1),
    })
    extra = {"echt": fib_distance(pos, FIB_REAL, "fib"), "erfunden": fib_distance(pos, FIB_FAKE, "fib")}
    return f, market, group, extra


def rank_row(a: np.ndarray, member: np.ndarray) -> np.ndarray:
    """Rang je Tag unter den Indexmitgliedern, von -1 bis 1. Fehlende Werte werden 0 (Mitte)."""
    df = pd.DataFrame(np.where(member & np.isfinite(a), a, np.nan))
    r = df.rank(axis=1)
    n = r.count(axis=1).to_numpy()[:, None]
    return np.nan_to_num(((r.to_numpy() - 0.5) / np.maximum(n, 1) * 2 - 1), nan=0.0).astype(np.float32)
