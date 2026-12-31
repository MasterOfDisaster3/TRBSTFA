"""Bekannte Kalenderregeln (Stock Trader's Almanac und Forschung), geprüft erst nach ihrem Erscheinen. Prüfplan: README.md, Nachtrag 7.

    python kalender.py usa ORDNER [ERGEBNIS.md]
    python kalender.py regionen ORDNER [ERGEBNIS.md]    # Weihnachtsrallye außerhalb der USA, Nachtrag 8
    python kalender.py euro ORDNER [ERGEBNIS.md]        # dasselbe in Euro gerechnet, Nachtrag 9
    python kalender.py halbjahr ORDNER [ERGEBNIS.md]    # Sell in May und Monatswechsel außerhalb der USA, Nachtrag 14

ORDNER/french-taeglich enthält die Tagesfaktoren von Kenneth French (alle US-Aktien seit 1926), ORDNER/trader/kalender dieselben für Europa, Japan und
Asien-Pazifik (seit 1990), dazu eurofxref-hist.csv, die Referenzkurse der EZB (seit 1999). Schreibt Ergebnisse, keine Kurse.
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
import trader as tr  # noqa: E402

KOSTEN = (0.0005, 0.0)                        # je Kauf und je Verkauf: entscheidet, zur Ansicht
# Tage, nach denen die Börse geschlossen blieb, ohne dass es ein Feiertag war: Trauertage, Stromausfall, Stürme, Anschläge und die Mittwoche von 1968
KEIN_FEIERTAG = ("1973-01-24 1977-07-13 1985-09-26 1994-04-26 2001-09-10 2004-06-10 2012-10-26 2018-12-04 2025-01-08 "
                 "1968-06-11 1968-06-18 1968-06-25 1968-07-09 1968-07-16 1968-07-23 1968-07-30 1968-08-06 1968-08-13 1968-08-20 1968-08-27 1968-09-10 "
                 "1968-09-17 1968-09-24 1968-10-01 1968-10-08 1968-10-15 1968-10-22 1968-10-29 1968-11-19 1968-12-03 1968-12-10 1968-12-17").split()


USA = r"F-F_Research_Data(_3)?_Factors_daily\.csv"
REGIONEN = {"Europa": r"Europe_3_Factors_Daily\.csv", "Japan": r"Japan_3_Factors_Daily\.csv", "Asien-Pazifik ohne Japan": r"Asia_Pacific_ex_Japan_3_Factors_Daily\.csv"}


def lies(ordner: Path, name: str = USA) -> pd.DataFrame:
    """Aktienmarkt und Geldzins je Handelstag, in Dollar."""
    datei, = [f for f in ordner.rglob("*") if re.fullmatch(name, f.name, re.IGNORECASE)]
    zeilen = [z.split(",") for z in datei.read_text(encoding="latin-1").splitlines() if re.match(r"\s*\d{8}\s*,", z)]
    return pd.DataFrame({"ueber": [float(z[1]) / 100 for z in zeilen], "geld": [float(z[-1]) / 100 for z in zeilen]}, pd.to_datetime([z[0].strip() for z in zeilen]))


# ---------- Regeln: an welchen Tagen das Geld im Markt ist (Rendite von Schluss zu Schluss) ----------

def _im_monat(tage: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    """(wievielter Handelstag des Monats ab 1, wie viele danach noch kommen)."""
    g = pd.Series(1, tage).groupby(tage.to_period("M"))
    vorn = g.cumsum().to_numpy()
    return vorn, g.transform("size").to_numpy() - vorn


def monatswechsel(d):
    vorn, noch = _im_monat(d.index)
    return (vorn <= 3) | (noch == 0)


def halloween(d):
    return np.isin(d.index.month, (11, 12, 1, 2, 3, 4))


def weihnachten(d):
    vorn, noch = _im_monat(d.index)
    return ((d.index.month == 12) & (noch < 5)) | ((d.index.month == 1) & (vorn <= 2))


def januar(d):
    """Der Januar ist immer dabei, Februar bis Dezember nur nach einem Januar im Plus."""
    markt = (d["ueber"] + d["geld"])[d.index.month == 1]
    plus = (1 + markt).groupby(markt.index.year).prod() > 1
    return (d.index.month == 1) | pd.Series(d.index.year, d.index).map(plus).eq(True).to_numpy()


def vorwahljahr(d):
    return np.asarray(d.index.year % 4 == 3)


def vor_feiertag(d):
    """Bis zum nächsten Handelstag fällt mindestens ein Werktag aus. In der Praxis steht das im Börsenkalender. Bis 1952 war auch samstags Handel."""
    tag = d.index.values.astype("datetime64[D]")
    frei = np.r_[np.busday_count(tag[:-1] + np.timedelta64(1, "D"), tag[1:]) > 0, False]
    return frei & ~d.index.isin(pd.to_datetime(KEIN_FEIERTAG))


def ohne_montag(d):
    return np.asarray(d.index.day_of_week != 0)


# Name, Quelle, Regel, geprüft ab
REGELN = (
    ("Weihnachtsrallye: letzte fünf und erste zwei Handelstage", "Yale Hirsch 1972", weihnachten, "1973-01-15"),
    ("Januar-Barometer: Rest des Jahres nur nach gutem Januar", "Yale Hirsch 1972", januar, "1973-01-01"),
    ("nur im Jahr vor der US-Präsidentenwahl", "Yale Hirsch um 1970", vorwahljahr, "1973-01-01"),
    ("ohne Montag", "Kenneth French 1980", ohne_montag, "1981-01-01"),
    ("Monatswechsel: letzter und erste drei Handelstage", "Lakonishok und Smidt 1988", monatswechsel, "1989-01-01"),
    ("nur am Tag vor Feiertagen", "Robert Ariel 1990", vor_feiertag, "1991-01-01"),
    ("Sell in May: nur November bis April", "Bouman und Jacobsen 2002", halloween, "2003-01-01"),
)


def messen(d: pd.DataFrame, drin: np.ndarray, kosten: float) -> dict:
    """Alles über dem Geldzins. Gebühr am ersten Tag im Markt für den Kauf, am letzten für den Verkauf."""
    drin = np.asarray(drin, bool)
    wechsel = (drin & ~np.r_[False, drin[:-1]]).astype(int) + (drin & ~np.r_[drin[1:], False]).astype(int)
    markt, geld = d["ueber"].to_numpy(), d["geld"].to_numpy()
    regel = np.where(drin, markt, 0.0) - wechsel * kosten
    h = len(d) // 2
    a, t, beta = md.alpha(regel, markt)
    rest = markt[~drin]
    return {"jahr": tr.verlauf(regel + geld), "markt": tr.verlauf(markt + geld), "alpha": a, "t": t, "beta": beta, "anteil": drin.mean(), "kaeufe": wechsel.sum() / 2 / len(d) * 252,
            "haelften": [md.alpha(regel[s], markt[s])[0] for s in (slice(None, h), slice(h, None))], "je_tag": (markt[drin].mean() * 1e4, rest.mean() * 1e4)}


def rechnen(d: pd.DataFrame, kosten: float) -> list[dict]:
    out = []
    for name, wer, regel, ab in REGELN:
        drin = pd.Series(np.asarray(regel(d), bool), d.index)
        out.append({"name": name, "wer": wer, "ab": ab, **messen(d.loc[ab:], drin.loc[ab:], kosten),
                    "davor": messen(d.loc[:ab].iloc[:-1], drin.loc[:ab].iloc[:-1], kosten)})
    return out


def urteil(e: dict) -> str:
    if min(e["alpha"], *e["haelften"]) <= 0 or e["t"] < 2:
        return "nein"
    return "belegt" if e["t"] >= 3 else "Kandidat"


def bericht(d: pd.DataFrame) -> str:
    p, z = md.pct, md.num
    out = [f"## Bekannte Kalenderregeln auf dem US-Aktienmarkt, {d.index[0]:%d.%m.%Y} bis {d.index[-1]:%d.%m.%Y}"]
    for kosten in KOSTEN:
        out += ["", f"### {'Kosten ' + p(kosten, 2) + ' je Kauf und je Verkauf' if kosten else 'Ohne Kosten, nur zur Ansicht'}", "",
                "| Regel | von | geprüft ab | Zeit im Markt | Käufe pro Jahr | pro Jahr | Markt | größter Rückgang | Markt | Punkte je Tag: dabei | sonst | Alpha (t) | Hälften | Alpha vor dem Erscheinen (t) | Urteil |",
                "| --- |" + " --- |" * 14]
        for e in rechnen(d, kosten):
            v = e["davor"]
            out.append(f"| {e['name']} | {e['wer']} | {e['ab'][:4]} | {e['anteil']:.0%} | {e['kaeufe']:.0f} | {p(e['jahr'][0])} | {p(e['markt'][0])} | {p(e['jahr'][1])} | {p(e['markt'][1])} | "
                       f"{z(e['je_tag'][0], 1)} | {z(e['je_tag'][1], 1)} | {p(e['alpha'])} ({z(e['t'])}) | {p(e['haelften'][0])} und {p(e['haelften'][1])} | {p(v['alpha'])} ({z(v['t'])}) | {urteil(e)} |")
    return "\n".join(out) + "\n\nPunkte je Tag: hundertstel Prozent über dem Geldzins, ohne Kosten.\n"


# ---------- Nachtrag 8: Weihnachtsrallye außerhalb der USA ----------

def monatsfenster(usa: pd.DatetimeIndex, tage: pd.DatetimeIndex, vorher: int = 5, nachher: int = 2) -> np.ndarray:
    """0 außerhalb, sonst der Monat, der gerade endet: vom fünftletzten US-Handelstag bis zum zweiten des neuen Monats, überall dieselben Kalendertage."""
    out, monate = np.zeros(len(tage), int), pd.Series(usa, usa).groupby(usa.to_period("M"))
    paare = list(monate)
    for (m, alt), (danach, neu) in zip(paare, paare[1:]):
        if m + 1 == danach and len(alt) >= vorher and len(neu) >= nachher:
            out[(tage >= alt.iloc[-vorher]) & (tage <= neu.iloc[nachher - 1])] = m.month
    return out


def regionen(usa: pd.DatetimeIndex, daten: dict[str, pd.DataFrame], kosten: float = KOSTEN[0]) -> list[dict]:
    """Je Region und im gleich gewichteten Mittel: Weihnachtsrallye gegen den eigenen Markt und gegen die elf anderen Monatswechsel."""
    gemeinsam = pd.concat({k: d["ueber"] for k, d in daten.items()}, axis=1).dropna()
    alle = {**{k: d.loc[gemeinsam.index] for k, d in daten.items()},
            "alle drei": pd.DataFrame({"ueber": gemeinsam.mean(axis=1), "geld": next(iter(daten.values()))["geld"].reindex(gemeinsam.index)})}
    fenster, out = monatsfenster(usa, gemeinsam.index), []
    for name, d in alle.items():
        x = d["ueber"].to_numpy()
        x_w, x_a = x[fenster == 12], x[(fenster > 0) & (fenster != 12)]
        t = (x_w.mean() - x_a.mean()) / np.sqrt(x_w.var(ddof=1) / len(x_w) + x_a.var(ddof=1) / len(x_a))
        wann = d.index[fenster == 12]
        out.append({"name": name, "von": d.index[0], "bis": d.index[-1], **messen(d, fenster == 12, kosten), "andere": x_a.mean() * 1e4, "mehr_t": float(t),
                    "gewonnen": pd.Series(x_w).groupby((wann - pd.Timedelta(days=15)).year).sum()})
    return out


def urteil_regionen(zeilen: list[dict]) -> str:
    e, einzeln = zeilen[-1], [z["alpha"] for z in zeilen[:-1]]
    if min(e["alpha"], *e["haelften"]) <= 0 or sum(a > 0 for a in einzeln) < 2:
        return "nicht bestätigt"
    return "bestätigt" if e["t"] >= 2 else "offen"


def in_euro(d: pd.DataFrame, dollar_je_euro: pd.Series) -> pd.DataFrame:
    """Rendite für jemanden, der in Euro rechnet. Als Geldzins gilt weiter der amerikanische, über sieben Tage macht das kaum etwas aus."""
    kurs = dollar_je_euro.reindex(d.index, method="ffill")
    d = d.assign(ueber=(1 + d["ueber"] + d["geld"]) * kurs.shift(1) / kurs - 1 - d["geld"])
    return d[kurs.shift(1).notna()]


def bericht_euro(usa: pd.DataFrame, daten: dict[str, pd.DataFrame], dollar_je_euro: pd.Series) -> str:
    """Die drei Regionen in Euro entscheiden. Zum Vergleich dieselben Jahre in Dollar, dazu die USA und der Dollar selbst."""
    ab = "1999-01-06"  # am 05.01.1999 endet ein Fenster, von dem es sonst keinen Kurs in Euro gibt
    z, euro = md.num, {k: in_euro(d, dollar_je_euro).loc[ab:] for k, d in daten.items()}
    dollar = pd.DataFrame({"ueber": in_euro(usa * 0, dollar_je_euro)["ueber"], "geld": 0.0}).loc[ab:]
    fenster = monatsfenster(usa.index, dollar.index)
    x = dollar["ueber"].to_numpy()
    paar = {"USA": usa}
    return "\n".join((
        bericht_regionen(regionen(usa.index, euro), "Weihnachtsrallye außerhalb der USA, in Euro"),
        bericht_regionen(regionen(usa.index, {k: d.loc[ab:] for k, d in daten.items()}), "Zum Vergleich: dieselben Jahre in Dollar").rsplit("\n\n", 1)[0] + "\n",
        bericht_regionen(regionen(usa.index, {k: in_euro(d, dollar_je_euro).loc[ab:] for k, d in paar.items()})[:1], "Zur Ansicht: US-Aktien in Euro").rsplit("\n\n", 1)[0] + "\n",
        bericht_regionen(regionen(usa.index, {k: d.loc[ab:] for k, d in paar.items()})[:1], "Zur Ansicht: US-Aktien in Dollar").rsplit("\n\n", 1)[0] + "\n",
        f"Der Dollar selbst gegen den Euro, Punkte je Tag: Weihnachten {z(x[fenster == 12].mean() * 1e4, 1)}, andere Monatswechsel {z(x[(fenster > 0) & (fenster != 12)].mean() * 1e4, 1)}, "
        f"übrige Tage {z(x[fenster == 0].mean() * 1e4, 1)}.\n"))


def bericht_regionen(zeilen: list[dict], titel: str = "Weihnachtsrallye außerhalb der USA, in Dollar") -> str:
    p, z = md.pct, md.num
    out = [f"## {titel}, {zeilen[-1]['von']:%d.%m.%Y} bis {zeilen[-1]['bis']:%d.%m.%Y}", "",
           "| Region | Jahreswechsel | davon im Plus | Punkte je Tag: Weihnachten | andere Monatswechsel | t des Unterschieds | übrige Tage | Alpha nach Kosten (t) | Hälften |", "| --- |" + " --- |" * 8]
    for e in zeilen:
        g = e["gewonnen"]
        out.append(f"| {e['name']} | {len(g)} | {int((g > 0).sum())} | {z(e['je_tag'][0], 1)} | {z(e['andere'], 1)} | {z(e['mehr_t'])} | {z(e['je_tag'][1], 1)} | {p(e['alpha'])} ({z(e['t'])}) | "
                   f"{p(e['haelften'][0])} und {p(e['haelften'][1])} |")
    return "\n".join(out) + f"\n\nUrteil: **{urteil_regionen(zeilen)}**. Punkte je Tag: hundertstel Prozent über dem Geldzins, ohne Kosten.\n"


# ---------- Nachtrag 14: Sell in May und Monatswechsel außerhalb der USA ----------

def halbjahr(usa: pd.DatetimeIndex, daten: dict[str, pd.DataFrame], dollar_je_euro: pd.Series, kosten: float = KOSTEN[0]) -> list[dict]:
    """Beide Regeln ab ihrem Erscheinen, je Region und im gleich gewichteten Mittel, in Dollar und in Euro."""
    out = []
    for name, ab in (("Sell in May", "2003-01-01"), ("Monatswechsel", "2008-04-01")):
        for geld, welt in (("Dollar", daten), ("Euro", {k: in_euro(d, dollar_je_euro) for k, d in daten.items()})):
            gemeinsam = pd.concat({k: d["ueber"] for k, d in welt.items()}, axis=1).dropna()
            drin = pd.Series(halloween(gemeinsam) if name == "Sell in May" else monatsfenster(usa, gemeinsam.index, 1, 3) > 0, gemeinsam.index).loc[ab:]
            alle = {**{k: d.loc[drin.index] for k, d in welt.items()},
                    "alle drei": pd.DataFrame({"ueber": gemeinsam.mean(axis=1), "geld": next(iter(welt.values()))["geld"].reindex(gemeinsam.index)}).loc[drin.index]}
            zeilen = [{"name": k, "von": d.index[0], "bis": d.index[-1], **messen(d, drin.to_numpy(), kosten)} for k, d in alle.items()]
            out.append({"regel": name, "geld": geld, "zeilen": zeilen, "ohne": messen(alle["alle drei"], drin.to_numpy(), 0.0)})
    return out


def urteil_halbjahr(ergebnisse: list[dict]) -> str:
    """Dollar und Euro müssen beide bestehen, das schwächere zählt."""
    stufen = ["nicht bestätigt", "offen", "bestätigt"]
    return stufen[min(stufen.index(urteil_regionen(e["zeilen"])) for e in ergebnisse)]


def bericht_halbjahr(ergebnisse: list[dict]) -> str:
    p, z = md.pct, md.num
    out = [f"## Sell in May und Monatswechsel außerhalb der USA, bis {ergebnisse[0]['zeilen'][-1]['bis']:%d.%m.%Y}, nach {p(KOSTEN[0], 2)} je Kauf und je Verkauf"]
    for regel in dict.fromkeys(e["regel"] for e in ergebnisse):
        teil = [e for e in ergebnisse if e["regel"] == regel]
        out += ["", f"### {regel}, ab {teil[0]['zeilen'][-1]['von']:%d.%m.%Y}: {urteil_halbjahr(teil)}", "",
                "| in | Region | pro Jahr | Markt | größter Rückgang | Markt | Punkte je Tag: dabei | sonst | Alpha (t) | Hälften |", "| --- |" + " --- |" * 9]
        for t in teil:
            for e in t["zeilen"]:
                out.append(f"| {t['geld']} | {e['name']} | {p(e['jahr'][0])} | {p(e['markt'][0])} | {p(e['jahr'][1])} | {p(e['markt'][1])} | {z(e['je_tag'][0], 1)} | {z(e['je_tag'][1], 1)} | "
                           f"{p(e['alpha'])} ({z(e['t'])}) | {p(e['haelften'][0])} und {p(e['haelften'][1])} |")
            out.append(f"| {t['geld']} | alle drei ohne Kosten | | | | | | | {p(t['ohne']['alpha'])} ({z(t['ohne']['t'])}) | |")
    return "\n".join(out) + "\n"


def main() -> None:
    was, folder, *ziel = sys.argv[1:]
    folder = Path(folder).expanduser()
    usa = lies(folder / "french-taeglich")
    if was == "usa":
        text = bericht(usa)
    else:
        daten = {k: lies(folder / "trader" / "kalender", v) for k, v in REGIONEN.items()}
        if was in ("euro", "halbjahr"):
            ezb = pd.read_csv(folder / "trader" / "kalender" / "eurofxref-hist.csv", index_col="Date", parse_dates=["Date"], na_values="N/A")["USD"].dropna().sort_index()
            text = bericht_euro(usa, daten, ezb) if was == "euro" else bericht_halbjahr(halbjahr(usa.index, daten, ezb))
        else:
            text = bericht_regionen(regionen(usa.index, daten))
    print(text)
    if ziel:
        Path(ziel[0]).write_text(text)


if __name__ == "__main__":
    main()
