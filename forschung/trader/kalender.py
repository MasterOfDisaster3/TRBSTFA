"""Bekannte Kalenderregeln (Stock Trader's Almanac und Forschung), geprüft erst nach ihrem Erscheinen. Prüfplan: README.md, Nachtrag 7.

    python kalender.py ORDNER [ERGEBNIS.md]

ORDNER/french-taeglich enthält die Tagesfaktoren von Kenneth French (alle US-Aktien seit 1926). Schreibt Ergebnisse, keine Kurse.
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


def lies(folder: Path) -> pd.DataFrame:
    """Aktienmarkt und Geldzins je Handelstag."""
    datei, = [f for f in (folder / "french-taeglich").rglob("*") if re.fullmatch(r"F-F_Research_Data(_3)?_Factors_daily\.csv", f.name, re.IGNORECASE)]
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
    frei = np.r_[np.busday_count(tag[:-1] + 1, tag[1:]) > 0, False]
    return frei & ~d.index.isin(pd.to_datetime(KEIN_FEIERTAG))


def ohne_montag(d):
    return np.asarray(d.index.dayofweek != 0)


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


def main() -> None:
    text = bericht(lies(Path(sys.argv[1]).expanduser()))
    print(text)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text)


if __name__ == "__main__":
    main()
