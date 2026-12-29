"""Lädt die historische S&P-500-Zusammensetzung und Tageskurse von Yahoo. Alles bleibt lokal.

Aufruf: python laden.py ORDNER
Unterbrochene Läufe setzen fort: Vorhandene Dateien werden nicht noch einmal geladen.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from trbstfa import net  # noqa: E402

START = datetime(2003, 1, 1, tzinfo=timezone.utc)
MEMBERS_FROM = "2005-01-01"
SECTOR_ETFS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
EXTRA = ["SPY", "RSP", "^VIX", *SECTOR_ETFS]
REPO = "https://api.github.com/repos/fja05680/sp500/contents/"
UA = {"User-Agent": net.BOT}
PAUSE = 0.35


def get(url: str, tries: int = 5) -> bytes:
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as exc:
            if exc.code in (400, 404, 422):
                raise
            time.sleep(5 * 2 ** i)
        except OSError:
            time.sleep(5 * 2 ** i)
    raise RuntimeError(f"nicht erreichbar: {url}")


def pick_members_file(files: list[dict]) -> dict:
    """Die aktuellste Datei mit der Zusammensetzung je Datum."""
    hits = [f for f in files if f["name"].startswith("S&P 500 Historical Components") and f["name"].endswith(".csv")]
    if not hits:
        raise RuntimeError("Liste der Indexmitglieder nicht gefunden")

    def key(f):
        m = re.search(r"(\d\d)-(\d\d)-(\d{4})", f["name"])
        return ("Updated" in f["name"], (m[3], m[1], m[2]) if m else ("", "", ""), f["size"])
    return max(hits, key=key)


def yahoo_symbol(ticker: str) -> str:
    """BRK.B -> BRK-B, Zusätze wie ABC-201203 (Datum des Ausscheidens) entfallen."""
    return re.sub(r"-\d{6}$", "", ticker.strip()).replace(".", "-")


def load_members(raw: bytes) -> list[tuple[str, list[str]]]:
    rows = []
    csv.field_size_limit(10_000_000)
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        rows.append((r["date"][:10], sorted({yahoo_symbol(t) for t in r["tickers"].split(",") if t.strip()})))
    return sorted(rows)


def fetch(symbol: str) -> list[list]:
    """[Datum, Eröffnung, Hoch, Tief, Schluss, bereinigter Schluss, Volumen]"""
    q = urllib.parse.urlencode({"period1": int(START.timestamp()), "period2": int(time.time()), "interval": "1d",
                                "events": "div,splits", "includeAdjustedClose": "true"})
    data = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?{q}"))
    res = data["chart"]["result"][0]
    quote, off = res["indicators"]["quote"][0], res["meta"].get("gmtoffset", 0)
    adj = (res["indicators"].get("adjclose") or [{}])[0].get("adjclose") or quote.get("close") or []
    out = []
    for i, ts in enumerate(res.get("timestamp") or []):
        row = [quote[k][i] for k in ("open", "high", "low", "close")] + [adj[i]]
        if None in row or min(row) <= 0:
            continue
        out.append([datetime.fromtimestamp(ts + off, timezone.utc).date().isoformat(), *row, quote["volume"][i] or 0])
    return out


def main(folder: Path) -> None:
    prices = folder / "kurse"
    prices.mkdir(parents=True, exist_ok=True)
    f = pick_members_file(json.loads(get(REPO)))
    print("Indexmitglieder:", f["name"], flush=True)
    members = load_members(get(f["download_url"]))
    (folder / "mitglieder.json").write_text(json.dumps(members))
    current = [m for m in members if m[0] >= MEMBERS_FROM]
    symbols = sorted({s for _, ts in current for s in ts})
    print(f"{len(members)} Stände von {members[0][0]} bis {members[-1][0]}, {len(symbols)} Aktien seit {MEMBERS_FROM}", flush=True)
    missing_file = folder / "fehlend.json"
    missing = json.loads(missing_file.read_text()) if missing_file.exists() else {}
    for n, s in enumerate(EXTRA + symbols, 1):
        path = prices / f"{urllib.parse.quote(s)}.csv.gz"
        if path.exists() or s in missing:
            continue
        try:
            rows = fetch(s)
            if len(rows) < 30:
                raise ValueError("zu wenig Kurse")
            with gzip.open(path, "wt", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["date", "open", "high", "low", "close", "adj", "volume"])
                w.writerows(rows)
        except (urllib.error.HTTPError, ValueError, KeyError, TypeError, IndexError) as exc:
            missing[s] = str(exc)[:80]
            missing_file.write_text(json.dumps(missing, indent=0))
        time.sleep(PAUSE)
        if n % 100 == 0:
            print(f"{n}/{len(EXTRA) + len(symbols)}, ohne Kurse: {len(missing)}", flush=True)
    print(f"Fertig: {len(list(prices.glob('*.csv.gz')))} Dateien, ohne Kurse: {len(missing)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
