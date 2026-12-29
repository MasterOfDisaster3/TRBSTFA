"""Kurse von Twelve Data planen, laden und einlesen.

python kurse_twelve.py plan ORDNER TAGESORDNER       schreibt abrufe.json: welche Aktie, welche Kerzen, welcher Zeitraum
python kurse_twelve.py laden ORDNER ANZAHL           lädt höchstens so viele der fehlenden Abrufe, mit dem Schlüssel des Bots
python kurse_twelve.py offen ORDNER                  zeigt die nächsten fehlenden Abrufe, für die Verbindung in Claude ohne Schlüssel
python kurse_twelve.py einlesen ORDNER TAGESORDNER   macht aus roh/*.json die Kerzen für versuche.py

Jeder Abruf liefert höchstens 5000 Kerzen und kommt nach roh/<name>.json: {"result": "datetime;open;high;low;close;volume\\n..."}
mit Zeiten aus New York. Vor Juli 2020 sind die Zeiten der Stundenkerzen fehlerhaft, deshalb beginnt der Plan danach.

Das Laden bucht jeden Abruf im selben Zähler wie der Bot und ruht an Börsentagen von 9:25 bis 17:05 Uhr New York. Dann gehört das
Kontingent den Stops.
"""

from __future__ import annotations

import bisect
import csv
import io
import json
import sys
import urllib.parse
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from tageskurse import adjust, daily, store

MEMBERS_AT, SEED = "2020-07-01", 2020
FIRST, FINE = 64, 32  # zuerst 64 zufällig gewählte Aktien, davon 32 auch mit 5-Minuten-Kerzen, danach in derselben Reihenfolge alle übrigen
HOURS = [("2020-07-01", "2022-09-30"), ("2022-10-01", "2024-12-31"), ("2025-01-01", "2026-12-23")]
MINUTES = [("2022-07-01", "2022-09-30"), ("2022-10-01", "2022-12-31"), ("2023-01-01", "2023-03-31"), ("2023-04-01", "2023-06-30"),
           ("2025-01-01", "2025-03-31"), ("2025-04-01", "2025-06-30"), ("2025-07-01", "2025-09-30"), ("2025-10-01", "2025-12-31")]
NEW_YORK = ZoneInfo("America/New_York")


def plan(folder: Path, source: Path) -> None:
    history = json.loads((source / "mitglieder.json").read_text())
    members = history[bisect.bisect_right([m[0] for m in history], MEMBERS_AT) - 1][1]
    known = [s for s in members if (source / "kurse" / f"{urllib.parse.quote(s)}.csv.gz").exists()]
    chosen = np.random.default_rng(SEED).permutation(sorted(known)).tolist()
    calls = [(s, "1h", a, b) for a, b in HOURS for s in chosen[:FIRST]] + [(s, "5min", a, b) for a, b in MINUTES for s in chosen[:FINE]]
    calls += [(s, "1h", a, b) for a, b in HOURS for s in chosen[FIRST:]]
    # Twelve Data schließt das Enddatum aus, deshalb ein Tag mehr
    rows = [{"name": f"{s}_{i}_{a}", "symbol": s.replace("-", "."), "interval": i, "start_date": a,
             "end_date": (date.fromisoformat(b) + timedelta(days=1)).isoformat(), "outputsize": 5000} for s, i, a, b in calls]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "roh").mkdir(exist_ok=True)
    (folder / "quelle.txt").write_text("twelve")
    (folder / "abrufe.json").write_text(json.dumps({"aktien": chosen, "abrufe": rows}, indent=0))
    print(f"{len(members)} Mitglieder am {MEMBERS_AT}, {len(known)} mit Tageskursen, zuerst: {' '.join(chosen[:FIRST])}")
    print(f"{len(rows)} Abrufe, davon {len(HOURS) * len(chosen)} für Stundenkerzen")


def pending(folder: Path) -> list[dict]:
    return [r for r in json.loads((folder / "abrufe.json").read_text())["abrufe"] if not (folder / "roh" / f"{r['name']}.json").exists()]


def quiet(now: datetime) -> bool:
    """Braucht der Bot das Kontingent gerade nicht? An Börsentagen von kurz vor der Eröffnung bis zum Tagesabschluss schon."""
    t = now.astimezone(NEW_YORK)
    return t.weekday() > 4 or not (9, 25) <= (t.hour, t.minute) < (17, 5)


def fetch(folder: Path, count: int) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
    from trbstfa import twelve
    if not twelve.key():
        raise SystemExit("Kein Schlüssel für Twelve Data. Er wird in der App unter Profil eingetragen.")
    done, missing = 0, {}
    for r in pending(folder)[:count]:
        if not quiet(datetime.now(NEW_YORK)):
            print("Börsenzeit, der Rest kommt später.")
            break
        try:
            twelve._spend(urgent=False)
            values = twelve._ask("time_series", country="United States", **{k: r[k] for k in ("symbol", "interval", "start_date", "end_date", "outputsize")})["values"]
        except RuntimeError as exc:
            missing[r["name"]] = str(exc)
            if "kontingent" in str(exc).lower() or len(missing) > 40:
                break
            continue
        keys = ("datetime", "open", "high", "low", "close", "volume")
        text = "\n".join([";".join(keys), *(";".join(str(v.get(k, "")) for k in keys) for v in values)])
        (folder / "roh" / f"{r['name']}.json").write_text(json.dumps({"result": text}))
        done += 1
    print(f"{done} geladen, {len(pending(folder))} offen, ohne Ergebnis: {json.dumps(missing, ensure_ascii=False)}")


def parse(text: str) -> dict:
    rows = list(csv.DictReader(io.StringIO(json.loads(text)["result"]), delimiter=";"))
    out = {}
    for r in rows:
        ts = int(datetime.fromisoformat(r["datetime"]).replace(tzinfo=NEW_YORK).timestamp())
        out[ts] = (float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]))
    ts = np.array(sorted(out), np.int64)
    o, h, l, c = np.array([out[t] for t in ts.tolist()]).reshape(-1, 4).T
    return {"ts": ts, "o": o, "h": np.maximum.reduce([o, h, c]), "l": np.minimum.reduce([o, l, c]), "c": c}


def regular(bars: dict, seconds: int) -> dict:
    """Nur Kerzen im Raster ab 9:30 Uhr New York."""
    local = np.array([(t.hour * 60 + t.minute) for t in (datetime.fromtimestamp(x, NEW_YORK) for x in bars["ts"].tolist())])
    keep = (local >= 570) & (local < 960) & ((local - 570) * 60 % seconds == 0)
    return {k: x[keep] for k, x in bars.items()}


def read_in(folder: Path, source: Path) -> None:
    for sub in ("stunde", "minute", "tag"):
        (folder / sub).mkdir(exist_ok=True)
    problems, counts = {}, {"1h": 0, "5min": 0}
    for s in json.loads((folder / "abrufe.json").read_text())["aktien"]:
        d = daily(source / "kurse" / f"{urllib.parse.quote(s)}.csv.gz")
        for interval, sub, seconds in (("1h", "stunde", 3600), ("5min", "minute", 300)):
            parts = []
            for p in sorted((folder / "roh").glob(f"{s}_{interval}_*.json")):
                try:
                    parts.append(parse(p.read_text()))
                except (KeyError, ValueError, TypeError) as exc:
                    problems[p.stem] = str(exc)[:80]
            if not parts:
                continue
            bars = regular({k: np.concatenate([x[k] for x in parts]) for k in ("ts", "o", "h", "l", "c")}, seconds)
            order = np.argsort(bars["ts"])
            bars, off, wrong = adjust({k: x[order] for k, x in bars.items()}, d)
            days = len(np.unique(bars["ts"] // 86400))
            if off > 0.005 or wrong > 0.01 or days < 60:
                problems[f"{s} {interval}"] = f"{days} Tage, Abweichung vom Tagesschluss {off:.2%}, falsche Tage {wrong:.1%}"
                continue
            store(folder / sub / f"{s}.npz", bars)
            counts[interval] += 1
        if (folder / "stunde" / f"{s}.npz").exists():
            store(folder / "tag" / f"{s}.npz", d)
    (folder / "markt.npz").unlink(missing_ok=True)
    print("Aktien mit Kerzen:", counts, "Probleme:", json.dumps(problems, ensure_ascii=False))


if __name__ == "__main__":
    step, target = sys.argv[1], Path(sys.argv[2]).expanduser()
    if step == "plan":
        plan(target, Path(sys.argv[3]).expanduser())
    elif step == "laden":
        fetch(target, int(sys.argv[3]))
    elif step == "offen":
        left = pending(target)
        print(len(left), "offen")
        for r in left[:int(sys.argv[3]) if len(sys.argv) > 3 else 8]:
            print(json.dumps(r))
    else:
        read_in(target, Path(sys.argv[3]).expanduser())
