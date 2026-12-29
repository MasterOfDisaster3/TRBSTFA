"""Teil 2 und 3: Käufe von Vorständen und Pflichtmeldungen (Prüfplan: README.md).

Aufruf: python ereignisse.py ORDNER vorstand      braucht duckdb, liest ORDNER/vorstand (Hugging Face austin-starks/sec-ownership-disclosures, MIT)
        python ereignisse.py ORDNER meldungen     liest ORDNER/meldungen (Hugging Face ZipLime/earnings-calendar, Apache-2.0)
"""

from __future__ import annotations

import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rangliste"))
import berichte_kopie as bk  # noqa: E402
import modell as md  # noqa: E402
from modell import COST, num, pct  # noqa: E402

HOLD, SLOTS = 60, 10                       # Handelstage, Mindestzahl der Plätze im Depot
PROVEN, CANDIDATE = 3.0, 2.0
WINDOW, BUYERS, AMOUNT = 30, 3, 10_000     # Kalendertage, verschiedene Käufer, Dollar je Käufer
MIN_CASES, MAX_KINDS, SEARCH_UNTIL = 200, 4, 2014
SKIP = {"2.02", "9.01"}


class Market:
    """Tagesrenditen, Indexzugehörigkeit und Durchschnitt aller Indexaktien."""

    def __init__(self, panel: md.Panel):
        self.days, self.member = panel.days, panel.member.to_numpy(copy=True)
        r = panel.close.pct_change(fill_method=None)
        self.r, self.mean = r.to_numpy(copy=True), r.where(panel.member).mean(axis=1).fillna(0).to_numpy(copy=True)

    def at(self, dates) -> np.ndarray:
        """Handelstag der Veröffentlichung, am Wochenende der nächste."""
        return self.days.searchsorted(pd.DatetimeIndex(dates).normalize())


def owners(folder: Path, symbols: list[str]) -> tuple[dict[int, int], dict[str, int]]:
    """Firmennummer -> Spalte. Kürzel zählen nur für Aktien, denen keine Firmennummer zugeordnet ist."""
    with gzip.open(folder / "berichte.json.gz", "rt") as fh:
        reports = json.load(fh)
    col = {s: j for j, s in enumerate(symbols)}
    by_cik = {c: col[s] for s, v in reports.items() if s in col for c in bk.with_old(s, v["cik"])}
    return by_cik, {s: j for s, j in col.items() if s not in reports}


def columns_of(ciks, tickers, by_cik: dict[int, int], by_ticker: dict[str, int]) -> np.ndarray:
    """Spalte je Zeile, -1 ohne Zuordnung."""
    return np.array([by_cik.get(int(c), by_ticker.get(bk.ticker(t), -1) if isinstance(t, str) else -1) for c, t in zip(ciks, tickers)], int)


def cases(m: Market, stock: np.ndarray, p: np.ndarray) -> list[tuple[int, int]]:
    """Fälle (Aktie, Tag der Veröffentlichung), nur Indexaktien und je Aktie höchstens einer zugleich."""
    out, busy = [], {}
    for d, j in sorted(set(zip(p.tolist(), stock.tolist()))):
        if j >= 0 and d + 2 < len(m.days) and m.member[d, j] and d >= busy.get(j, 0):
            out.append((j, d))
            busy[j] = d + HOLD + 1
    return out


def excess(m: Market, found: list[tuple[int, int]], cost: float) -> tuple[np.ndarray, np.ndarray]:
    """Tägliche Rendite über dem Durchschnitt: Kauf am Schluss des Tages nach der Veröffentlichung, Verkauf 60 Handelstage später.

    Zweiter Wert: Vorsprung je Fall über die ganze Haltedauer, vor Kosten."""
    total, n, fees, each = np.zeros(len(m.days)), np.zeros(len(m.days)), np.zeros(len(m.days)), []
    for j, d in found:
        span = slice(d + 2, min(d + 2 + HOLD, len(m.days)))
        own = m.r[span, j]
        alive = np.isfinite(own)  # endet die Aktie, endet auch der Fall
        total[span] += np.where(alive, own - m.mean[span], 0)
        n[span] += alive
        fees[d + 2] += cost
        fees[min(d + 1 + HOLD, len(m.days) - 1)] += cost
        each.append(np.where(alive, own - m.mean[span], 0).sum())
    return (total - fees) / np.maximum(n, SLOTS), np.array(each)


def measure(m: Market, found: list[tuple[int, int]], cost: float, first: int, last: int) -> dict:
    """Alpha und t-Wert für die Fälle der Jahre first bis last."""
    year = m.days.year
    found = [(j, d) for j, d in found if first <= year[d] <= last]
    if not found:
        return {"faelle": 0, "alpha": 0.0, "t": 0.0, "je_fall": 0.0}
    e, each = excess(m, found, cost)
    begin, end = min(d for _, d in found) + 2, min(max(d for _, d in found) + 2 + HOLD, len(e))
    a, t, _ = md.alpha(e[begin:end], m.mean[begin:end], HOLD)
    return {"faelle": len(found), "alpha": a, "t": t, "je_fall": float(each.mean())}


# ---------- Teil 2 ----------

BUYS = """
WITH leute AS (
    SELECT accession, min(ownerCik) AS person FROM read_parquet(?)
    WHERE (isDirector OR isOfficer) AND NOT coalesce(aff10b5One, false) GROUP BY accession),
kaeufe AS (
    SELECT issuerCik, resolvedTicker, issuerTicker, accession, transactionDate AS gehandelt, shares, pricePerShare, sharesOwnedFollowing,
           CAST(availableAt AT TIME ZONE 'UTC' AT TIME ZONE 'America/New_York' AS DATE) AS bekannt
    FROM read_parquet(?)
    WHERE transactionCode = 'P' AND rowKind = 'nonderiv' AND formType IN ('4', '5') AND acquiredDisposed = 'A'
      AND shares > 0 AND pricePerShare BETWEEN 1 AND 10000 AND year(availableAt) >= 2006)
SELECT issuerCik, coalesce(resolvedTicker, issuerTicker), person, gehandelt, bekannt, shares * pricePerShare
FROM kaeufe JOIN leute USING (accession)
QUALIFY row_number() OVER (PARTITION BY issuerCik, gehandelt, shares, pricePerShare, sharesOwnedFollowing ORDER BY bekannt, accession) = 1
"""


def read_buys(folder: Path, by_cik: dict[int, int], by_ticker: dict[str, int]) -> pd.DataFrame:
    """Käufe an der Börse. Eine gemeinsame Meldung zählt als eine Person, derselbe Kauf nur einmal (in der frühesten Meldung)."""
    import duckdb
    files = sorted((folder / "vorstand").rglob("*.parquet"))
    people = [str(p) for p in files if p.parent.name == "insider_filings"]
    rows = duckdb.connect().execute(BUYS, [people, [str(p) for p in files if str(p) not in people]]).fetchall()
    d = pd.DataFrame(rows, columns=["cik", "kuerzel", "person", "gehandelt", "bekannt", "betrag"])
    d["aktie"] = columns_of(d["cik"], d["kuerzel"], by_cik, by_ticker)
    d = d[(d["aktie"] >= 0) & (d["gehandelt"].astype(str) >= "2005") & (d["gehandelt"] <= d["bekannt"])]
    return d.astype({"gehandelt": "datetime64[s]", "bekannt": "datetime64[s]"})[["aktie", "person", "gehandelt", "bekannt", "betrag"]]

def clusters(buys: pd.DataFrame) -> pd.DataFrame:
    """Tage, an denen öffentlich wird, dass genug verschiedene Personen binnen 30 Tagen gekauft haben.

    buys: aktie, person, gehandelt, bekannt (Tage) und betrag in Dollar."""
    out = []
    for j, g in buys.sort_values("bekannt").groupby("aktie"):
        done, known, who, amount = (g[k].to_numpy() for k in ("gehandelt", "bekannt", "person", "betrag"))
        for day in np.unique(known):
            use = (known <= day) & (done <= day) & (done > day - np.timedelta64(WINDOW, "D"))
            sums = pd.Series(amount[use]).groupby(who[use]).sum()
            if (sums >= AMOUNT).sum() >= BUYERS:
                out.append((j, day))
    return pd.DataFrame(out, columns=["aktie", "tag"])


def judge_cluster(m: Market, buys: pd.DataFrame) -> dict:
    c = clusters(buys)
    found = cases(m, c["aktie"].to_numpy(int), m.at(c["tag"]))
    r = {"alles": measure(m, found, COST, 2006, 2100), "bis 2015": measure(m, found, COST, 2006, 2015), "ab 2016": measure(m, found, COST, 2016, 2100)}
    steady = min(r["bis 2015"]["alpha"], r["ab 2016"]["alpha"]) > 0
    r["urteil"] = "belegt" if steady and r["alles"]["t"] >= PROVEN else "Kandidat" if steady and r["alles"]["t"] >= CANDIDATE else "nein"
    return r


# ---------- Teil 3 ----------

def read_filings(folder: Path, m: Market, by_cik: dict[int, int], by_ticker: dict[str, int]) -> pd.DataFrame:
    """Pflichtmeldungen ab 2005, eine Zeile je Aktie, Tag der Einreichung und Art."""
    import duckdb
    files = sorted(str(p) for p in (folder / "meldungen").rglob("*.parquet"))
    rows = duckdb.connect().execute("SELECT DISTINCT cik, CASE WHEN ticker_confidence = 'as_of' THEN ticker END, filed_date, item FROM read_parquet(?) "
                                    "WHERE filed_date >= DATE '2005-01-01' AND item LIKE '%.%'", [files]).fetchall()
    d = pd.DataFrame(rows, columns=["cik", "kuerzel", "tag", "art"])
    d["aktie"] = columns_of(d["cik"], d["kuerzel"], by_cik, by_ticker)
    d = d[d["aktie"] >= 0]
    return pd.DataFrame({"aktie": d["aktie"], "p": m.at(d["tag"]), "art": d["art"]}).drop_duplicates()

def without_results(rows: pd.DataFrame) -> pd.DataFrame:
    """Streicht Meldungen, die höchstens zwei Handelstage neben Quartalszahlen derselben Aktie liegen. rows: aktie, p, art."""
    results = defaultdict(set)
    for j, p in rows.loc[rows["art"] == "2.02", ["aktie", "p"]].itertuples(index=False):
        results[j].update(range(p - 2, p + 3))
    near = np.array([p in results[j] for j, p in zip(rows["aktie"], rows["p"])], bool)
    return rows[~near & ~rows["art"].isin(SKIP)]


def judge_kinds(m: Market, rows: pd.DataFrame) -> dict:
    """Sucht bis 2014 die auffälligsten Arten und prüft nur diese ab 2015."""
    rows, search = without_results(rows), {}
    found = {k: cases(m, g["aktie"].to_numpy(), g["p"].to_numpy()) for k, g in rows.groupby("art")}
    for k, f in found.items():
        s = measure(m, f, 0.0, 2005, SEARCH_UNTIL)
        if s["faelle"] >= MIN_CASES:
            search[k] = s
    chosen = sorted((k for k, s in search.items() if abs(s["t"]) >= CANDIDATE), key=lambda k: -abs(search[k]["t"]))[:MAX_KINDS]
    confirm = {}
    for k in chosen:
        sign = np.sign(search[k]["alpha"])
        c = measure(m, found[k], COST if sign > 0 else 0.0, SEARCH_UNTIL + 1, 2100)
        good = c["t"] * sign
        confirm[k] = {**c, "richtung": "kaufen" if sign > 0 else "meiden",
                      "urteil": "belegt" if good >= PROVEN else "Kandidat" if good >= CANDIDATE else "nein"}
    return {"suche": search, "bestaetigung": confirm}


def line(name: str, r: dict) -> str:
    return f"| {name} | {r['faelle']} | {pct(r['je_fall'])} | {pct(r['alpha'])} | {num(r['t'])} |"


HEAD = ["| Fälle | Anzahl | Vorsprung je Fall vor Kosten | Alpha pro Jahr | t |", "| --- | --- | --- | --- | --- |"]
NAMES = {"1.01": "wichtiger Vertrag", "1.02": "Vertrag beendet", "1.03": "Insolvenz", "2.01": "Kauf oder Verkauf von Firmenteilen", "2.03": "neue Schulden",
         "2.04": "Schulden vorzeitig fällig", "2.05": "Umbau, Stellenabbau", "2.06": "Abschreibung", "3.01": "Börsenregeln verletzt oder Wechsel der Börse",
         "3.02": "neue Aktien außerhalb der Börse", "3.03": "Rechte der Aktionäre geändert", "4.01": "Wechsel des Prüfers", "4.02": "alte Zahlen falsch",
         "5.01": "neuer Eigentümer", "5.02": "Wechsel im Vorstand", "5.03": "Satzung geändert", "5.07": "Hauptversammlung", "7.01": "freiwillige Mitteilung",
         "8.01": "sonstiges Ereignis"}


def report_cluster(r: dict) -> str:
    rows = [line(k, r[k]) for k in ("alles", "bis 2015", "ab 2016")]
    return "\n".join(["# Käufe von Vorständen und Aufsichtsräten", "", *HEAD, *rows, "", f"Urteil: {r['urteil']}"]) + "\n"


def report_kinds(r: dict) -> str:
    name = lambda k: f"{k} {NAMES.get(k, '')}".strip()
    out = ["# Pflichtmeldungen nach Art", "", f"## Suche 2005 bis {SEARCH_UNTIL}, vor Kosten", "", *HEAD]
    out += [line(name(k), s) for k, s in sorted(r["suche"].items(), key=lambda kv: -abs(kv[1]["t"]))]
    out += ["", f"## Bestätigung ab {SEARCH_UNTIL + 1}", ""]
    found = [line(f"{name(k)}: {c['richtung']}, {c['urteil']}", c) for k, c in r["bestaetigung"].items()]
    out += [*HEAD, *found] if found else ["Keine Art war auffällig genug."]
    return "\n".join(out) + "\n"


def main(folder: Path, part: str) -> None:
    panel, _ = md.load_panel(folder)
    m, known = Market(panel), owners(folder, list(panel.close.columns))
    if part == "vorstand":
        r = judge_cluster(m, read_buys(folder, *known))
        text = report_cluster(r)
    else:
        r = judge_kinds(m, read_filings(folder, m, *known))
        text = report_kinds(r)
    (folder / f"{part}.md").write_text(text)
    (folder / f"{part}.json").write_text(json.dumps(r, indent=1, default=float))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser(), sys.argv[2])
