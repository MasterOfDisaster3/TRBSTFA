"""Kauft nach, was bekannte Investoren im Quartalsbericht (Formular 13F) melden. Prüfplan: README.md, Nachtrag 2.

    python nachkaufen.py ORDNER [ERGEBNIS.md]          bis Ende 2023

ORDNER/trader/13f enthält quelle/holdings.csv (Hugging Face, eagle0504/sec-13f-holdings, CC0), kuerzel.csv (cusip, kuerzel_empfohlen, ort) und kurse/.
Schreibt Ergebnisse, keine Kurse.
"""

from __future__ import annotations

import sys
import urllib.parse
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import modell as md  # noqa: E402
import trader as tr  # noqa: E402

AB, BIS, MITTE = "2013-08-01", "2023-12-31", "2019-01-01"
# Wählen selbst einzelne Aktien aus und waren 2013 schon berühmt. Nur sie entscheiden.
AUSWAEHLER = ("berkshire", "greenlight", "lone", "paulson", "pershing", "third")
ZEHN, NEU_GEWICHT, NEU_TAGE = 10, 0.02, 252


def lies_meldungen(datei: Path, kuerzel: pd.DataFrame) -> pd.DataFrame:
    """Eine Zeile je Verwalter, Quartal und Wertpapier: nur Aktien, keine Optionen, keine verkauften Positionen."""
    d = pd.read_csv(datei, dtype={"cusip": str, "put_call": str}, parse_dates=["period", "filed"], low_memory=False)
    d = d[d["filed"] == d.groupby(["fund_slug", "period"])["filed"].transform("min")]  # Berichtigungen kennt am ersten Meldetag niemand
    gesamt = d[d["value_usd"] > 0].groupby(["fund_slug", "period"])["value_usd"].sum()
    d = d[d["put_call"].isna() & (d["shares"] > 0) & (d["value_usd"] > 0) & d["share_type"].fillna("SH").eq("SH")]
    d = d.groupby(["fund_slug", "period", "filed", "cusip"], as_index=False).agg(value_usd=("value_usd", "sum"), issuer=("issuer", "first"))
    d["gewicht"] = d["value_usd"] / gesamt.reindex(pd.MultiIndex.from_frame(d[["fund_slug", "period"]])).to_numpy()
    k = kuerzel.dropna(subset=["kuerzel_empfohlen"]).drop_duplicates("cusip").set_index("cusip")["kuerzel_empfohlen"]
    d["kuerzel"] = d["cusip"].map(k)
    return d


def berichte(d: pd.DataFrame) -> dict[str, list[tuple[pd.Timestamp, pd.DataFrame, set]]]:
    """Je Verwalter (Meldetag, Positionen, Firmen im Quartal davor) nach Meldetag. Kommt ein älteres Quartal später nach, zählt es nicht mehr.
    Verglichen wird mit dem jüngsten früheren Quartal, das am Meldetag schon eingereicht war."""
    out = {}
    for name, g in d.groupby("fund_slug"):
        quartale = {p: x for p, x in g.groupby("period")}
        liste, neuestes = [], pd.Timestamp.min
        for p, x in sorted(quartale.items(), key=lambda q: (q[1]["filed"].iloc[0], q[0])):
            if p > neuestes:
                gemeldet = x["filed"].iloc[0]
                bekannt = [q for q, y in quartale.items() if q < p and y["filed"].iloc[0] <= gemeldet]
                davor = quartale[max(bekannt)] if bekannt else None
                liste.append((gemeldet, x.sort_values("value_usd", ascending=False),
                              None if davor is None else set(davor["cusip"]) | set(davor["kuerzel"].dropna())))
                neuestes = p
        out[name] = liste
    return out


def tag_danach(tage: pd.DatetimeIndex, gemeldet: pd.Timestamp) -> int:
    """Erster Handelstag nach dem Meldetag. Gekauft wird dort zum Schluss."""
    return int(np.searchsorted(tage, gemeldet, side="right"))


def depot(plan: dict[int, np.ndarray], rend: np.ndarray, zins: np.ndarray, kosten: float = tr.KOSTEN) -> tuple[np.ndarray, np.ndarray]:
    """(Rendite über dem Geldzins nach Kosten, investierter Anteil) je Tag. Zwischen zwei Meldungen bleibt das Depot liegen."""
    w, ueber, anteil = np.zeros(rend.shape[1]), np.zeros(len(rend)), np.zeros(len(rend))
    for d in range(len(rend)):
        tag = float(w @ rend[d]) + (1 - w.sum()) * zins[d] if w.any() else zins[d]
        w = w * (1 + rend[d]) / (1 + tag)
        if d in plan:
            tag = (1 + tag) * (1 - np.abs(plan[d] - w).sum() * kosten) - 1
            w = plan[d].copy()
        ueber[d], anteil[d] = tag - zins[d], w.sum()
    return ueber, anteil


def plaene(liste: list, tage: pd.DatetimeIndex, spalte: dict[str, int], lebt: np.ndarray, anzahl: int, ersatz: int | None = None) -> tuple[dict, list]:
    """Zieldepot je Kauftag aus den größten Positionen, gleich gewichtet. Ohne Kurs: auf die übrigen verteilt oder durch `ersatz` ersetzt."""
    plan, deckung = {}, []
    for gemeldet, x, _ in liste:
        t = tag_danach(tage, gemeldet)
        if t >= len(tage):
            continue
        w, oben = np.zeros(len(spalte)), x.head(anzahl)
        da = [spalte[k] for k in oben["kuerzel"] if k in spalte and lebt[t, spalte[k]]]
        deckung.append(len(da) / len(oben))
        for j in da:
            w[j] += 1 / len(oben) if ersatz is not None else 1 / len(da)
        if ersatz is not None:
            w[ersatz] += 1 - len(da) / len(oben)
        plan[t] = w
    return plan, deckung


def neue_kaeufe(liste: list, tage: pd.DatetimeIndex, spalte: dict[str, int], lebt: np.ndarray, ersatz: int | None = None) -> tuple[list, int]:
    """(Kauftag, Aktie) je neuer Position ab 2 % des Depots. Neue Nummern alter Firmen zählen nicht als Kauf."""
    out, fehlt = [], 0
    for gemeldet, x, davor in liste:
        if davor is None:
            continue
        t = tag_danach(tage, gemeldet)
        neu = x[(x["gewicht"] >= NEU_GEWICHT) & ~x["cusip"].isin(davor) & ~x["kuerzel"].isin(davor)]
        for k in neu["kuerzel"]:
            if t < len(tage) and k in spalte and lebt[t, spalte[k]]:
                out.append((t, spalte[k]))
            elif t < len(tage):
                fehlt += 1
                if ersatz is not None:
                    out.append((t, ersatz))
    return out, fehlt


def verkaufstag(close: np.ndarray, t: int, j: int) -> int:
    """Nach einem Jahr, oder am ersten Tag ohne Kurs zum letzten bekannten. Ob der Kurs je wiederkommt, weiß man dann nicht."""
    ende = min(t + NEU_TAGE, len(close) - 1)
    ohne = np.flatnonzero(~np.isfinite(close[t + 1:ende + 1, j]))
    return t + 1 + int(ohne[0]) if len(ohne) else ende


def kaufdepot(kaeufe: list, close: np.ndarray, zins: np.ndarray, kosten: float = tr.KOSTEN) -> tuple[np.ndarray, np.ndarray]:
    summe, anteil = np.zeros(len(close)), np.zeros(len(close))
    for t, j in kaeufe:
        ende = verkaufstag(close, t, j)
        if ende <= t:
            continue
        c = pd.Series(close[:, j]).ffill().to_numpy()
        s, w = tr.tagesrenditen([(t, c[t], ende, c[ende], 1.0)], c, kosten)
        summe, anteil = summe + np.nan_to_num(s), anteil + w
    return tr.ueberrendite(summe, anteil, zins, tr.PLAETZE), anteil / np.maximum(anteil, tr.PLAETZE)


def auswerten(name: str, ueber: np.ndarray, markt: np.ndarray, zins: np.ndarray, tage: pd.DatetimeIndex, erster: int, **mehr) -> dict:
    a = slice(erster, None)
    return {"name": name, **tr.auswerten(ueber[a], (markt - zins)[a], tage[a], 0, MITTE), "depot": tr.verlauf((ueber + zins)[a]), "spy": tr.verlauf(markt[a]), **mehr}


def zusammenlegen(reihen: dict[str, pd.Series], tage: pd.DatetimeIndex) -> pd.DataFrame:
    return pd.DataFrame(reihen).reindex(tage).ffill(limit=3)


def rechnen(d: pd.DataFrame, close: pd.DataFrame, spy: pd.Series, zins: np.ndarray, auswaehler=AUSWAEHLER) -> tuple[list[dict], list[dict]]:
    """(entscheidend, zur Ansicht). close: bereinigte Schlusskurse je Kürzel, SPY ist eine Spalte davon."""
    tage, spalte = close.index, {s: j for j, s in enumerate(close.columns)}
    c, lebt = close.to_numpy(), close.notna().to_numpy()
    voll = close.ffill().to_numpy()
    rend = np.where(lebt, np.nan_to_num(close.ffill().pct_change().to_numpy()), zins[:, None])  # nach dem letzten Kurs liegt der Erlös als Geld
    markt, alle = spy.pct_change().fillna(0).to_numpy(), berichte(d)
    vorn = [n for n in alle if n.startswith(tuple(auswaehler))]
    assert len(vorn) == len(auswaehler), (vorn, list(alle))
    ersatz = spalte["SPY"]
    haupt, ansicht = [], []
    for e in (None, ersatz):
        gruppe = []
        for titel, anzahl in (("die zehn größten Positionen", ZEHN), ("nur die größte Position", 1)):
            ueber, deckung, start = [], [], []
            for n in vorn:
                plan, quote = plaene(alle[n], tage, spalte, lebt, anzahl, e)
                start.append(min(plan))
                ueber.append(depot(plan, rend, zins)[0])
                deckung += quote
            gruppe.append(auswerten(titel, np.mean(ueber, axis=0), markt, zins, tage, max(start), deckung=float(np.mean(deckung))))
        kaeufe, fehlt = [], 0
        for n in vorn:
            k, f = neue_kaeufe(alle[n], tage, spalte, lebt, e)
            kaeufe, fehlt = kaeufe + k, fehlt + f
        anzahl = len(kaeufe) - (fehlt if e is not None else 0)
        ueber, _ = kaufdepot(kaeufe, c, zins)
        index = np.cumprod(1 + markt)
        je = [voll[verkaufstag(c, t, j), j] / voll[t, j] - index[b] / index[t] for t, j in kaeufe if (b := min(t + NEU_TAGE, len(c) - 1)) > t]
        gruppe.append(auswerten("neue Käufe ab 2 % des Depots, ein Jahr gehalten", ueber, markt, zins, tage, min(t for t, _ in kaeufe), kaeufe=anzahl,
                                deckung=anzahl / (anzahl + fehlt), je_kauf=float(np.mean(je)), besser=float(np.mean(np.array(je) > 0))))
        (haupt if e is None else ansicht).extend(gruppe if e is None else [{**g, "name": f"{g['name']}, Lücken durch SPY ersetzt"} for g in gruppe])
    for n in alle:
        plan, quote = plaene(alle[n], tage, spalte, lebt, ZEHN)
        ueber, _ = depot(plan, rend, zins)
        ansicht.append(auswerten(f"zehn größte von {n}", ueber, markt, zins, tage, min(plan), deckung=float(np.mean(quote))))
    return haupt, ansicht


def tabelle(zeilen: list[dict], entscheidet: bool) -> str:
    p, z = md.pct, md.num
    kopf = "| Nachgekauft | mit Kursen | pro Jahr | S&P 500 | Alpha (t) | bis und ab 2019 | Beta | größter Rückgang | S&P 500 | " + ("Urteil |" if entscheidet else "")
    out = [kopf, "| --- |" + " --- |" * (9 if entscheidet else 8)]
    for e in zeilen:
        name = e["name"] + (f" ({e['kaeufe']} Käufe, je Kauf {p(e['je_kauf'])} gegen den S&P 500, {z(e['besser'] * 100, 0)} % besser)" if "kaeufe" in e else "")
        out.append(f"| {name} | {z(e['deckung'] * 100, 0)} % | {p(e['depot'][0])} | {p(e['spy'][0])} | {p(e['alpha'])} ({z(e['t'])}) | {p(e['haelften'][0])} und "
                   f"{p(e['haelften'][1])} | {z(e['beta'])} | {p(e['depot'][1])} | {p(e['spy'][1])} | " + (f"{tr.urteil(e)} |" if entscheidet else ""))
    return "\n".join(out)


def main() -> None:
    folder = Path(sys.argv[1]).expanduser()
    quelle, fonds = folder / "trader" / "13f", folder / "trader" / "fonds"
    k = pd.read_csv(quelle / "kuerzel.csv", dtype=str)
    d = lies_meldungen(quelle / "quelle" / "holdings.csv", k)
    spy = tr.lies(fonds / "SPY.csv.gz").loc[AB:BIS, "close"]
    reihen = {"SPY": spy}
    for s in sorted(set(d["kuerzel"].dropna()) - {"SPY"}):
        datei = next((o / f"{urllib.parse.quote(s, safe='')}.csv.gz" for o in (folder / "kurse", folder / "kurse-neu", quelle / "kurse", fonds)
                      if (o / f"{urllib.parse.quote(s, safe='')}.csv.gz").exists()), None)
        if datei is not None:
            reihen[s] = tr.lies(datei).loc[AB:BIS, "close"]
    close = zusammenlegen(reihen, spy.index)
    haupt, ansicht = rechnen(d, close, spy, tr.zins_je_tag(fonds / "%5EIRX.csv.gz", spy.index))
    text = (f"## Käufe bekannter Investoren nachkaufen, bis {spy.index[-1]:%d.%m.%Y}\n\n{len(reihen)} Aktien mit Kursen, Kosten {md.pct(tr.KOSTEN, 2)} je Kauf und je Verkauf.\n\n"
            f"### Entscheidet\n\n{tabelle(haupt, True)}\n\n### Nur zur Ansicht\n\n{tabelle(ansicht, False)}\n")
    print(text)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text)


if __name__ == "__main__":
    main()
