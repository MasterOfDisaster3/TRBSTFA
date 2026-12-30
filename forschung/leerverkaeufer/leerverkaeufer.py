"""Laufen Aktien mit großen Leerverkaufspositionen schlechter? (Prüfplan: README.md)

Aufruf: python leerverkaeufer.py ORDNER laden            Kurse nach ORDNER/short/roh/kurse, langsam
        python leerverkaeufer.py ORDNER nur-abdeckung    zählt nur
        python leerverkaeufer.py ORDNER                  Schweden und Niederlande, mit frankreich davor nur Frankreich
Das jeweils andere Ergebnis kommt aus leerverkaeufer.json.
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
import nebenwerte as nw  # noqa: E402
from landkarte import alpha, num, pct  # noqa: E402

LEAST, STRONG, WAIT, MIN_STOCKS = 0.5, 3.0, 12, 10
SPLIT, NONSENSE = 2020, 25.0  # Meldungen über 25 % sind Tippfehler
LEAST_TURNOVER = {"fr": 1e6, "nl": 1e6, "se": 1e7}  # Euro und Kronen je Woche
FORGOTTEN = 730  # Tage, nach denen eine nie geschlossene Meldung nicht mehr zählt
WRONG_WEEKS = [("ATO.PA", "2024-11-08", "2024-12-06"), ("EMEIS.PA", "2023-11-10", "2023-12-01"), ("ALNEV.PA", "2022-01-28", "2022-02-04"),
               ("VIV.PA", "2024-12-06", "2024-12-13"), ("KINV-B.ST", "2019-11-08", "2019-11-15"), ("KINV-B.ST", "2024-05-31", "2024-06-07"),
               ("MTG-B.ST", "2022-06-10", "2022-06-17"), ("TEL2-B.ST", "2013-05-08", "2013-05-17")]
# Festgelegt vor der ersten Rendite. ATO, EMEIS und ALNEV sind falsch umgerechnet, bei den anderen fehlt eine große Ausschüttung in den Daten.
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


def weekly(adj: pd.DataFrame, turnover: pd.DataFrame, least: float | np.ndarray = 1e6) -> tuple[pd.DatetimeIndex, np.ndarray, np.ndarray]:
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
    return days[ends], r, (per_week >= least) & np.isfinite(last)


def without_country(r: np.ndarray, member: np.ndarray, land: np.ndarray) -> np.ndarray:
    """Zieht je Woche den Durchschnitt des eigenen Landes ab und den aller Länder wieder dazu. Sonst misst man Länder statt Leerverkäufer."""
    out, own = r.copy(), {c: land == c for c in np.unique(land)}
    whole = means(r, member)
    for k in own.values():
        out[:, k] += (whole - means(r[:, k], member[:, k]))[:, None]
    return out


def together(per: dict[str, dict]) -> dict[str, dict]:
    """Beide Schätzungen nach ihrer Genauigkeit gewichtet."""
    out = {}
    for kind in KINDS:
        v = [p[kind] for p in per.values()]
        w = np.array([(x["t"] / x["alpha"]) ** 2 for x in v])
        a = float(w @ [x["alpha"] for x in v] / w.sum())
        out[kind] = {"alpha": a, "t": float(a * np.sqrt(w.sum())), "einig": all(max(x["haelften"]) < 0 for x in v)}
    return out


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
                         "position": day(find("debut (de )?position")), "von": day(find("debut.*publication")),
                         "bis": day(find("fin.*publication"))}).dropna(subset=["isin", "anteil", "position", "von"])


def _utf8(raw: bytes) -> bool:
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def north(path: Path) -> pd.DataFrame:
    """Schweden und Niederlande: land, halter, isin, position, anteil. Der Tag der Veröffentlichung fehlt, gemeldet wird bis zum nächsten Handelstag."""
    d = pd.read_csv(path, dtype=str)
    d = d[d["land"].isin(["se", "nl"])]
    position = pd.to_datetime(d["position"])
    return pd.DataFrame({"halter": d["halter"], "isin": d["isin"], "anteil": pd.to_numeric(d["anteil"], errors="coerce").fillna(0.0), "position": position,
                         "von": position + pd.offsets.BDay(1), "bis": position + pd.Timedelta(days=FORGOTTEN)}).dropna(subset=["isin", "position"])


COUNTRIES = {"Frankreich": (("fr",), "frankreich.csv", france), "Schweden und Niederlande": (("se", "nl"), "nord.csv.gz", north)}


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
        close = d["close"].to_numpy()
        paid, _ = nw.dividends(close, d["adj"].to_numpy())
        parts["adj"][s] = pd.Series(nw.too_early(d.index.to_numpy(), d["high"].to_numpy(), d["low"].to_numpy(), close, paid)[0], d.index)
        parts["umsatz"][s] = d["close"] * d["volume"]
    adj, turnover = (pd.DataFrame(parts[k]).sort_index() for k in ("adj", "umsatz"))
    busy = adj.notna().sum(axis=1) >= 0.3 * adj.notna().sum(axis=1).rolling(20, min_periods=1).max()  # Feiertage mit einzelnen Kursen
    return adj[busy], turnover[busy]


def names(folder: Path, codes: tuple[str, ...]) -> pd.DataFrame:
    """isin -> kuerzel, land"""
    parts = [pd.read_csv(folder / "short" / f"kuerzel_{c}.csv", dtype=str).dropna(subset=["isin", "kuerzel"]).assign(land=c) for c in codes]
    return pd.concat(parts).drop_duplicates("isin").set_index("isin")


def load(folder: Path, country: str) -> tuple[pd.DataFrame, tuple, np.ndarray, list[str]]:
    """(Meldungen mit Kürzel statt ISIN, Kurse, Land je Aktie, Hinweise). Alte und neue ISIN einer Firma laufen so unter einem Kürzel."""
    codes, file, parse = COUNTRIES[country]
    rows, symbol = parse(folder / "short" / file), names(folder, codes)
    wrong = rows["anteil"] > NONSENSE
    p = prices(folder / "short" / "roh" / "kurse", sorted(set(symbol["kuerzel"])))
    known = rows["isin"].map(symbol["kuerzel"]).where(lambda x: x.isin(p[0].columns))
    land = symbol.drop_duplicates("kuerzel").set_index("kuerzel")["land"].reindex(p[0].columns).to_numpy()
    notes = [f"{country}: {len(rows)} Meldungen zu {rows['isin'].nunique()} ISIN, {known.notna().mean():.0%} davon mit Kursen ({p[0].shape[1]} Aktien), "
             f"{int(wrong.sum())} unsinnige Meldungen weggelassen."]
    return rows.assign(isin=known)[~wrong & known.notna()], p, land, notes


def study(folder: Path, country: str) -> tuple[pd.DatetimeIndex, np.ndarray, dict[str, np.ndarray], list[str]]:
    rows, (adj, turnover), land, notes = load(folder, country)
    weeks, r, usable = weekly(adj, turnover, np.array([LEAST_TURNOVER[c] for c in land]))
    total, seen = open_positions(rows, weeks, list(adj.columns))
    if len(set(land)) > 1:
        r = without_country(r, seen & usable, land)
    g = groups(total, seen, usable)
    counts = pd.DataFrame({k: g[k].sum(axis=1) for k in (*KINDS, "frei")}, weeks)["2012":].groupby(lambda x: x.year).mean().round().astype(int)
    notes += ["", f"Aktien je Woche im Schnitt, bis {weeks[-1]:%d.%m.%Y}:", "", "| Jahr | " + " | ".join(counts.columns) + " |", "| --- " * 5 + "|",
              *(f"| {y} | " + " | ".join(map(str, c)) + " |" for y, c in zip(counts.index, counts.to_numpy())), ""]
    return weeks, r, g, notes


def main(folder: Path, only_count: bool, country: str = "Schweden und Niederlande") -> None:
    weeks, r, g, notes = study(folder, country)
    if only_count:
        print("\n".join(notes))
        return
    store = folder / "leerverkaeufer.json"
    per = (json.loads(store.read_text()) if store.exists() else {}) | {country: judge(weeks, r, g)}
    text = report(verdicts(per), notes)
    if len(per) > 1:
        text += "\nBeide zusammen, nach Genauigkeit gewichtet: " + ", ".join(
            f"{KINDS[k]} {pct(v['alpha'])} (t {num(v['t'])}{', belegt' if v['einig'] and v['t'] <= -PROVEN else ''})" for k, v in together(per).items()) + ".\n"
    (folder / "leerverkaeufer.md").write_text(text)
    store.write_text(json.dumps(per))
    print(text)


if __name__ == "__main__":
    where = Path(sys.argv[1]).expanduser()
    if "laden" in sys.argv:
        ke.load_all(where / "short" / "roh", sorted({s for codes, *_ in COUNTRIES.values() for s in names(where, codes)["kuerzel"]}))
    else:
        main(where, "nur-abdeckung" in sys.argv, "Frankreich" if "frankreich" in sys.argv else "Schweden und Niederlande")
