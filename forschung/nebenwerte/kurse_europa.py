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

PLACES = {".DE": ("DE", "Germany"), ".VI": ("AT", "Austria"), ".SW": ("CH LI", "Switzerland|Liechtenstein"), ".ST": ("SE", "Sweden"),
          ".OL": ("NO", "Norway"), ".CO": ("DK FO GL", "Denmark|Faroe Islands|Greenland"), ".HE": ("FI", "Finland"),
          ".L": ("GB GG JE IM", "United Kingdom|Guernsey|Jersey|Isle of Man"), ".IR": ("IE", "Ireland"), ".PA": ("FR", "France"),
          ".AS": ("NL", "Netherlands"), ".BR": ("BE", "Belgium"), ".MI": ("IT", "Italy"), ".MC": ("ES", "Spain"), ".LS": ("PT", "Portugal")}
FUND = re.compile(r"\b(?:investment trust|vct|funds?|sicav|sicaf|etf|etn|warrants?|rights|zdp|zero dividend)\b", re.I)
REAL = re.compile(r"daily mail|secure trust|caledonian trust", re.I)  # heißen Trust, sind aber keine Fonds
OTHER = re.compile(r"-PREF|-D\.[A-Z]+$|^BE\d|^0.*\.L$")  # Vorzugs- und D-Aktien, Auktionspapiere, Zweitnotierungen
EXTRA = ["EURSEK=X", "EURNOK=X", "EURDKK=X", "EURCHF=X", "EURGBP=X", "EURUSD=X", "EXSA.DE"]
START, PAUSE = datetime(2003, 1, 1, tzinfo=timezone.utc), 1.2


class Refused(RuntimeError):
    pass


def same_firm(d: pd.DataFrame) -> list[int]:
    """Nummer je Firma. Gleiche ISIN, gleiche LEI oder gleicher Name im selben Land gehören zusammen, auch über Umbenennungen hinweg."""
    parent = list(range(len(d)))

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = i = parent[parent[i]]
        return i

    for column in ("isin", "lei", "name"):
        first: dict[tuple, int] = {}
        for i, (land, value) in enumerate(zip(d["land"], d[column])):
            if isinstance(value, str) and value:
                parent[root(i)] = root(first.setdefault((land, value), i))
    return [root(i) for i in range(len(d))]


def choose(d: pd.DataFrame) -> tuple[dict[str, dict], list[str]]:
    """Aktien an der Heimatbörse, auch verschwundene. In London fällt die ganze Branche der Kapitalmarktfirmen weg, dort sind fast alle Fonds.

    Eine Liste mit Ausnahmen würde Firmen bevorzugen, die es noch gibt."""
    d = d.dropna(subset=["symbol"]).copy()
    d["endung"] = d["symbol"].str.extract(r"(\.[A-Z]+)$")[0]
    d = d[d["endung"].isin(PLACES)]
    home = [bool(re.fullmatch(PLACES[e][1], c)) if isinstance(c, str) and c else isinstance(i, str) and i[:2] in PLACES[e][0].split()
            for e, c, i in zip(d["endung"], d["country"], d["isin"])]
    d = d[home]
    market = (d["industry"] == "Capital Markets") | (d["industry_group"] == "Capital Markets")
    london, name = d["endung"] == ".L", d["name"].fillna("")
    fund = name.str.contains(FUND) | (london & (market | (name.str.contains(r"\btrust\b", case=False) & ~name.str.contains(REAL))))
    other = d["symbol"].str.contains(OTHER) | name.str.contains(r"\bPRF\b")
    notes = [f"{int(fund.sum())} Fonds und {int((other & ~fund).sum())} andere Papiere weggelassen"]
    d = d[~fund & ~other].copy()
    d["land"] = [PLACES[e][0][:2] for e in d["endung"]]
    d["name"] = d["name"].fillna("").str.lower().str.replace(r"[^a-z0-9]+", " ", regex=True).str.replace(
        r"\b(?:ab|asa|as|a s|plc|ag|se|sa|nv|spa|oyj|class|ser|series|publ|a|b|c|vz|st|pref)\b", " ", regex=True).str.split().str.join(" ")
    d["firma"] = same_firm(d)
    gone = d["delisted"].astype(str) == "True"
    notes += [f"{e}: {len(g)} Zeilen, {g['firma'].nunique()} Firmen, {int(gone[g.index].sum())} Zeilen verschwunden" for e, g in d.groupby("endung")]
    return {s: {"land": l, "firma": int(f), "weg": bool(w)} for s, l, f, w in zip(d["symbol"], d["land"], d["firma"], gone)}, notes


HEAD = ["date", "high", "low", "close", "adj", "volume"]


def ask(symbol: str) -> dict:
    """Antwort der Quelle für eine Aktie."""
    q = urllib.parse.urlencode({"period1": int(START.timestamp()), "period2": int(time.time()), "interval": "1d",
                                "events": "div,splits", "includeAdjustedClose": "true"})
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?{q}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": net.BOT}), timeout=30) as r:
            return json.loads(r.read())["chart"]["result"][0]
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403, 429, 999):
            raise Refused(f"Quelle lehnt ab ({exc.code})") from exc
        raise


def prices(res: dict) -> tuple[list[list], str]:
    """(Tageskurse wie in HEAD, Währung)"""
    quote, off = res["indicators"]["quote"][0], res["meta"].get("gmtoffset", 0)
    adj = (res["indicators"].get("adjclose") or [{}])[0].get("adjclose") or quote.get("close") or []
    out = []
    for i, ts in enumerate(res.get("timestamp") or []):
        row = [quote[k][i] for k in ("high", "low", "close")] + [adj[i]]
        if None not in row and min(row) > 0:
            out.append([datetime.fromtimestamp(ts + off, timezone.utc).date().isoformat(), *row, quote["volume"][i] or 0])
    return out, res["meta"].get("currency") or ""


def fetch(symbol: str) -> tuple[list[list], str]:
    return prices(ask(symbol))


def load_all(folder: Path, symbols: list[str], rounds: int = 3, get=None, head: list[str] = HEAD) -> None:
    """Lädt nach folder/kurse und merkt sich den Stand in folder/stand.json. Endgültig fehlt nur, was die Quelle nicht kennt. Störungen kommen später noch einmal dran."""
    target, state = folder / "kurse", folder / "stand.json"
    target.mkdir(parents=True, exist_ok=True)
    done = json.loads(state.read_text()) if state.exists() else {}  # Kürzel -> Währung oder Grund, warum es keine Kurse gibt
    for k in range(rounds):
        todo, troubled = [s for s in symbols if s not in done], 0
        for n, s in enumerate(todo, 1):
            try:
                rows, currency = (get or fetch)(s)
                if len(rows) < 30:
                    raise ValueError("zu wenig Kurse")
                with gzip.open(target / f"{s}.csv.gz", "wt", newline="") as fh:
                    csv.writer(fh).writerows([head, *rows])
                done[s], troubled = currency, 0
            except Refused as exc:
                state.write_text(json.dumps(done))
                print(f"Abgebrochen nach {n - 1} von {len(todo)}: {exc}")
                return
            except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
                if isinstance(exc, OSError) and getattr(exc, "code", 0) not in (400, 404, 422):
                    troubled += 1
                    time.sleep(PAUSE * 20 * min(troubled, 10))
                    if troubled > 20:
                        state.write_text(json.dumps(done))
                        print(f"Abgebrochen nach {n} von {len(todo)}: Quelle seit {troubled} Versuchen gestört")
                        return
                else:
                    done[s], troubled = f"fehlt: {exc}"[:80], 0
            if n % 50 == 0:
                state.write_text(json.dumps(done))
            if n % 200 == 0:
                print(f"{n}/{len(todo)}, ohne Kurse: {sum(v.startswith('fehlt') for v in done.values())}", flush=True)
            time.sleep(PAUSE)
        state.write_text(json.dumps(done))
        print(f"Runde {k + 1}: {len(todo)} versucht, {sum(s not in done for s in symbols)} noch offen", flush=True)
        if all(s in done for s in symbols):
            return


def finish(folder: Path, currencies: tuple[str, ...] = ("EUR", "GBp", "GBP", "SEK", "NOK", "DKK", "CHF", "USD")) -> list[str]:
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
    keep = {s: {"land": info[s]["land"], "waehrung": done[s]} for s in best.values() if done[s] in currencies}
    (folder / "aktien-mit-kursen.json").write_text(json.dumps(keep))
    firms, gone = {(v["land"], v["firma"]) for v in info.values()}, [s for s, v in info.items() if v["weg"]]
    return [f"{land}: {sum(k[0] == land for k in firms)} Firmen auf der Liste, {sum(v['land'] == land for v in keep.values())} mit Kursen"
            for land in sorted({k[0] for k in firms})] + [f"verschwundene Aktien: {len(gone)} auf der Liste, {sum(s in volume for s in gone)} mit Kursen"]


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
