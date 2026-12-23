"""Vorrunde mit kostenlosen Yahoo-Kursen: Stundenkerzen über zwei Jahre, 5-Minuten-Kerzen über 60 Tage, dazu Tageskerzen.

Aufruf: python kurse_yahoo.py ORDNER TAGESORDNER
TAGESORDNER enthält kurse/ und mitglieder.json von forschung/rangliste/laden.py. Unterbrochene Läufe setzen fort.
"""

from __future__ import annotations

import bisect
import csv
import gzip
import json
import sys
import time
import urllib.error
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rangliste"))
from laden import get  # noqa: E402

MEMBERS_AT = "2024-12-20"  # Aktienliste vom Beginn der Stundenkerzen, damit spätere Aufsteiger nicht bevorzugt sind


def fetch(symbol: str, interval: str, span: str) -> dict:
    q = urllib.parse.urlencode({"interval": interval, "range": span, "includePrePost": "false"})
    res = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?{q}"))["chart"]["result"][0]
    quote = res["indicators"]["quote"][0]
    today = int(datetime.combine(date.today(), datetime.min.time(), timezone.utc).timestamp())
    rows = [(ts, *(quote[k][i] for k in ("open", "high", "low", "close")), quote["volume"][i] or 0)
            for i, ts in enumerate(res.get("timestamp") or []) if ts < today and None not in [quote[k][i] for k in ("open", "high", "low", "close")]]
    a = np.array(rows, float).reshape(-1, 6)
    return dict(zip(("ts", "o", "h", "l", "c", "v"), a.T))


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


def main() -> None:
    folder, source = (Path(a).expanduser() for a in sys.argv[1:3])
    for sub in ("stunde", "minute", "tag"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    (folder / "quelle.txt").write_text("yahoo")
    history = json.loads((source / "mitglieder.json").read_text())
    symbols = history[bisect.bisect_right([m[0] for m in history], MEMBERS_AT) - 1][1]
    problems: dict[str, str] = {}

    def one(s: str) -> None:
        path = source / "kurse" / f"{urllib.parse.quote(s)}.csv.gz"
        if not path.exists():
            problems[s] = "keine Tageskurse"
            return
        d = daily(path)
        if len(d["ts"]) < 300 or np.abs(np.diff(np.log(d["c"][-600:]))).max() > 1:
            problems[s] = "Tageskurse unbrauchbar"
            return
        for sub, interval, span, least in (("stunde", "60m", "730d", 1500), ("minute", "5m", "60d", 1500)):
            if (folder / sub / f"{s}.npz").exists():
                continue
            try:
                bars, off = adjust(fetch(s, interval, span), d)
            except (urllib.error.HTTPError, RuntimeError, KeyError, TypeError, IndexError) as exc:
                problems[f"{s} {interval}"] = str(exc)[:80]
                continue
            finally:
                time.sleep(0.5)
            if len(bars["ts"]) < least or off > 0.005:
                problems[f"{s} {interval}"] = f"{len(bars['ts'])} Kerzen, Abweichung vom Tagesschluss {off:.2%}"
                continue
            store(folder / sub / f"{s}.npz", bars)
        if (folder / "stunde" / f"{s}.npz").exists():
            store(folder / "tag" / f"{s}.npz", d)

    done = 0
    with ThreadPoolExecutor(3) as pool:
        for _ in pool.map(one, symbols):
            done += 1
            if done % 50 == 0:
                print(f"{done}/{len(symbols)}, Probleme {len(problems)}", flush=True)
    (folder / "probleme.json").write_text(json.dumps(problems, indent=0, ensure_ascii=False))
    first = np.load(next(iter(sorted((folder / "stunde").glob("*.npz")))))["ts"][0]
    print(f"{len(symbols)} Aktien im Index am {MEMBERS_AT}, Stunde {len(list((folder / 'stunde').glob('*.npz')))}, "
          f"5 Minuten {len(list((folder / 'minute').glob('*.npz')))}, Beginn {datetime.fromtimestamp(int(first), timezone.utc):%d.%m.%Y}")
    print(json.dumps(problems, ensure_ascii=False))


if __name__ == "__main__":
    main()
