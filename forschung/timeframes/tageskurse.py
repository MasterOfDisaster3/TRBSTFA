"""Tageskerzen von forschung/rangliste/laden.py lesen und Kerzen kleiner Timeframes damit bereinigen und vergleichen."""

from __future__ import annotations

import csv
import gzip
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np


def daily(path: Path) -> dict:
    """Tageskerzen, bereinigt um Splits und Dividenden, dazu der nur um Splits bereinigte Schluss."""
    with gzip.open(path, "rt", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["date"] < date.today().isoformat()]
    raw = np.array([[float(r[k]) for k in ("open", "high", "low", "close", "adj")] for r in rows])
    f = raw[:, 4] / raw[:, 3]
    ts = np.array([datetime.fromisoformat(r["date"]).replace(tzinfo=timezone.utc).timestamp() for r in rows]) + 52200  # 14:30 UTC
    o, h, l, c = (raw[:, k] * f for k in range(4))
    return {"ts": ts.astype(np.int64), "o": o, "h": np.maximum.reduce([o, h, c]), "l": np.minimum.reduce([o, l, c]), "c": c, "roh": raw[:, 3], "faktor": f}


def adjust(bars: dict, d: dict) -> tuple[dict, float]:
    """Dividenden herausrechnen und mit den Tagesschlusskursen vergleichen. Gibt die mittlere Abweichung zurück."""
    day, want = bars["ts"] // 86400, d["ts"] // 86400
    i = np.searchsorted(want, day)
    known = (i < len(want)) & (want[np.minimum(i, len(want) - 1)] == day)
    bars = {k: x[known] for k, x in bars.items()}
    i, day = i[known], day[known]
    if not len(i):
        return bars, 1.0
    last = np.flatnonzero(np.concatenate((day[1:] != day[:-1], [True])))
    off = float(np.median(np.abs(bars["c"][last] / d["roh"][i[last]] - 1)))
    return {**bars, **{k: bars[k] * d["faktor"][i] for k in ("o", "h", "l", "c")}}, off


def store(path: Path, bars: dict) -> None:
    part = path.with_name(path.name + ".part")
    with part.open("wb") as fh:
        np.savez_compressed(fh, ts=bars["ts"].astype(np.int64), **{k: bars[k].astype(np.float64) for k in ("o", "h", "l", "c")})
    part.replace(path)
