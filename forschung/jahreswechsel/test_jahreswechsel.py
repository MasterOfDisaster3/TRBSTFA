"""Selbsttest ohne echte Kurse: Zufall bleibt Zufall, ein eingebauter Jahreswechsel-Effekt wird gefunden.

    python test_jahreswechsel.py [Zufallsmärkte]
"""

import math
import random
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import jahreswechsel as j
from trbstfa import gegenprobe
from trbstfa.models import Bar


def handelstage(von: int, bis: int) -> list[date]:
    return [d for i in range((date(bis, 12, 31) - date(von, 1, 1)).days + 1) if (d := date(von, 1, 1) + timedelta(days=i)).weekday() < 5]


def nach_neujahr(tag: date) -> bool:
    return (tag.month, tag.day) >= (12, 28) or (tag.month == 1 and tag.day <= 14)


def french(ordner: Path, seed: int, effekt: float = 0.0, von: int = 1926, bis: int = 2025) -> None:
    """Zwei Dateien im Aufbau der Datenbibliothek. Verlierer hängen stärker am Markt, und der Markt steigt um Neujahr: Das allein ist kein Effekt."""
    r, gruppen, faktoren = random.Random(seed), [], []
    for tag in handelstage(von, bis):
        markt = r.gauss(0.03 + 0.15 * nach_neujahr(tag), 1.0)
        werte = [(1.5 - 0.1 * (g % 5)) * markt + r.gauss(0, 0.6) + (effekt if g in (15, 20) and nach_neujahr(tag) else 0) for g in range(25)]
        gruppen.append(f"{tag:%Y%m%d}," + ",".join(f"{x + 0.01:7.2f}" for x in werte))
        faktoren.append(f"{tag:%Y%m%d},{markt:7.2f},   0.00,   0.00,   0.010")
    namen = [f"{('SMALL', 'ME2', 'ME3', 'ME4', 'BIG')[g // 5]} {('LoPRIOR', 'PRIOR2', 'PRIOR3', 'PRIOR4', 'HiPRIOR')[g % 5]}" for g in range(25)]
    leer = "19251231," + ",".join(["-99.99"] * 25)
    (ordner / "25_Portfolios_ME_Prior_12_2_Daily.csv").write_text("\n".join(
        ["Text, der stört", "", "  Average Value Weighted Returns -- Daily", "," + ",".join(namen), leer, *gruppen, "", "  Average Equal Weighted Returns -- Daily",
         "," + ",".join(namen), "19260101," + ",".join(["9.99"] * 25), ""]), encoding="latin-1")
    (ordner / "F-F_Research_Data_Factors_daily.csv").write_text("\n".join(["Text", "", ",Mkt-RF,SMB,HML,RF", *faktoren, "", "Copyright"]), encoding="latin-1")


def daten(seed: int, effekt: float = 0.0) -> tuple[dict, dict]:
    with tempfile.TemporaryDirectory() as name:
        french(Path(name), seed, effekt)
        gruppen, faktoren = j.french(Path(name))
    assert len(gruppen) == len(faktoren) + 1 and gruppen[date(1925, 12, 31)] == [None] * 25  # nur die erste Tabelle, Lücken erkannt
    return gruppen, faktoren


def jahre(seed: int, effekt: float = 0.0) -> dict:
    return j.jahre_rechnen(*daten(seed, effekt))


def aktien(seed: int, effekt: float = 0.0, zahl: int = 60, bis: int = 2022) -> list:
    """effekt: zusätzlicher Anstieg je Tag um Neujahr, wenn die Aktie Weihnachten über 30 % unter ihrem Hoch stand."""
    r, tage, out = random.Random(seed), handelstage(2003, bis), {}
    markt = [r.gauss(0.0003, 0.01) for _ in tage]
    for i in range(zahl):
        breite, c, bars, tief = r.uniform(0.012, 0.025), 100.0, [], False
        for t, tag in enumerate(tage):
            if (tag.month, tag.day) == (12, 24) or (tag.month, tag.day) == (12, 23):
                tief = c < 0.7 * max(b.high for b in bars[-250:])
            o, c = c, c * math.exp(markt[t] + r.gauss(0, breite) + (effekt if tief and nach_neujahr(tag) else 0.0))
            bars.append(Bar(datetime(tag.year, tag.month, tag.day, 21, tzinfo=timezone.utc), o, max(o, c) * 1.004, min(o, c) * 0.996, c, 1e6))
        out[f"S{i}"] = bars
    return gegenprobe.Gegenprobe(out, None, j.h.MAX_STOP).abschnitte()


if __name__ == "__main__":
    dez = [d for d in handelstage(2026, 2026) if d.month == 12]
    assert dez[j.signaltage([date(2026, 11, 30), *dez])[-1] - 1] == date(2026, 12, 24)  # danach kommen 25., 28., 29., 30. und 31.
    zahl = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    zufall = [jahre(seed) for seed in range(zahl)]
    ps = [z["1927 bis 2002"]["p"] for e in zufall for z in e["große Verlierer"].values()]
    print("Jahre, Zufall: p unter 0,05:", sum(p <= 0.05 for p in ps), "von", len(ps), "| bestanden:", sum(bool(e["bestanden"]) for e in zufall), "von", zahl)
    assert sum(bool(e["bestanden"]) for e in zufall) <= max(1, 0.1 * zahl)
    echt = jahre(99, effekt=0.12)
    print("Jahre, eingebaut:", echt["bestanden"], echt["große Verlierer"]["10 Tage"]["1927 bis 2002"], echt["große Gewinner"]["10 Tage"]["1927 bis 2002"])
    assert "10 Tage" in echt["bestanden"] and echt["große Gewinner"]["10 Tage"]["1927 bis 2002"]["p"] > 0.01
    ps = [z["p"] for seed in range(max(2, zahl // 4)) for z in j.aktien_rechnen(aktien(seed), proben=0)["gegen_andere_monatsenden"].values()]
    print("Aktien, Zufall: p unter 0,05:", sum(p <= 0.05 for p in ps), "von", len(ps))
    assert sum(p <= 0.05 for p in ps) <= max(3, 0.2 * len(ps))
    echt = j.aktien_rechnen(aktien(99, effekt=0.006), proben=1)
    print("Aktien, eingebaut:", echt["information"], echt["handelbar"], echt["gegen_andere_monatsenden"]["10 Tage"], echt["regel"]["10 Tage mit Stop"])
    assert "10 Tage" in echt["information"]
    gruppen, faktoren = daten(99, effekt=0.12)
    um_neujahr = j.verlauf(gruppen, faktoren, 1983, 2002)
    print("Verlauf:", um_neujahr)
    assert min(um_neujahr[d] for d in range(1, 8)) > 0 > min(um_neujahr[d] for d in range(-15, -4))
    schluss = j.schluss_jahre(gruppen, faktoren)
    assert set(schluss["5 Tage"]) == {2023, 2024}  # der Januar 2026 fehlt den erfundenen Dateien
    j.oeffnen()
    schluss = j.schluss_aktien(aktien(99, effekt=0.012, zahl=120, bis=2025))  # wenige Käufe je Jahr, deshalb ein großer Effekt
    print("Schlussprüfung, eingebaut:", schluss["20 Tage mit Stop"])
    assert set(schluss["5 Tage"]) <= {2023, 2024, 2025} and sum(z["markt_pct"] for z in schluss["5 Tage"].values()) > 0
