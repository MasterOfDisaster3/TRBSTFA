"""Steigen tief gefallene Aktien, wenn die Steuerverkäufe Ende Dezember vorbei sind? Einmal auf anderen Jahren, einmal auf anderen Aktien.

    python jahreswechsel.py jahre FRENCH [ERGEBNIS.json]
    python jahreswechsel.py aktien QUELLE GEGENPROBE [ERGEBNIS.json]
    python jahreswechsel.py nachtrag FRENCH QUELLE GEGENPROBE [ERGEBNIS.json]

Der Prüfplan steht in README.md und gilt vor dem ersten Lauf. Schreibt Ergebnisse, keine Kurse.
"""

from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import fmean

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "haltedauer"))
import haltedauer as h  # noqa: E402

TAGE, BETA_TAGE, REST, KOSTEN = (5, 10, 20), 250, 5, 0.34
SCHWELLE = h.w.SIGNIFIKANT / len(TAGE)
ZEITEN = {"1927 bis 2002": (1927, 2002), "1983 bis 2002": (1983, 2002), "1927 bis 1962": (1927, 1962), "1963 bis 1982": (1963, 1982), "2003 bis 2023": (2003, 2023)}
# Spalten der 25 Gruppen: je Größenfünftel (klein nach groß) fünf Gruppen, vom größten Verlierer zum größten Gewinner
GRUPPEN = {"große Verlierer": (15, 20), "große Gewinner": (19, 24), "kleine Verlierer": (0, 5)}
SPAET, SCHLUSS = 2, 2023  # Nachtrag: später Einstieg, und ab diesem Jahreswechsel die Schlussprüfung
AUSSTIEGE = {"ohne_stop": tuple(f"{n} Tage" for n in TAGE), "mit_stop": ("10 Tage mit Stop", "20 Tage mit Stop")}


def tabelle(datei: Path, ueberschrift: str = "") -> tuple[list[str], dict[date, list[float | None]]]:
    """(Spaltennamen, Werte je Tag in %) der ersten Tabelle nach der Überschrift."""
    zeilen = iter(datei.read_text(encoding="latin-1").splitlines())
    if ueberschrift:
        next(z for z in zeilen if ueberschrift in z)
    spalten = next(z for z in zeilen if z.startswith(","))
    out = {}
    for z in zeilen:
        tag, *werte = (x.strip() for x in z.split(","))
        if not (len(tag) == 8 and tag.isdigit()):
            break
        out[date(int(tag[:4]), int(tag[4:6]), int(tag[6:]))] = [None if float(x) <= -99 else float(x) for x in werte if x]
    return [x.strip() for x in spalten.split(",")[1:]], out


def rest(tag: date) -> int:
    """Wochentage, die der Monat nach diesem Tag noch hat, gezählt wie `tage_bis_monatsende` in rules.py."""
    zahl, d = 0, tag + timedelta(days=1)
    while d.month == tag.month:
        zahl, d = zahl + (d.weekday() < 5), d + timedelta(days=1)
    return zahl


def signaltage(tage: list[date], hoechstens: int = REST) -> list[int]:
    return [i for i in range(1, len(tage)) if rest(tage[i]) <= hoechstens and (rest(tage[i - 1]) > hoechstens or tage[i - 1].month != tage[i].month)]


def beta(gruppe: list[float], markt: list[float]) -> float:
    g, m = fmean(gruppe), fmean(markt)
    return sum((x - g) * (y - m) for x, y in zip(gruppe, markt)) / sum((y - m) ** 2 for y in markt)


def monatsenden(tage: list[date], gruppe: list[float], markt: list[float], hoechstens: int = REST) -> dict[int, dict[tuple[int, int], float]]:
    """Je Haltedauer und (Jahr, Monat): Rendite der Gruppe über ihrem Anteil am Markt, ab dem Schluss des Tages nach dem Signal."""
    out = {n: {} for n in TAGE}
    for i in signaltage(tage, hoechstens):
        if i < BETA_TAGE:
            continue
        b = beta(gruppe[i - BETA_TAGE + 1:i + 1], markt[i - BETA_TAGE + 1:i + 1])
        for n in TAGE:
            if i + 1 + n < len(tage):
                out[n][tage[i].year, tage[i].month] = sum(gruppe[t] - b * markt[t] for t in range(i + 2, i + 2 + n))
    return out


def abstand(dezember: dict[int, float], sonst: dict[int, list[float]], von: int = 0, bis: int = 9999) -> dict:
    """Je Jahr eine Zahl: Jahreswechsel minus Mittel der anderen Monatsenden."""
    jahre = {j: x - fmean(sonst[j]) for j, x in sorted(dezember.items()) if von <= j <= bis and sonst.get(j)}
    if not jahre:
        return {"jahre": 0}
    mittel, p = h.w.beleg(list(jahre.items()))
    return {"jahre": len(jahre), "jahreswechsel_pct": _r(fmean(dezember[j] for j in jahre)), "sonst_pct": _r(fmean(fmean(sonst[j]) for j in jahre)),
            "abstand_pct": _r(mittel), "p": None if p is None else round(p, 4), "jahre_im_plus": sum(x > 0 for x in jahre.values())}


def _r(x: float) -> float:
    return round(x, 2)


def ueber_markt(gruppen: dict, faktoren: dict, spalten: tuple[int, ...], bis: int) -> tuple[list[date], list[float], list[float]]:
    """(Tage, Gruppe, Markt), beide über dem Zins. faktoren: Spalten Mkt-RF, SMB, HML, RF."""
    tage = [t for t in sorted(gruppen) if t.year <= bis and t in faktoren and None not in [gruppen[t][s] for s in spalten]]
    return tage, [fmean(gruppen[t][s] for s in spalten) - faktoren[t][-1] for t in tage], [faktoren[t][0] for t in tage]


def teilen(werte: dict[tuple[int, int], float]) -> tuple[dict[int, float], dict[int, list[float]]]:
    """(Jahreswechsel je Jahr, die anderen Monatsenden je Jahr)"""
    sonst = defaultdict(list)
    for (jahr, monat), x in werte.items():
        if monat < 12:
            sonst[jahr].append(x)
    return {jahr: x for (jahr, monat), x in werte.items() if monat == 12}, sonst


def jahre_rechnen(gruppen: dict[date, list[float | None]], faktoren: dict[date, list[float | None]], hoechstens: int = REST) -> dict:
    out = {}
    for name, spalten in GRUPPEN.items():
        je_monat = monatsenden(*ueber_markt(gruppen, faktoren, spalten, h.w.GRENZE.year - 1), hoechstens)
        out[name] = {}
        for n, werte in je_monat.items():
            dezember, sonst = teilen(werte)
            out[name][f"{n} Tage"] = {**{z: abstand(dezember, sonst, *grenzen) for z, grenzen in ZEITEN.items()},
                                      "je_monatsende_bis_2002": {m: _r(fmean(v)) for m in range(1, 13) if (v := [x for (j, k), x in werte.items() if k == m and j <= 2002])}}
    zeit, spaet = list(ZEITEN)[:2]
    out["bestanden"] = [t for t, z in out["große Verlierer"].items() if z[zeit].get("p") is not None and z[zeit]["abstand_pct"] > 0 and z[zeit]["p"] <= SCHWELLE
                        and z[spaet].get("abstand_pct", 0) > KOSTEN]
    return out


def verlauf(gruppen: dict, faktoren: dict, von: int, bis: int) -> dict[int, float]:
    """Mittel je Handelstag um den letzten Dezembertag (0): Rendite der großen Verlierer über ihrem Anteil am Markt."""
    tage, reihe, markt = ueber_markt(gruppen, faktoren, GRUPPEN["große Verlierer"], h.w.GRENZE.year - 1)
    out = defaultdict(list)
    for i in range(BETA_TAGE + 30, len(tage) - 20):
        if tage[i].month == 12 and tage[i + 1].month == 1 and von <= tage[i].year <= bis:
            b = beta(reihe[i - BETA_TAGE - 20:i - 20], markt[i - BETA_TAGE - 20:i - 20])
            for d in range(-15, 21):
                out[d].append(reihe[i + d] - b * markt[i + d])
    return {d: _r(fmean(x)) for d, x in sorted(out.items())}


def lage(dezember: bool, hoechstens: int = REST) -> dict:
    v = lambda links, vergleich, rechts: {"links": links, "vergleich": vergleich, "rechts": rechts}
    return {"alle": [v({"groesse": "monat"}, ">=" if dezember else "<=", 12 if dezember else 11), v({"groesse": "tage_bis_monatsende"}, "<=", hoechstens),
                     v({"groesse": "abstand_hoch_pct", "n": 250}, "<", -30)]}


def je_jahr(feld: h.Feld, node, ausstieg: str) -> dict[int, list[float]]:
    zeilen, out = h.kaeufe(feld, *h.signale(feld, node), ausstieg)[0], defaultdict(list)
    for z in zeilen:
        if z["aehnlich"] is not None:
            out[z["halbjahr"][0]].append(z["aehnlich"])
    return out


def aktien_rechnen(teile, proben: int = 5, hoechstens: int = REST) -> dict:
    feld, out = h.Feld(teile), {}
    dezember, sonst = (h.rules.bedingung(lage(x, hoechstens)) for x in (True, False))
    for ausstieg in AUSSTIEGE["ohne_stop"]:
        out[ausstieg] = abstand({j: fmean(x) for j, x in je_jahr(feld, dezember, ausstieg).items()}, je_jahr(feld, sonst, ausstieg))
    regel = {}
    belegt, faelle = h.signale(feld, dezember)
    zufall = random.Random(2026)
    for ausstieg in ("wie der Bot", *AUSSTIEGE["ohne_stop"], *AUSSTIEGE["mit_stop"]):
        regel[ausstieg] = {**h.messen(feld, belegt, faelle, ausstieg),
                           "kontrolle": [{k: m.get(k) for k in ("aehnlich_pct", "aehnlich_p", "markt_pct", "markt_p")}
                                         for m in (h.kontrolle(feld, belegt, faelle, ausstieg, zufall) for _ in range(proben))]}
    ja = lambda m: m.get("markt_p") is not None and m["markt_pct"] > 0 and m["markt_p"] <= h.w.SIGNIFIKANT / len(AUSSTIEGE["mit_stop"])
    return {"aktien": len(teile), "zeitraum": h.w.Werkstatt.zeitraum(teile), "gegen_andere_monatsenden": out, "regel": regel,
            "information": [a for a, z in out.items() if z.get("p") is not None and z["abstand_pct"] > 0 and z["p"] <= SCHWELLE],
            "handelbar": [a for a in AUSSTIEGE["mit_stop"] if ja(regel[a])]}


def oeffnen() -> None:
    """Nur für die Schlussprüfung: Sie sieht die verdeckten Jahre ab 2024 einmal."""
    import bauen
    h.gegenprobe.GRENZE, bauen.ENDE = datetime(9999, 1, 1, tzinfo=timezone.utc), "9999-12-31"


def schluss_jahre(gruppen: dict, faktoren: dict) -> dict:
    """Je Haltedauer und Jahr der Abstand der verdeckten Jahreswechsel zu den anderen Monatsenden."""
    werte = monatsenden(*ueber_markt(gruppen, faktoren, GRUPPEN["große Verlierer"], 9999))
    out = {}
    for n in TAGE:
        dezember, sonst = teilen(werte[n])
        out[f"{n} Tage"] = {j: _r(x - fmean(sonst[j])) for j, x in sorted(dezember.items()) if j >= SCHLUSS}
    return out


def schluss_aktien(teile) -> dict:
    """Je Ausstieg und Jahr: Käufe, gegen ähnliche Aktien, gegen den Markt nach Kosten."""
    feld, out = h.Feld(teile), {}
    belegt, faelle = h.signale(feld, h.rules.bedingung(lage(True)))
    faelle = [(nr, t) for nr, t in faelle if feld.teile[nr].bars[t].time.year >= SCHLUSS]
    for ausstieg in ("wie der Bot", *AUSSTIEGE["ohne_stop"], *AUSSTIEGE["mit_stop"]):
        je = defaultdict(list)
        for z in h.kaeufe(feld, belegt, faelle, ausstieg)[0]:
            je[z["halbjahr"][0]].append(z)
        out[ausstieg] = {j: {"kaeufe": len(zz), "markt_pct": _r(fmean(z["markt"] for z in zz)), "netto_pct": _r(fmean(z["netto"] for z in zz)),
                             "aehnlich_pct": _r(fmean(x)) if (x := [z["aehnlich"] for z in zz if z["aehnlich"] is not None]) else None} for j, zz in sorted(je.items())}
    return out


def nachtrag(gruppen: dict, faktoren: dict, quelle: Path, ordner: Path) -> dict:
    spaet = {"jahre": jahre_rechnen(gruppen, faktoren, SPAET), "aktien": aktien_rechnen(h.aktien(quelle, ordner)[0].abschnitte(), hoechstens=SPAET)}
    a, b = spaet["jahre"]["große Verlierer"]["5 Tage"], spaet["aktien"]["gegen_andere_monatsenden"]["5 Tage"]
    ja = lambda z: z["abstand_pct"] > 0 and z["p"] <= h.w.SIGNIFIKANT
    spaet["bestanden"] = ja(a["1927 bis 2002"]) and a["1983 bis 2002"]["abstand_pct"] > KOSTEN and ja(b)
    oeffnen()
    alle = h.gegenprobe.Gegenprobe(*h.rest(quelle, set()), h.MAX_STOP)
    schluss = {"jahre": schluss_jahre(gruppen, faktoren), "aktien": schluss_aktien(alle.abschnitte()), "zahl_aktien": len(alle)}
    mittel = {"jahre, 5 Tage": fmean(schluss["jahre"]["5 Tage"].values()), **{a: fmean(z["markt_pct"] for z in schluss["aktien"][a].values()) for a in AUSSTIEGE["mit_stop"]}}
    return {"später Einstieg": spaet, "Schlussprüfung": {**schluss, "mittel": {k: _r(x) for k, x in mittel.items()}, "bestanden": min(mittel.values()) > 0},
            "Verlauf um Neujahr": {"1983 bis 2002": verlauf(gruppen, faktoren, 1983, 2002), "2003 bis 2022": verlauf(gruppen, faktoren, 2003, 2022)}}


def french(ordner: Path) -> tuple[dict, dict]:
    datei = lambda muster: next(x for x in sorted(ordner.rglob("*")) if x.suffix.lower() == ".csv" and muster in x.name)
    spalten, gruppen = tabelle(datei("25_Portfolios_ME_Prior"), "Value Weight")
    assert len(spalten) == 25 and "LoPRIOR" in spalten[0] and "LoPRIOR" in spalten[20] and "HiPRIOR" in spalten[24], spalten
    namen, faktoren = tabelle(datei("F-F_Research_Data_Factors"))
    assert namen[0] == "Mkt-RF" and namen[-1] == "RF", namen
    return gruppen, faktoren


def main() -> None:
    was, *orte = sys.argv[1:]
    if was == "jahre":
        ergebnis = jahre_rechnen(*french(Path(orte.pop(0)).expanduser()))
    elif was == "nachtrag":
        ergebnis = nachtrag(*french(Path(orte.pop(0)).expanduser()), *(Path(orte.pop(0)).expanduser() for _ in range(2)))
    else:
        neu, alt = h.aktien(*(Path(orte.pop(0)).expanduser() for _ in range(2)))
        ergebnis = {"entscheidend": aktien_rechnen(neu.abschnitte()), "zum Vergleich, die 200": aktien_rechnen(alt.abschnitte())}
    if orte:
        Path(orte[0]).write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(ergebnis, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
