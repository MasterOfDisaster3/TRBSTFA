"""Wann ist ein Trendkanal wirklich gebrochen, und hält sein Boden? Auf Tageskerzen vieler Aktien.

Aufruf: python bruch.py TAGESORDNER   (mit kurse/ von forschung/rangliste/laden.py, schreibt bruch.md dorthin)

Festgelegt vor dem ersten Lauf:
- Bruch: Ein Aufwärtskanal (mindestens zwei Berührungen unten) wird nach unten verlassen, geprüft für Grenzen von 0 bis 2 ATR.
  Fehlalarm heißt, dass der Kurs danach die Mitte des Kanals erreicht, bevor er noch einmal so weit fällt.
- Boden: Ein Kurs berührt die untere Linie eines laufenden Aufwärtskanals. Er hält, wenn der Kurs die Mitte erreicht, bevor er
  gleich weit fällt, jeweils vom Schluss der Kerze aus.
- Vergleich: zufällige Tage derselben Aktie im selben Jahr mit gleich weit entfernten Marken. Nur der Abstand dazu zählt.
- Reihen fremder Firmen (FALSE_FIRMS in forschung/rangliste/modell.py) vorher aus dem Ordner nehmen.
- Die Grenze wird an den Jahren bis 2015 gewählt und an den Jahren ab 2016 überprüft.
"""

from __future__ import annotations

import csv
import gzip
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.parse import unquote

import numpy as np

import kanal

TOLERANCES = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0)
AHEAD, SPLIT, WORKERS, DRAWS = 250, 2016, 8, 5


def first_hit(h, l, i: int, up: float, down: float) -> int:
    """1: obere Marke zuerst, 0: untere zuerst oder beide am selben Tag, -1: keine."""
    a = np.flatnonzero(h[i + 1:i + 1 + AHEAD] >= up)
    b = np.flatnonzero(l[i + 1:i + 1 + AHEAD] <= down)
    if not a.size and not b.size:
        return -1
    return int(a.size > 0 and (not b.size or a[0] < b[0]))


def events(h, l, c, size: float, tol: float):
    """(Kerze, Abstand nach oben, Abstand nach unten, Art), Abstände als Anteil am Kurs, Art 0 Bruch, 1 Berührung des Bodens."""
    atr = kanal.atr_series(h, l, c)
    t = kanal.Tracker(h, l, c, atr, size, tol)
    out, touched = [], False
    for i in range(1, len(c)):
        ch = t.now
        t.step(i)
        if ch and ch.direction == kanal.UP and ch.end == i and ch.why == "unten" and len(ch.touch_low) >= 2:
            mid = (ch.lower(i) + ch.upper(i)) / 2
            out.append((i, mid / c[i] - 1, mid / c[i] - 1, 0))
        if t.now is not ch:
            touched = False
        elif ch and ch.direction == kanal.UP and len(ch.touch_low) >= 2:
            line = ch.lower(i)
            half = (ch.upper(i) - line) / 2
            if l[i] <= line and not touched and c[i] < line + half:  # gemessen wird ab dem Schluss dieser Kerze
                mid = line + half
                out.append((i, mid / c[i] - 1, mid / c[i] - 1, 1))
                touched = True
            elif l[i] > line + half / 2:
                touched = False
    return out


def _stock(args):
    path, seed = args
    with gzip.open(path, "rt", newline="") as fh:
        rows = [r for r in csv.DictReader(fh)]
    if len(rows) < 500:
        return None
    raw = np.array([[float(r[k]) for k in ("high", "low", "close", "adj")] for r in rows])
    h, l, c = (raw[:, k] * raw[:, 3] / raw[:, 2] for k in range(3))
    if (np.abs(np.diff(np.log(c))) > 1).any():
        return None
    year = np.array([int(r["date"][:4]) for r in rows])
    month = year * 12 + np.array([int(r["date"][5:7]) for r in rows]) - 1
    rng, out = np.random.default_rng(seed), []
    lists = [x.tolist() for x in (h, l, c)]
    for name, size in kanal.SIZES.items():
        for tol in TOLERANCES:
            for i, up, down, kind in events(*lists, size, tol):
                hit = first_hit(h, l, i, c[i] * (1 + up), c[i] * (1 - down))
                same = np.flatnonzero(year == year[i])
                draws = [first_hit(h, l, j, c[j] * (1 + up), c[j] * (1 - down)) for j in rng.choice(same, DRAWS).tolist()]
                draws = [d for d in draws if d >= 0]
                if hit >= 0 and draws:
                    out.append((name, tol, kind, month[i], hit, sum(draws) / len(draws)))
    return out


def main(folder: Path) -> None:
    files = sorted((folder / "kurse").glob("*.csv.gz"))
    files = [f for f in files if not unquote(f.name).startswith("^")]
    rows, used = [], 0
    with ProcessPoolExecutor(WORKERS) as pool:
        for part in pool.map(_stock, [(f, i) for i, f in enumerate(files)], chunksize=4):
            rows += part or []
            used += part is not None
    a = np.array([r[1:] for r in rows], float)
    names = np.array([r[0] for r in rows])
    text = [f"# Bruch und Boden von Trendkanälen, {used} von {len(files)} Reihen gerechnet, Tageskerzen", ""]
    for kind, title in ((0, "Nach dem Bruch: Kurs erreicht die Mitte des Kanals zuerst (Fehlalarm)"), (1, "Am Boden: Kurs erreicht die Mitte zuerst (Boden hält)")):
        text += [f"## {title}", "", "| Kanal | Grenze in ATR | Fälle | bis 2015 | Zufall | Abstand | t | ab 2016 | Zufall | Abstand | t |", "|" + " --- |" * 11]
        for name in kanal.SIZES:
            for tol in TOLERANCES:
                pick = (names == name) & (a[:, 0] == tol) & (a[:, 1] == kind)
                cells = []
                for part in (a[:, 2] < SPLIT * 12, a[:, 2] >= SPLIT * 12):
                    both = a[pick & part]
                    if len(both) < 30:
                        cells += ["-"] * 4
                        continue
                    d = both[:, 3] - both[:, 4]
                    _, idx = np.unique(both[:, 2], return_inverse=True)
                    s = np.bincount(idx, d - d.mean())  # Fälle eines Monats hängen zusammen
                    t = d.mean() / (np.sqrt(s @ s * len(s) / max(len(s) - 1, 1)) / len(d))
                    cells += [f"{both[:, 3].mean():.1%}", f"{both[:, 4].mean():.1%}", f"{d.mean():+.1%}", f"{t:.1f}"]
                text.append(f"| {name} | {tol} | {int(pick.sum())} | " + " | ".join(cells) + " |")
        text.append("")
    out = "\n".join(text)
    (folder / "bruch.md").write_text(out, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
