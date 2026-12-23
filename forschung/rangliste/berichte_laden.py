"""Bereitet Quartals- und Jahresberichte aus den Sammeldateien der US-Börsenaufsicht SEC auf. Alles bleibt lokal.

Aufruf: python berichte_laden.py ORDNER

Die beiden Sammeldateien (zusammen einige GB) liegen in ORDNER/sec. Fehlen sie, gibt es zwei Wege:
- im Browser von den Adressen in BULK herunterladen und dort ablegen
- vom Programm laden lassen. Die SEC verlangt dafür eine Kontaktangabe. Sie kommt aus der Umgebungsvariable SEC_KONTAKT und steht nie im Code.
"""

from __future__ import annotations

import gzip
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

from laden import PAUSE, get

BULK = {"companyfacts.zip": "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip",
        "submissions.zip": "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip"}
FLOW = {  # Größen über einen Zeitraum, je Größe die üblichen Bezeichnungen in der bevorzugten Reihenfolge
    "gewinn": ("NetIncomeLoss", "ProfitLoss"),
    "umsatz": ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet",
               "RevenueFromContractWithCustomerIncludingAssessedTax", "RevenuesNetOfInterestExpense"),
    "cashflow": ("NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"),
    "brutto": ("GrossProfit",),
    "kosten": ("CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"),
}
STOCK = {"vermoegen": ("Assets",), "eigenkapital": ("StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest")}
SHARES = ("WeightedAverageNumberOfDilutedSharesOutstanding", "WeightedAverageNumberOfSharesOutstandingBasic")
FORMS = {"10-Q", "10-K", "10-QT", "10-KT"}


def days(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def twelve_months(known: dict, end: str) -> float | None:
    """Summe der letzten zwölf Monate bis end: Jahreswert, oder letztes Jahr + laufendes Jahr - gleicher Zeitraum im Vorjahr."""
    here = sorted(((days(s, e), s) for s, e in known if e == end), reverse=True)
    for length, start in here:
        if 350 <= length <= 380:
            return known[start, end]
    for length, start in here:
        if not 80 <= length <= 290:
            continue
        year = next((v for (s, e), v in known.items() if 350 <= days(s, e) <= 380 and abs(days(e, start) - 1) <= 10), None)
        before = next((v for (s, e), v in known.items() if abs(days(e, end) - 365) <= 10 and abs(days(s, e) - length) <= 10), None)
        if year is not None and before is not None:
            return year + known[start, end] - before
    return None


def reports(facts: dict) -> list[dict]:
    """Eine Zeile je Bericht, in der Reihenfolge der Einreichung. Verwendet nur, was bis dahin gemeldet war."""
    gaap, filings = facts.get("us-gaap", {}), {}
    wanted = {t for tags in (*FLOW.values(), *STOCK.values(), SHARES) for t in tags}
    for tag in wanted & gaap.keys():
        for unit in ("USD", "shares"):
            for f in gaap[tag].get("units", {}).get(unit, []):
                if f.get("form") in FORMS and f["end"] <= f["filed"]:
                    filings.setdefault((f["filed"], f["accn"]), []).append((tag, f.get("start"), f["end"], f["val"]))
    known: dict[str, dict] = {t: {} for t in wanted}
    out: list[dict] = []
    for (filed, _), items in sorted(filings.items()):
        ends = [e for tag, s, e, _ in items if s and tag not in SHARES]
        for tag, s, e, v in items:
            known[tag][s, e] = v
        if not ends:
            continue
        end = max(ends)
        if days(end, filed) > 200 or (out and end <= out[-1]["ende"]):
            continue  # verspätete Nachmeldung alter Zeiträume
        row = {"ende": end, "gemeldet": filed}
        for name, tags in FLOW.items():
            row[name] = {t: v for t in tags if (v := twelve_months(known[t], end)) is not None}
        for name, tags in STOCK.items():
            row[name] = next((known[t][None, end] for t in tags if (None, end) in known[t]), None)
        count = [(days(s, e), v) for t in SHARES for (s, e), v in known[t].items() if s and e == end and v > 0]
        row["aktien"] = min(count)[1] if count else None
        out.append(row)
    return out


def near(rows: list[dict], i: int, back: int, tolerance: int) -> dict | None:
    return next((r for r in reversed(rows[:i]) if abs(days(r["ende"], rows[i]["ende"]) - back) <= tolerance), None)


def change(new: dict, old: dict | None, name: str) -> tuple[float, float] | None:
    """(neuer, alter Wert) mit derselben Bezeichnung, damit ein Wechsel der Bezeichnung nicht wie Wachstum aussieht."""
    return next(((v, old[name][t]) for t, v in new[name].items() if t in old[name]), None) if old else None


def key_figures(rows: list[dict]) -> list[dict]:
    """Kennzahlen je Bericht, die ohne Kurs auskommen, dazu die Beträge für die Bewertung."""
    out, moves = [], {"gewinn": [], "umsatz": []}
    first = lambda d: next(iter(d.values()), None)
    ratio = lambda a, b: a / b if a is not None and b else None
    for i, r in enumerate(rows):
        quarter, year = near(rows, i, 91, 15), near(rows, i, 365, 15)
        k = {"ende": r["ende"], "gemeldet": r["gemeldet"], "gewinn": first(r["gewinn"]), "umsatz": first(r["umsatz"]), "cashflow": first(r["cashflow"]),
             "eigenkapital": r["eigenkapital"], "aktien": r["aktien"]}
        for name, past in moves.items():  # Veränderung der Zwölfmonatssumme = Quartal minus Vorjahresquartal
            c = change(r, quarter, name)
            d = c[0] - c[1] if c else None
            recent = past[-8:]
            k[f"{name}_ueberraschung"] = None
            if d is not None:
                if len(recent) >= 4:
                    mean = sum(recent) / len(recent)
                    sd = (sum((x - mean) ** 2 for x in recent) / (len(recent) - 1)) ** 0.5
                    k[f"{name}_ueberraschung"] = ratio(d, sd)
                past.append(d)
        gross = first(r["brutto"])
        if gross is None and k["umsatz"] is not None and r["kosten"]:
            gross = k["umsatz"] - first(r["kosten"])
        assets = r["vermoegen"]
        k["bruttogewinn_zu_vermoegen"] = ratio(gross, assets)
        k["eigenkapitalrendite"] = ratio(k["gewinn"], r["eigenkapital"]) if (r["eigenkapital"] or 0) > 0 else None
        k["gewinn_ohne_geld"] = ratio(k["gewinn"] - k["cashflow"], assets) if None not in (k["gewinn"], k["cashflow"]) else None
        k["eigenkapitalquote"] = ratio(r["eigenkapital"], assets)
        k["wachstum_vermoegen"] = assets / year["vermoegen"] - 1 if year and assets and year["vermoegen"] else None
        sales, profit = change(r, year, "umsatz"), change(r, year, "gewinn")
        k["wachstum_umsatz"] = sales[0] / sales[1] - 1 if sales and sales[1] > 0 else None
        k["marge_veraenderung"] = profit[0] / sales[0] - profit[1] / sales[1] if sales and profit and min(sales) > 0 else None
        k["aktien_vorjahr"], k["gemeldet_vorjahr"] = (year["aktien"], year["gemeldet"]) if year else (None, None)
        out.append(k)
    return out


def result_days(read, name: str) -> list[str]:
    """Tage, an denen die Firma ihr Geschäftsergebnis gemeldet hat (8-K, Punkt 2.02)."""
    main = read(name)
    blocks = [main["filings"]["recent"], *(b for f in main["filings"].get("files", []) if (b := read(f["name"])))]
    return sorted({d for b in blocks for d, form, items in zip(b["filingDate"], b["form"], b["items"]) if form == "8-K" and "2.02" in (items or "")})


def fetch_splits(symbol: str) -> list[list]:
    q = urllib.parse.urlencode({"period1": 1041379200, "period2": int(time.time()), "interval": "1mo", "events": "splits"})
    res = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?{q}"))["chart"]["result"][0]
    return sorted([datetime.fromtimestamp(s["date"], timezone.utc).date().isoformat(), s["numerator"] / s["denominator"]]
                  for s in (res.get("events") or {}).get("splits", {}).values() if s.get("denominator"))


def download(target: Path, url: str) -> None:
    contact = os.environ.get("SEC_KONTAKT")
    if not contact:
        raise SystemExit(f"{target} fehlt. Entweder im Browser laden: {url}\noder die Umgebungsvariable SEC_KONTAKT setzen (Kontaktangabe für die SEC).")
    part = target.with_suffix(".teil")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": contact}), timeout=120) as r, part.open("wb") as fh:
        shutil.copyfileobj(r, fh, 1 << 20)
    part.rename(target)


def main(folder: Path) -> None:
    sec = folder / "sec"
    sec.mkdir(parents=True, exist_ok=True)
    for name, url in BULK.items():
        if not (sec / name).exists():
            print(f"Lade {name}", flush=True)
            download(sec / name, url)
    symbols = {urllib.parse.unquote(p.name[:-7]) for p in (folder / "kurse").glob("*.csv.gz")}
    with zipfile.ZipFile(sec / "companyfacts.zip") as facts, zipfile.ZipFile(sec / "submissions.zip") as subs:
        names = set(subs.namelist())
        read = lambda n: json.loads(subs.read(n)) if n in names else None
        owner: dict[str, str] = {}
        for n in facts.namelist():  # nur Firmen mit Zahlen, das spart fast alle Dateien
            for t in (read(n) or {}).get("tickers") or []:
                owner.setdefault(t.replace(".", "-").upper(), n)
        print(f"{len(symbols & owner.keys())} von {len(symbols)} Kürzeln bei der SEC gefunden", flush=True)
        out = {}
        for s in sorted(symbols & owner.keys()):
            rows = key_figures(reports(json.loads(facts.read(owner[s])).get("facts", {})))
            if rows:
                out[s] = {"berichte": rows, "termine": result_days(read, owner[s])}
    with gzip.open(folder / "berichte.json.gz", "wt") as fh:
        json.dump(out, fh)
    print(f"{len(out)} Firmen, {sum(len(v['berichte']) for v in out.values())} Berichte, {sum(len(v['termine']) for v in out.values())} Berichtstage", flush=True)
    path = folder / "splits.json"
    splits = json.loads(path.read_text()) if path.exists() else {}
    for n, s in enumerate(sorted(out.keys() - splits.keys()), 1):
        try:
            splits[s] = fetch_splits(s)
        except (urllib.error.HTTPError, KeyError, TypeError, IndexError) as exc:
            print(f"Splits für {s} fehlen: {exc}", flush=True)
        time.sleep(PAUSE)
        if n % 100 == 0:
            path.write_text(json.dumps(splits))
            print(f"Splits: {n}", flush=True)
    path.write_text(json.dumps(splits))
    print(f"Fertig: Splits für {len(splits)} Firmen")


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
