"""Prüft veröffentlichte Regeln bekannter Trader. Prüfplan: README.md.

    python trader.py aktien ORDNER [ERGEBNIS.md]       Regeln auf den Aktien des S&P 500, bis Ende 2023
    python trader.py indexfonds ORDNER [ERGEBNIS.md]   Connors und Williams auf Indexfonds, bis Ende 2023
    python trader.py fonds ORDNER [ERGEBNIS.md]        Fonds, die bekannte Strategien mit echtem Geld umsetzen
    python trader.py neu ORDNER REGEL ... [ERGEBNIS.md] Wiederholung auf den Firmen aus kurse-neu, nur für Regeln, die auffielen

ORDNER ist der von ../rangliste/laden.py, die Fonds liegen in ORDNER/trader/fonds. Schreibt Ergebnisse, keine Kurse.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import modell as md  # noqa: E402
import regeln as r  # noqa: E402

AB, BIS, MITTE = "2005-01-01", "2023-12-31", "2014-07-01"
KOSTEN, KOSTEN_FONDS = 0.0017, 0.0005    # je Kauf und je Verkauf
PLAETZE = 20
KERNE = 4
SEIT = {"turtle_kurz": 2003, "turtle_lang": 2003, "darvas": 1960, "oneil": 1988, "weinstein": 1988, "minervini_vorlage": 2013, "minervini_vcp": 2013,
        "clenow": 2015, "kullamaegi": 2020, "raschke_gral": 1995, "raschke_suppe": 1995, "connors_rsi2": 2009, "wilcox": 2005,
        "hoch52": 2004}
DEPOTS = ("clenow", "hoch52")  # führen ein eigenes Depot statt einzelner Trades
US, BRANCHEN = "SPY QQQ IWM DIA MDY".split(), "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
LAENDER = "EFA EEM EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWT EWU EWW EWY EWZ".split()


# ---------- Depot aus allen Trades ----------

def tagesrenditen(trades: list, c: np.ndarray, kosten: float) -> tuple[np.ndarray, np.ndarray]:
    """(Summe Anteil mal Rendite nach Kosten, Summe der Anteile) je Tag für eine Aktie."""
    summe, anteil = np.zeros(len(c)), np.zeros(len(c))
    for ein, kauf, aus, verkauf, w in trades:
        if ein == aus:
            summe[ein] += w * (verkauf / kauf - 1)
        else:
            summe[ein] += w * (c[ein] / kauf - 1)
            if aus > ein + 1:
                summe[ein + 1:aus] += w * (c[ein + 1:aus] / c[ein:aus - 1] - 1)
            summe[aus] += w * (verkauf / c[aus - 1] - 1)
        summe[ein] -= w * kosten
        summe[aus] -= w * kosten
        anteil[ein:aus + 1] += w
    return summe, anteil


def ueberrendite(summe: np.ndarray, anteil: np.ndarray, zins: np.ndarray, plaetze: int) -> np.ndarray:
    """Rendite über dem Geldzins. Jeder Trade zählt gleich viel, bei weniger als `plaetze` Trades liegt der Rest als Geld."""
    return (summe - anteil * zins) / np.maximum(anteil, plaetze)


def gruppen(trades: list) -> list[list]:
    """Teile eines Kaufs gehören zusammen."""
    out: list[list] = []
    for t in sorted(trades):
        if out and t[0] <= max(x[2] for x in out[-1]):
            out[-1].append(t)
        else:
            out.append([t])
    return out


def kleines_depot(alle: dict[int, list], close: np.ndarray, rang: np.ndarray, zins: np.ndarray, kosten: float, erster: int, plaetze: int = PLAETZE) -> np.ndarray:
    """So sähe es für einen Anleger aus: höchstens 20 Aktien zu je 5 %, bei zu vielen Signalen die mit der größten relativen Stärke zuerst."""
    neu: dict[int, list] = {}
    for j, trades in alle.items():
        for g in gruppen(trades):
            neu.setdefault(g[0][0], []).append((-np.nan_to_num(rang[max(g[0][0] - 1, 0), j]), j, g))
    n = len(close)
    geld, frei_ab, wert, stand = 1.0, [], 1.0, np.ones(n)
    laufend: list[tuple[int, float, list]] = []  # (Aktie, Einsatz, Teile)
    for d in range(erster, n):
        geld *= 1 + zins[d]
        heute = sorted(neu.get(d, []), key=lambda x: x[:2])
        for _, j, g in heute[:max(0, plaetze - len(laufend))]:
            laufend.append((j, wert / plaetze, g))
        offen, depot = [], 0.0
        for j, einsatz, g in laufend:
            for ein, kauf, aus, verkauf, w in g:
                if ein == d:
                    geld -= einsatz * w * (1 + kosten)
                if aus == d:
                    geld += einsatz * w * verkauf / kauf * (1 - kosten)
                elif ein <= d < aus:
                    depot += einsatz * w * close[d, j] / kauf
            if d < max(x[2] for x in g):
                offen.append((j, einsatz, g))
        laufend, wert = offen, geld + depot
        stand[d] = wert
    return stand[erster:]


# ---------- Clenow: eigenes Depot ----------

def steigung(c: np.ndarray, n: int = 90) -> np.ndarray:
    """Aufs Jahr gerechnete Steigung der Regression durch die Logarithmen der letzten n Schlusskurse, mal Bestimmtheitsmaß."""
    y = np.log(c)
    out, x = np.full(c.shape, np.nan), np.arange(n) - (n - 1) / 2
    sxx = (x ** 2).sum()
    for t in range(n - 1, len(c)):
        w = y[t - n + 1:t + 1]
        b = x @ w / sxx
        syy = ((w - w.mean(axis=0)) ** 2).sum(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[t] = (np.exp(b * 252) - 1) * (b ** 2 * sxx / syy)
    return out


def clenow(wide: dict, mitglied: np.ndarray, markt: np.ndarray, tage: pd.DatetimeIndex, kosten: float, erster: int) -> tuple[np.ndarray, np.ndarray, int]:
    """(Rendite nach Kosten, investierter Anteil, Käufe) je Tag. Entscheidung mittwochs, gehandelt zum Schluss des nächsten Tages."""
    c = wide["close"].to_numpy()
    gefuellt, rend = wide["close"].ffill().to_numpy(), wide["close"].pct_change(fill_method=None)
    punkte, s100 = steigung(c), wide["close"].rolling(100).mean().to_numpy()
    sprung = rend.abs().rolling(90).max().to_numpy() > 0.15
    vc = wide["close"].shift(1)
    tr = np.fmax(wide["high"] - wide["low"], np.fmax((wide["high"] - vc).abs(), (wide["low"] - vc).abs()))
    atr20 = tr.ewm(alpha=1 / 20, adjust=False, min_periods=20).mean().to_numpy()
    kw = tage.isocalendar().week.to_numpy()
    mittwoch = [int(g[np.argmax(tage[g].weekday >= 2)]) if (tage[g].weekday >= 2).any() else int(g[-1])
                for g in np.split(np.arange(len(tage)), np.flatnonzero(np.diff(kw)) + 1)]
    plan = {t + 1: (t, k) for k, t in enumerate(mittwoch) if t >= erster and t + 1 < len(tage)}
    w, out, anteil, kaeufe = np.zeros(c.shape[1]), np.zeros(len(c)), np.zeros(len(c)), 0
    for d in range(erster + 1, len(c)):
        with np.errstate(invalid="ignore", divide="ignore"):
            x = np.nan_to_num(gefuellt[d] / gefuellt[d - 1] - 1)
        tag = float(w @ x)
        w = w * (1 + x) / (1 + tag)
        out[d] = tag
        if d in plan:
            t, k = plan[d]
            gut = mitglied[t] & np.isfinite(punkte[t]) & np.isfinite(atr20[t])
            folge = np.argsort(-np.where(gut, punkte[t], -np.inf), kind="stable")[:gut.sum()]
            vorn = np.zeros(len(w), bool)
            vorn[folge[:round(0.2 * len(folge))]] = True
            halten = vorn & (c[t] > s100[t]) & ~sprung[t]
            neu = np.where(halten, w, 0.0)
            with np.errstate(invalid="ignore", divide="ignore"):
                ziel = np.nan_to_num(0.001 * c[t] / atr20[t], posinf=0.0)
            if k % 2 == 0:  # jede zweite Woche Größen angleichen
                neu = np.where(neu > 0, ziel, 0.0)
                neu *= min(1.0, 1 / max(neu.sum(), 1e-9))
            if markt[t]:
                for j in folge[halten[folge] & (neu[folge] == 0)]:
                    if neu.sum() + ziel[j] > 1:
                        break
                    neu[j] = ziel[j]
                    kaeufe += 1
            out[d] = (1 + tag) * (1 - np.abs(neu - w).sum() * kosten) - 1
            w = neu
        anteil[d] = w.sum()
    return out, anteil, kaeufe


def hoch52(wide: dict, mitglied: np.ndarray, tage: pd.DatetimeIndex, kosten: float, erster: int) -> tuple[np.ndarray, np.ndarray, int]:
    """George und Hwang: jeden Monat das Zehntel der Aktien, das seinem Jahreshoch am nächsten ist, gleich gewichtet. Wer im besten Fünftel bleibt, bleibt
    im Depot. Entscheidung am Monatsende, gehandelt zum Schluss des nächsten Tages."""
    c, gefuellt = wide["close"].to_numpy(), wide["close"].ffill().to_numpy()
    naehe = np.where(mitglied, c / wide["high"].rolling(252).max().to_numpy(), np.nan)
    enden = np.flatnonzero(np.diff(tage.month) != 0)
    plan = {int(t) + 1: int(t) for t in enden if t >= erster}
    w, out, anteil, kaeufe = np.zeros(c.shape[1]), np.zeros(len(c)), np.zeros(len(c)), 0
    for d in range(erster + 1, len(c)):
        with np.errstate(invalid="ignore", divide="ignore"):
            x = np.nan_to_num(gefuellt[d] / gefuellt[d - 1] - 1)
        tag = float(w @ x)
        w, out[d] = w * (1 + x) / (1 + tag), tag
        if d in plan:
            s = naehe[plan[d]]
            folge = np.argsort(-np.where(np.isfinite(s), s, -np.inf), kind="stable")[:np.isfinite(s).sum()]
            platz = round(0.1 * len(folge))
            bleibt = [j for j in folge[:2 * platz] if w[j] > 0][:platz]
            dazu = [j for j in folge if w[j] == 0][:platz - len(bleibt)]
            neu = np.zeros_like(w)
            neu[bleibt + dazu] = 1 / max(platz, PLAETZE)
            kaeufe += len(dazu)
            out[d] = (1 + tag) * (1 - np.abs(neu - w).sum() * kosten) - 1
            w = neu
        anteil[d] = w.sum()
    return out, anteil, kaeufe


# ---------- Vorbereitung ----------

def raenge(close: pd.DataFrame, mitglied: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rang unter den Indexaktien des Tages: relative Stärke nach IBD, dazu der beste aus 1, 3 und 6 Monaten."""
    def rang(x: pd.DataFrame) -> np.ndarray:
        return x.where(mitglied).rank(axis=1, pct=True).to_numpy()
    p = {n: close.pct_change(n, fill_method=None) for n in (21, 63, 126, 189, 252)}
    return rang(0.4 * p[63] + 0.2 * p[126] + 0.2 * p[189] + 0.2 * p[252]), np.fmax(np.fmax(rang(p[21]), rang(p[63])), rang(p[126]))


def marktlage(spy: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    s10, s20 = r.sma(spy, 10), r.sma(spy, 20)
    return spy > r.sma(spy, 200), (s10 > s20) & (s10 > r.vor(s10, 1)) & (s20 > r.vor(s20, 1))


def aktien(wide: dict, mitglied: np.ndarray, spy: np.ndarray, tage: pd.DatetimeIndex, ab: str = AB) -> dict[int, tuple[np.ndarray, r.Aktie]]:
    staerke, rang = raenge(wide["close"], mitglied)
    markt, kurz = marktlage(spy)
    kw = tage.isocalendar().week.to_numpy()
    woche = np.r_[np.diff(kw) != 0, False]
    felder = {k: v.to_numpy() for k, v in wide.items()}
    out, darf = {}, mitglied & np.asarray(tage >= ab)[:, None]
    for j in np.flatnonzero(darf.any(axis=0)):
        i = np.flatnonzero(np.isfinite(felder["close"][:, j]) & np.isfinite(felder["open"][:, j]))
        reif = darf[i, j] & (np.arange(len(i)) >= 299)  # gekauft wird erst ab dem 300. Kurstag, gezählt nur bis zum jeweiligen Tag
        if not reif.any():
            continue
        out[int(j)] = i, r.Aktie(*(felder[k][i, j] for k in ("open", "high", "low", "close")), np.nan_to_num(felder["volume"][i, j]), reif,
                                 np.nan_to_num(staerke[i, j]), np.nan_to_num(rang[i, j]), markt[i], kurz[i], spy[i], woche[i])
    return out


def _handeln(auftrag) -> tuple[int, dict[str, list]]:
    j, i, a, namen = auftrag
    regeln = {**r.AKTIEN, **r.FONDS}
    return j, {n: [(int(i[t[0]]), float(t[1]), int(i[t[2]]), float(t[3]), t[4]) for t in regeln[n](a)] for n in namen}


def handeln(papiere: dict, namen, kerne: int = KERNE) -> dict[str, dict[int, list]]:
    auftraege = [(j, i, a, tuple(namen)) for j, (i, a) in papiere.items()]
    if kerne > 1:
        with ProcessPoolExecutor(kerne) as pool:
            fertig = list(pool.map(_handeln, auftraege, chunksize=8))
    else:
        fertig = [_handeln(x) for x in auftraege]
    return {n: {j: t[n] for j, t in fertig if t[n]} for n in namen}


# ---------- Auswertung ----------

def auswerten(ueber: np.ndarray, markt: np.ndarray, tage: pd.DatetimeIndex, seit: int, mitte: str = MITTE) -> dict:
    """Alpha gegen den Durchschnitt derselben Aktien, beides über dem Geldzins."""
    alpha, t, beta = md.alpha(ueber, markt)
    vorher = np.asarray(tage < mitte)
    out = {"alpha": alpha, "t": t, "beta": beta, "haelften": [md.alpha(ueber[m], markt[m])[0] for m in (vorher, ~vorher)]}
    m = np.asarray(tage.year > seit)
    if m.sum() > 500 and not m.all():
        out["danach"] = md.alpha(ueber[m], markt[m])[:2]
    return out


def je_trade(alle: dict[int, list], markt: np.ndarray, tage: pd.DatetimeIndex, kosten: float) -> dict:
    """Ergebnis je Kauf nach Kosten und gegen den Markt in denselben Tagen. Käufe desselben Halbjahrs zählen für den t-Wert als ein Fall."""
    index = np.cumprod(1 + markt)
    zeilen = []
    for trades in alle.values():
        for g in gruppen(trades):
            w = sum(x[4] for x in g)
            netto = sum(x[4] * (x[3] / x[1] * (1 - kosten) / (1 + kosten) - 1) for x in g) / w
            vergleich = sum(x[4] * (index[x[2]] / index[x[0]] - 1) for x in g) / w
            zeilen.append((tage[g[0][0]].year * 2 + (tage[g[0][0]].month > 6), netto, netto - vergleich, max(x[2] for x in g) - g[0][0]))
    if not zeilen:
        return {"trades": 0}
    d = pd.DataFrame(zeilen, columns=["halbjahr", "netto", "vorsprung", "tage"])
    summe = (d["vorsprung"] - d["vorsprung"].mean()).groupby(d["halbjahr"]).sum()
    fehler = float((summe ** 2).sum() ** 0.5 / len(d))
    return {"trades": len(d), "gewinner": float((d["netto"] > 0).mean()), "netto": float(d["netto"].mean()), "vorsprung": float(d["vorsprung"].mean()),
            "vorsprung_t": float(d["vorsprung"].mean() / fehler) if fehler else 0.0, "tage": float(d["tage"].median()),
            "gewinn_zu_verlust": float(d.loc[d["netto"] > 0, "netto"].mean() / -d.loc[d["netto"] <= 0, "netto"].mean())}


def urteil(e: dict) -> str:
    if e["alpha"] > 0 and min(e["haelften"]) > 0:
        return "belegt" if e["t"] >= 3 else "Kandidat" if e["t"] >= 2 else "nein"
    return "nein"


def verlauf(tag: np.ndarray) -> tuple[float, float]:
    """(Rendite pro Jahr, größter Rückgang)."""
    s = np.cumprod(1 + tag)
    return s[-1] ** (252 / len(s)) - 1, float((s / np.maximum.accumulate(np.r_[1.0, s])[1:]).min() - 1)


def tabelle(zeilen: list[dict]) -> str:
    p, z = md.pct, md.num
    out = ["| Regel | Käufe | Gewinner | Gewinn zu Verlust | netto je Kauf | gegen den Markt (t) | Tage | Alpha pro Jahr | t | Hälften | nach Veröffentlichung (t) | Beta | "
           "Depot mit 20 Plätzen | größter Rückgang | Urteil |", "| --- |" + " --- |" * 14]
    for e in sorted(zeilen, key=lambda e: -e["t"]):
        j = e.get("je_trade") or {}
        danach = f"{p(e['danach'][0])} ({z(e['danach'][1])})" if "danach" in e else "alles danach"
        kauf = (f"{j['trades']} | {z(j['gewinner'] * 100, 0)} % | {z(j['gewinn_zu_verlust'], 1)} : 1 | {p(j['netto'], 2)} | {p(j['vorsprung'], 2)} ({z(j['vorsprung_t'])}) | {z(j['tage'], 0)}"
                if j.get("trades") else f"{e.get('kaeufe', 0)} | | | | | ")
        out.append(f"| {e['name']} | {kauf} | {p(e['alpha'])} | {z(e['t'])} | {p(e['haelften'][0])} und {p(e['haelften'][1])} | {danach} | {z(e['beta'])} | "
                   f"{p(e['depot'][0]) if 'depot' in e else ''} | {p(e['depot'][1]) if 'depot' in e else ''} | {urteil(e)} |")
    return "\n".join(out)


def zins_je_tag(datei: Path, tage: pd.DatetimeIndex) -> np.ndarray:
    d = pd.read_csv(datei, index_col="date", parse_dates=["date"])["close"]
    return (d[~d.index.duplicated()].reindex(tage, method="ffill").fillna(0) / 100 / 252).to_numpy()


def regeln_pruefen(wide: dict, mitglied: np.ndarray, spy: pd.Series, zins: np.ndarray, namen, kosten: float = KOSTEN, kerne: int = KERNE) -> tuple[list[dict], dict]:
    tage = wide["close"].index
    erster = int(np.searchsorted(tage, pd.Timestamp(AB)))
    papiere = aktien(wide, mitglied, spy.to_numpy(), tage)
    handel = handeln(papiere, [n for n in namen if n not in DEPOTS], kerne)
    rend = wide["close"].pct_change(fill_method=None).to_numpy()
    gestern = np.vstack([np.zeros((1, mitglied.shape[1]), bool), mitglied[:-1]])
    markt = np.nan_to_num(np.nanmean(np.where(gestern, rend, np.nan)[1:], axis=1), nan=0.0)
    markt = np.r_[0.0, markt]
    close, staerke = wide["close"].ffill().to_numpy(), raenge(wide["close"], mitglied)[0]
    zeilen = []
    for name in namen:
        if name in DEPOTS:
            tag, anteil, kaeufe = (clenow(wide, mitglied, marktlage(spy.to_numpy())[0], tage, kosten, erster) if name == "clenow" else
                                   hoch52(wide, mitglied, tage, kosten, erster))
            ueber = tag - anteil * zins
            e = {"kaeufe": kaeufe, "depot": verlauf((tag + (1 - anteil) * zins)[erster:]), "investiert": float(anteil[erster:].mean())}
        else:
            summe, anteil = np.zeros(len(tage)), np.zeros(len(tage))
            for j, trades in handel[name].items():
                i, a = papiere[j]
                ort = np.full(len(tage), -1)
                ort[i] = np.arange(len(i))
                s, w = tagesrenditen([(ort[t[0]], t[1], ort[t[2]], t[3], t[4]) for t in trades], a.c, kosten)
                summe[i], anteil[i] = summe[i] + s, anteil[i] + w
            ueber = ueberrendite(summe, anteil, zins, PLAETZE)
            stand = kleines_depot(handel[name], close, staerke, zins, kosten, erster)
            e = {"je_trade": je_trade(handel[name], markt, tage, kosten), "depot": verlauf(np.diff(np.r_[1.0, stand]) / np.r_[1.0, stand[:-1]]),
                 "investiert": float((anteil / np.maximum(anteil, PLAETZE))[erster:].mean())}
        zeilen.append({"name": name, **auswerten(ueber[erster:], (markt - zins)[erster:], tage[erster:], SEIT.get(name, 0)), **e})
    r_spy = spy.pct_change().fillna(0).to_numpy()
    return zeilen, {"alle Aktien gleich gewichtet": verlauf(markt[erster:]), "SPY": verlauf(r_spy[erster:])}


# ---------- Aufrufe ----------

def lies(datei: Path, tage: pd.DatetimeIndex | None = None) -> pd.DataFrame:
    d = pd.read_csv(datei, index_col="date", parse_dates=["date"])
    d = d[~d.index.duplicated(keep="last")]
    q = d["adj"] / d["close"]
    d = pd.DataFrame({k: d[k] * q for k in ("open", "high", "low", "close")} | {"volume": d["volume"]})
    return d if tage is None else d.reindex(tage)


def breit(frames: dict[str, pd.DataFrame], tage: pd.DatetimeIndex) -> dict[str, pd.DataFrame]:
    wide = {k: pd.DataFrame({s: d[k] for s, d in frames.items()}).reindex(tage).astype(float) for k in ("open", "high", "low", "close", "volume")}
    # Höchstens drei fehlende Tage füllen, auch am Ende: Ob eine Aktie dort aufhört, weiß am selben Tag niemand
    return {k: v.ffill(limit=3) for k, v in wide.items()}


def grenzen(e: dict) -> str:
    return "\n".join(f"- {k}: {md.pct(v[0])} pro Jahr, größter Rückgang {md.pct(v[1])}" for k, v in e.items())


def main_aktien(folder: Path) -> str:
    wide, adj = md.read_prices(folder)
    wide, adj = {k: v.loc[:BIS] for k, v in wide.items()}, adj.loc[:BIS]
    fehler = md.clean(wide)
    tage = wide["close"].index
    mitglied, _ = md.member_table(json.loads((folder / "mitglieder.json").read_text()), tage, list(wide["close"].columns))
    gut = md.trusted(mitglied, wide["close"]).to_numpy()
    zins = zins_je_tag(folder / "trader" / "fonds" / "%5EIRX.csv.gz", tage)
    zeilen, vergleich = regeln_pruefen(wide, gut, adj["SPY"], zins, [*r.AKTIEN, *DEPOTS])
    return (f"## Regeln auf Aktien des S&P 500, {tage[tage >= AB][0]:%d.%m.%Y} bis {tage[-1]:%d.%m.%Y}\n\n{int(gut.any(axis=0).sum())} Aktien, {fehler} Datenfehler "
            f"entfernt, Kosten {md.pct(KOSTEN, 2)} je Kauf und je Verkauf.\n\n{tabelle(zeilen)}\n\n{grenzen(vergleich)}\n")


def main_neu(folder: Path, namen: list[str]) -> str:
    spy = lies(folder / "kurse" / "SPY.csv.gz").loc[:BIS, "close"]
    frames = {urllib.parse.unquote(p.name[:-7]): lies(p).loc[:BIS] for p in sorted((folder / "kurse-neu").glob("*.csv.gz"))}
    wide = breit({s: d for s, d in frames.items() if s != "SPY"}, spy.index)
    fehler = md.clean(wide)
    dabei = wide["close"].notna().to_numpy()
    zins = zins_je_tag(folder / "trader" / "fonds" / "%5EIRX.csv.gz", spy.index)
    zeilen, vergleich = regeln_pruefen(wide, dabei, spy, zins, namen)
    return (f"## Wiederholung auf {dabei.shape[1]} anderen Firmen, bis {spy.index[-1]:%d.%m.%Y}\n\n{fehler} Datenfehler entfernt, Kosten {md.pct(KOSTEN, 2)} je Kauf "
            f"und je Verkauf.\n\n{tabelle(zeilen)}\n\n{grenzen(vergleich)}\n")


def indexfonds(frames: dict[str, pd.DataFrame], tage: pd.DatetimeIndex, zins: np.ndarray, kosten: float, ab: str = "2010-01-01") -> list[dict]:
    """Jeder Fonds hat einen festen gleichen Anteil und liegt ohne Signal in Geld. Vergleich: alle Fonds der Gruppe gleich gewichtet."""
    wide = breit(frames, tage)
    dabei = wide["close"].notna().to_numpy()
    papiere = aktien(wide, dabei, wide["close"].iloc[:, 0].ffill().to_numpy(), tage, ab="1900-01-01")
    handel, erster = handeln(papiere, r.FONDS, 1), int(np.searchsorted(tage, pd.Timestamp(ab)))
    rend = wide["close"].pct_change(fill_method=None).to_numpy()
    markt = np.nan_to_num(np.nanmean(np.where(np.isfinite(rend).any(axis=1)[:, None], rend, 0.0), axis=1))
    zeilen = []
    for name in r.FONDS:
        summe, anteil = np.zeros(len(tage)), np.zeros(len(tage))
        for j, trades in handel[name].items():
            i, a = papiere[j]
            ort = np.full(len(tage), -1)
            ort[i] = np.arange(len(i))
            s, w = tagesrenditen([(ort[t[0]], t[1], ort[t[2]], t[3], t[4]) for t in trades], a.c, kosten)
            summe[i], anteil[i] = summe[i] + s, anteil[i] + w
        da = np.maximum(dabei.sum(axis=1), 1)
        ueber = (summe - anteil * zins) / da
        spaet = {j: [t for t in x if t[0] >= erster] for j, x in handel[name].items()}
        zeilen.append({"name": name, **auswerten(ueber[erster:], (markt - zins)[erster:], tage[erster:], 0, "2017-01-01"),
                       "je_trade": je_trade(spaet, markt, tage, kosten), "depot": verlauf((ueber + zins)[erster:]), "investiert": float((anteil / da)[erster:].mean())})
    return zeilen + [{"name": "alle halten", "markt": verlauf(markt[erster:])}]


def main_indexfonds(folder: Path) -> str:
    fonds = folder / "trader" / "fonds"
    out = []
    tage = lies(fonds / "SPY.csv.gz").loc[:BIS].index
    zins = zins_je_tag(fonds / "%5EIRX.csv.gz", tage)
    for titel, namen in (("US-Indizes, entscheidet", US), ("US-Branchen", BRANCHEN), ("Länder", LAENDER)):
        frames = {s: lies(fonds / f"{s}.csv.gz", tage) for s in namen}
        for kosten in (KOSTEN_FONDS, KOSTEN) if namen is US else (KOSTEN_FONDS,):
            *zeilen, markt = indexfonds(frames, tage, zins, kosten)
            out.append(f"### {titel}, 2010 bis 2023, Kosten {md.pct(kosten, 2)} je Kauf und je Verkauf\n\n{tabelle(zeilen)}\n\n{grenzen({markt['name']: markt['markt']})}\n")
    return "## Kurzfristige Regeln auf Indexfonds\n\n„Depot“ ist hier jeder Fonds mit festem gleichem Anteil.\n\n" + "\n".join(out)


def wochen_alpha(x: pd.Series, s: pd.Series, zins: pd.Series) -> tuple[float, float, float]:
    """Alpha pro Jahr aus Wochenrenditen: Manche Fonds schließen in Europa, Tagesrenditen passen dann nicht zum S&P 500."""
    d = pd.DataFrame({"x": np.log1p(x), "s": np.log1p(s), "z": zins}).dropna().resample("W-FRI").sum(min_count=1).dropna()
    a, t, beta = md.alpha((np.expm1(d["x"]) - d["z"]).to_numpy(), (np.expm1(d["s"]) - d["z"]).to_numpy(), lag=8)
    return a * 52 / 252, t, beta


FONDS_BIS = "2026-11-30"  # für Dezember 2026 fehlten bei Yahoo am 29.12. noch Ausschüttungen, sie sähen wie Verluste aus


def main_fonds(folder: Path) -> str:
    """Alle Fonds der Liste, ab ihrem ersten Tag bis FONDS_BIS, gegen den SPY mit Ausschüttungen."""
    liste = json.loads((HERE / "fonds.json").read_text())
    ordner = folder / "trader" / "fonds"
    spy = lies(ordner / "SPY.csv.gz")["close"].loc[:FONDS_BIS].pct_change()
    zins = pd.Series(zins_je_tag(ordner / "%5EIRX.csv.gz", spy.index), spy.index)
    p, z, zeilen, reihen, fehlt = md.pct, md.num, [], {}, []
    for f in liste:
        datei = ordner / f"{urllib.parse.quote(f['kuerzel'])}.csv.gz"
        k = lies(datei)["close"] if datei.exists() else pd.Series(dtype=float)
        k = k[k.index.isin(spy.index)]
        if len(k) < 250:
            fehlt.append(f["kuerzel"])
            continue
        x = reihen[f["kuerzel"]] = k.pct_change().iloc[1:]
        s = (1 + spy.fillna(0)).cumprod().reindex(k.index).pct_change().iloc[1:]
        a, t, beta = wochen_alpha(x, s, zins)
        (rf, df), (rs, ds) = verlauf(x.to_numpy()), verlauf(s.to_numpy())
        zeilen.append((f["gruppe"], rf - rs, f"| {f['strategie']} | {f['name']} ({f['kuerzel']}) | {k.index[0]:%m/%Y} | {p(rf)} | {p(rs)} | {p(rf - rs)} | "
                                             f"{p(a)} ({z(t)}) | {z(beta)} | {p(df)} | {p(ds)} |"))
    kopf = ("| Strategie | Fonds | seit | pro Jahr | S&P 500 im selben Zeitraum | Unterschied | Alpha (t) | Beta | größter Rückgang | S&P 500 |\n| --- |" + " --- |" * 9)
    out = [f"## Fonds mit echtem Geld, bis {spy.index[-1]:%d.%m.%Y}\n\n{sum(x[1] > 0 for x in zeilen)} von {len(zeilen)} schlugen den S&P 500 seit ihrem ersten Tag."]
    for g in dict.fromkeys(x[0] for x in zeilen):
        korb = pd.DataFrame({f["kuerzel"]: reihen[f["kuerzel"]] for f in liste if f["gruppe"] == g and f["kuerzel"] in reihen}).loc["2005":].mean(axis=1).dropna()
        gleich = spy.reindex(korb.index).fillna(0)
        a, t, beta = wochen_alpha(korb, gleich, zins)
        out.append(f"### {g}\n\n{kopf}\n" + "\n".join(x[2] for x in sorted(zeilen, key=lambda x: -x[1]) if x[0] == g)
                   + f"\n\nAlle zusammen, gleich gewichtet, seit {korb.index[0]:%m/%Y}: {p(verlauf(korb.to_numpy())[0])} pro Jahr, S&P 500 "
                     f"{p(verlauf(gleich.to_numpy())[0])}, Alpha {p(a)} (t = {z(t)}), Beta {z(beta)}.")
    return "\n\n".join(out) + (f"\n\nOhne brauchbare Kurse: {', '.join(fehlt)}\n" if fehlt else "\n")


def main() -> None:
    was, folder, *rest = sys.argv[1:]
    ziel = Path(rest.pop()) if rest and rest[-1].endswith(".md") else None
    folder, start = Path(folder).expanduser(), time.time()
    text = {"aktien": main_aktien, "indexfonds": main_indexfonds, "fonds": main_fonds}[was](folder) if was != "neu" else main_neu(folder, rest)
    text += f"\nLaufzeit {time.time() - start:.0f} Sekunden.\n"
    print(text)
    if ziel:
        ziel.write_text(text)


if __name__ == "__main__":
    main()
