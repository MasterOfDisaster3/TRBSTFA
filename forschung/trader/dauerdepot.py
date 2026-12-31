"""Harry Brownes Permanent Portfolio in den Jahren, die der Test mit Indexfonds nicht kennt. Prüfplan: README.md, Nachtrag 6.

    python dauerdepot.py eichen ORDNER                      # nur 2005 bis 2026, muss zu den Indexfonds passen
    python dauerdepot.py rechnen ORDNER [ERGEBNIS.md]       # die Jahre davor

ORDNER/trader/dauerdepot enthält gold.csv (Date,Price je Monat), TNX.csv.gz und TYX.csv.gz (Yahoo), ORDNER/french-taeglich die Tagesfaktoren von
Kenneth French. Schreibt Ergebnisse, keine Kurse.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import modell as md  # noqa: E402

BROWNE = {"aktien": 0.25, "lang": 0.25, "gold": 0.25, "geld": 0.25}
MISCHUNG = {"aktien": 0.6, "mittel": 0.4}
KOSTEN = 0.0005
ENTSCHEIDET = ("1988-01", "2004-12")   # nach dem Erscheinen des Buchs im November 1987, vor dem Test mit Indexfonds
ANSICHT = (("1978-01", "1987-12"), ENTSCHEIDET, ("2005-02", "2026-11"))


def anleihe(rendite: pd.Series, jahre: int) -> pd.Series:
    """Monatsrendite einer neuen Staatsanleihe zum Nennwert, einen Monat gehalten und zur neuen Marktrendite bewertet."""
    alt, neu = rendite.shift(1).to_numpy()[:, None] / 100, rendite.to_numpy()[:, None] / 100
    wann = np.arange(1, 2 * jahre + 1) / 2 - 1 / 12
    wert = (alt / 2 / (1 + neu / 2) ** (2 * wann)).sum(axis=1) + 1 / (1 + neu[:, 0] / 2) ** (2 * wann[-1])
    return pd.Series(wert - 1, rendite.index)


def depot(r: pd.DataFrame, anteile: dict[str, float], alle: int, kosten: float = 0.0) -> pd.Series:
    """Monatsrendite, angeglichen am Anfang und dann alle so viele Monate."""
    ziel = np.array([anteile.get(c, 0.0) for c in r.columns])
    w, out = np.zeros(len(ziel)), []
    for i, zeile in enumerate(r.to_numpy()):
        gebuehr = np.abs(ziel - w).sum() * kosten if i % alle == 0 else 0.0
        w = ziel if i % alle == 0 else w
        tag = float(w @ np.where(w > 0, zeile, 0.0))
        w = w * (1 + np.where(w > 0, zeile, 0.0)) / (1 + tag)
        out.append((1 + tag) * (1 - gebuehr) - 1)
    return pd.Series(out, r.index)


def french(datei: Path) -> pd.DataFrame:
    """Aktienmarkt und Geldzins je Monat aus den Tagesfaktoren."""
    zeilen = [z.split(",") for z in datei.read_text(encoding="latin-1").splitlines() if re.match(r"\s*\d{8}\s*,", z)]
    d = pd.DataFrame({"tag": pd.to_datetime([z[0].strip() for z in zeilen]), "markt": [float(z[1]) for z in zeilen], "geld": [float(z[-1]) for z in zeilen]}).set_index("tag") / 100
    return pd.DataFrame({"aktien": d["markt"] + d["geld"], "geld": d["geld"]}).add(1).groupby(d.index.to_period("M")).prod() - 1


def lade(folder: Path) -> pd.DataFrame:
    quelle = folder / "trader" / "dauerdepot"
    faktoren = [f for f in sorted((folder / "french-taeglich").rglob("*")) if re.fullmatch(r"F-F_Research_Data(_3)?_Factors_daily\.csv", f.name, re.IGNORECASE)]
    r = french(faktoren[0])
    gold = pd.read_csv(quelle / "gold.csv")
    r["gold"] = pd.Series(gold["Price"].to_numpy(), pd.PeriodIndex(gold["Date"].str[:7], freq="M")).pct_change()
    for name, datei, jahre in (("mittel", "TNX", 10), ("lang", "TYX", 30)):
        y = pd.read_csv(quelle / f"{datei}.csv.gz", index_col="date", parse_dates=["date"])["close"]
        r[name] = anleihe(y.groupby(y.index.to_period("M")).last(), jahre)
    return r


def messen(r: pd.DataFrame, von: str, bis: str) -> dict:
    x = r.loc[von:bis].dropna()
    if len(x) < 24:
        raise ValueError(f"zu wenige Monate zwischen {von} und {bis}")
    geld = x["geld"].to_numpy()
    b, m, a = depot(x, BROWNE, 12, KOSTEN).to_numpy(), depot(x, MISCHUNG, 1).to_numpy(), x["aktien"].to_numpy()

    def gegen(y, s=slice(None)):
        alpha, t, beta = md.alpha((b - geld)[s], (y - geld)[s], lag=12)
        return alpha * 12 / 252, t, beta

    def lauf(y):
        s = np.cumprod(1 + y)
        return s[-1] ** (12 / len(s)) - 1, float((s / np.maximum.accumulate(np.r_[1.0, s])[1:]).min() - 1), float((y - geld).mean() / (y - geld).std() * 12 ** 0.5)
    h = len(x) // 2
    return {"von": x.index[0], "bis": x.index[-1], "monate": len(x), "browne": lauf(b), "aktien": lauf(a), "misch": lauf(m), "gegen_aktien": gegen(a), "gegen_misch": gegen(m),
            "haelften": [gegen(a, s)[0] for s in (slice(None, h), slice(h, None))], "teile": {c: float((x[c] - x["geld"]).mean() * 12) for c in ("aktien", "lang", "gold")}, "geld": float(np.prod(1 + geld) ** (12 / len(geld)) - 1)}


def urteil(e: dict) -> str:
    if min(e["gegen_aktien"][0], e["gegen_misch"][0], *e["haelften"]) <= 0:
        return "nicht bestätigt"
    return "bestätigt" if min(e["gegen_aktien"][1], e["gegen_misch"][1]) >= 2 else "offen"


def bericht(werte: list[dict]) -> str:
    p, z = md.pct, md.num
    out = ["## Permanent Portfolio mit nachgebauten Bausteinen", "",
           "| Zeitraum | pro Jahr | US-Aktien | 60/40 | größter Rückgang | US-Aktien | 60/40 | Sharpe | US-Aktien | 60/40 | Alpha gegen Aktien (t) | Hälften | Alpha gegen 60/40 (t) | Urteil |", "| --- |" + " --- |" * 13]
    for e in werte:
        out.append(f"| {e['von']} bis {e['bis']} | " + " | ".join((z if i == 2 else p)(e[k][i]) for i in (0, 1, 2) for k in ("browne", "aktien", "misch"))
                   + f" | {p(e['gegen_aktien'][0])} ({z(e['gegen_aktien'][1])}) | {p(e['haelften'][0])} und {p(e['haelften'][1])} | {p(e['gegen_misch'][0])} ({z(e['gegen_misch'][1])}) | {urteil(e)} |")
    out += ["", "Was die Bausteine im Mittel über dem Geldzins brachten, pro Jahr:", "", "| Zeitraum | US-Aktien | lange Staatsanleihen | Gold | Geldzins selbst |", "| --- | --- | --- | --- | --- |"]
    out += [f"| {e['von']} bis {e['bis']} | " + " | ".join(p(x) for x in e["teile"].values()) + f" | {p(e['geld'])} |" for e in werte]
    return "\n".join(out) + "\n"


def main() -> None:
    was, folder, *ziel = sys.argv[1:]
    r = lade(Path(folder).expanduser())
    text = bericht([messen(r, *z) for z in (ANSICHT[-1:] if was == "eichen" else ANSICHT)])
    print(text)
    if ziel:
        Path(ziel[0]).write_text(text)


if __name__ == "__main__":
    main()
