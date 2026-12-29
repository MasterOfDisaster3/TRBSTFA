"""Rechnet die 2024 veröffentlichte Intraday-Strategie „Beat the Market“ (Zarattini, Aziz, Barbon) auf Jahren nach ihrem Erscheinen nach.

    python intraday.py ORDNER [ERGEBNIS.md]     Prüfplan: README.md, Nachtrag 1

ORDNER enthält je Fonds 30-Minuten-Kerzen der Börsenzeit (New York) als SPY*.csv, QQQ*.csv, IWM*.csv, DIA*.csv mit den Spalten
datetime, open, high, low, close, volume. Schreibt Ergebnisse, keine Kurse.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import modell as md  # noqa: E402

ERSCHIENEN = "2024-06-01"       # Studie vom 10.05.2024, ihre Kurse reichen bis ins Frühjahr 2024
TAGE_RUHE = 14                  # so viele Tage bestimmen, welche Bewegung zu dieser Uhrzeit üblich ist
KOSTEN = (0.0002, 0.00001, 0.0005)  # je Kauf und je Verkauf: entscheidet, wie in der Studie, wie bei den Indexfonds
FONDS = ("SPY", "QQQ", "IWM", "DIA")
KERZEN = 13                     # 9:30 bis 16:00


def lies(ordner: Path, name: str) -> pd.DataFrame:
    teile = [pd.read_csv(p, sep=None, engine="python", parse_dates=["datetime"]) for p in sorted(ordner.glob(f"{name}*.csv"))]
    d = pd.concat(teile).drop_duplicates("datetime").set_index("datetime").sort_index().astype(float)
    return d.between_time("09:30", "15:59")


def tafel(d: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Je Feld eine Tabelle: Zeile Tag, Spalte Nummer der Kerze."""
    nummer = ((d.index.hour * 60 + d.index.minute) - 570) // 30
    d = d.assign(tag=d.index.normalize(), nummer=nummer)
    d = d[(d.index.minute % 30) == 0]
    return {k: d.pivot(index="tag", columns="nummer", values=k).reindex(columns=range(KERZEN)) for k in ("open", "high", "low", "close", "volume")}


def signale(t: dict[str, pd.DataFrame]) -> np.ndarray:
    """1, 0 oder -1 je Tag und Prüfzeit (10:00, 10:30, ... 15:30), nur aus Kursen bis dahin."""
    c, auf = t["close"].to_numpy(), t["open"].iloc[:, 0]
    weg = (t["close"].div(auf, axis=0) - 1).abs()
    ruhe = weg.shift(1).rolling(TAGE_RUHE, min_periods=10).mean().to_numpy()
    gestern = t["close"].ffill(axis=1).iloc[:, -1].shift(1).to_numpy()
    auf = auf.to_numpy()
    oben = np.fmax(auf, gestern)[:, None] * (1 + ruhe)
    unten = np.fmin(auf, gestern)[:, None] * (1 - ruhe)
    mitte = (t["high"] + t["low"] + t["close"]) / 3
    vwap = ((mitte * t["volume"]).cumsum(axis=1) / t["volume"].cumsum(axis=1)).to_numpy()
    with np.errstate(invalid="ignore"):
        s = np.where(c > np.fmax(oben, vwap), 1, np.where(c < np.fmin(unten, vwap), -1, 0))
    s[~np.isfinite(ruhe) | ~np.isfinite(gestern)[:, None]] = 0
    return s


def tagesrendite(t: dict[str, pd.DataFrame], s: np.ndarray, kosten: float) -> tuple[pd.Series, float]:
    """(Rendite je Tag nach Kosten, Käufe und Verkäufe je Tag). Gehandelt wird zur Eröffnung der nächsten Kerze, am Ende des Tages ist alles verkauft."""
    o, c = t["open"].to_numpy(), t["close"].to_numpy()
    out, orders = np.zeros(len(c)), 0.0
    for d in range(len(c)):
        da = np.flatnonzero(np.isfinite(c[d]) & np.isfinite(o[d]))
        if len(da) < 2:
            continue
        wert, halte, kurs = 1.0, 0, 0.0
        for k, n in zip(da[:-1], da[1:]):
            if s[d, k] != halte:
                neu = o[d, n]
                if halte:
                    wert *= 1 + halte * (neu / kurs - 1)
                wert *= 1 - abs(s[d, k] - halte) * kosten
                orders += abs(s[d, k] - halte)
                halte, kurs = int(s[d, k]), neu
        if halte:
            wert *= (1 + halte * (c[d, da[-1]] / kurs - 1)) * (1 - kosten)
            orders += 1
        out[d] = wert - 1
    return pd.Series(out, t["close"].index), orders / max(len(c), 1)


def zeile(name: str, r: pd.Series, halten: pd.Series, orders: float) -> dict:
    a, t, beta = md.alpha(r.to_numpy(), halten.to_numpy(), lag=5)
    halb = len(r) // 2
    s = np.cumprod(1 + r.to_numpy())
    return {"name": name, "alpha": a, "t": t, "beta": beta, "haelften": [md.alpha(x.to_numpy(), y.to_numpy(), lag=5)[0] for x, y in
                                                                        ((r[:halb], halten[:halb]), (r[halb:], halten[halb:]))],
            "jahr": s[-1] ** (252 / len(s)) - 1, "rueckgang": float((s / np.maximum.accumulate(np.r_[1.0, s])[1:]).min() - 1),
            "sharpe": float(r.mean() / r.std() * 252 ** 0.5) if r.std() else 0.0, "orders": orders, "tage": len(r)}


def urteil(e: dict) -> str:
    if e["alpha"] <= 0:
        return "hält nicht"
    return "Kandidat" if e["t"] >= 2 and min(e["haelften"]) > 0 else "offen"


def rechnen(kerzen: dict[str, pd.DataFrame], ab: str | None, bis: str | None, kosten: float, nur_kauf: bool = False) -> list[dict]:
    out = []
    for name, d in kerzen.items():
        t = tafel(d)
        s = signale(t)
        if nur_kauf:
            s = np.maximum(s, 0)
        schluss = t["close"].ffill(axis=1).iloc[:, -1]
        halten = schluss.pct_change().fillna(0)
        teil = {k: v.loc[ab:bis] for k, v in t.items()}
        wo = t["close"].index.get_indexer(teil["close"].index)
        r, orders = tagesrendite(teil, s[wo], kosten)
        out.append(zeile(name, r, halten.loc[r.index], orders))
    return out


def tabelle(zeilen: list[dict]) -> str:
    p, z = md.pct, md.num
    kopf = "| Fonds | Tage | Orders je Tag | pro Jahr | Alpha (t) | Hälften | Beta | Sharpe | größter Rückgang | Urteil |\n| --- |" + " --- |" * 9
    return "\n".join([kopf] + [f"| {e['name']} | {e['tage']} | {z(e['orders'], 1)} | {p(e['jahr'])} | {p(e['alpha'])} ({z(e['t'])}) | {p(e['haelften'][0])} und "
                               f"{p(e['haelften'][1])} | {z(e['beta'])} | {z(e['sharpe'])} | {p(e['rueckgang'])} | {urteil(e)} |" for e in zeilen])


def bericht(kerzen: dict[str, pd.DataFrame]) -> str:
    teile = ["## Intraday-Strategie „Beat the Market“ nach ihrem Erscheinen"]
    for kosten in KOSTEN:
        teile.append(f"### Ab {pd.Timestamp(ERSCHIENEN):%d.%m.%Y}, Kosten {md.pct(kosten, 3)} je Kauf und je Verkauf\n\n{tabelle(rechnen(kerzen, ERSCHIENEN, None, kosten))}")
    teile.append(f"### Nur Käufe, keine Wetten auf fallende Kurse, Kosten {md.pct(KOSTEN[0], 3)}\n\n{tabelle(rechnen(kerzen, ERSCHIENEN, None, KOSTEN[0], True))}")
    vorher = str((pd.Timestamp(ERSCHIENEN) - pd.Timedelta(days=1)).date())
    teile.append(f"### Kontrolle des Nachbaus: die Jahre vor dem Erscheinen, Kosten wie in der Studie\n\n{tabelle(rechnen(kerzen, None, vorher, KOSTEN[1]))}")
    return "\n\n".join(teile) + "\n"


def main() -> None:
    ordner = Path(sys.argv[1]).expanduser()
    text = bericht({n: lies(ordner, n) for n in FONDS})
    print(text)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text)


if __name__ == "__main__":
    main()
