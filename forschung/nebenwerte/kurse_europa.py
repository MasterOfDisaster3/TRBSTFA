"""Wählt die europäischen Aktien aus und lädt ihre Tageskurse von Yahoo, langsam. Alles bleibt lokal. (Prüfplan: README.md)

Aufruf: python kurse_europa.py ORDNER auswahl     schreibt ORDNER/europa/aktien.json und zählt
        python kurse_europa.py ORDNER laden       lädt nach ORDNER/europa/kurse, setzt unterbrochene Läufe fort
Beim ersten Nein der Quelle hört es auf: Der laufende Bot braucht dieselbe Quelle, und eine Ablehnung wird nicht umgangen.
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from trbstfa import net  # noqa: E402

PLACES = {".DE": ("DE", ["Germany"]), ".VI": ("AT", ["Austria"]), ".SW": ("CH", ["Switzerland", "Liechtenstein"]), ".ST": ("SE", ["Sweden"]),
          ".OL": ("NO", ["Norway"]), ".CO": ("DK", ["Denmark", "Faroe Islands", "Greenland"]), ".HE": ("FI", ["Finland"]),
          ".L": ("GB", ["United Kingdom", "Guernsey", "Jersey", "Isle of Man"]), ".IR": ("IE", ["Ireland"]), ".PA": ("FR", ["France"]),
          ".AS": ("NL", ["Netherlands"]), ".BR": ("BE", ["Belgium"]), ".MI": ("IT", ["Italy"]), ".MC": ("ES", ["Spain"]), ".LS": ("PT", ["Portugal"])}
FUND = re.compile(r"\b(?:trust|vct|fund|funds|fonds|sicav|sicaf|reit|etf|etn|warrants?|rights|investment co|investment company)\b", re.I)
EXTRA = ["EURSEK=X", "EURNOK=X", "EURDKK=X", "EURCHF=X", "EURGBP=X", "EURUSD=X", "EXSA.DE"]
START, PAUSE = datetime(2003, 1, 1, tzinfo=timezone.utc), 1.2


class Refused(RuntimeError):
    pass


def choose(d: pd.DataFrame) -> tuple[dict[str, dict], list[str]]:
    """Eine Aktie je Firma an der Heimatbörse. d: symbol, name, country, industry, isin, market_cap und, falls bekannt, delisted."""
    d = d.dropna(subset=["symbol"]).copy()
    d["endung"] = d["symbol"].str.extract(r"(\.[A-Z]+)$")[0]
    d = d[d["endung"].isin(PLACES)]
    d = d[[c in PLACES[e][1] for c, e in zip(d["country"], d["endung"])]]
    text = d["name"].fillna("") + " " + d.get("industry", pd.Series("", d.index)).fillna("")
    fund = text.str.contains(FUND)
    d = d[~fund]
    d["firma"] = d["name"].fillna(d["symbol"]).str.lower().str.replace(r"[^a-z0-9]+", " ", regex=True).str.replace(
        r"\b(ab|asa|as|a s|plc|ag|se|sa|nv|spa|oyj|class|ser|series|publ|a|b|c|vz|st|pref|prf)\b", " ", regex=True).str.split().str.join(" ")
    counts = [f"{e}: {len(g)} Zeilen, {g['firma'].nunique()} Firmen" for e, g in d.groupby("endung")]
    return {s: {"land": PLACES[e][0], "firma": f} for s, e, f in zip(d["symbol"], d["endung"], d["firma"])}, [f"{int(fund.sum())} Fonds und Ähnliches weggelassen", *counts]


HEAD = ["date", "high", "low", "close", "adj", "volume", "roh"]


def as_traded(stamps: list[int], splits: dict) -> list[float]:
    """Faktor je Tag, der aus dem rückwirkend geteilten Kurs wieder den damaligen macht. Sonst wüsste ein Mindestkurs von späteren Zusammenlegungen."""
    known = [(int(v["date"]), float(v["numerator"]) / float(v["denominator"])) for v in splits.values()
             if float(v.get("denominator") or 0) and float(v.get("numerator") or 0)]
    out = []
    for ts in stamps:
        factor = 1.0
        for day, ratio in known:
            factor *= ratio if day // 86400 > ts // 86400 else 1.0
        out.append(factor)
    return out


def fetch(symbol: str) -> tuple[list[list], str]:
    """(Tageskurse wie in HEAD, Währung)"""
    q = urllib.parse.urlencode({"period1": int(START.timestamp()), "period2": int(time.time()), "interval": "1d",
                                "events": "div,splits", "includeAdjustedClose": "true"})
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?{q}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": net.BOT}), timeout=30) as r:
            res = json.loads(r.read())["chart"]["result"][0]
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403, 429, 999):
            raise Refused(f"Quelle lehnt ab ({exc.code})") from exc
        raise
    quote, off = res["indicators"]["quote"][0], res["meta"].get("gmtoffset", 0)
    adj = (res["indicators"].get("adjclose") or [{}])[0].get("adjclose") or quote.get("close") or []
    stamps = res.get("timestamp") or []
    factors, out = as_traded(stamps, (res.get("events") or {}).get("splits") or {}), []
    for i, ts in enumerate(stamps):
        row = [quote[k][i] for k in ("high", "low", "close")] + [adj[i]]
        if None not in row and min(row) > 0:
            out.append([datetime.fromtimestamp(ts + off, timezone.utc).date().isoformat(), *row, quote["volume"][i] or 0, row[2] * factors[i]])
    return out, res["meta"].get("currency") or ""


def load_all(folder: Path, symbols: list[str]) -> None:
    """Lädt nach folder/kurse und merkt sich den Stand in folder/stand.json."""
    target, state = folder / "kurse", folder / "stand.json"
    target.mkdir(parents=True, exist_ok=True)
    done = json.loads(state.read_text()) if state.exists() else {}  # Kürzel -> Währung oder Grund, warum es keine Kurse gibt
    todo = [s for s in symbols if s not in done]
    for n, s in enumerate(todo, 1):
        try:
            rows, currency = fetch(s)
            if len(rows) < 30:
                raise ValueError("zu wenig Kurse")
            with gzip.open(target / f"{s}.csv.gz", "wt", newline="") as fh:
                csv.writer(fh).writerows([HEAD, *rows])
            done[s] = currency
        except Refused as exc:
            print(f"Abgebrochen nach {n - 1} von {len(todo)}: {exc}")
            break
        except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
            done[s] = f"fehlt: {exc}"[:80]
        if n % 50 == 0 or n == len(todo):
            state.write_text(json.dumps(done))
        if n % 200 == 0:
            print(f"{n}/{len(todo)}, ohne Kurse: {sum(v.startswith('fehlt') for v in done.values())}", flush=True)
        time.sleep(PAUSE)
    state.write_text(json.dumps(done))


def finish(folder: Path) -> list[str]:
    """Trägt die Währung ein und behält je Firma die Aktie mit dem höheren Umsatz. Ohne Kurse bleibt die Firma in der Liste und zählt als fehlend."""
    info, done = json.loads((folder / "aktien.json").read_text()), json.loads((folder / "stand.json").read_text())
    volume = {}
    for s in info:
        if not done.get(s, "fehlt").startswith("fehlt"):
            with gzip.open(folder / "kurse" / f"{s}.csv.gz", "rt", newline="") as fh:
                volume[s] = sum(float(r["close"]) * float(r["volume"]) for r in csv.DictReader(fh))
    best: dict[tuple, str] = {}
    for s in sorted(volume, key=volume.get, reverse=True):
        best.setdefault((info[s]["land"], info[s]["firma"]), s)
    keep = {s: {"land": info[s]["land"], "waehrung": done[s]} for s in best.values() if done[s] in ("EUR", "GBp", "GBP", "SEK", "NOK", "DKK", "CHF", "USD")}
    (folder / "aktien-mit-kursen.json").write_text(json.dumps(keep))
    firms = {(v["land"], v["firma"]) for v in info.values()}
    return [f"{land}: {sum(k[0] == land for k in firms)} Firmen auf der Liste, {sum(v['land'] == land for v in keep.values())} mit Kursen"
            for land in sorted({k[0] for k in firms})]


def main(folder: Path, what: str) -> None:
    base = folder / "europa"
    if what == "auswahl":
        source = next(p for p in sorted((base / "liste").rglob("*")) if re.search(r"equities.*\.(csv|bz2|gz|zip)$", p.name.lower()))
        info, notes = choose(pd.read_csv(source, dtype=str))
        (base / "aktien.json").write_text(json.dumps(info))
        print("\n".join([f"{len(info)} Aktien", *notes]))
    else:
        load_all(base, [*EXTRA, *json.loads((base / "aktien.json").read_text())])
        print("\n".join(finish(base)))


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser(), sys.argv[2])
