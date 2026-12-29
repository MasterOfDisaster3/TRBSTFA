"""Bekannte Regeln für Fondsdepots (Faber, Antonacci, Keller, Dalio und andere), jede erst ab ihrem Erscheinen. Prüfplan: README.md, Nachtrag 5.

    python fondsdepots.py laden ORDNER      # fehlende Kurse nach ORDNER/trader/fonds, nur auf dem eigenen Rechner
    python fondsdepots.py pruefen ORDNER    # Beginn, Lücken, große Sprünge, ohne Ergebnis
    python fondsdepots.py rechnen ORDNER [ERGEBNIS.md]
"""

from __future__ import annotations

import csv
import gzip
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import modell as md  # noqa: E402
import nachkaufen as nk  # noqa: E402
import trader as tr  # noqa: E402

KOSTEN = (0.0005, 0.0017)       # je Kauf und je Verkauf: entscheidet, zur Ansicht
SEKTOREN = "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
G12 = "SPY IWM QQQ VGK EWJ VWO VNQ GLD TLT HYG LQD".split()  # dazu Rohstoffe: GSG bei DAA, DBC bei BAA
SCHUTZ = "TIP DBC BIL IEF TLT LQD BND".split()


# ---------- Momentum, jeweils aus Monatsschlüssen m (letzte Zeile: heute) ----------

def r(m: pd.DataFrame, monate: int) -> pd.Series:
    return m.iloc[-1] / m.iloc[-1 - monate] - 1


def w13612(m: pd.DataFrame) -> pd.Series:
    return 12 * r(m, 1) + 4 * r(m, 3) + 2 * r(m, 6) + r(m, 12)


def u13612(m: pd.DataFrame) -> pd.Series:
    return (r(m, 1) + r(m, 3) + r(m, 6) + r(m, 12)) / 4


def sma12(m: pd.DataFrame) -> pd.Series:
    return m.iloc[-1] / m.iloc[-13:].mean() - 1


def gleich(namen) -> dict[str, float]:
    out: dict[str, float] = {}
    for n in namen:
        out[n] = out.get(n, 0) + 1 / len(namen)
    return out


# ---------- Regeln: Monatsschlüsse bis heute -> Gewichte, der Rest ist Geld ----------

def gtaa5(m):
    fonds = ["SPY", "EFA", "IEF", "VNQ", "DBC"]
    return {f: 0.2 for f in fonds if m[f].iloc[-1] > m[f].iloc[-10:].mean()}


def faber_sektoren(m):
    if m["SPY"].iloc[-1] <= m["SPY"].iloc[-10:].mean():
        return {}
    x = m[SEKTOREN]
    return gleich(sum(r(x, n) for n in (1, 3, 6, 9, 12)).nlargest(3).index)


def gem(m):
    x = r(m, 12)
    if x["SPY"] <= x["BIL"]:
        return {"AGG": 1.0}
    return {"SPY" if x["SPY"] >= x["VEU"] else "VEU": 1.0}


def vaa(m):
    x, riskant = w13612(m), ["SPY", "EFA", "EEM", "AGG"]
    return {(x[riskant] if (x[riskant] > 0).all() else x[["LQD", "IEF", "SHY"]]).idxmax(): 1.0}


def adm(m):
    x = r(m, 1) + r(m, 3) + r(m, 6)
    return {x[["SPY", "SCZ"]].idxmax() if x[["SPY", "SCZ"]].max() > 0 else "TLT": 1.0}


def daa(m):
    x = w13612(m)
    schlecht = int((x[["VWO", "BND"]] <= 0).sum())
    out = {n: 1 / 6 for n in x[[*G12, "GSG"]].nlargest(6 - 3 * schlecht).index}
    if schlecht:
        sicher = x[["SHY", "IEF", "LQD"]].idxmax()
        out[sicher] = out.get(sicher, 0) + schlecht / 2
    return out


def _baa(m, offensiv, anzahl):
    rang = sma12(m)
    if (w13612(m)[["SPY", "VWO", "VEA", "BND"]] < 0).any():
        return gleich([n if rang[n] >= rang["BIL"] else "BIL" for n in rang[SCHUTZ].nlargest(3).index])
    return gleich(rang[offensiv].nlargest(anzahl).index)


def baa_g12(m):
    return _baa(m, [*G12, "DBC"], 6)


def baa_g4(m):
    return _baa(m, ["QQQ", "VWO", "VEA", "BND"], 1)


def haa(m):
    x = u13612(m)
    sicher = x[["BIL", "IEF"]].idxmax()
    if x["TIP"] <= 0:
        return {sicher: 1.0}
    return gleich([n if x[n] > 0 else sicher for n in x["SPY IWM VEA VWO VNQ DBC IEF TLT".split()].nlargest(4).index])


def fest(**anteile):
    return lambda m: anteile


# Name, Urheber, Regel, geprüft ab (nach dem Erscheinen), angeglichen alle so viele Monate
REGELN = (
    ("Permanent Portfolio", "Harry Browne", fest(SPY=0.25, TLT=0.25, SHY=0.25, GLD=0.25), "2005-01-01", 12),
    ("GTAA 5", "Meb Faber 2007", gtaa5, "2007-07-01", 1),
    ("drei stärkste Branchen", "Meb Faber 2010", faber_sektoren, "2011-01-01", 1),
    ("Global Equities Momentum", "Gary Antonacci 2014", gem, "2015-01-01", 1),
    ("All Weather", "Ray Dalio, bekannt seit 2014", fest(SPY=0.30, TLT=0.40, IEF=0.15, GLD=0.075, DBC=0.075), "2015-01-01", 12),
    ("doppelter S&P 500 über dem 200-Tage-Schnitt", "Gayed und Bilello 2016", None, "2016-04-01", 0),
    ("VAA-G4", "Keller und Keuning 2017", vaa, "2017-08-01", 1),
    ("Accelerating Dual Momentum", "Engineered Portfolio 2018", adm, "2018-06-01", 1),
    ("DAA-G12", "Keller und Keuning 2018", daa, "2018-08-01", 1),
    ("55 % dreifacher S&P 500, 45 % dreifache Anleihen", "Hedgefundie 2019", fest(UPRO=0.55, TMF=0.45), "2019-09-01", 3),
    ("BAA-G12", "Wouter Keller 2022", baa_g12, "2022-08-01", 1),
    ("BAA-G4", "Wouter Keller 2022", baa_g4, "2022-08-01", 1),
    ("HAA", "Keller und Keuning 2023", haa, "2023-03-01", 1),
)
NAMEN = sorted({*SEKTOREN, *G12, *SCHUTZ, "GSG", "EFA", "EEM", "AGG", "VEU", "VEA", "SCZ", "SHY", "SSO", "UPRO", "TMF"})


def monatsenden(tage: pd.DatetimeIndex) -> np.ndarray:
    """Letzter Handelstag jedes abgeschlossenen Monats."""
    return np.flatnonzero(np.diff(tage.year * 12 + tage.month) != 0)


def plan(regel, close: pd.DataFrame, ab: str, alle: int) -> dict[int, np.ndarray]:
    """Zielgewichte je Handelstag. Entscheidung zum Schluss, gehandelt zum Schluss des nächsten Tages."""
    enden, spalte, out = monatsenden(close.index), {s: j for j, s in enumerate(close.columns)}, {}
    m = close.iloc[enden]
    los = int(np.searchsorted(close.index[enden + 1], pd.Timestamp(ab)))  # erste Entscheidung, die ab diesem Tag gehandelt wird
    for k in range(los, len(enden)):
        if (k - los) % alle == 0:
            w = np.zeros(len(spalte))
            for n, x in regel(m.iloc[max(0, k - 13):k + 1]).items():
                w[spalte[n]] += x
            if not np.isfinite(close.to_numpy()[enden[k] + 1, w > 0]).all():
                raise ValueError(f"Kurs fehlt am {close.index[enden[k] + 1]:%d.%m.%Y}")
            out[int(enden[k]) + 1] = w
    return out


def plan_schnitt(close: pd.DataFrame, ab: str) -> dict[int, np.ndarray]:
    """Doppelter S&P 500, solange er über dem Schnitt der letzten 200 Tage schließt, sonst Geld. Täglich entschieden."""
    drin = (close["SPY"] > close["SPY"].rolling(200).mean()).to_numpy()
    los, out, war = int(np.searchsorted(close.index, pd.Timestamp(ab))), {}, None
    for t in range(los - 1, len(close) - 1):
        if drin[t] != war:
            w = np.zeros(close.shape[1])
            w[close.columns.get_loc("SSO")] = float(drin[t])
            out[t + 1], war = w, drin[t]
    return out


def rechnen(close: pd.DataFrame, zins: np.ndarray, kosten: float, regeln=REGELN) -> tuple[list[dict], pd.DataFrame]:
    rend = np.nan_to_num(close.pct_change(fill_method=None).to_numpy())
    spy = rend[:, close.columns.get_loc("SPY")]
    zeilen, reihen = [], {}
    for name, wer, regel, ab, alle in regeln:
        ziele = plan(regel, close, ab, alle) if regel else plan_schnitt(close, ab)
        erster = min(ziele) + 1
        ueber, _ = nk.depot(ziele, rend, zins, kosten)
        misch, _ = nk.depot(plan(fest(SPY=0.6, IEF=0.4), close, ab, 1), rend, zins, 0.0)
        a = slice(erster, None)
        halb = erster + (len(close) - erster) // 2
        g_spy, g_misch = md.alpha(ueber[a], (spy - zins)[a]), md.alpha(ueber[a], misch[a])
        sharpe = [float(x[a].mean() / x[a].std() * 252 ** 0.5) for x in (ueber, spy - zins, misch)]
        zeilen.append({"name": name, "wer": wer, "ab": close.index[erster], "depot": tr.verlauf((ueber + zins)[a]), "spy": tr.verlauf(spy[a]), "misch": tr.verlauf((misch + zins)[a]),
                       "gegen_spy": g_spy, "gegen_misch": g_misch, "sharpe": sharpe,
                       "haelften": [md.alpha(ueber[s], (spy - zins)[s])[0] for s in (slice(erster, halb), slice(halb, None))]})
        reihen[name] = pd.Series(ueber[a], close.index[a])
    return zeilen, pd.DataFrame(reihen).reindex(close.index)


def urteil(e: dict) -> str:
    t = min(e["gegen_spy"][1], e["gegen_misch"][1])
    if min(e["gegen_spy"][0], e["gegen_misch"][0], *e["haelften"]) > 0:
        return "belegt" if t >= 3 else "Kandidat" if t >= 2 else "nein"
    return "nein"


def tabelle(zeilen: list[dict]) -> str:
    p, z = md.pct, md.num
    out = ["| Regel | von | geprüft ab | pro Jahr | S&P 500 | 60/40 | größter Rückgang | S&P 500 | 60/40 | Sharpe | S&P 500 | 60/40 | Alpha gegen S&P 500 (t) | Hälften | Alpha gegen 60/40 (t) | Urteil |",
           "| --- |" + " --- |" * 15]
    for e in zeilen:
        out.append(f"| {e['name']} | {e['wer']} | {e['ab']:%m/%Y} | " + " | ".join(p(e[k][i]) for i in (0, 1) for k in ("depot", "spy", "misch")) + " | "
                   + " | ".join(z(x) for x in e["sharpe"]) + f" | {p(e['gegen_spy'][0])} ({z(e['gegen_spy'][1])}) | {p(e['haelften'][0])} und {p(e['haelften'][1])} | "
                   f"{p(e['gegen_misch'][0])} ({z(e['gegen_misch'][1])}) | {urteil(e)} |")
    return "\n".join(out)


def bericht(close: pd.DataFrame, zins: np.ndarray, regeln=REGELN) -> str:
    p, z = md.pct, md.num
    out = [f"## Bekannte Fondsdepots seit ihrem Erscheinen, bis {close.index[-1]:%d.%m.%Y}"]
    for kosten in KOSTEN:
        zeilen, reihen = rechnen(close, zins, kosten, regeln)
        out.append(f"### Kosten {p(kosten, 2)} je Kauf und je Verkauf{'' if kosten == KOSTEN[0] else ', nur zur Ansicht'}\n\n{tabelle(zeilen)}")
        if kosten == KOSTEN[0]:
            mehr = sum(e["depot"][0] > e["spy"][0] for e in zeilen), sum(e["depot"][0] > e["misch"][0] for e in zeilen), sum(e["sharpe"][0] > max(e["sharpe"][1:]) for e in zeilen)
            korb = reihen.loc["2015":].mean(axis=1).dropna()
            spy = close["SPY"].pct_change().fillna(0).to_numpy() - zins
            spy = pd.Series(spy, close.index).reindex(korb.index)
            a, t, beta = md.alpha(korb.to_numpy(), spy.to_numpy())
            out.append(f"Von {len(zeilen)} Regeln brachten {mehr[0]} mehr als der S&P 500, {mehr[1]} mehr als 60/40, {mehr[2]} hatten die beste Sharpe-Zahl.\n\n"
                       f"Alle seit 2015 schon erschienenen zusammen, gleich gewichtet: Alpha gegen den S&P 500 {p(a)} pro Jahr (t = {z(t)}), Beta {z(beta)}.")
    return "\n\n".join(out) + "\n"


def laden(fonds: Path) -> None:
    import laden as quelle
    for n in NAMEN:
        ziel = fonds / f"{n}.csv.gz"
        if ziel.exists():
            continue
        zeilen = quelle.fetch(n)
        with gzip.open(ziel, "wt", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["date", "open", "high", "low", "close", "adj", "volume"])
            w.writerows(zeilen)
        print(n, len(zeilen), "Tage", flush=True)
        time.sleep(quelle.PAUSE)


def kurse(fonds: Path) -> pd.DataFrame:
    tage = tr.lies(fonds / "SPY.csv.gz").index
    tage = tage[tage < pd.Timestamp.now().normalize()]  # der laufende Handelstag ist noch nicht fertig
    return pd.DataFrame({n: tr.lies(fonds / f"{n}.csv.gz", tage)["close"] for n in NAMEN})


def pruefen(close: pd.DataFrame) -> None:
    for n, c in close.items():
        ab = c.first_valid_index()
        sprung = c.dropna().pct_change().abs()
        print(f"{n}: ab {ab:%d.%m.%Y}, bis {c.last_valid_index():%d.%m.%Y}, Lücken {int(c.loc[ab:].isna().sum())}, größter Sprung {sprung.max():.1%} am {sprung.idxmax():%d.%m.%Y}")


def main() -> None:
    was, folder, *ziel = sys.argv[1:]
    fonds = Path(folder).expanduser() / "trader" / "fonds"
    if was == "laden":
        return laden(fonds)
    close = kurse(fonds)
    if was == "pruefen":
        return pruefen(close)
    text = bericht(close.ffill(limit=3), tr.zins_je_tag(fonds / "%5EIRX.csv.gz", close.index))
    print(text)
    if ziel:
        Path(ziel[0]).write_text(text)


if __name__ == "__main__":
    main()
