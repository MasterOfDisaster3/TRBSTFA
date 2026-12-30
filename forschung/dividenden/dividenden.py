"""Laufen Aktien in den Wochen vor ihrer Dividende besser? (Prüfplan: README.md)

Aufruf: python dividenden.py ORDNER abdeckung    zählt nur, zeigt keine Rendite
        python dividenden.py ORDNER usa          die beiden amerikanischen Gruppen, mit europa die beiden europäischen
Liest ORDNER/europa (siehe ../nebenwerte), ORDNER/kurse mit mitglieder.json (siehe ../rangliste) und ORDNER/kurse-neu (siehe ../firmendaten).
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / k) for k in ("landkarte", "nebenwerte", "insider", "rangliste")]
import insider as base  # noqa: E402
import nebenwerte as nw  # noqa: E402
from landkarte import num, pct  # noqa: E402

BEFORE, LATEST, QUIET, YEAR = 21, 10, 30, 370
SEEN, LEAST, MOST = 0.0005, 0.002, 0.08  # ab wann ein Abschlag zählt, ab wann er einen Kauf lohnt, darüber ist es eine Abspaltung
SPLIT, PROVEN, TRACE, NEW = 2019, 3.5, 2.0, 1.65
US_COST = 0.0017
MIDDLE, LARGE = 1, 2  # Klassen in nw.SIZES
FIRST = pd.Timestamp("2005-01-01")


@dataclass
class Area:
    """Ein Markt mit seinen Dividenden. paid: Tage mal Aktien, Ausschüttung am Tag des Abschlags als Anteil des Kurses."""
    m: base.Market
    paid: np.ndarray
    cost: np.ndarray   # je Order nach Klasse
    stamp: np.ndarray  # Steuer je Kauf, Tage mal Aktien
    group: np.ndarray  # Ländergruppe

    def __post_init__(self):
        days = self.m.days.to_numpy()
        since = np.searchsorted(days, days - np.timedelta64(YEAR, "D"))
        total = np.vstack([np.zeros(self.paid.shape[1], int), np.cumsum(self.paid > 0, axis=0)])
        self.payer = total[np.arange(len(days)) + 1] - total[since] > 0


def payouts(close: np.ndarray, adj: np.ndarray) -> np.ndarray:
    """Dividende je Tag als Anteil des Kurses davor. Yahoo rechnet nur Ausschüttungen in adj ein, Splits stecken in beiden Reihen."""
    part = np.append(0.0, 1 - (adj[:-1] / close[:-1]) / (adj[1:] / close[1:]))
    return np.where((part >= SEEN) & (part <= MOST), part, 0.0)


def windows(a: Area, before: int = BEFORE, collect: bool = False) -> pd.DataFrame:
    """Ein Kauf je erwarteter Dividende. collect: bis zum Tag des Abschlags halten, also mit Dividende."""
    m, rows = a.m, []
    for j in range(len(m.symbols)):
        ex = np.flatnonzero(a.paid[:, j])
        free = 0
        for e in ex:
            k = expected(m, e)
            if a.paid[e, j] < LEAST or k is None or m.days[k] < FIRST:
                continue
            live = np.flatnonzero(m.live[max(0, k - before):k - before + 5, j]) if k >= before else []
            if not len(live):
                continue
            von = k - before + int(live[0])
            if m.size[von, j] < 0 or von < free or ((ex > von - QUIET) & (ex <= von)).any():
                continue
            bis = min(k + LATEST, int(m.last[j]))
            following = ex[ex > von]
            if len(following) and following[0] - 1 <= bis:
                bis = int(following[0]) - (0 if collect else 1)
            if bis <= von:
                continue
            free = bis
            rows.append((j, von, bis, k, m.size[von, j], m.third[von, j], a.paid[e, j]))
    return pd.DataFrame(rows, columns=["aktie", "von", "bis", "termin", "klasse", "drittel", "hoehe"]).sort_values("von", kind="stable", ignore_index=True)


def expected(m: base.Market, e: int) -> int | None:
    k = int(m.days.searchsorted(m.days[e] + pd.Timedelta(days=364)))
    return k if k < len(m.days) else None


def fees(a: Area, buys: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    c = a.cost[buys["klasse"].to_numpy()]
    return c + a.stamp[buys["von"].to_numpy(), buys["aktie"].to_numpy()], c


def stamps(days: pd.DatetimeIndex, size: np.ndarray, country: list[str]) -> np.ndarray:
    """Steuer beim Kauf je Tag und Aktie. In Frankreich, Italien und Spanien trifft sie nur Firmen mit hohem Börsenwert, hier die großen."""
    out = np.zeros(size.shape, np.float32)
    for j, c in enumerate(country):
        for start, rate in nw.TAXES.get(c, []):
            out[days >= start, j] = rate
        if c not in nw.ALWAYS:
            out[size[:, j] != LARGE, j] = 0
    return out


def measure(a: Area, buys: pd.DataFrame, label: np.ndarray | None = None) -> dict | None:
    if buys.empty:
        return None
    return base.judge(a.m, buys, base.follow(a.m, buys, pool=a.payer, label=label), fees(a, buys), SPLIT)


def verdict(v: dict | None) -> str:
    if v is None or not all(h > 0 for h in v["haelften"]) or not v["t"] >= TRACE:
        return "nein"
    return "belegt" if v["t"] >= PROVEN and v["t_haelften"][1] >= NEW else "reif für einen Versuch"


def course(a: Area, buys: pd.DataFrame) -> dict[str, float]:
    """Mittlerer Vorsprung vor Kosten je Abschnitt von 21 Handelstagen rund um den erwarteten Termin, Dividende eingerechnet."""
    out = {}
    for start in (-63, -42, -21, 0, 21):
        end = start + 21
        b = buys.assign(von=buys["termin"] + start, bis=buys["termin"] + end)
        b = b[(b["von"] >= 0) & (b["bis"] < len(a.m.days))]
        known = a.m.size[b["von"], b["aktie"]]
        b = b.assign(klasse=known)[known >= 0].reset_index(drop=True)
        d = base.follow(a.m, b, pool=a.payer) if len(b) else pd.DataFrame()
        out[f"{start:+d} bis {end:+d}"] = float((d["r"] - d["vergleich"]).groupby(d["kauf"]).sum().mean()) if len(d) else np.nan
    return out


def only(a: Area, size: int) -> Area:
    m = a.m
    return Area(base.Market(m.days, m.symbols, m.price, np.where(m.size == size, m.size, -1), m.third, m.live), a.paid, a.cost, a.stamp, a.group)


# Daten

def column(d: pd.DataFrame, odd: bool = True) -> tuple[pd.DataFrame, np.ndarray]:
    """(Kurs, Umsatz, gehandelt, Dividende je Tag; Zahl der Berichtigungen). odd: krumme Kurse deuten, das geht nur mit europäischen Handelsstufen."""
    close, raw = d["close"].to_numpy(), d["adj"].to_numpy()
    paid, wrong = nw.dividends(close, raw)
    early = 0
    if odd:
        paid, early = nw.too_early(d.index.to_numpy(), d["high"].to_numpy(), d["low"].to_numpy(), close, paid)
    fixed, ok, spikes, bridged = nw.clean(paid)
    moved = np.append(False, close[1:] != close[:-1]) | (d["high"] > d["low"]).to_numpy() | (d["volume"] > 0).to_numpy()
    out = pd.DataFrame({"adj": fixed, "umsatz": close * d["volume"].to_numpy(), "gehandelt": moved.astype(float), "dividende": payouts(close, raw)}, d.index)
    return out[ok], np.array([spikes, bridged, wrong, early])


def assemble(parts: dict[str, pd.DataFrame], cost: np.ndarray, land: dict[str, str] | None = None,
             member: pd.DataFrame | None = None, days: pd.DatetimeIndex | None = None) -> Area:
    wide = {k: pd.DataFrame({s: p[k] for s, p in parts.items()}).sort_index() for k in ("adj", "umsatz", "gehandelt", "dividende")}
    if days is None:
        count = wide["adj"].notna().sum(axis=1)
        days = wide["adj"].index[count >= 0.3 * count.rolling(20, min_periods=1).max()]  # Feiertage mit einzelnen Kursen
    wide = {k: v.reindex(days) for k, v in wide.items()}
    m = base.build(wide["adj"], wide["umsatz"], wide["gehandelt"], pd.Series(1.0, days))
    if member is not None:
        m.size = np.where(member.reindex(index=days, columns=m.symbols).fillna(False).to_numpy(bool), LARGE, -1)
    country = [(land or {}).get(s, "") for s in m.symbols]
    where = {c: g for g, countries in nw.GROUPS.items() for c in countries}
    return Area(m, wide["dividende"].fillna(0.0).to_numpy(), cost, stamps(days, m.size, country), np.array([where.get(c, "") for c in country]))


def europe(folder: Path) -> tuple[Area, list[str]]:
    info = json.loads((folder / "europa" / "aktien-mit-kursen.json").read_text())
    days = pd.date_range("2003-01-01", "2026-12-31")
    rate = {"EUR": pd.Series(1.0, days)}
    for cur in {"GBP" if v["waehrung"] == "GBp" else v["waehrung"] for v in info.values()} - {"EUR"}:
        rate[cur] = 1 / nw.read(folder / "europa" / "kurse" / f"EUR{cur}=X.csv.gz")["close"].reindex(days, method="ffill").bfill()
    rate["GBp"] = rate.get("GBP", rate["EUR"]) / 100
    parts, errors = {}, np.zeros(4, int)
    for s, v in info.items():
        path = folder / "europa" / "kurse" / f"{s}.csv.gz"
        d = nw.european(path, v["waehrung"]) if path.exists() else pd.DataFrame()
        if len(d) < 260:
            continue
        p, found = column(d)
        euro = rate[v["waehrung"]].reindex(p.index).to_numpy()
        p = p.assign(adj=p["adj"] * euro, umsatz=p["umsatz"] * euro)
        if not p["umsatz"].rolling(base.HOLD, min_periods=100).median().max() >= nw.SIZES["mittel"][0]:
            continue  # war nie groß genug
        parts[s] = p.astype(np.float32).astype({"adj": float})
        errors += found
    a = assemble(parts, base.COSTS, {s: info[s]["land"] for s in parts})
    return a, [f"Europa: {len(parts)} Aktien waren zeitweise mittel oder groß. {errors[0]} Tage als Ausreißer entfernt, {errors[1]} Sprünge überbrückt, "
               f"{errors[2]} falsche Ausschüttungen und {errors[3]} zu früh umgerechnete Tage berichtigt"]


def plain(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path, index_col="date", parse_dates=["date"]).dropna(subset=["high", "low", "close", "adj"])
    return d[~d.index.duplicated(keep="last")].fillna({"volume": 0.0}).astype(float)


def america(folder: Path, name: str) -> tuple[Area, list[str]]:
    """name: kurse (S&P 500) oder kurse-neu."""
    import urllib.parse

    from laden import SECTOR_ETFS
    skip, parts, errors = {"SPY", "RSP", "^VIX", *SECTOR_ETFS}, {}, np.zeros(4, int)
    for path in sorted((folder / name).glob("*.csv.gz")):
        s = urllib.parse.unquote(path.name[:-7])
        d = plain(path) if s not in skip else pd.DataFrame()
        if len(d) < 260:
            continue
        parts[s], found = column(d, odd=False)
        errors += found
    days = plain(folder / "kurse" / "SPY.csv.gz").index
    member = None
    if name == "kurse":
        import modell
        close = pd.DataFrame({s: p["adj"] for s, p in parts.items()}).reindex(days)
        table, _ = modell.member_table(json.loads((folder / "mitglieder.json").read_text()), days, list(close))
        member = modell.trusted(table, close)
    a = assemble(parts, np.full(3, US_COST), None, member, days)
    return a, [f"{name}: {len(parts)} Aktien. {errors[0]} Tage als Ausreißer entfernt, {errors[1]} Sprünge überbrückt, {errors[2]} falsche Ausschüttungen berichtigt"]


def areas(folder: Path, where: str = "") -> tuple[dict[str, Area], list[str]]:
    out, notes = {}, []
    if where != "usa":
        eu, notes = europe(folder)
        out |= {"Europa, große": only(eu, LARGE), "Europa, mittlere": only(eu, MIDDLE)}
    if where != "europa":
        sp, more = america(folder, "kurse")
        new, last = america(folder, "kurse-neu")
        out |= {"USA, S&P 500": sp, "USA, andere Firmen": only(new, LARGE)}
        notes = notes + more + last
    return out, notes


HEAD = ["| | Käufe | im Schnitt zugleich | Alpha pro Jahr | t | bis 2018 und ab 2019 (t) | vor Kosten (t) | je Trade gegen Vergleich | besser als Vergleich | Urteil |",
        "| --- " * 10 + "|"]


def row(name: str, v: dict | None, word: str = "") -> str:
    if v is None:
        return f"| {name} | zu wenige |" + " |" * 8
    return (f"| {name} | {v['faelle']} | {v['laufend']:.0f} | {pct(v['alpha'])} | {num(v['t'])} | {pct(v['haelften'][0])} und {pct(v['haelften'][1])} "
            f"({num(v['t_haelften'][1])}) | {pct(v['vor_kosten'])} ({num(v['t_vor'])}) | {pct(v['je_trade'])} | {100 * v['besser']:.0f} % | {word} |")


def coverage(name: str, a: Area) -> list[str]:
    b = windows(a)
    hit = a.paid[np.minimum(b["bis"] + 1, len(a.m.days) - 1), b["aktie"]] > 0
    year = a.m.days[b["von"]].year
    per = lambda y: f"{y}: {(year == y).sum()}"
    pool = ((a.m.size >= 0) & a.payer).sum(axis=1)
    month = a.m.days[b["von"]].month.value_counts().sort_index()
    return [f"{name}: {len(b)} Käufe ({', '.join(per(y) for y in (2006, 2010, 2014, 2018, 2022, 2026))}), im Mittel {(b['bis'] - b['von']).mean():.0f} "
            f"Handelstage gehalten, {100 * hit.mean():.0f} % enden am Tag vor einem Abschlag",
            f"  Käufe je Kalendermonat: {', '.join(f'{k}: {n}' for k, n in month.items())}",
            f"  Vergleichsaktien am Jahresende: {', '.join(f'{y}: {pool[a.m.days.year == y][-1]}' for y in (2006, 2010, 2014, 2018, 2022, 2026) if (a.m.days.year == y).any())}"]


def report(found: dict[str, Area], notes: list[str]) -> tuple[str, dict]:
    main, shown, ways, raw = [], [], [], {}
    for name, a in found.items():
        buys = windows(a)
        v = measure(a, buys)
        main.append(row(name, v, verdict(v)))
        raw[name] = v and v | {"urteil": verdict(v)}
        high = (buys["hoehe"] >= buys["hoehe"].median()).to_numpy()
        more = {"Kauf 10 Tage vorher": measure(a, windows(a, 10)), "Kauf 42 Tage vorher": measure(a, windows(a, 42)),
                "mit Dividende": measure(a, windows(a, collect=True)), "hohe Dividenden": measure(a, buys[high].reset_index(drop=True)),
                "niedrige Dividenden": measure(a, buys[~high].reset_index(drop=True))}
        if len(set(a.group)) > 1:
            more["Vergleich in der Ländergruppe"] = measure(a, buys, a.group)
        shown += [row(f"{name}: {k}", x) for k, x in more.items()]
        way = course(a, buys)
        ways.append(f"| {name} | " + " | ".join(pct(x) for x in way.values()) + " |")
        raw |= {f"{name}: {k}": x for k, x in more.items()} | {f"{name}: Verlauf": way}
    text = ["# Vor der Dividende kaufen, nach Kosten", "", *HEAD, *main, "", "## Nur gezeigt", "", *HEAD, *shown, "",
            "Vorsprung vor Kosten in Abschnitten rund um den erwarteten Termin (Handelstage):", "", "| | " + " | ".join(way) + " |", "| --- " * (len(way) + 1) + "|", *ways,
            "", *(f"- {n}" for n in notes)]
    return "\n".join(text) + "\n", raw


def main(folder: Path, what: str) -> None:
    found, notes = areas(folder, what)
    notes += [l for name, a in found.items() for l in coverage(name, a)]
    if what == "abdeckung":
        print("\n".join(notes))
        return
    text, raw = report(found, notes)
    (folder / f"dividenden-{what}.md").write_text(text)
    (folder / f"dividenden-{what}.json").write_text(json.dumps(raw))
    print(text)


if __name__ == "__main__":
    if sys.argv[2] not in ("abdeckung", "usa", "europa"):
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]).expanduser(), sys.argv[2])
