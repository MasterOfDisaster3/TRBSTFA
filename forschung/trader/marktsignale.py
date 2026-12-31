"""Bekannte Signale, wann man den ganzen Aktienmarkt verlassen soll, jedes erst ab seinem Erscheinen. Prüfplan: README.md, Nachtrag 12.

    python marktsignale.py laden ORDNER                    # fehlende Reihen nach ORDNER/trader/signale, nur auf dem eigenen Rechner
    python marktsignale.py pruefen ORDNER                  # Beginn, Ende und alle Wechsel, ohne Renditen
    python marktsignale.py rechnen ORDNER [ERGEBNIS.md]
    python marktsignale.py regionen ORDNER REGEL ...       # Wiederholung außerhalb der USA, nur für Kandidaten

ORDNER/french-taeglich enthält die Tagesfaktoren von Kenneth French, ORDNER/trader/kalender dieselben für Europa, Japan und Asien-Pazifik.
"""

from __future__ import annotations

import csv
import gzip
import sys
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import kalender as ka  # noqa: E402
import modell as md  # noqa: E402
import trader as tr  # noqa: E402

KOSTEN = 0.0005                 # je Kauf und je Verkauf, bezogen auf den bewegten Teil
LAG = 63                        # Newey-West über ein Vierteljahr, weil die Signale lange stehen
ALLE_AB = "1989-01-01"          # ab hier gibt es mindestens drei der Signale
YAHOO = ("^GSPC", "^TNX", "^IRX")
FRED = {"ziel_alt": "DFEDTAR", "ziel_oben": "DFEDTARU", "sahm": "SAHMREALTIME"}
SHILLER = "https://raw.githubusercontent.com/datasets/s-and-p-500/main/data/data.csv"  # PDDL, Robert Shillers Tabelle


# ---------- Signale: gewünschter Anteil am Markt nach dem Schluss des Tages, 1 = ganz investiert ----------

def monatsende(tage: pd.DatetimeIndex) -> np.ndarray:
    m = tage.to_period("M")
    return np.r_[m[1:] != m[:-1], False]


def auf_tage(monat: pd.Series, tage: pd.DatetimeIndex) -> pd.Series:
    """Wert eines Monats (Index: Period) gilt ab dem Schluss seines letzten Handelstags."""
    ende = tage[monatsende(tage)]
    return pd.Series(monat.reindex(ende.to_period("M")).to_numpy(), ende).reindex(tage).ffill()


def coppock(d: dict) -> pd.Series:
    """Rein, wenn die Kurve unter null nach oben dreht, raus, wenn sie von oben unter null fällt."""
    k = d["index"]["close"]
    m = k[monatsende(k.index)]
    summe = (m / m.shift(14) - 1) + (m / m.shift(11) - 1)
    kurve = summe.rolling(10).apply(lambda x: (x * np.arange(1, 11)).sum() / 55, raw=True)
    drin, out = 1.0, []
    for alt, neu in zip(kurve.shift(1), kurve):
        if neu > alt and alt < 0:
            drin = 1.0
        elif neu < 0 <= alt:
            drin = 0.0
        out.append(drin)
    return pd.Series(out, m.index).reindex(k.index).ffill()


def zweig(d: dict) -> pd.Series:
    """Rein nach 4 % Anstieg seit dem tiefsten, raus nach 4 % Rückgang seit dem höchsten Wochenschluss."""
    k = d["index"]["close"]
    w = k.index.to_period("W-FRI")
    woche = k[np.r_[w[1:] != w[:-1], False]]
    drin, marke, out = 1.0, woche.iloc[0], []
    for c in woche:
        marke = max(marke, c) if drin else min(marke, c)
        if drin and c <= marke * 0.96 or not drin and c >= marke * 1.04:
            drin, marke = 1.0 - drin, c
        out.append(drin)
    return pd.Series(out, woche.index).reindex(k.index).ffill()


def oneil(d: dict) -> pd.Series:
    """Raus nach fünf Verteilungstagen in 25 Tagen oder wenn der Anlauf scheitert, rein am Bestätigungstag (Follow-Through Day)."""
    k = d["index"].loc["1980":]
    c, tief, vol = (k[x].to_numpy() for x in ("close", "low", "volume"))
    schwelle = np.where(k.index < "2003", 0.01, 0.017)
    drin, verteilung, boden, tag, tag1, out = True, [], -np.inf, 0, np.inf, [1.0]
    for i in range(1, len(c)):
        r, mehr = c[i] / c[i - 1] - 1, vol[i] > vol[i - 1]
        if drin:
            verteilung = [j for j in verteilung if i - j < 25 and c[i] <= c[j] * 1.05]
            if r <= -0.002 and mehr:
                verteilung.append(i)
            if len(verteilung) >= 5 or tief[i] < boden:
                drin, boden, tag = False, tief[i], 0
        else:
            if tief[i] < boden or tag and tief[i] < tag1:
                boden, tag = min(boden, tief[i]), 0
            if tag:
                tag += 1
            elif r > 0:
                tag, tag1 = 1, tief[i]
            if tag >= 4 and r >= schwelle[i] and mehr:
                drin, verteilung, boden = True, [], tag1
        out.append(float(drin))
    return pd.Series(out, k.index)


def anleiherendite(diskont: pd.Series) -> pd.Series:
    """^IRX ist der Diskontsatz eines Schatzwechsels über 91 Tage. Mit der Rendite einer Anleihe vergleichbar wird er erst umgerechnet."""
    x = diskont / 100
    return 100 * 365 * x / (360 - 91 * x)


def zinskurve(d: dict) -> pd.Series:
    """Raus um ein Zwölftel je Monat der letzten zwölf, in dem zehnjährige Zinsen das dritte Mal in Folge unter dreimonatigen lagen."""
    s = (d["lang"] - d["kurz"]).dropna()
    m = s.groupby(s.index.to_period("M")).mean() < 0
    invers = m & m.shift(1, fill_value=False) & m.shift(2, fill_value=False)
    return auf_tage(1 - invers.astype(float).rolling(12, min_periods=1).sum() / 12, d["tage"])


def schritte(d: dict) -> pd.Series:
    """Änderungen des Leitzinsziels, an anderen Tagen 0."""
    z = d["leitzins"].reindex(d["tage"], method="ffill")
    return z.diff().fillna(0).round(4)


def drei_schritte(d: dict) -> pd.Series:
    """Raus nach der dritten Zinserhöhung ohne Senkung dazwischen, rein bei der ersten Senkung."""
    n, out = 0, []
    for x in schritte(d):
        n = 0 if x < 0 else n + (x > 0)
        out.append(float(n < 3))
    return pd.Series(out, d["tage"])


def notenbank(d: dict) -> pd.Series:
    """Raus bei der ersten Erhöhung nach Senkungen, rein bei der ersten Senkung nach Erhöhungen."""
    x = schritte(d)
    return pd.Series(np.where(x < 0, 1.0, np.where(x > 0, 0.0, np.nan)), x.index).ffill()


def shiller(d: dict) -> pd.Series:
    """Drin nur, wenn das Shiller-KGV des Vormonats nicht über seinem Durchschnitt seit 1881 lag."""
    k = d["kgv"].dropna()
    return auf_tage((k <= k.expanding().mean()).astype(float).shift(1), d["tage"])


def schwankung(d: dict) -> pd.Series:
    """Anteil im Verhältnis zum Kehrwert der Varianz des Monats, höchstens ganz investiert."""
    r = d["markt"]
    g = r.groupby(r.index.to_period("M"))
    var, monat = g.apply(lambda x: float((x ** 2).sum())), g.apply(lambda x: float((1 + x).prod() - 1))
    roh = monat / var.shift(1)
    c = monat.expanding(60).std() / roh.expanding(60).std()
    return auf_tage((c / var).clip(upper=1.0), r.index)


def sahm(d: dict) -> pd.Series:
    """Raus, solange die Arbeitslosenregel mindestens 0,5 zeigt. Der Wert eines Monats ist am 10. des Folgemonats bekannt."""
    s = d["sahm"].dropna()
    wert = pd.Series((s < 0.5).astype(float).to_numpy(), s.index + pd.offsets.MonthBegin(1) + pd.Timedelta(days=9))
    return wert.reindex(d["tage"], method="ffill")


REGELN = {  # Name: (Signal, geprüft ab, Beschreibung)
    "coppock": (coppock, "1962-11-01", "Coppock-Kurve, 1962"),
    "zweig": (zweig, "1987-01-01", "4-%-Regel, Martin Zweig, 1986"),
    "oneil": (oneil, "1989-01-01", "Bestätigungstag und Verteilungstage, William O'Neil, 1988"),
    "drei_schritte": (drei_schritte, "1994-02-01", "Drei Erhöhungen und ein Stolpern, Edson Gould"),
    "zinskurve": (zinskurve, "1997-01-01", "Umgekehrte Zinskurve, Estrella und Mishkin, 1996"),
    "notenbank": (notenbank, "1998-01-01", "Nicht gegen die Notenbank, Prather und Bertin, 1997"),
    "shiller": (shiller, "1998-07-01", "Shiller-KGV, Campbell und Shiller, 1998"),
    "schwankung": (schwankung, "2017-09-01", "Weniger bei Unruhe, Moreira und Muir, 2017"),
    "sahm": (sahm, "2019-06-01", "Sahm-Regel, Claudia Sahm, 2019"),
}


# ---------- Rechnen ----------

def ueberrendite(anteil: pd.Series, ueber: pd.Series, kosten: float = KOSTEN) -> tuple[pd.Series, pd.Series]:
    """(Rendite über dem Geldzins, gehaltener Anteil): entschieden zum Schluss, gehandelt zum Schluss des nächsten Tages."""
    a = anteil.reindex(ueber.index, method="ffill").shift(1)     # Anteil nach dem Schluss des Tages, an dem gehandelt wird
    gehalten = a.shift(1)
    return gehalten * ueber - a.diff().abs().fillna(0) * kosten, gehalten


def messen(x: pd.Series, d: pd.DataFrame, anteil: pd.Series) -> dict:
    """Alpha gegen den Markt, beide über dem Geldzins, dazu Rendite und Rückgang samt Zins."""
    x = x.dropna()
    u, g, halb = d["ueber"].reindex(x.index), d["geld"].reindex(x.index), len(x) // 2
    a, t, beta = md.alpha(x.to_numpy(), u.to_numpy(), LAG)
    e = {"alpha": a, "t": t, "beta": beta, "haelften": [md.alpha(x.to_numpy()[s], u.to_numpy()[s], LAG)[0] for s in (slice(None, halb), slice(halb, None))],
         "von": x.index[0], "bis": x.index[-1], "anteil": float(anteil.reindex(x.index).mean()), "wechsel": float(anteil.reindex(x.index).diff().abs().sum())}
    (e["rendite"], e["rueckgang"]), (e["markt"], e["markt_rueckgang"]) = tr.verlauf((x + g).to_numpy()), tr.verlauf((u + g).to_numpy())
    return e | {"urteil": tr.urteil(e)}


def alle_regeln(signale: dict[str, pd.Series], d: pd.DataFrame, regeln=REGELN) -> tuple[dict[str, dict], pd.DataFrame]:
    reihen, anteile, e = {}, {}, {}
    for name, (_, ab, _text) in regeln.items():
        x, gehalten = ueberrendite(signale[name], d["ueber"])
        reihen[name], anteile[name] = x.loc[ab:], gehalten.loc[ab:]
        e[name] = messen(reihen[name], d, anteile[name])
    alle = pd.DataFrame(reihen).loc[ALLE_AB:].mean(axis=1)
    e["alle"] = messen(alle, d, pd.DataFrame(anteile).loc[ALLE_AB:].mean(axis=1))
    return e, pd.DataFrame(reihen)


def bericht(e: dict[str, dict], titel: str) -> str:
    p, n = md.pct, md.num
    out = [f"## {titel}\n\n| Signal | geprüft | im Markt | Wechsel | pro Jahr | Markt | größter Rückgang | Markt | Alpha (t) | erste, zweite Hälfte | Urteil |\n|" + " --- |" * 11]
    for name, x in e.items():
        text = REGELN[name][2] if name in REGELN else "**alle zusammen**, je Tag gleich gewichtet"
        out.append(f"| {text} | {x['von']:%m/%Y} bis {x['bis']:%m/%Y} | {x['anteil']:.0%} | {x['wechsel']:.0f} | {p(x['rendite'])} | {p(x['markt'])} | {p(x['rueckgang'])} | "
                   f"{p(x['markt_rueckgang'])} | {p(x['alpha'])} ({n(x['t'])}) | {p(x['haelften'][0])}, {p(x['haelften'][1])} | {x['urteil']} |")
    return "\n".join(out) + "\n"


# ---------- Daten ----------

def laden(ordner: Path) -> None:
    import laden as quelle
    quelle.START = datetime(1927, 1, 1, tzinfo=timezone.utc)
    ordner.mkdir(parents=True, exist_ok=True)
    for k in YAHOO:
        ziel = ordner / f"{urllib.parse.quote(k)}.csv.gz"
        if not ziel.exists():
            zeilen = quelle.fetch(k)
            with gzip.open(ziel, "wt", newline="") as fh:
                csv.writer(fh).writerows([["date", "open", "high", "low", "close", "adj", "volume"], *zeilen])
            print(k, len(zeilen), "Tage", flush=True)
            time.sleep(3)
    for name, url in {**{n: f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}" for n, i in FRED.items()}, "shiller": SHILLER}.items():
        ziel = ordner / f"{name}.csv"
        if not ziel.exists():
            ziel.write_bytes(quelle.get(url))
            print(name, len(ziel.read_text().splitlines()), "Zeilen", flush=True)
            time.sleep(3)


def reihe(datei: Path) -> pd.Series:
    d = pd.read_csv(datei, na_values=["."])
    return pd.Series(d.iloc[:, 1].to_numpy(dtype=float), pd.to_datetime(d.iloc[:, 0]))


def lies(folder: Path) -> tuple[dict, pd.DataFrame]:
    o, d = folder / "trader" / "signale", ka.lies(folder / "french-taeglich")
    yahoo = {k: tr.lies(o / f"{urllib.parse.quote(k)}.csv.gz") for k in YAHOO}
    s = pd.read_csv(o / "shiller.csv", parse_dates=["Date"])
    leitzins = pd.concat([reihe(o / "ziel_alt.csv").dropna(), reihe(o / "ziel_oben.csv").dropna()])
    return {"tage": d.index, "markt": d["ueber"], "index": yahoo["^GSPC"], "lang": yahoo["^TNX"]["close"], "kurz": anleiherendite(yahoo["^IRX"]["close"]),
            "leitzins": leitzins, "sahm": reihe(o / "sahm.csv"), "kgv": pd.Series(s["PE10"].to_numpy(), s["Date"].dt.to_period("M"))}, d


def pruefen(d: dict) -> None:
    for name, x in d.items():
        if hasattr(x, "index"):
            print(f"{name}: {x.dropna().index[0]} bis {x.dropna().index[-1]}, {len(x.dropna())} Werte, leer {int(np.asarray(x.isna()).sum())}")
    k = d["index"].loc["1988":]
    print("Index ab 1988: Tage ohne Volumen", int((k["volume"] <= 0).sum()), "größte Sprünge", (k["close"].pct_change().abs().nlargest(5) * 100).round(1).to_dict(),
          "Tage des Marktes, die dem Index fehlen", len(d["tage"][d["tage"] >= "1950"].difference(d["index"].index)))
    for name, (regel, ab, _) in REGELN.items():
        s = regel(d).loc[ab:].dropna()
        w = s[s.diff().abs() > (0.5 if name != "zinskurve" else 0.01)]
        print(f"{name}: am Anfang {s.iloc[0]:.2f}, {len(w)} Wechsel" + (": " + ", ".join(f"{t:%d.%m.%Y} {v:.2f}" for t, v in w.items()) if len(w) <= 60 and name != "schwankung" else ""))


def main() -> None:
    was, folder, *rest = sys.argv[1:]
    folder = Path(folder).expanduser()
    if was == "laden":
        return laden(folder / "trader" / "signale")
    d, usa = lies(folder)
    if was == "pruefen":
        return pruefen(d)
    if was == "regionen":
        signale = {n: REGELN[n][0](d) for n in rest}
        for region, muster in ka.REGIONEN.items():
            print(bericht(alle_regeln(signale, ka.lies(folder / "trader" / "kalender", muster), {n: REGELN[n] for n in rest})[0], f"US-Signale auf Aktien in {region}"))
        return None
    text = bericht(alle_regeln({n: r[0](d) for n, r in REGELN.items()}, usa)[0], f"Bekannte Marktsignale, bis {usa.index[-1]:%d.%m.%Y}")
    print(text)
    if rest:
        Path(rest[0]).write_text(text)


if __name__ == "__main__":
    main()
