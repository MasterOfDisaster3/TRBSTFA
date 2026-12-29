"""Bereitet Quartalszahlen und Berichtstage aus frei zugänglichen Kopien der SEC-Daten auf. Alles bleibt lokal.

Aufruf: python berichte_kopie.py ORDNER      braucht duckdb, liest ORDNER/sec-kopie, schreibt ORDNER/berichte.json.gz und ORDNER/splits.json

Gesucht werden in sec-kopie, egal in welchem Unterordner:
- anuncios.csv               Berichtstage von quant500.com (CC0)
- Facts_UsGaap.parquet       Firmenzahlen, Hugging Face DenyTranDFW/edgar_xbrl_companyfacts
- key_metrics.parquet        heutige Kürzel, Hugging Face CyberMax-tools/figurewell-sec-xbrl-financials (CC0)
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import sys
import urllib.parse
from collections import defaultdict
from datetime import date
from pathlib import Path

import berichte_laden as bl

# Nach einem Konzernumbau berichtet dieselbe Firma unter neuer Nummer (CIK). Ohne die alte Nummer fehlten ihre früheren Jahre.
VORGAENGER = {"APA": [6769], "AVGO": [1441634, 1649338], "BG": [1144519], "BLK": [1364742], "CI": [701221], "DIS": [1001039], "GOOGL": [1288776],
              "ICE": [1174746], "MDT": [64670], "PRGO": [820096]}
FACTORS = sorted({f for n in (*range(2, 31), 40, 50) for f in (float(n), 1 / n)} | {3 / 2, 5 / 2, 4 / 3, 5 / 4, 2 / 3, 2 / 5})


def ticker(name: str) -> str:
    return (name or "").strip().upper().replace(".", "-")


def nearest_factor(ratio: float) -> float | None:
    best = min(FACTORS, key=lambda f: abs(ratio / f - 1))
    return best if abs(ratio / best - 1) <= 0.005 else None


def splits_from_reports(gaap: dict) -> list[list]:
    """Splits aus den Berichten selbst: Nach einem Split meldet die Firma die Aktienzahl alter Zeiträume im neuen Maßstab.

    Datiert auf den ersten Bericht im neuen Maßstab. Für den Börsenwert genügt das, denn umgerechnet werden nur gemeldete Aktienzahlen."""
    events = defaultdict(list)
    for tag in bl.SHARES:
        periods = defaultdict(dict)
        for f in gaap.get(tag, {}).get("units", {}).get("shares", []):
            if f["form"] in bl.FORMS and f.get("start") and f["val"] > 0:
                periods[f["start"], f["end"]][f["filed"]] = f["val"]
        for values in periods.values():
            seen = sorted(values.items())
            for (before, old), (after, new) in zip(seen, seen[1:]):
                events[after].append((before, new / old))
    found: list[list] = []
    for after in sorted(events):
        votes = defaultdict(int)
        for before, ratio in events[after]:
            if abs(ratio - 1) <= 0.02:
                continue  # unverändert gemeldet, auch wenn der Split erst später erkannt wurde
            for day, factor in found:
                if before < day <= after:
                    ratio /= factor
            factor = nearest_factor(ratio)
            if factor:
                votes[factor] += 1
        if votes:
            best = max(votes, key=votes.get)
            if votes[best] * 2 >= len(events[after]):  # die Mehrheit der Zeiträume muss denselben Faktor zeigen
                found.append([after, best])
    return found


def windows(folder: Path) -> dict[str, tuple[str, str]]:
    """Je Kürzel der erste und letzte Tag, an dem es im Index war und es Kurse gibt."""
    members = json.loads((folder / "mitglieder.json").read_text())
    span: dict[str, list[str]] = {}
    for i, (day, names) in enumerate(members):
        until = members[i + 1][0] if i + 1 < len(members) else "9999-12-31"
        for s in names:
            span.setdefault(s, [day, until])[1] = until
    out = {}
    for path in (folder / "kurse").glob("*.csv.gz"):
        s = urllib.parse.unquote(path.name[:-7])
        if s in span:
            with gzip.open(path, "rt") as fh:
                days = [r["date"] for r in csv.DictReader(fh)]
            first, last = max(days[0], span[s][0]), min(days[-1], span[s][1])
            if first < last:
                out[s] = first, last
    return out


def fits(filed: list[str], window: tuple[str, str]) -> bool:
    """Hat die Firma in der Zeit berichtet, in der ihre Aktie im Index war? Schützt vor Kürzeln, die den Besitzer gewechselt haben."""
    first, last = max(window[0], "2011-06-30"), min(window[1], "2026-09-30")
    if first >= last:
        return False
    years = (date.fromisoformat(last) - date.fromisoformat(first)).days / 365
    return sum(first <= d <= last for d in filed) >= max(1, 2 * years)


def with_old(s: str, cik: int) -> list[int]:
    return [*VORGAENGER.get(s, []), cik]


def merged(parts: list[dict]) -> dict:
    """Zahlen einer Firma aus mehreren Nummern zusammengelegt."""
    out: dict = {}
    for gaap in parts:
        for tag, t in gaap.items():
            for unit, items in t["units"].items():
                out.setdefault(tag, {"units": {}})["units"].setdefault(unit, []).extend(items)
    return out


def choose(symbols: dict, candidates: list[dict], filed: dict[int, list[str]]) -> dict[str, int]:
    """Kürzel -> CIK. Frühere Listen gehen vor, jede Firma gehört höchstens einem Kürzel."""
    out, taken = {}, set()
    for table in candidates:
        for s, window in sorted(symbols.items()):
            cik = table.get(s)
            if s not in out and cik and cik not in taken and fits([d for c in with_old(s, cik) for d in filed.get(c, [])], window):
                out[s] = cik
                taken.add(cik)
    return out


def result_days(rows) -> tuple[dict[int, list[str]], dict[str, int]]:
    """Berichtstage je Firma (8-K, Punkt 2.02, Tag der Meldung) und Kürzel -> CIK."""
    days, names = defaultdict(set), {}
    for r in rows:
        cik = int(r["cik"])
        if ticker(r["ticker"]):
            names[ticker(r["ticker"])] = cik
        if r["form"] == "8-K" and "2.02" in r["items"]:
            days[cik].add(r["filing_date"][:10])
    return {k: sorted(v) for k, v in days.items()}, names


def as_facts(rows) -> dict[int, dict]:
    """Zeilen (Ordner, Bezeichnung, Einheit, Beginn, Ende, Wert, Meldung, Form, Meldetag) in den Aufbau der SEC-Datei."""
    out: dict[int, dict] = {}
    at_date = {t for tags in bl.STOCK.values() for t in tags}
    for source, tag, unit, start, end, value, accn, form, filed in rows:
        if not start and tag not in at_date:
            continue  # Gewinn oder Umsatz ohne Beginn des Zeitraums ist nicht zuzuordnen
        gaap = out.setdefault(cik_of(source), {})
        item = {"end": end, "val": float(value), "accn": accn, "form": form, "filed": filed, **({"start": start} if start else {})}
        gaap.setdefault(tag, {"units": {}})["units"].setdefault(unit, []).append(item)
    return out


def cik_of(source: str) -> int:
    return int(re.match(r"CIK(\d{10})", source)[1])


def main(folder: Path) -> None:
    import duckdb
    copy = folder / "sec-kopie"
    find = lambda name: str(next(copy.rglob(name)))
    db = duckdb.connect()
    with open(find("anuncios.csv"), newline="", encoding="utf-8-sig") as fh:
        days, old_names = result_days(csv.DictReader(line for line in fh if not line.startswith("#")))
    today = {ticker(t): int(c) for t, c in db.execute(
        "SELECT ticker, cik FROM read_parquet(?) WHERE ticker IS NOT NULL ORDER BY filed_date", [find("key_metrics.parquet")]).fetchall()}
    symbols = windows(folder)
    wanted = {c for t in (today, old_names) for s in symbols if (cik := t.get(s)) for c in with_old(s, cik)}
    tags = sorted({t for group in (*bl.FLOW.values(), *bl.STOCK.values(), bl.SHARES) for t in group})
    facts = as_facts(db.execute(
        "SELECT source_folder, item, unit_type, start, \"end\", val_dec, accn, form, filed FROM read_parquet(?) WHERE list_contains(?, item) "
        "AND list_contains(?, form) AND unit_type IN ('USD', 'shares') AND val_dec IS NOT NULL AND list_contains(?, substr(source_folder, 1, 13)) ORDER BY filed, accn",
        [find("Facts_UsGaap.parquet"), tags, sorted(bl.FORMS), [f"CIK{c:010d}" for c in wanted]]).fetchall())
    filed = {c: sorted({f["filed"] for t in g.values() for u in t["units"].values() for f in u}) for c, g in facts.items()}
    owner = choose(symbols, [today, old_names], filed)
    print(f"{len(owner)} von {len(symbols)} Aktien mit Indextagen und Kursen einer Firma zugeordnet. Ohne Zahlen: "
          f"{', '.join(sorted(s for s in symbols.keys() - owner.keys() if symbols[s][1] > '2015-01-01'))}", flush=True)
    out, splits = {}, {}
    for s, cik in owner.items():
        gaap = merged([facts[c] for c in with_old(s, cik) if c in facts])
        rows = bl.key_figures(bl.reports({"us-gaap": gaap}))
        if rows:
            out[s] = {"cik": cik, "berichte": rows, "termine": sorted({d for c in with_old(s, cik) for d in days.get(c, [])})}
            splits[s] = splits_from_reports(gaap)
    with gzip.open(folder / "berichte.json.gz", "wt") as fh:
        json.dump(out, fh)
    (folder / "splits.json").write_text(json.dumps(splits))
    print(f"{len(out)} Firmen, {sum(len(v['berichte']) for v in out.values())} Berichte, {sum(len(v['termine']) for v in out.values())} Berichtstage, "
          f"{sum(map(len, splits.values()))} Splits")
    names = dict(db.execute("SELECT DISTINCT substr(source_folder, 4, 10), source_folder FROM read_parquet(?) WHERE list_contains(?, substr(source_folder, 1, 13))",
                            [find("Facts_UsGaap.parquet"), [f"CIK{c:010d}" for old in VORGAENGER.values() for c in old]]).fetchall())
    for s, old in VORGAENGER.items():
        print(f"{s} früher: {', '.join(names.get(f'{c:010d}', f'{c} fehlt') for c in old)}, Berichte ab {out[s]['berichte'][0]['gemeldet'] if s in out else 'keine'}")
    for s in ("AAPL", "NVDA", "TSLA", "GOOGL", "AMZN", "WMT", "CMG", "NFLX", "GE", "C", "MSFT", "KO"):
        print(s, [[d, round(f, 3)] for d, f in splits.get(s, [])])
    near = total = 0
    for v in out.values():
        for r in v["berichte"]:
            gap = [abs(bl.days(d, r["gemeldet"])) for d in v["termine"]]
            total, near = total + bool(gap), near + bool(gap and min(gap) <= 1)
    print(f"Bei {near / total:.0%} der Berichte kam das Geschäftsergebnis höchstens einen Tag vor oder nach der Einreichung")


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
