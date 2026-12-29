"""Legt die Kurse der Gegenprobe an: zufällig gezogene S&P-500-Aktien, auf denen die Werkstatt nie entwickelt.

    python bauen.py QUELLE ZIEL

QUELLE: Ordner von forschung/rangliste/laden.py mit kurse/*.csv.gz und mitglieder.json. ZIEL: data/gegenprobe des Bots, privat.
Kurse sind um Splits und Dividenden bereinigt. Eine Aktie zählt nur, solange sie im Index war, dazu ein Jahr Vorlauf.
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import random
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "forschung" / "gewinnziel")]
from gewinnziel import FALSE_FIRMS, VALID_FROM  # noqa: E402
from trbstfa.data import save_csv  # noqa: E402
from trbstfa.gegenprobe import AB  # noqa: E402
from trbstfa.lab import WARMUP  # noqa: E402
from trbstfa.models import Bar  # noqa: E402
from trbstfa.paper_runner import DEFAULT_WATCHLIST  # noqa: E402
from trbstfa.study import STUDY_UNIVERSE  # noqa: E402
from trbstfa.werkstatt import GRENZE, MIN_TAGE  # noqa: E402

AKTIEN, STARTWERT, ENDE = 200, 2026, GRENZE.date().isoformat()


def im_index(staende: list) -> dict[str, tuple[str, str]]:
    """Je Aktie der längste zusammenhängende Zeitraum im Index: (erster Tag, Tag des Ausscheidens)."""
    offen, laengste = {}, {}
    for tag, namen in [*staende, ("9999-12-31", [])]:
        for name in [n for n in offen if n not in namen]:
            von = offen.pop(name)
            tage = lambda a, b: (datetime.fromisoformat(min(b, ENDE)) - datetime.fromisoformat(min(a, ENDE))).days
            if name not in laengste or tage(von, tag) > tage(*laengste[name]):
                laengste[name] = (von, tag)
        for name in namen:
            offen.setdefault(name, tag)
    return laengste


def kerzen(datei: Path, ab: str = "") -> list[Bar]:
    out = []
    with gzip.open(datei, "rt", newline="") as fh:
        for r in csv.DictReader(fh):
            o, h, l, c, adj = (float(r[k]) for k in ("open", "high", "low", "close", "adj"))
            if ab <= r["date"] < ENDE:
                f = adj / c
                out.append(Bar(datetime.fromisoformat(r["date"]).replace(hour=21, tzinfo=timezone.utc), o * f, max(o, h, c) * f, min(o, l, c) * f, adj,
                               float(r["volume"])))
    return out


def brauchbar(bars: list[Bar], boersentage: set) -> bool:
    """Wie in den anderen Tests: keine unmöglichen Sprünge, höchstens 5 % Lücken."""
    if len(bars) < WARMUP + MIN_TAGE or any(abs(math.log(b.close / a.close)) > 1 for a, b in zip(bars, bars[1:])):
        return False
    soll = sum(bars[0].time <= t <= bars[-1].time for t in boersentage)
    return len(bars) >= 0.95 * soll


def bauen(quelle: Path, ziel: Path) -> dict[str, str]:
    zeiten = im_index(json.loads((quelle / "mitglieder.json").read_text()))
    bekannt = {*DEFAULT_WATCHLIST, *STUDY_UNIVERSE, *FALSE_FIRMS}
    dateien = {unquote(p.name.removesuffix(".csv.gz")): p for p in (quelle / "kurse").glob("*.csv.gz")}
    moeglich = sorted(s for s in dateien if s in zeiten and s not in bekannt)
    random.Random(STARTWERT).shuffle(moeglich)
    boersentage = {b.time for b in kerzen(quelle / "kurse" / "SPY.csv.gz")}
    ziel.mkdir(parents=True, exist_ok=True)
    ab = {}
    for symbol in moeglich:
        if len(ab) == AKTIEN:
            break
        von, bis = zeiten[symbol]
        bars = kerzen(dateien[symbol], VALID_FROM.get(symbol, ""))
        start = next((i for i, b in enumerate(bars) if b.time.date().isoformat() >= von), len(bars))
        bars = [b for b in bars[max(0, start - WARMUP):] if b.time.date().isoformat() < bis]
        if brauchbar(bars, boersentage):
            save_csv(bars, ziel / f"{symbol}.csv")
            ab[symbol] = von
    (ziel / AB).write_text(json.dumps(ab), encoding="utf-8")
    return ab


if __name__ == "__main__":
    ab = bauen(Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser())
    print(f"{len(ab)} Aktien, im Index ab {min(ab.values())} bis {max(ab.values())}")
