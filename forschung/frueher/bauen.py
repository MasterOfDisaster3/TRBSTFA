"""Legt die früheren Jahre der Gegenprobe an: 49 US-Branchen, Tag für Tag, 1946 bis 2002.

    python bauen.py QUELLE ZIEL

QUELLE: 49_Industry_Portfolios_Daily.csv aus der Datenbibliothek von Kenneth French oder der Ordner, in dem sie liegt.
ZIEL: data/frueher des Bots, privat. Aus den Tagesrenditen (nach Firmenwert gewichtet, mit Dividenden) wird je Branche ein Kurs ab 100.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src")]
from trbstfa.data import save_csv  # noqa: E402
from trbstfa.gegenprobe import AB, MIN_BRANCHEN  # noqa: E402
from trbstfa.lab import WARMUP  # noqa: E402
from trbstfa.models import Bar  # noqa: E402

VON, BIS = "1946-01-01", "2003-01-01"  # davor Weltwirtschaftskrise und Krieg, danach die Jahre der Gegenprobe
TEIL = "Average Value Weighted Returns"


def tabelle(text: str) -> tuple[list[str], list[tuple[str, list[float | None]]]]:
    """(Branchen, je Tag die Renditen in %) aus dem Teil mit den nach Firmenwert gewichteten Renditen. Fehlendes steht als -99.99 in der Datei."""
    zeilen = iter(text.splitlines())
    next(z for z in zeilen if TEIL in z)
    namen, tage = [x.strip() for x in next(z for z in zeilen if z.startswith(",")).split(",")[1:]], []
    for z in zeilen:
        tag, *werte = (x.strip() for x in z.split(","))
        if not (len(tag) == 8 and tag.isdigit()):
            break
        if len(werte) != len(namen):
            raise ValueError(f"{tag}: {len(werte)} Werte für {len(namen)} Branchen")
        tage.append((f"{tag[:4]}-{tag[4:6]}-{tag[6:]}", [None if float(x) <= -99 else float(x) for x in werte]))
    return namen, tage


def kerzen(tage: list[tuple[str, float | None]]) -> list[Bar]:
    """Kurs einer Branche seit ihrem letzten fehlenden Tag. Es gibt nur Schlusskurse, Umsatz ist unbekannt."""
    ab = max((i + 1 for i, (_, x) in enumerate(tage) if x is None), default=0)
    kurs, out = 100.0, []
    for tag, x in tage[ab:]:
        kurs *= 1 + x / 100
        out.append(Bar(datetime.fromisoformat(tag).replace(hour=21, tzinfo=timezone.utc), kurs, kurs, kurs, kurs, 0.0))
    return out


def bauen(quelle: Path, ziel: Path, von: str = VON, bis: str = BIS) -> dict[str, str]:
    """{Branche: erster Tag mit Kurs}."""
    if quelle.is_dir():
        quelle = next(p for p in sorted(quelle.rglob("*")) if p.suffix.lower() == ".csv" and p.name.lower().startswith("49_industry"))
    namen, tage = tabelle(quelle.read_text(encoding="latin-1"))
    start = next(i for i, (tag, _) in enumerate(tage) if tag >= von)
    tage = [t for t in tage[max(0, start - WARMUP):] if t[0] < bis]
    ziel.mkdir(parents=True, exist_ok=True)
    beginn = {}
    for nr, name in enumerate(namen):
        bars = kerzen([(tag, werte[nr]) for tag, werte in tage])
        if bars:
            save_csv(bars, ziel / f"{name}.csv")
            beginn[name] = bars[0].time.date().isoformat()
    if len(beginn) < MIN_BRANCHEN:
        raise ValueError(f"Nur {len(beginn)} Branchen mit Kursen, gebraucht werden {MIN_BRANCHEN}")
    (ziel / AB).write_text(json.dumps(dict.fromkeys(beginn, von)), encoding="utf-8")
    return beginn


if __name__ == "__main__":
    angelegt = bauen(*(Path(x).expanduser() for x in sys.argv[1:3]))
    print(f"{len(angelegt)} Branchen angelegt, später dazu: {({n: t for n, t in angelegt.items() if t > VON})}")
