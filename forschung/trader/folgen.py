"""Folgt den US-Verwaltern, die zuletzt am besten waren, statt den berühmten. Prüfplan: README.md, Nachtrag 3.

    python folgen.py ORDNER [ERGEBNIS.md]          bis Ende 2023

ORDNER/trader/13f-alle enthält, was meldungen_bauen.py aus allen Quartalsmeldungen macht:
preise.csv.gz (cusip, period, preis, stueck, streuung, gemeinsame) und positionen.csv.gz (cik, period, cusip, rang, positionen).
Alle Renditen kommen aus den Meldungen selbst, deshalb fehlen auch Firmen nicht, die es nicht mehr gibt. Schreibt Ergebnisse, keine Kurse.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import modell as md  # noqa: E402
import trader as tr  # noqa: E402

SEIT, BIS, SPY = "2013-06-30", "2023-12-31", "78462F103"  # vorher meldeten nur einzelne Verwalter in dieser Form
KOSTEN = tr.KOSTEN
OBEN, RUECKBLICK, BESTE = 10, 8, 20      # Positionen je Verwalter, Quartale für die Wertung, Verwalter im Depot
KORB, HALTER, WICHTIG = 50, 10, 5        # Aktien im Korb, Mindestzahl an Haltern, „wichtig“: unter den ersten fünf
GLAUBWUERDIG = 20                        # so viele gemeinsame Halter braucht ein Sprung über +200 % oder unter -60 %
GANZE = np.arange(2, 101)
SPLITS = np.unique(np.r_[GANZE, 1 / GANZE, 1.25, 4 / 3, 1.5, 2.5])


class Daten:
    """Tafeln Quartal mal Aktie. Zeile q: Stand am Ende des Quartals q. rend[q]: Rendite vom Ende von q-1 bis zum Ende von q."""

    def __init__(self, preise: pd.DataFrame, positionen: pd.DataFrame, bis: str | None = BIS):
        preise, positionen = preise[preise["period"] >= SEIT], positionen[positionen["period"] >= SEIT]
        if bis:
            preise, positionen = preise[preise["period"] <= bis], positionen[positionen["period"] <= bis]
        self.quartale = pd.DatetimeIndex(sorted(preise["period"].unique()))
        self.aktien = pd.Index(sorted(preise["cusip"].unique()))
        self.verwalter = pd.Index(sorted(positionen["cik"].unique()))
        form = (len(self.quartale), len(self.aktien))
        q, j = self.quartale.get_indexer(preise["period"]), self.aktien.get_indexer(preise["cusip"])
        preis, stueck, streuung, gemeinsame = np.full(form, np.nan), np.full(form, np.nan), np.full(form, np.nan), np.zeros(form)
        preis[q, j], stueck[q, j], streuung[q, j], gemeinsame[q, j] = preise["preis"], preise["stueck"], preise["streuung"], preise["gemeinsame"]
        self.preis, self.rend = preis, renditen(preis, stueck, streuung, gemeinsame)
        self.markt = self.rend[:, self.aktien.get_loc(SPY)]
        p = positionen[positionen["cusip"].isin(self.aktien)]
        self.pos = pd.DataFrame({"q": self.quartale.get_indexer(p["period"]), "m": self.verwalter.get_indexer(p["cik"]), "j": self.aktien.get_indexer(p["cusip"]),
                                 "rang": p["rang"].to_numpy()})


def renditen(preis: np.ndarray, stueck: np.ndarray, streuung: np.ndarray, gemeinsame: np.ndarray) -> np.ndarray:
    """stueck: Um welchen Faktor hat sich die Stückzahl je Halter im Median verändert. Ein Split ist es nur nahe einem runden Faktor, bei fast allen
    Haltern zugleich und gegenläufig zum Preis. Sonst haben die Halter bloß gekauft. Unglaubwürdige Sprünge mit wenigen gemeinsamen Haltern bleiben leer."""
    out = np.full(preis.shape, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        roh = preis[1:] / preis[:-1]
        x = np.nan_to_num(stueck[1:], nan=1.0)
        hoch = np.clip(np.searchsorted(SPLITS, x), 1, len(SPLITS) - 1)
        rund = np.where(np.abs(x / SPLITS[hoch - 1] - 1) < np.abs(x / SPLITS[hoch] - 1), SPLITS[hoch - 1], SPLITS[hoch])
        split = (gemeinsame[1:] >= 5) & (np.abs(stueck[1:] / rund - 1) <= 0.03) & (streuung[1:] < 1.6)
        geteilt = np.where(split & (np.abs(np.log(roh * rund)) < np.abs(np.log(roh))), roh * rund, roh) - 1
        geteilt[((geteilt < -0.6) | (geteilt > 2)) & (gemeinsame[1:] < GLAUBWUERDIG)] = np.nan
    out[1:] = geteilt
    return out


def kopien(d: Daten) -> tuple[np.ndarray, dict]:
    """Rendite je Quartal und Verwalter, wenn man seine zehn größten Positionen gleich gewichtet nachkauft. Der Stand vom Ende des Quartals q ist erst
    im Quartal danach gemeldet, gekauft wird am Ende von q+1 und bis zum Ende von q+2 gehalten. Verschwundene Aktien zählen wie der Markt."""
    oben = d.pos[d.pos["rang"] <= OBEN]
    listen = {k: g.to_numpy() for k, g in oben.groupby(["q", "m"])["j"]}
    out = np.full((len(d.quartale), len(d.verwalter)), np.nan)
    for (q, m), j in listen.items():
        if q + 2 < len(d.quartale):
            r = d.rend[q + 2, j]
            out[q + 2, m] = np.where(np.isfinite(r), r, d.markt[q + 2]).mean()
    return out, listen


def wertung(kopie: np.ndarray, markt: np.ndarray, t: int) -> np.ndarray:
    """t-Wert des Vorsprungs vor dem S&P 500 in den letzten acht Quartalen bis t. Wer nicht alle hat, bekommt keine Wertung."""
    x = kopie[t - RUECKBLICK + 1:t + 1] - markt[t - RUECKBLICK + 1:t + 1, None]
    with np.errstate(invalid="ignore", divide="ignore"):
        return x.mean(axis=0) / x.std(axis=0, ddof=1) * RUECKBLICK ** 0.5


def quartalsdepot(ziele: dict[int, np.ndarray], d: Daten, kosten: float = KOSTEN) -> tuple[pd.Series, float, float]:
    """(Rendite je Quartal nach Kosten, Umschlag je Quartal, Anteil ohne Kurs). ziele[t]: Gewichte, gekauft am Ende von t, gehalten bis t+1."""
    w, out, umschlag, leer = np.zeros(len(d.aktien)), {}, [], []
    for t, neu in sorted(ziele.items()):
        if t + 1 >= len(d.quartale):
            break
        handel = np.abs(neu - w).sum()
        r = d.rend[t + 1]
        leer.append(neu[~np.isfinite(r)].sum())
        r = np.where(np.isfinite(r), r, d.markt[t + 1])
        out[d.quartale[t + 1]] = (1 - handel * kosten) * (1 + neu @ r) - 1
        w = neu * (1 + r) / (1 + neu @ r)
        umschlag.append(handel / 2)
    return pd.Series(out), float(np.mean(umschlag)), float(np.mean(leer))


def folge_besten(d: Daten) -> tuple[dict, dict, pd.DataFrame, pd.Series]:
    """(Ziele aus den 20 besten Verwaltern, Ziele aus allen mit Wertung, Fünftel, ihr Durchschnitt). Fünftel: Vorsprung des nächsten Quartals je Gruppe."""
    kopie, listen = kopien(d)
    beste, alle, fuenftel = {}, {}, {}
    for t in range(RUECKBLICK + 1, len(d.quartale)):
        s = wertung(kopie, d.markt, t)
        s[[m for m in range(len(s)) if (t - 1, m) not in listen]] = np.nan  # nur wer zuletzt noch gemeldet hat
        dabei = np.flatnonzero(np.isfinite(s))
        if len(dabei) < 5 * BESTE:
            continue
        folge = dabei[np.argsort(-s[dabei], kind="stable")]
        for ziel, gruppe in ((beste, folge[:BESTE]), (alle, folge)):
            w = np.zeros(len(d.aktien))
            for m in gruppe:
                j = listen[t - 1, m]
                w[j] += 1 / len(j) / len(gruppe)
            ziel[t] = w
        if t + 1 < len(d.quartale):
            fuenftel[d.quartale[t + 1]] = [kopie[t + 1, g].mean() - d.markt[t + 1] for g in np.array_split(folge, 5)]
    return beste, alle, pd.DataFrame(fuenftel, index=range(1, 6)).T


def koerbe(d: Daten) -> dict[str, tuple[dict, dict]]:
    """Je Regel (Ziele, Ziele des Durchschnitts derselben Aktien)."""
    form = (len(d.quartale), len(d.aktien))
    halter, wichtig = np.zeros(form), np.zeros(form)
    np.add.at(halter, (d.pos["q"], d.pos["j"]), 1)
    oben = d.pos[d.pos["rang"] <= WICHTIG]
    np.add.at(wichtig, (oben["q"], oben["j"]), 1)
    da = [set(g) for _, g in d.pos.groupby("q")["m"]] if len(d.pos) else []
    q_da = {q: s for q, s in zip(sorted(d.pos["q"].unique()), da)}
    out = {"ueberzeugung": ({}, {}), "breite": ({}, {})}
    for q in range(1, len(d.quartale) - 1):
        if q not in q_da or q - 1 not in q_da:
            continue
        beide = q_da[q] & q_da[q - 1]
        jetzt, vorher = (np.zeros(len(d.aktien)) for _ in range(2))
        for ziel, wann in ((jetzt, q), (vorher, q - 1)):
            x = d.pos[(d.pos["q"] == wann) & d.pos["m"].isin(beide)]
            np.add.at(ziel, x["j"].to_numpy(), 1)
        for name, wert, gut in (("ueberzeugung", wichtig[q] / np.maximum(halter[q], 1), halter[q] >= HALTER),
                                ("breite", (jetzt - vorher) / max(len(beide), 1), np.maximum(jetzt, vorher) >= HALTER)):
            gut = gut & (d.preis[q] >= 5)
            if name == "breite":  # Börsengänge und neue Nummern alter Firmen hatten vorher keine Halter
                gut = gut & np.isfinite(d.preis[q - 1])
            if gut.sum() < 2 * KORB:
                continue
            folge = np.argsort(-np.where(gut, wert, -np.inf), kind="stable")[:KORB]
            for ziel, dabei in zip(out[name], (folge, np.flatnonzero(gut))):
                w = np.zeros(len(d.aktien))
                w[dabei] = 1 / len(dabei)
                ziel[q + 1] = w
    return out


# ---------- Auswertung ----------

def alpha(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    a, t, beta = md.alpha(np.asarray(x), np.asarray(y), lag=2)
    return a / 252 * 4, t, beta


def zeile(name: str, ziele: dict, vergleich: dict, d: Daten, zins: pd.Series) -> dict:
    x, umschlag, leer = quartalsdepot(ziele, d)
    v = quartalsdepot(vergleich, d, 0.0)[0].reindex(x.index)
    m, z = pd.Series(d.markt, d.quartale).reindex(x.index), zins.reindex(x.index)
    halb = len(x) // 2
    pro_jahr = lambda s: float((1 + s).prod() ** (4 / len(s)) - 1)  # noqa: E731
    return {"name": name, "quartale": len(x), "seit": x.index[0], "jahr": pro_jahr(x), "spy": pro_jahr(m), "durchschnitt": pro_jahr(v), "umschlag": umschlag, "leer": leer,
            "markt": alpha(x - z, m - z), "haelften": [alpha((x - z)[s], (m - z)[s])[0] for s in (slice(None, halb), slice(halb, None))], "auswahl": alpha(x - z, v - z)}


def urteil(e: dict) -> str:
    if e["markt"][0] > 0 and e["auswahl"][0] > 0 and min(e["haelften"]) > 0:
        t = min(e["markt"][1], e["auswahl"][1])
        return "belegt" if t >= 3 else "Kandidat" if t >= 2 else "nein"
    return "nein"


NAMEN = {"besten": "den 20 zuletzt besten Verwaltern folgen", "ueberzeugung": "50 Aktien, von denen ihre Halter am meisten überzeugt sind",
         "breite": "50 Aktien, die am meisten Verwalter neu gekauft haben"}


def rechnen(d: Daten, zins: pd.Series) -> tuple[list[dict], pd.DataFrame]:
    beste, alle, fuenftel = folge_besten(d)
    return [zeile(NAMEN["besten"], beste, alle, d, zins)] + [zeile(NAMEN[n], a, b, d, zins) for n, (a, b) in koerbe(d).items()], fuenftel


def bericht(d: Daten, zins: pd.Series) -> str:
    p, z = md.pct, md.num
    zeilen, fuenftel = rechnen(d, zins)
    out = [f"## Allen US-Verwaltern über die Schulter geschaut, bis {d.quartale[-1]:%d.%m.%Y}\n\n{len(d.verwalter)} Verwalter mit Auswahl, {len(d.aktien)} Wertpapiere, Kosten {p(KOSTEN, 2)} "
           "je Kauf und je Verkauf. Alle Renditen ohne Dividenden, auch die des S&P 500.\n",
           "| Regel | seit | Quartale | pro Jahr | S&P 500 | Durchschnitt ohne Auswahl | Alpha gegen S&P 500 (t) | Hälften | Alpha gegen Durchschnitt (t) | Beta | Umschlag je Quartal | "
           "ohne Kurs | Urteil |", "| --- |" + " --- |" * 12]
    for e in zeilen:
        out.append(f"| {e['name']} | {e['seit']:%m/%Y} | {e['quartale']} | {p(e['jahr'])} | {p(e['spy'])} | {p(e['durchschnitt'])} | {p(e['markt'][0])} ({z(e['markt'][1])}) | "
                   f"{p(e['haelften'][0])} und {p(e['haelften'][1])} | {p(e['auswahl'][0])} ({z(e['auswahl'][1])}) | {z(e['markt'][2])} | {z(e['umschlag'] * 100, 0)} % | {z(e['leer'] * 100, 1)} % | {urteil(e)} |")
    out.append("\n### Bleiben die Guten gut? Vorsprung vor dem S&P 500 im nächsten Quartal, aufs Jahr gerechnet, ohne Kosten\n\n"
               "| | bestes Fünftel | zweites | drittes | viertes | schlechtestes | bestes minus schlechtestes (t) |\n| --- |" + " --- |" * 6)
    s = fuenftel[1] - fuenftel[5]
    out.append(f"| {len(fuenftel)} Quartale | " + " | ".join(p(fuenftel[k].mean() * 4) for k in range(1, 6)) + f" | {p(s.mean() * 4)} ({z(md.nw_t(s.to_numpy(), 2))}) |")
    return "\n".join(out) + "\n"


def main() -> None:
    folder = Path(sys.argv[1]).expanduser()
    ordner = folder / "trader" / "13f-alle"
    preise = pd.read_csv(ordner / "preise.csv.gz", dtype={"cusip": str}, parse_dates=["period"])
    positionen = pd.read_csv(ordner / "positionen.csv.gz", dtype={"cusip": str, "cik": str}, parse_dates=["period"])
    d = Daten(preise, positionen)
    irx = pd.read_csv(folder / "trader" / "fonds" / "%5EIRX.csv.gz", index_col="date", parse_dates=["date"])["close"]
    zins = irx.resample("QE").mean().div(400).reindex(d.quartale).ffill()
    text = bericht(d, zins)
    print(text)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text)


if __name__ == "__main__":
    main()
