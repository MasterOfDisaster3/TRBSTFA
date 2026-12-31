"""Wählt die Aktien aus Australien und Kanada aus und lädt ihre Tageskurse samt Splits von Yahoo, langsam. Alles bleibt lokal. (Prüfplan: README.md)

Aufruf: python kurse.py ORDNER auswahl     liest ORDNER/europa/liste, schreibt ORDNER/uebersee/aktien.json und zählt
        python kurse.py ORDNER laden       lädt nach ORDNER/uebersee/kurse, setzt unterbrochene Läufe fort
Regeln beim Laden wie in Europa: Beim ersten Nein der Quelle hört es auf.
"""

from __future__ import annotations

import json
import re
import sys
from bisect import bisect_left
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nebenwerte"))
import kurse_europa as ke  # noqa: E402

PLACES = {".AX": ("AU", "Australia"), ".TO": ("CA", "Canada"), ".V": ("CA", "Canada")}
FUND = re.compile(r"\betf\b|\bcdr\b|\bphysical (?:uranium|gold|silver|platinum)|\bselect income\b|\bmulti-family\b|\buranium participation\b|\bgrowth portfolio\b|^test security|\bsplit (?:banc |share )?corp|\b(?:opportunities|equities|shares) fund\b", re.I)
VEHICLE = re.compile(r"\b(?:funds?|trusts?|split|income)\b", re.I)  # nur zusammen mit einer Finanzbranche oder ohne Angabe
FINANCE = "Investing, Lending & Payments"
# Vorzugsaktien, Dollar-Notierungen, Bezugsrechte und Optionsscheine, Mantelfirmen an der Venture. In Australien haben Stammaktien drei Zeichen.
# Kürzel auf -H bleiben: So heißen Firmen, denen es heute schlecht geht. Sie wegzulassen, wäre ein Blick in die Zukunft.
OTHER = re.compile(r"-P[A-Z]{1,2}\.(?:TO|V)$|-(?:U|WR|RT|RTU|CV|R|DB)\.(?:TO|V)$|[-.]P\.V$|^(?![^.]{3}\.AX$).*\.AX$")
FORM = re.compile(r"\b(?:limited|ltd|incorporated|inc|corporation|corp|company|co|plc|nl|no liability|the|class|subordinate|voting|shares|units?|a|b|c|x)\b")
CURRENCIES, HEAD = ("AUD", "CAD"), [*ke.HEAD, "split"]


def choose(d: pd.DataFrame) -> tuple[dict[str, dict], list[str]]:
    """Aktien an der Heimatbörse, auch verschwundene."""
    d = d.dropna(subset=["symbol"]).copy()
    d["endung"] = d["symbol"].str.extract(r"(\.[A-Z]+)$")[0]
    d = d[d["endung"].isin(PLACES)]
    text = lambda v: v if isinstance(v, str) else ""  # ohne Land und ohne ISIN bleibt eine Aktie drin, das sind fast nur kleine heimische Firmen
    home = [text(c) == PLACES[e][1] if text(c) else text(i)[:2] in ("", PLACES[e][0]) for e, c, i in zip(d["endung"], d["country"], d["isin"])]
    d = d[home]
    name, group = d["name"].fillna(""), d["industry_group"].fillna("")
    fund = (d["industry"] == "Capital Markets") | name.str.contains(FUND) | (group.isin(["", FINANCE]) & name.str.contains(VEHICLE))
    other = d["symbol"].str.contains(OTHER)
    notes = [f"{int(fund.sum())} Fonds und Beteiligungsgesellschaften und {int((other & ~fund).sum())} andere Papiere weggelassen"]
    d = d[~fund & ~other].copy()
    d["land"] = [PLACES[e][0] for e in d["endung"]]
    d["name"] = d["name"].fillna("").str.lower().str.replace(r"\(.*?\)", " ", regex=True).str.replace(r"[^a-z0-9]+", " ", regex=True).str.replace(
        FORM, " ", regex=True).str.split().str.join(" ")
    d["firma"] = ke.same_firm(d)
    # Toronto und Venture teilen sich die Kürzel, vergeben sie aber auch neu. Dieselbe Firma ist es nur, wenn auch der Name gleich beginnt.
    root = d["symbol"].str.extract(r"^([^.-]+)")[0].where(d["land"] == "CA", d["symbol"]) + " " + d["name"].str.split().str[0].fillna("")
    d["firma"] = ke.same_firm(d.assign(isin=root, lei=None, name=d["firma"].astype(str)))
    gone = d["delisted"].astype(str) == "True"
    notes += [f"{e}: {len(g)} Zeilen, {g['firma'].nunique()} Firmen, {int(gone[g.index].sum())} Zeilen verschwunden" for e, g in d.groupby("endung")]
    return {s: {"land": l, "firma": int(f), "weg": bool(w)} for s, l, f, w in zip(d["symbol"], d["land"], d["firma"], gone)}, notes


def with_splits(res: dict) -> tuple[list[list], str]:
    """(Tageskurse wie in HEAD, Währung). split: neue Aktien je alter, eingetragen am ersten Handelstag, ab dem sie gelten."""
    rows, currency = ke.prices(res)
    days, factor = [r[0] for r in rows], [1.0] * len(rows)
    for s in (res.get("events") or {}).get("splits", {}).values():
        day = datetime.fromtimestamp(s["date"] + res["meta"].get("gmtoffset", 0), timezone.utc).date().isoformat()
        i = bisect_left(days, day)
        if i < len(rows) and s.get("numerator") and s.get("denominator"):
            factor[i] *= s["numerator"] / s["denominator"]
    return [[*r, f] for r, f in zip(rows, factor)], currency


def main(folder: Path, what: str) -> None:
    base = folder / "uebersee"
    if what == "auswahl":
        source = next(p for p in sorted((folder / "europa" / "liste").rglob("*")) if re.search(r"equities.*\.(csv|bz2|gz|zip)$", p.name.lower()))
        info, notes = choose(pd.read_csv(source, dtype=str))
        base.mkdir(parents=True, exist_ok=True)
        (base / "aktien.json").write_text(json.dumps(info))
        print("\n".join([f"{len(info)} Aktien", *notes]))
    else:
        symbols = [*(f"EUR{c}=X" for c in CURRENCIES), *json.loads((base / "aktien.json").read_text())]
        ke.load_all(base, symbols, get=lambda s: with_splits(ke.ask(s)), head=HEAD)
        print("\n".join(ke.finish(base, CURRENCIES)))


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser(), sys.argv[2])
