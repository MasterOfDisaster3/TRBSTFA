"""Trendregeln für Fonds (Prüfplan: README.md).

Aufruf: python fondstrend.py ORDNER [laden|pruefen]
"""

from __future__ import annotations

import csv
import gzip
import json
import sys
import time
import urllib.parse
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rangliste"))
from modell import alpha, num, pct, stats  # noqa: E402

GRUPPEN = {"Anlagen": "SPY IWM EFA EEM VNQ TLT IEF LQD HYG GLD DBC UUP".split(),
           "Länder": "EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWT EWU EWW EWY EWZ".split(),
           "Branchen": "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()}
ZINS = "^IRX"
REGELN = ("staerkste", "trend", "beides")
KOSTEN, LAG = 0.0017, 63
BELEGT, KANDIDAT = 3.0, 2.0


def monatsenden(days: pd.DatetimeIndex) -> np.ndarray:
    """Letzter Handelstag jedes Monats. Der letzte Tag der Reihe zählt nicht, sein Monat kann noch laufen."""
    m = days.year * 12 + days.month
    return np.flatnonzero(m[1:] != m[:-1])


def ziele(close: np.ndarray, ends: np.ndarray, regel: str) -> dict[int, np.ndarray]:
    """Anteile je Monatsende, nur aus Kursen bis zu diesem Tag. Beginnt, sobald zwei Drittel der Fonds zwölf Monate Geschichte haben."""
    out, n = {}, close.shape[1]
    for k in range(12, len(ends)):
        month = close[ends[k - 12:k + 1]]  # 13 Monatsschlüsse
        ready = np.isfinite(month).all(axis=0)
        if ready.sum() * 3 < n * 2:
            continue
        above = ready & (month[-1] > np.where(ready, month[-10:].mean(axis=0), np.inf))
        gain = np.where(ready, month[-1] / month[0], -np.inf)
        best = np.zeros(n, bool)
        best[np.argsort(-gain, kind="stable")[:max(1, round(ready.sum() / 3))]] = True
        chosen, slots = {"staerkste": (best, best.sum()), "trend": (above, ready.sum()), "beides": (best & above, best.sum()),
                         "alle": (ready, ready.sum())}[regel]
        out[int(ends[k])] = chosen / slots
    return out


def depot(close: np.ndarray, cash: np.ndarray, target: dict[int, np.ndarray], kosten: float) -> tuple[int, np.ndarray, np.ndarray, float]:
    """(erster Tag, tägliche Rendite, investierter Anteil, Umschlag pro Jahr). Umgeschichtet wird zum Schluss des Tages nach der Entscheidung."""
    r = np.nan_to_num(close[1:] / close[:-1] - 1)
    r = np.vstack([np.zeros(close.shape[1]), r])
    marks = {d + 1: w for d, w in target.items() if d + 1 < len(close)}
    first, w = min(marks), np.zeros(close.shape[1])
    out, share, moved = np.zeros(len(close)), np.zeros(len(close)), 0.0
    for d in range(first, len(close)):
        if d > first:
            share[d] = w.sum()
            out[d] = w @ r[d] + (1 - w.sum()) * cash[d]
            w = w * (1 + r[d]) / (1 + out[d])
        if d in marks:
            traded = np.abs(marks[d] - w).sum()
            moved += traded if d > first else 0
            out[d] = (1 + out[d]) * (1 - traded * kosten) - 1
            w = marks[d].copy()
    years = (len(close) - first) / 252
    return first, out[first:], share[first + 1:], moved / 2 / years


def pruefe(close: pd.DataFrame, cash: pd.Series, regel: str) -> dict:
    days, c = close.index, close.to_numpy()
    z, ends = cash.to_numpy(), monatsenden(days)
    first, own, share, turn = depot(c, z, ziele(c, ends, regel), KOSTEN)
    base = depot(c, z, ziele(c, ends, "alle"), 0.0)[1]
    days, z = days[first:], z[first:]
    a, t, beta = alpha(own - z, base - z, LAG)
    half = len(own) // 2
    parts = [alpha((own - z)[s], (base - z)[s], LAG)[0] for s in (slice(None, half), slice(half, None))]
    cheap = depot(c, cash.to_numpy(), ziele(c, ends, regel), 0.0005)[1]
    yearly = lambda x: (1 + pd.Series(x, days)).groupby(days.year).prod() - 1
    return {"alpha": a, "t": t, "beta": beta, "haelften": parts, "alpha_guenstig": alpha(cheap - z, base - z, LAG)[0], "anteil": float(share.mean()),
            "umschlag": turn, "von": f"{days[0]:%d.%m.%Y}", "mitte": f"{days[half]:%d.%m.%Y}", "bis": f"{days[-1]:%d.%m.%Y}",
            "regel": stats(pd.Series(own, days)), "alle": stats(pd.Series(base, days)),
            "je_jahr": {int(y): [float(v), float(b)] for (y, v), b in zip(yearly(own).items(), yearly(base))}}


def urteile(r: dict[str, dict[str, dict]]) -> dict[str, str]:
    out = {}
    for regel in REGELN:
        a, others = r["Anlagen"][regel], [r[g][regel]["alpha"] for g in ("Länder", "Branchen")]
        steady = min(a["haelften"]) > 0
        out[regel] = ("belegt" if steady and a["t"] >= BELEGT and min(others) > 0 else
                      "Kandidat" if steady and a["t"] >= KANDIDAT and sum(others) > 0 else "nein")
    return out


SPALTEN = ("Regel", "Alpha pro Jahr", "t", "Hälften", "bei 0,05 % Kosten", "Rendite pro Jahr", "Schwankung", "Sharpe Ratio", "Größter Rückgang", "investiert",
           "Umschlag")


def bericht(r: dict, urteil: dict, spy: dict) -> str:
    out = ["# Trendregeln für Fonds", ""]
    for g, regeln in r.items():
        a = next(iter(regeln.values()))
        out += [f"## {g} ({a['von']} bis {a['bis']}, Mitte {a['mitte']})", "",
                f"| {' | '.join(SPALTEN)} |", "|" + " --- |" * len(SPALTEN)]
        row = lambda s: f"{pct(s['rendite'])} | {num(s['schwankung'] * 100, 1)} % | {num(s['sharpe'])} | {pct(-s['rueckgang'])}"
        out += [f"| {k} | {pct(v['alpha'])} | {num(v['t'])} | {pct(v['haelften'][0])} und {pct(v['haelften'][1])} | {pct(v['alpha_guenstig'])} | "
                f"{row(v['regel'])} | {num(v['anteil'] * 100, 0)} % | {num(v['umschlag'], 1)} |" for k, v in regeln.items()]
        out += [f"| alle gleich gewichtet | | | | | {row(a['alle'])} | 100 % | |"]
        out += [f"| SPY | | | | | {row(spy[g])} | 100 % | |", ""]
    out += ["## Urteil", "", *(f"- {k}: {v}" for k, v in urteil.items()), "", "## Anlagen je Jahr", "", f"| Jahr | {' | '.join(REGELN)} | alle |",
            f"| --- |{' --- |' * (len(REGELN) + 1)}"]
    y = r["Anlagen"]
    out += [f"| {j} | {' | '.join(pct(y[k]['je_jahr'][j][0]) for k in REGELN)} | {pct(y[REGELN[0]]['je_jahr'][j][1])} |" for j in y[REGELN[0]]["je_jahr"]]
    return "\n".join(out) + "\n"


# ---------- Daten ----------

def pfad(folder: Path, symbol: str) -> Path:
    return folder / "fonds" / f"{urllib.parse.quote(symbol)}.csv.gz"


def lade_herunter(folder: Path) -> None:
    import laden
    from datetime import datetime, timezone
    laden.START = datetime(1996, 1, 1, tzinfo=timezone.utc)
    (folder / "fonds").mkdir(parents=True, exist_ok=True)
    for s in (*dict.fromkeys(x for g in GRUPPEN.values() for x in g), ZINS):
        if pfad(folder, s).exists():
            continue
        rows = laden.fetch(s)
        with gzip.open(pfad(folder, s), "wt", newline="") as fh:
            csv.writer(fh).writerows([["date", "open", "high", "low", "close", "adj", "volume"], *rows])
        print(f"{s}: {len(rows)} Tage ab {rows[0][0]}", flush=True)
        time.sleep(laden.PAUSE)


def lies(folder: Path, symbols: list[str]) -> pd.DataFrame:
    read = lambda s: pd.read_csv(pfad(folder, s), index_col="date", parse_dates=["date"])["adj"]
    return pd.DataFrame({s: (c := read(s))[~c.index.duplicated(keep="last")] for s in symbols})


def daten(folder: Path) -> tuple[pd.DataFrame, pd.Series]:
    """Bereinigte Kurse auf den Handelstagen des SPY und der Geldzins je Tag (Stand vom Vortag)."""
    alle = lies(folder, [*dict.fromkeys(["SPY", *(x for g in GRUPPEN.values() for x in g)]), ZINS])
    alle = alle[alle["SPY"].notna()]
    zins = (alle.pop(ZINS).ffill().shift(1).fillna(0).clip(lower=0) / 100 / 252)
    first = alle.apply(pd.Series.first_valid_index)
    voll = alle.ffill(limit=5)
    if (fehlt := [s for s in alle if voll.loc[first[s]:, s].isna().any()]):
        raise SystemExit(f"Zu große Lücken: {', '.join(fehlt)}")
    return voll, zins


def pruefen(folder: Path) -> None:
    close, zins = daten(folder)
    print(f"{len(close)} Handelstage bis {close.index[-1]:%d.%m.%Y}, Geldzins zuletzt {num(zins.iloc[-1] * 25200)} % pro Jahr")
    for s in close:
        c = close[s].dropna()
        r = c.pct_change()
        big = r[r.abs() > 0.15]
        print(f"{s}: ab {c.index[0]:%d.%m.%Y}, {pct((c.iloc[-1] / c.iloc[0]) ** (252 / len(c)) - 1)} pro Jahr, Tage über 15 %: "
              f"{', '.join(f'{d:%d.%m.%Y} {pct(x, 0)}' for d, x in big.items()) or 'keine'}, unveränderte Tage {num((r == 0).mean() * 100, 1)} %")


def main(folder: Path) -> None:
    close, zins = daten(folder)
    r = {g: {regel: pruefe(close[names], zins, regel) for regel in REGELN} for g, names in GRUPPEN.items()}
    since = lambda g: pd.to_datetime(r[g][REGELN[0]]["von"], dayfirst=True)
    spy = {g: stats(close["SPY"].pct_change().loc[since(g):].iloc[1:]) for g in r}
    urteil = urteile(r)
    text = bericht(r, urteil, spy)
    (folder / "fondstrend.md").write_text(text)
    (folder / "fondstrend.json").write_text(json.dumps({"urteil": urteil, **r}, indent=1))
    print(text)


if __name__ == "__main__":
    {"laden": lade_herunter, "pruefen": pruefen}.get(sys.argv[2] if len(sys.argv) > 2 else "", main)(Path(sys.argv[1]).expanduser())
