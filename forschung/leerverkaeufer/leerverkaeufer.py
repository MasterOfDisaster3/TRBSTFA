"""Laufen Aktien mit großen Leerverkaufspositionen schlechter? (Prüfplan: README.md)

Aufruf: python leerverkaeufer.py ORDNER laden            Kurse nach ORDNER/short/roh/kurse, langsam
        python leerverkaeufer.py ORDNER nur-abdeckung    zählt nur
        python leerverkaeufer.py ORDNER
Liest ORDNER/short: die Meldungen, kuerzel_LAND.csv (isin, kuerzel) und die Kurse.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / k) for k in ("landkarte", "nebenwerte")]
import kurse_europa as ke  # noqa: E402
from landkarte import alpha, num, pct  # noqa: E402

LEAST, STRONG, WAIT, MIN_STOCKS = 0.5, 3.0, 12, 10
SPLIT, NONSENSE = 2020, 25.0  # Meldungen über 25 % sind Tippfehler
LEAST_TURNOVER = {"EUR": 1e6, "KR": 1e7}  # je Woche
WRONG_WEEKS = [("ATO.PA", "2024-11-08", "2024-12-06"), ("EMEIS.PA", "2023-11-10", "2023-12-01"), ("ALNEV.PA", "2022-01-28", "2022-02-04"),
               ("VIV.PA", "2024-12-06", "2024-12-13")]  # falsch umgerechnet, bei VIV fehlt der Wert der Abspaltungen; festgelegt vor der ersten Rendite
PROVEN, TRACE, LAG = 3.5, 2.0, 8
KINDS = {"leer": "mit Leerverkäufern", "stark": "Summe ab 3 %", "beendet": "gerade beendet"}


def open_positions(rows: pd.DataFrame, weeks: pd.DatetimeIndex, isins: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """(Summe der offenen Positionen in Prozent, je zuvor veröffentlicht) je Woche und Aktie. rows: halter, isin, position, anteil, von, bis.

    Am selben Tag zählt die Meldung mit der jüngsten Position. Was nachgereicht wird, obwohl schon eine jüngere bekannt ist, zählt nicht."""
    who = ["halter", "isin"]
    rows = rows[rows["isin"].isin(isins)].sort_values([*who, "von", "position"], kind="stable")
    rows = rows[rows["position"] >= rows.groupby(who)["position"].cummax()].reset_index(drop=True)
    following = rows.groupby(who)["von"].shift(-1)  # eine neue Meldung ersetzt die alte
    end = pd.concat([rows["bis"], following], axis=1).min(axis=1)
    col = {s: j for j, s in enumerate(isins)}
    total, seen = np.zeros((len(weeks), len(isins))), np.zeros((len(weeks), len(isins)), bool)
    first = weeks.searchsorted(pd.DatetimeIndex(rows["von"]), side="right")
    last = np.where(end.notna(), weeks.searchsorted(pd.DatetimeIndex(end.fillna(weeks[-1])), side="right"), len(weeks))
    for a, b, isin, share in zip(first, last, rows["isin"], rows["anteil"]):
        j = col[isin]
        seen[a:, j] = True
        if share >= LEAST:
            total[a:b, j] += share
    return total, seen


def groups(total: np.ndarray, seen: np.ndarray, usable: np.ndarray) -> dict[str, np.ndarray]:
    busy = total > 0
    lately = np.zeros_like(busy)
    for k in range(1, WAIT + 1):
        lately[k:] |= busy[:-k]
    ok = seen & usable
    return {"leer": ok & busy, "stark": ok & (total >= STRONG), "beendet": ok & ~busy & lately, "frei": ok & ~busy & ~lately}


def weekly(adj: pd.DataFrame, turnover: pd.DataFrame, money: str = "EUR") -> tuple[pd.DatetimeIndex, np.ndarray, np.ndarray]:
    """(Wochen, Rendite bis zum nächsten Wochenschluss, handelbar)"""
    days = adj.index
    number = days.isocalendar().week.to_numpy()
    ends = np.flatnonzero(np.append(number[1:] != number[:-1], False))  # die laufende Woche zählt nicht
    last = adj.ffill(limit=5).to_numpy()[ends]
    r = np.full(last.shape, np.nan)
    r[:-1] = last[1:] / last[:-1] - 1
    with np.errstate(invalid="ignore"):
        back = (np.abs(r[:-1]) > 0.5) & (np.abs((1 + r[:-1]) * (1 + r[1:]) - 1) < 0.1)
    r[:-1][back] = np.nan
    r[1:][back] = np.nan
    for symbol, a, b in WRONG_WEEKS:
        if symbol in adj:
            r[(days[ends] >= a) & (days[ends] < b), adj.columns.get_loc(symbol)] = np.nan
    per_week = turnover.rolling(5, min_periods=3).sum().rolling(126, min_periods=60).median().to_numpy()[ends]
    return days[ends], r, (per_week >= LEAST_TURNOVER[money]) & np.isfinite(last)


def means(r: np.ndarray, member: np.ndarray) -> np.ndarray:
    ok = member & np.isfinite(r)
    n = ok.sum(axis=1)
    return np.where(n >= MIN_STOCKS, np.where(ok, r, 0).sum(axis=1) / np.maximum(n, 1), np.nan)


def judge(weeks: pd.DatetimeIndex, r: np.ndarray, g: dict[str, np.ndarray]) -> dict:
    free, out = means(r, g["frei"]), {}
    per_year = 52 / 12  # alpha rechnet mit zwölf Zeiträumen im Jahr
    for kind in KINDS:
        mine = means(r, g[kind])
        both = np.isfinite(mine) & np.isfinite(free)
        early = weeks.year < SPLIT
        a, t, beta = alpha(mine, free, LAG)
        count = lambda k: float(g[k][both].sum(axis=1).mean()) if both.any() else 0.0
        out[kind] = {"alpha": a * per_year, "t": t, "beta": beta, "haelften": [alpha(mine[k], free[k], LAG)[0] * per_year for k in (early, ~early)],
                     "abstand": float((mine - free)[both].mean() * 52) if both.any() else np.nan,
                     "aktien": count(kind), "frei": count("frei"), "wochen": int(both.sum())}
    return out


def verdicts(per: dict[str, dict]) -> dict[str, dict]:
    for country, kinds in per.items():
        for kind, v in kinds.items():
            steady = max(v["haelften"]) < 0 and v["alpha"] < 0
            everywhere = len(per) > 1 and all(p[kind]["alpha"] < 0 for p in per.values())
            v["urteil"] = "belegt" if steady and v["t"] <= -PROVEN else "Spur" if steady and v["t"] <= -TRACE and everywhere else "nein"
    return per


def report(per: dict[str, dict], notes: list[str]) -> str:
    head = ["Land", "Aktien", "im Schnitt je Woche", "Wochen", "Alpha pro Jahr gegen freie", "t", "bis 2019 und ab 2020", "Abstand pro Jahr", "Beta", "Urteil"]
    out = ["# Leerverkäufer in Europa", "", *notes, "", "| " + " | ".join(head) + " |", "| --- " * len(head) + "|"]
    out += [f"| {c} | {KINDS[k]} | {v['aktien']:.0f} neben {v['frei']:.0f} freien | {v['wochen']} | {pct(v['alpha'])} | {num(v['t'])} | "
            f"{pct(v['haelften'][0])} und {pct(v['haelften'][1])} | {pct(v['abstand'])} | {num(v['beta'])} | {v['urteil']} |"
            for c, kinds in per.items() for k, v in kinds.items()]
    return "\n".join(out) + "\n"


def france(path: Path) -> pd.DataFrame:
    """Meldungen der französischen Aufsicht. Das Ende steht dort bei allen Zeilen einer Kette, darum gilt immer die nächste Meldung zuerst."""
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig") if b"\xef\xbb\xbf" in raw[:3] or _utf8(raw) else raw.decode("latin-1")
    head = text.split("\n", 1)[0]
    d = pd.read_csv(io.StringIO(text), sep=";" if head.count(";") > head.count(",") else ",", dtype=str)
    find = lambda pattern: next(c for c in d if re.search(pattern, c.lower().replace("é", "e")))
    day = lambda c: pd.to_datetime(d[c], errors="coerce", dayfirst="/" in str(d[c].dropna().iloc[0]))
    return pd.DataFrame({"halter": d[find("detenteur")].str.strip(), "isin": d[find("isin")].str.strip(),
                         "anteil": pd.to_numeric(d[find("ratio|quote")].str.replace(",", "."), errors="coerce"),
                         "position": day(find("debut (de )?position")), "von": day(find("debut.*publication")), "bis": day(find("fin.*publication"))}).dropna(subset=["isin", "anteil", "position", "von"])


def _utf8(raw: bytes) -> bool:
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


COUNTRIES = {"Frankreich": ("fr", "frankreich.csv", france, "EUR")}


def prices(folder: Path, symbols: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(bereinigter Kurs, Umsatz)"""
    parts = {"adj": {}, "umsatz": {}}
    for s in symbols:
        path = folder / f"{s}.csv.gz"
        if not path.exists():
            continue
        with gzip.open(path, "rt", newline="") as fh:
            d = pd.DataFrame(list(csv.DictReader(fh)))
        d = d.set_index(pd.DatetimeIndex(d.pop("date"))).astype(float)
        d = d[~d.index.duplicated(keep="last")]
        parts["adj"][s], parts["umsatz"][s] = d["adj"], d["close"] * d["volume"]
    adj, turnover = (pd.DataFrame(parts[k]).sort_index() for k in ("adj", "umsatz"))
    busy = adj.notna().sum(axis=1) >= 0.3 * adj.notna().sum(axis=1).rolling(20, min_periods=1).max()  # Feiertage mit einzelnen Kursen
    return adj[busy], turnover[busy]


def load(folder: Path, country: str) -> tuple[pd.DataFrame, tuple, list[str]]:
    """(Meldungen mit Kürzel statt ISIN, Kurse, Hinweise). Alte und neue ISIN einer Firma laufen so unter einem Kürzel."""
    code, name, parse, _ = COUNTRIES[country]
    rows = parse(folder / "short" / name)
    wrong = rows["anteil"] > NONSENSE
    symbol = pd.read_csv(folder / "short" / f"kuerzel_{code}.csv", dtype=str).dropna(subset=["isin", "kuerzel"]).set_index("isin")["kuerzel"]
    p = prices(folder / "short" / "roh" / "kurse", sorted(set(symbol)))
    known = rows["isin"].map(symbol).where(lambda x: x.isin(p[0].columns))
    notes = [f"{country}: {len(rows)} Meldungen zu {rows['isin'].nunique()} ISIN, {known.notna().mean():.0%} davon mit Kursen ({p[0].shape[1]} Aktien), "
             f"{int(wrong.sum())} unsinnige Meldungen weggelassen."]
    return rows.assign(isin=known)[~wrong & known.notna()], p, notes


def symbols(folder: Path) -> list[str]:
    lists = [pd.read_csv(folder / "short" / f"kuerzel_{code}.csv", dtype=str)["kuerzel"].dropna() for code, *_ in COUNTRIES.values()]
    return sorted(set(pd.concat(lists)))


def main(folder: Path, only_count: bool) -> None:
    per, notes = {}, []
    for country, (*_, money) in COUNTRIES.items():
        rows, (adj, turnover), n = load(folder, country)
        weeks, r, usable = weekly(adj, turnover, money)
        g = groups(*open_positions(rows, weeks, list(adj.columns)), usable)
        counts = pd.DataFrame({k: g[k].sum(axis=1) for k in (*KINDS, "frei")}, weeks).groupby(weeks.year).mean().round().astype(int)
        notes += [*n, "", f"Von {weeks[0]:%d.%m.%Y} bis {weeks[-1]:%d.%m.%Y}. Aktien je Woche im Schnitt:", "", "| Jahr | " + " | ".join(counts.columns) + " |",
                  "| --- " * 5 + "|", *(f"| {y} | " + " | ".join(map(str, c)) + " |" for y, c in zip(counts.index, counts.to_numpy())), ""]
        if not only_count:
            per[country] = judge(weeks, r, g)
    text = "\n".join(notes) if only_count else report(verdicts(per), notes)
    if not only_count:
        (folder / "leerverkaeufer.md").write_text(text)
        (folder / "leerverkaeufer.json").write_text(json.dumps(per))
    print(text)


if __name__ == "__main__":
    where = Path(sys.argv[1]).expanduser()
    if "laden" in sys.argv:
        ke.load_all(where / "short" / "roh", symbols(where))
    else:
        main(where, "nur-abdeckung" in sys.argv)
