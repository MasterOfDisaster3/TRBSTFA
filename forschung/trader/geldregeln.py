"""Geldregeln berühmter Trader auf Käufen ohne jede Meinung. Prüfplan: README.md, Nachtrag 13.

    python geldregeln.py ORDNER [ERGEBNIS.md]

ORDNER ist der von ../rangliste/laden.py. Schreibt Ergebnisse, keine Kurse.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import modell as md  # noqa: E402
import trader as tr  # noqa: E402

TAGE = 252
VERGLEICHE = {"nachziehen": "halten", "oneil": "halten", "mitnehmen": "halten", "verbilligen": "halten", "aufstocken": "halten", "turtle_voll": "turtle"}
ANSICHT = {"turtle": "halten", "zwei_zu_eins": "halten"}
STOPS = ("nachziehen", "oneil", "turtle", "zwei_zu_eins")
REGELN = ("halten", *VERGLEICHE, *ANSICHT)
FEST = {"oneil": (0.08, 0.20), "mitnehmen": (None, 0.10), "zwei_zu_eins": (0.08, 0.16)}  # Stop, Ziel
STUFEN = {"verbilligen": (0.9, 0.8, 0.7), "aufstocken": (1.1, 1.2, 1.3)}


def kennzahlen(o, h, l, c) -> dict:  # noqa: E741
    """Alles aus Kursen bis einschließlich desselben Tages."""
    v = np.r_[np.nan, c[:-1]]
    spanne = pd.Series(np.where(np.isfinite(v), np.fmax(h, v) - np.fmin(l, v), np.nan))
    return {"atr10": spanne.ewm(span=10, adjust=False, min_periods=10).mean().to_numpy(), "n": spanne.ewm(alpha=1 / 20, adjust=False, min_periods=20).mean().to_numpy(),
            "tief20": pd.Series(l).rolling(20).min().to_numpy()}


def positionen(regel: str, o, h, l, c, k: dict, kauf: np.ndarray, kosten: float) -> dict:  # noqa: E741
    """Alle Käufe einer Aktie auf einmal. Zeilen sind Käufe, Spalten die Tage 1 bis 252 danach. Eingesetzt wird jedes Mal ein Dollar."""
    ort = kauf[:, None] + np.arange(1, TAGE + 1)
    lebt = ort < len(c)
    ort = np.minimum(ort, len(c) - 1)
    letzter = lebt.sum(axis=1) - 1
    zeile = np.arange(len(kauf))
    auf, hoch, tief, schluss, vortag = o[ort], h[ort], l[ort], c[ort], c[ort - 1]
    preis = c[kauf][:, None]

    stop, ziel = np.full(ort.shape, -np.inf), np.full(ort.shape, np.inf)
    stufen = np.empty((len(kauf), 0))
    if regel in FEST:
        verlust, gewinn = FEST[regel]
        stop = np.full(ort.shape, -np.inf) if verlust is None else np.broadcast_to(preis * (1 - verlust), ort.shape)
        ziel = np.broadcast_to(preis * (1 + gewinn), ort.shape)
    elif regel == "nachziehen":
        # Stand Vortag, der Kauftag selbst zählt mit
        gipfel = np.maximum.accumulate(vortag, axis=1)
        stop = np.maximum.accumulate(gipfel - 3 * k["atr10"][ort - 1], axis=1)
    elif regel in STUFEN:
        stufen = preis * np.array(STUFEN[regel])
    elif regel.startswith("turtle"):
        n = k["n"][kauf][:, None]
        erreicht = np.zeros(ort.shape)
        if regel == "turtle_voll":
            stufen = preis + n * np.array([0.5, 1.0, 1.5])
            bisher = np.maximum.accumulate(hoch, axis=1)
            erreicht = (bisher[:, :, None] >= stufen[:, None, :]).sum(axis=2)
        gestern = np.hstack([np.zeros((len(kauf), 1)), erreicht[:, :-1]])
        stop = np.maximum(preis + (0.5 * gestern - 2) * n, k["tief20"][ort - 1])

    raus_stop, raus_ziel = (tief <= stop) & lebt, (hoch >= ziel) & lebt
    raus = raus_stop | raus_ziel
    ende = np.where(raus.any(axis=1), raus.argmax(axis=1), letzter)
    verkauf = np.where(raus_stop[zeile, ende], np.minimum(auf, stop)[zeile, ende],
                       np.where(raus_ziel[zeile, ende], np.maximum(auf, ziel)[zeile, ende], schluss[zeile, ende]))

    tag = np.arange(TAGE)
    aktien_vortag, dazu_geld, dazu_gewinn = np.repeat(1 / preis, TAGE, axis=1), np.zeros(ort.shape), np.zeros(ort.shape)
    einheiten = np.ones(len(kauf))
    for s in range(stufen.shape[1]):
        marke = stufen[:, s][:, None]
        beruehrt = (tief <= marke) if regel == "verbilligen" else (hoch >= marke)
        erster = np.where(beruehrt.any(axis=1), beruehrt.argmax(axis=1), TAGE)
        ja = erster < ende  # nicht am Tag des Verkaufs, nicht am letzten Tag
        z, t = zeile[ja], erster[ja]
        kurs = np.minimum(auf[z, t], marke[z, 0]) if regel == "verbilligen" else np.maximum(auf[z, t], marke[z, 0])
        stueck = 1 / preis[z, 0] if regel == "turtle_voll" else 1 / kurs
        einheiten[z] += 1
        dazu_geld[z, t] += stueck * kurs
        dazu_gewinn[z, t] += stueck * (schluss[z, t] - kurs)
        spaeter = tag[None, :] > t[:, None]
        aktien_vortag[z] += spaeter * stueck[:, None]

    laeuft = tag[None, :] <= ende[:, None]
    am_ende = tag[None, :] == ende[:, None]
    schluss_heute = np.where(am_ende, verkauf[:, None], schluss)
    gewinn = np.where(laeuft, aktien_vortag * (schluss_heute - vortag) + dazu_gewinn, 0.0)
    # Ohne die Zukäufe von heute: Sie fallen auf Tage mit großer Bewegung und verdünnten sonst nur deren Rendite
    basis = np.where(laeuft, aktien_vortag * vortag, 0.0)
    gebuehr = np.where(laeuft, dazu_geld * kosten, 0.0)
    gebuehr[:, 0] += kosten
    gebuehr[zeile, ende] += aktien_vortag[zeile, ende] * verkauf * kosten
    return {"ort": ort, "laeuft": laeuft, "gewinn": gewinn, "basis": basis, "gebuehr": gebuehr, "tage": ende + 1,
            "netto": (gewinn - gebuehr).sum(axis=1) / (1 + dazu_geld.sum(axis=1)), "einheiten": einheiten}


def eine_aktie(auftrag) -> tuple[np.ndarray, dict]:
    i, o, h, l, c, darf, kosten = auftrag  # noqa: E741
    k = kennzahlen(o, h, l, c)
    kauf = np.flatnonzero(darf & np.isfinite(k["atr10"]) & np.isfinite(k["n"]) & np.isfinite(k["tief20"]))
    kauf = kauf[kauf < len(c) - 1]
    out = {}
    if len(kauf):
        for regel in REGELN:
            p = positionen(regel, o, h, l, c, k, kauf, kosten)
            wo = p["ort"][p["laeuft"]]
            summe = {x: np.bincount(wo, p[x][p["laeuft"]], len(c)) for x in ("gewinn", "basis", "gebuehr")}
            out[regel] = {**summe, "offen": np.bincount(wo, minlength=len(c)), "netto": p["netto"], "tage": p["tage"], "einheiten": p["einheiten"]}
    return i, out


def kauftage(tage: pd.DatetimeIndex, ab: str = tr.AB) -> np.ndarray:
    """Erster Handelstag jeder Woche."""
    kw = tage.to_period("W")
    return np.r_[False, kw[1:] != kw[:-1]] & np.asarray(tage >= ab)


def sammeln(wide: dict, mitglied: np.ndarray, kosten: float, kerne: int = tr.KERNE, ab: str = tr.AB) -> dict:
    tage = wide["close"].index
    felder = {x: wide[x].to_numpy() for x in ("open", "high", "low", "close")}
    gestern = np.vstack([np.zeros((1, mitglied.shape[1]), bool), mitglied[:-1]])
    darf = gestern & kauftage(tage, ab)[:, None]
    auftraege = []
    for j in np.flatnonzero(darf.any(axis=0)):
        i = np.flatnonzero(np.isfinite(np.column_stack([f[:, j] for f in felder.values()])).all(axis=1))
        if len(i) > 20:  # ein Kauf braucht 20 Kurstage, kürzere Reihen können keinen haben
            auftraege.append((i, *(felder[x][i, j] for x in ("open", "high", "low", "close")), darf[i, j], kosten))
    if kerne > 1:
        with ProcessPoolExecutor(kerne) as pool:
            fertig = list(pool.map(eine_aktie, auftraege, chunksize=4))
    else:
        fertig = [eine_aktie(x) for x in auftraege]
    out = {}
    for regel in REGELN:
        s = {x: np.zeros(len(tage)) for x in ("gewinn", "basis", "gebuehr", "offen")}
        je = {x: [] for x in ("netto", "tage", "einheiten")}
        for i, e in fertig:
            if regel in e:
                for x in s:
                    s[x][i] += e[regel][x]
                for x in je:
                    je[x].append(e[regel][x])
        with np.errstate(invalid="ignore", divide="ignore"):
            brutto, netto = np.nan_to_num(s["gewinn"] / s["basis"]), np.nan_to_num((s["gewinn"] - s["gebuehr"]) / s["basis"])
        out[regel] = {"brutto": brutto, "rendite": netto, "offen": s["offen"], **{x: np.concatenate(v) for x, v in je.items()}}
    return out


def unterschied(a: np.ndarray, b: np.ndarray, markt: np.ndarray, vorher: np.ndarray) -> dict:
    alpha, t, beta = md.alpha(a - b, markt)
    return {"alpha": alpha, "t": t, "beta": beta, "haelften": [md.alpha((a - b)[m], markt[m])[0] for m in (vorher, ~vorher)]}


def urteil(e: dict) -> str:
    if e["t"] >= 2 and min(e["haelften"]) > 0:
        return "belegt" if e["t"] >= 3 else "hilft"
    return "schadet" if e["t"] <= -2 and max(e["haelften"]) < 0 else "kein Unterschied belegt"


def gleicher_rueckgang(halten: np.ndarray, zins: np.ndarray, rueckgang: float) -> tuple[float, float]:
    """(fester Anteil, Rendite pro Jahr) des Haltens, das genauso tief fällt."""
    unten, oben = 0.0, 1.0
    for _ in range(40):
        w = (unten + oben) / 2
        unten, oben = (w, oben) if tr.verlauf(w * halten + (1 - w) * zins)[1] > rueckgang else (unten, w)
    return unten, tr.verlauf(unten * halten + (1 - unten) * zins)[0]


def schutz(regel: dict, halten: dict, markt: np.ndarray, zins: np.ndarray, vorher: np.ndarray) -> dict:
    """Ausgestopptes Geld liegt auf dem Konto. Verglichen mit Halten in derselben durchschnittlichen Höhe."""
    anteil = regel["offen"] / np.maximum(halten["offen"], 1)
    out = {"anteil": float(anteil.mean())}
    mit = anteil * regel["rendite"] + (1 - anteil) * zins
    fest = anteil.mean() * halten["rendite"] + (1 - anteil.mean()) * zins
    out["regel"], out["fest"] = tr.verlauf(mit), tr.verlauf(fest)
    out["haelften"] = [tr.verlauf(mit[m])[1] / tr.verlauf(fest[m])[1] for m in (vorher, ~vorher)]
    # Erst nach dem Ergebnis dazugekommen, nur zur Ansicht
    out["alpha"] = unterschied(mit, zins, markt, vorher)
    out["gleich"] = gleicher_rueckgang(halten["rendite"], zins, out["regel"][1])
    out["schuetzt"] = max(out["haelften"]) <= 0.9 and out["regel"][0] >= out["fest"][0]
    return out


def rechnen(wide: dict, mitglied: np.ndarray, zins: np.ndarray, kosten: float = tr.KOSTEN, kerne: int = tr.KERNE, ab: str = tr.AB, mitte: str = tr.MITTE) -> dict:
    tage = wide["close"].index
    alle = sammeln(wide, mitglied, kosten, kerne, ab)
    rend = wide["close"].pct_change(fill_method=None).to_numpy()
    gestern = np.vstack([np.zeros((1, mitglied.shape[1]), bool), mitglied[:-1]])
    markt = np.r_[0.0, np.nan_to_num(np.nanmean(np.where(gestern, rend, np.nan)[1:], axis=1))]
    # Die Rechnung beginnt am Tag nach dem ersten Kauf
    erster = int(np.flatnonzero(alle["halten"]["offen"])[0])
    m, z, vorher = (markt - zins)[erster:], zins[erster:], np.asarray(tage[erster:] < mitte)
    alle = {n: {k: v[erster:] if k in ("brutto", "rendite", "offen") else v for k, v in e.items()} for n, e in alle.items()}
    vergleiche = {n: {**unterschied(alle[n]["rendite"], alle[g]["rendite"], m, vorher),
                      "brutto": unterschied(alle[n]["brutto"], alle[g]["brutto"], m, vorher)} for n, g in {**VERGLEICHE, **ANSICHT}.items()}
    allein = {n: {**unterschied(e["rendite"], z, m, vorher), "verlauf": tr.verlauf(e["rendite"])} for n, e in alle.items()}
    je_kauf = {n: {"kaeufe": len(e["netto"]), "gewinner": float((e["netto"] > 0).mean()), "netto": float(e["netto"].mean()), "minus20": float((e["netto"] < -0.2).mean()),
                   "minus50": float((e["netto"] < -0.5).mean()), "tage": float(e["tage"].mean()), "einheiten": float(e["einheiten"].mean())} for n, e in alle.items()}
    return {"vergleiche": vergleiche, "allein": allein, "je_kauf": je_kauf, "schutz": {n: schutz(alle[n], alle["halten"], m, z, vorher) for n in STOPS},
            "markt": tr.verlauf(markt[erster:]), "von": tage[erster], "bis": tage[-1]}


def bericht(e: dict) -> str:
    p, z = md.pct, md.num
    out = [f"{e['von']:%d.%m.%Y} bis {e['bis']:%d.%m.%Y}, alle Aktien gleich gewichtet: {p(e['markt'][0])} pro Jahr, größter Rückgang {p(e['markt'][1])}.", "",
           "| Regel | gegen | Unterschied pro Jahr | t | Hälften | ohne Kosten (t) | Urteil |", "| --- |" + " --- |" * 6]
    for n, g in {**VERGLEICHE, **ANSICHT}.items():
        v = e["vergleiche"][n]
        out.append(f"| {n} | {g} | {p(v['alpha'], 2)} | {z(v['t'])} | {p(v['haelften'][0], 2)} und {p(v['haelften'][1], 2)} | {p(v['brutto']['alpha'], 2)} ({z(v['brutto']['t'])}) | "
                   f"{urteil(v) if n in VERGLEICHE else 'zur Ansicht: ' + urteil(v)} |")
    out += ["", "| Regel | Rendite pro Jahr auf das eingesetzte Geld | Alpha (t) | Käufe | Gewinner | netto je Kauf | über 20 % Verlust | über 50 % Verlust | Tage | Einheiten |", "| --- |" + " --- |" * 9]
    for n in REGELN:
        a, j = e["allein"][n], e["je_kauf"][n]
        out.append(f"| {n} | {p(a['verlauf'][0], 2)} | {p(a['alpha'], 2)} ({z(a['t'])}) | {j['kaeufe']} | {z(j['gewinner'] * 100, 1)} % | {p(j['netto'], 2)} | {z(j['minus20'] * 100, 1)} % | "
                   f"{z(j['minus50'] * 100, 1)} % | {z(j['tage'], 1)} | {z(j['einheiten'])} |")
    out += ["", "| Regel | investiert | Rendite pro Jahr | größter Rückgang | fester Anteil: Rendite | größter Rückgang | Rückgang im Verhältnis, Hälften | schützt |", "| --- |" + " --- |" * 7]
    for n in STOPS:
        s = e["schutz"][n]
        out.append(f"| {n} | {z(s['anteil'] * 100, 1)} % | {p(s['regel'][0], 2)} | {p(s['regel'][1])} | {p(s['fest'][0], 2)} | {p(s['fest'][1])} | {z(s['haelften'][0])} und {z(s['haelften'][1])} | "
                   f"{'ja' if s['schuetzt'] else 'nein'} |")
    out += ["", "| Regel, zur Ansicht | Alpha des Depots (t) | Hälften | Beta | Halten mit gleichem Rückgang: Anteil | Rendite pro Jahr |", "| --- |" + " --- |" * 5]
    for n in STOPS:
        s = e["schutz"][n]
        a = s["alpha"]
        out.append(f"| {n} | {p(a['alpha'], 2)} ({z(a['t'])}) | {p(a['haelften'][0], 2)} und {p(a['haelften'][1], 2)} | {z(a['beta'])} | {z(s['gleich'][0] * 100, 1)} % | {p(s['gleich'][1], 2)} |")
    return "\n".join(out)


def main(folder: Path) -> str:
    wide, _ = md.read_prices(folder)
    wide = {k: v.loc[:tr.BIS] for k, v in wide.items()}
    fehler = md.clean(wide)
    tage = wide["close"].index
    mitglied, _ = md.member_table(json.loads((folder / "mitglieder.json").read_text()), tage, list(wide["close"].columns))
    gut = md.trusted(mitglied, wide["close"]).to_numpy()
    zins = tr.zins_je_tag(folder / "trader" / "fonds" / "%5EIRX.csv.gz", tage)
    return f"## Geldregeln auf Käufen ohne Meinung\n\n{fehler} Datenfehler entfernt, Kosten {md.pct(tr.KOSTEN, 2)} je Kauf und je Verkauf.\n\n{bericht(rechnen(wide, gut, zins))}\n"


if __name__ == "__main__":
    text = main(Path(sys.argv[1]).expanduser())
    if len(sys.argv) > 2:
        Path(sys.argv[2]).expanduser().write_text(text)
    print(text)
