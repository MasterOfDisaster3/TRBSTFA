"""Steigen tief gefallene Aktien, wenn die Steuerverkäufe Ende Dezember vorbei sind? Einmal auf anderen Jahren, einmal auf anderen Aktien.

    python jahreswechsel.py jahre FRENCH [ERGEBNIS.json]
    python jahreswechsel.py aktien QUELLE GEGENPROBE [ERGEBNIS.json]

Der Prüfplan steht in README.md und gilt vor dem ersten Lauf. Schreibt Ergebnisse, keine Kurse.
"""

from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from statistics import fmean

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "haltedauer"))
import haltedauer as h  # noqa: E402

TAGE, BETA_TAGE, REST, KOSTEN = (5, 10, 20), 250, 5, 0.34
SCHWELLE = h.w.SIGNIFIKANT / len(TAGE)
ZEITEN = {"1927 bis 2002": (1927, 2002), "1983 bis 2002": (1983, 2002), "1927 bis 1962": (1927, 1962), "1963 bis 1982": (1963, 1982), "2003 bis 2023": (2003, 2023)}
# Spalten der 25 Gruppen: je Größenfünftel (klein nach groß) fünf Gruppen, vom größten Verlierer zum größten Gewinner
GRUPPEN = {"große Verlierer": (15, 20), "große Gewinner": (19, 24), "kleine Verlierer": (0, 5)}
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


def signaltage(tage: list[date]) -> list[int]:
    return [i for i in range(1, len(tage)) if rest(tage[i]) <= REST and (rest(tage[i - 1]) > REST or tage[i - 1].month != tage[i].month)]


def beta(gruppe: list[float], markt: list[float]) -> float:
    g, m = fmean(gruppe), fmean(markt)
    return sum((x - g) * (y - m) for x, y in zip(gruppe, markt)) / sum((y - m) ** 2 for y in markt)


def monatsenden(tage: list[date], gruppe: list[float], markt: list[float]) -> dict[int, dict[tuple[int, int], float]]:
    """Je Haltedauer und (Jahr, Monat): Rendite der Gruppe über ihrem Anteil am Markt, ab dem Schluss des Tages nach dem Signal."""
    out = {n: {} for n in TAGE}
    for i in signaltage(tage):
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


def jahre_rechnen(gruppen: dict[date, list[float | None]], faktoren: dict[date, list[float | None]]) -> dict:
    """faktoren: Spalten Mkt-RF, SMB, HML, RF. Gerechnet wird mit Renditen über dem Zins."""
    out = {}
    for name, spalten in GRUPPEN.items():
        tage = [t for t in sorted(gruppen) if t.year < h.w.GRENZE.year and t in faktoren and None not in [gruppen[t][s] for s in spalten]]
        reihe, markt = [fmean(gruppen[t][s] for s in spalten) - faktoren[t][-1] for t in tage], [faktoren[t][0] for t in tage]
        je_monat = monatsenden(tage, reihe, markt)
        out[name] = {}
        for n, werte in je_monat.items():
            sonst = defaultdict(list)
            for (jahr, monat), x in werte.items():
                if monat < 12:
                    sonst[jahr].append(x)
            dezember = {jahr: x for (jahr, monat), x in werte.items() if monat == 12}
            out[name][f"{n} Tage"] = {**{z: abstand(dezember, sonst, *grenzen) for z, grenzen in ZEITEN.items()},
                                      "je_monatsende_bis_2002": {m: _r(fmean(v)) for m in range(1, 13) if (v := [x for (j, k), x in werte.items() if k == m and j <= 2002])}}
    zeit, spaet = list(ZEITEN)[:2]
    out["bestanden"] = [t for t, z in out["große Verlierer"].items() if z[zeit].get("p") is not None and z[zeit]["abstand_pct"] > 0 and z[zeit]["p"] <= SCHWELLE
                        and z[spaet].get("abstand_pct", 0) > KOSTEN]
    return out


def lage(dezember: bool) -> dict:
    v = lambda links, vergleich, rechts: {"links": links, "vergleich": vergleich, "rechts": rechts}
    return {"alle": [v({"groesse": "monat"}, ">=" if dezember else "<=", 12 if dezember else 11), v({"groesse": "tage_bis_monatsende"}, "<=", REST),
                     v({"groesse": "abstand_hoch_pct", "n": 250}, "<", -30)]}


def je_jahr(feld: h.Feld, node, ausstieg: str) -> dict[int, list[float]]:
    zeilen, out = h.kaeufe(feld, *h.signale(feld, node), ausstieg)[0], defaultdict(list)
    for z in zeilen:
        if z["aehnlich"] is not None:
            out[z["halbjahr"][0]].append(z["aehnlich"])
    return out


def aktien_rechnen(teile, proben: int = 5) -> dict:
    feld, out = h.Feld(teile), {}
    dezember, sonst = (h.rules.bedingung(lage(x)) for x in (True, False))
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


def main() -> None:
    was, *orte = sys.argv[1:]
    if was == "jahre":
        ordner = Path(orte.pop(0)).expanduser()
        datei = lambda muster: next(x for x in sorted(ordner.rglob("*")) if x.suffix.lower() == ".csv" and muster in x.name)
        spalten, gruppen = tabelle(datei("25_Portfolios_ME_Prior"), "Value Weight")
        assert len(spalten) == 25 and "LoPRIOR" in spalten[0] and "LoPRIOR" in spalten[20] and "HiPRIOR" in spalten[24], spalten
        namen, faktoren = tabelle(datei("F-F_Research_Data_Factors"))
        assert namen[0] == "Mkt-RF" and namen[-1] == "RF", namen
        ergebnis = jahre_rechnen(gruppen, faktoren)
    else:
        neu, alt = h.aktien(*(Path(orte.pop(0)).expanduser() for _ in range(2)))
        ergebnis = {"entscheidend": aktien_rechnen(neu.abschnitte()), "zum Vergleich, die 200": aktien_rechnen(alt.abschnitte())}
    if orte:
        Path(orte[0]).write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(ergebnis, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
