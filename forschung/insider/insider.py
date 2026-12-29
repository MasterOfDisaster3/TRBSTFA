"""Lohnt es sich, Führungskräften schwedischer Firmen nachzukaufen? (Prüfplan: README.md)

Aufruf: python insider.py ORDNER abdeckung    zählt nur, zeigt keine Rendite
        python insider.py ORDNER
Liest ORDNER/insider-se/faelle.csv und die Kurse aus ORDNER/europa (siehe ../nebenwerte).
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / k) for k in ("landkarte", "nebenwerte")]
import nebenwerte as nw  # noqa: E402
from landkarte import alpha, num, pct  # noqa: E402

HOLD, LEAST, FEWEST, LAG, SPLIT = 126, 10, 10, 8, 2022
PROVEN, TRACE, BUFFER = 3.5, 2.0, {"belegt": 0.30, "reif für einen Versuch": 0.15}
KINDS = {"drei": "drei kaufen", "gross": "großer Kauf"}
DROPS = {"gleichpreis": "gleicher Preis am selben Tag", "vorzug": "Vorzugsaktien", "verkauf": "gleichzeitige Verkäufe"}
COSTS = np.array([c for _, _, c in nw.SIZES.values()])
SMALL = 0  # erste Klasse in nw.SIZES


@dataclass
class Market:
    """Tage mal Aktien. klasse: 0 klein, 1 mittel, 2 groß, -1 nicht handelbar. drittel: Lauf des letzten halben Jahres in der Klasse, 0 bis 2."""
    days: pd.DatetimeIndex
    symbols: list[str]
    price: np.ndarray
    size: np.ndarray
    third: np.ndarray
    live: np.ndarray

    def __post_init__(self):
        seen = np.isfinite(self.price)
        self.first, self.last = seen.argmax(axis=0), len(self.days) - 1 - seen[::-1].argmax(axis=0)
        self.filled = pd.DataFrame(self.price).ffill().to_numpy()
        week = self.days.isocalendar().week.to_numpy()
        self.week_ends = np.append(np.flatnonzero(week[1:] != week[:-1]), len(self.days) - 1)

    def returns(self, a: int, b: int) -> np.ndarray:
        """Vom Schluss des Tages a bis zum Schluss des Tages b. Wer dazwischen verschwindet, behält seinen letzten Kurs, wer schon weg ist, fehlt."""
        with np.errstate(invalid="ignore"):
            r = self.filled[b] / self.filled[a] - 1
        return np.where((self.first <= a) & (self.last > a), r, np.nan)


def thirds(past: np.ndarray, size: np.ndarray) -> np.ndarray:
    out = np.full(past.shape, -1)
    for c in range(len(COSTS)):
        p = np.where(size == c, past, np.nan)
        rows = np.flatnonzero(np.isfinite(p).sum(axis=1) >= 3)
        if not len(rows):
            continue
        low, high = np.nanquantile(p[rows], [1 / 3, 2 / 3], axis=1)
        with np.errstate(invalid="ignore"):
            t = np.where(np.isfinite(p[rows]), (p[rows] > low[:, None]).astype(int) + (p[rows] > high[:, None]), -1)
        out[rows] = np.where(t >= 0, t, out[rows])
    return out


def load(folder: Path) -> tuple[Market, list[str]]:
    info = json.loads((folder / "europa" / "aktien-mit-kursen.json").read_text())
    prices = folder / "europa" / "kurse"
    columns, errors, short = {k: {} for k in ("adj", "umsatz", "gehandelt")}, np.zeros(4, int), 0
    for s, v in info.items():
        if not s.endswith(".ST") or v["waehrung"] != "SEK" or not (prices / f"{s}.csv.gz").exists():
            continue
        d = nw.read(prices / f"{s}.csv.gz")
        if len(d) < HOLD + 20:
            short += 1
            continue
        close = d["close"].to_numpy()
        paid, wrong = nw.dividends(close, d["adj"].to_numpy())
        paid, early = nw.too_early(d.index.to_numpy(), d["high"].to_numpy(), d["low"].to_numpy(), close, paid)
        fixed, ok, spikes, bridged = nw.clean(paid, d["volume"].to_numpy())
        errors += (spikes, bridged, wrong, early)
        moved = np.append(False, close[1:] != close[:-1]) | (d["high"] > d["low"]).to_numpy() | (d["volume"] > 0).to_numpy()
        columns["adj"][s] = pd.Series(fixed, d.index)[ok]
        columns["umsatz"][s] = (d["close"] * d["volume"])[ok]
        columns["gehandelt"][s] = pd.Series(moved.astype(float), d.index)[ok]
    adj, turnover, traded = (pd.DataFrame(columns[k]).sort_index() for k in columns)
    busy = adj.notna().sum(axis=1) >= 0.3 * adj.notna().sum(axis=1).rolling(20, min_periods=1).max()  # Feiertage mit einzelnen Kursen
    crowns = nw.read(prices / "EURSEK=X.csv.gz")["close"]
    market = build(adj[busy], turnover[busy], traded[busy], crowns)
    return market, [f"{len(market.symbols)} schwedisch notierte Aktien mit Kursen, {short} mit zu kurzer Reihe",
                    f"{errors[0]} Tage als Ausreißer entfernt, {errors[1]} Sprünge überbrückt, {errors[2]} falsche Ausschüttungen und "
                    f"{errors[3]} zu früh umgerechnete Tage berichtigt"]


def build(adj: pd.DataFrame, turnover: pd.DataFrame, traded: pd.DataFrame, crowns: pd.Series) -> Market:
    """Was am jeweiligen Tag schon bekannt war: Klasse nach Umsatz und Lauf, beides bis zum Vortag."""
    euro = turnover.div(crowns.reindex(adj.index, method="ffill").bfill(), axis=0)
    median = euro.rolling(HOLD, min_periods=100).median().shift(1).to_numpy()
    share = traded.fillna(0.0).rolling(HOLD).mean().shift(1).to_numpy()
    size = np.full(adj.shape, -1)
    for c, (low, high, _) in enumerate(nw.SIZES.values()):
        with np.errstate(invalid="ignore"):
            size[(median >= low) & (median < high) & (share >= nw.TRADED)] = c
    full = adj.ffill(limit=10)
    past = (full / full.shift(HOLD) - 1).shift(1).to_numpy()
    return Market(adj.index, list(adj.columns), adj.to_numpy(), size, thirds(past, size), (traded.to_numpy() > 0) & adj.notna().to_numpy())


def entries(m: Market, cases: pd.DataFrame, later: int = 0, most: int | None = None) -> tuple[pd.DataFrame, dict[str, int]]:
    """Ein Kauf je Fall: Schluss des ersten Handelstags nach der Veröffentlichung, an dem die Aktie gehandelt wird, höchstens fünf Tage danach.

    Der zweite Wert zählt Firmen, bei denen kein Kauf möglich war, jede höchstens einmal im halben Jahr."""
    col, lost = {s: j for j, s in enumerate(m.symbols)}, dict.fromkeys(("ohne Kurse", "nicht handelbar"), 0)
    free_from, counted, rows, running = {}, {}, [], []

    def miss(why: str, c) -> None:
        if c.tag >= counted.get(c.firma, c.tag):
            lost[why] += 1
            counted[c.firma] = c.tag + pd.Timedelta(days=183)

    for c in cases.sort_values("tag", kind="stable").itertuples():
        j = col.get(c.kuerzel)
        a = int(m.days.searchsorted(c.tag + pd.Timedelta(days=1))) + later
        if a >= len(m.days) - 1 or a < free_from.get(c.firma, 0):
            continue
        if j is None or m.first[j] > a or m.last[j] <= a:
            miss("ohne Kurse", c)
            continue
        hit = np.flatnonzero(m.live[a:a + 5, j])
        if not len(hit) or m.size[a + hit[0], j] < 0:
            miss("nicht handelbar", c)
            continue
        a += int(hit[0])
        b = min(a + HOLD, int(m.last[j]))
        running = [x for x in running if x > a]
        if a >= b or a < free_from.get(c.firma, 0) or most and len(running) >= most:
            continue
        running.append(b)
        free_from[c.firma] = b
        rows.append((j, a, b, m.size[a, j], m.third[a, j], c.markt, m.days[a].year))
    return pd.DataFrame(rows, columns=["aktie", "von", "bis", "klasse", "drittel", "markt", "jahr"]), lost


def segments(m: Market, a: int, b: int) -> list[tuple[int, int, int]]:
    """(Woche, erster, letzter Tag). Zerlegt die Haltedauer an den Wochenenden, die erste und letzte Woche sind meist unvollständig."""
    k = int(np.searchsorted(m.week_ends, a, side="right"))
    out = []
    while a < b:
        end = min(int(m.week_ends[k]), b)
        out.append((k, a, end))
        a, k = end, k + 1
    return out


def follow(m: Market, buys: pd.DataFrame, alike: bool = False, days: int | None = None, pool: np.ndarray | None = None,
           label: np.ndarray | None = None) -> pd.DataFrame:
    """Je Kauf und Woche die Rendite der Aktie und die ihrer Vergleiche. Verglichen wird mit dem, was am Tag des Kaufs sonst zu haben war,
    solange es nicht selbst zum Fall wird.

    days: andere Haltedauer. pool: Tage mal Aktien, wer zum Vergleich taugt, dann auch laufende Fälle. label: nur Aktien mit gleichem Merkmal."""
    busy = np.zeros(m.price.shape, bool)
    if pool is None:
        for x in buys.itertuples():
            busy[x.von:x.bis + 1, x.aktie] = True
    returns, rows = lru_cache(4096)(m.returns), []
    for i, x in enumerate(buys.itertuples()):
        others = m.size[x.von] == x.klasse
        if alike:
            others &= m.third[x.von] == x.drittel
        if pool is not None:
            others &= pool[x.von]
        if label is not None:
            others &= label == label[x.aktie]
        others[x.aktie] = False
        for week, a, b in segments(m, x.von, min(x.von + days, int(m.last[x.aktie])) if days else x.bis):
            r = returns(a, b)
            peers = r[others & ~busy[a] & np.isfinite(r)]
            rows.append((i, week, r[x.aktie], peers.mean() if len(peers) >= FEWEST else np.nan, a == x.von, b == x.bis))
    d = pd.DataFrame(rows, columns=["kauf", "woche", "r", "vergleich", "erste", "letzte"])
    return d[np.isfinite(d["r"]) & np.isfinite(d["vergleich"])]


def judge(m: Market, buys: pd.DataFrame, held: pd.DataFrame, fees: tuple[np.ndarray, np.ndarray] | None = None, split: int = SPLIT) -> dict | None:
    """Alpha der laufenden Fälle gegen ihre Vergleiche, je Woche. fees: Kosten je Kauf und je Verkauf, sonst nach Größenklasse."""
    if held.empty:
        return None
    buy, sell = fees or (COSTS[buys["klasse"].to_numpy()],) * 2
    k = held["kauf"].to_numpy()
    d = held.assign(netto=held["r"] - buy[k] * held["erste"] - sell[k] * held["letzte"])
    w = d.groupby("woche").agg(netto=("netto", "mean"), brutto=("r", "mean"), basis=("vergleich", "mean"), n=("r", "size"))
    w = w[w["n"] >= LEAST]
    if len(w) < 104:
        return None
    year = m.days[m.week_ends[w.index]].year
    run = lambda k, on: alpha(w[k].to_numpy()[on], w["basis"].to_numpy()[on], LAG)
    everywhere = np.ones(len(w), bool)
    a, t, beta = run("netto", everywhere)
    parts = [run("netto", on) for on in (year < split, year >= split)]
    grown = d.assign(a=1 + d["r"], b=1 + d["vergleich"]).groupby("kauf")[["a", "b"]].prod()
    trade = (grown["a"] - grown["b"]).to_numpy() - buy[grown.index] - sell[grown.index]
    yearly = 52 / 12  # alpha rechnet mit zwölf Zeiträumen im Jahr
    return {"alpha": a * yearly, "t": t, "beta": beta, "haelften": [x[0] * yearly for x in parts], "t_haelften": [x[1] for x in parts],
            "vor_kosten": run("brutto", everywhere)[0] * yearly, "t_vor": run("brutto", everywhere)[1], "faelle": int(len(grown)), "laufend": float(w["n"].mean()),
            "wochen": len(w), "je_trade": float(trade.mean()), "median": float(np.median(trade)), "besser": float((trade > 0).mean()),
            "netto": w["netto"].tolist(), "basis": w["basis"].tolist(), "woche": [str(x.date()) for x in m.days[m.week_ends[w.index]]]}


def buffer(v: dict, missing: float) -> float:
    """Um so viel schlechter hätten Fälle ohne Kurse im halben Jahr laufen müssen, damit vom Vorteil nichts bleibt."""
    return v["alpha"] / 2 * (1 - missing) / missing if missing else np.inf


def verdict(v: dict | None, missing: float) -> str:
    if v is None or not all(h > 0 for h in v["haelften"]):
        return "nein"
    for word, least in (("belegt", PROVEN), ("reif für einen Versuch", TRACE)):
        if v["t"] >= least and buffer(v, missing) >= BUFFER[word]:
            return word
    return "nein"


def path(m: Market, buys: pd.DataFrame) -> dict[str, float]:
    """Mittlerer Vorsprung je Kauf vor Kosten nach 1, 3, 6 und 12 Monaten, Wochen zusammengezählt."""
    out = {}
    for name, days in (("1 Monat", 21), ("3 Monate", 63), ("6 Monate", 126), ("12 Monate", 252)):
        d = follow(m, buys[buys["von"] + days < len(m.days)], days=days)
        out[name] = float((d["r"] - d["vergleich"]).groupby(d["kauf"]).sum().mean()) if len(d) else np.nan
    return out


def cases_of(folder: Path) -> tuple[dict[str, pd.DataFrame], list[str]]:
    d = pd.read_csv(folder / "insider-se" / "faelle.csv", dtype={"kuerzel": str}, parse_dates=["tag"])
    d["tag"] = d["tag"].dt.normalize()
    out, notes = {}, []
    for kind, name in KINDS.items():
        c = d[d["art"] == kind]
        flags = c[list(DROPS)].astype(bool)
        notes.append(f"{name}: {len(c)} Tage mit erfüllter Bedingung, davon weggelassen " + ", ".join(f"{t} {int(flags[k].sum())}" for k, t in DROPS.items()))
        out[kind] = c[~flags.any(axis=1)]
    return out, notes


def lacking(m: Market, cases: pd.DataFrame) -> float:
    """Anteil der Fälle ohne Kurse, unter der Annahme, dass sie so oft handelbar gewesen wären wie die übrigen."""
    buys, lost = entries(m, cases)
    return lost["ohne Kurse"] / max(1, lost["ohne Kurse"] + len(buys) + lost["nicht handelbar"])


HEAD = ["| | Fälle | im Schnitt zugleich | Alpha pro Jahr | t | bis 2021 und ab 2022 | vor Kosten (t) | je Trade gegen Vergleich | besser als Vergleich | Puffer | Urteil |",
        "| --- " * 11 + "|"]


def row(name: str, v: dict | None, missing: float, word: str = "") -> str:
    if v is None:
        return f"| {name} | zu wenige |" + " |" * 9
    return (f"| {name} | {v['faelle']} | {v['laufend']:.0f} | {pct(v['alpha'])} | {num(v['t'])} | {pct(v['haelften'][0])} und {pct(v['haelften'][1])} | "
            f"{pct(v['vor_kosten'])} ({num(v['t_vor'])}) | {pct(v['je_trade'])} | {100 * v['besser']:.0f} % | {pct(buffer(v, missing))} | {word} |")


def coverage(m: Market, cases: dict[str, pd.DataFrame]) -> list[str]:
    out = []
    names = list(nw.SIZES)
    for kind, c in cases.items():
        buys, lost = entries(m, c)
        out += [f"{KINDS[kind]}: {len(buys)} Käufe. " + ", ".join(f"{k} {v}" for k, v in lost.items()) + f". Anteil ohne Kurse {100 * lacking(m, c):.0f} %, "
                f"an Wachstumsmärkten {100 * lacking(m, c[c['markt'] == 'wachstum']):.0f} %",
                "  je Jahr " + ", ".join(f"{y}: {n}" for y, n in buys["jahr"].value_counts().sort_index().items()),
                "  je Klasse " + ", ".join(f"{names[k]} {n}" for k, n in buys["klasse"].value_counts().sort_index().items())
                + ", je Markt " + ", ".join(f"{k} {n}" for k, n in buys["markt"].value_counts().items())]
    for y in (2017, 2020, 2023, 2026):
        row = m.size[int(m.days.searchsorted(pd.Timestamp(y, 6, 30)))]
        out.append(f"handelbar am 30.06.{y}: " + ", ".join(f"{names[c]} {(row == c).sum()}" for c in range(len(names))))
    return out


def report(m: Market, cases: dict[str, pd.DataFrame], notes: list[str]) -> tuple[str, dict]:
    main, shown, raw = [], [], {}
    for kind, name in KINDS.items():
        missing, (buys, _) = lacking(m, cases[kind]), entries(m, cases[kind])
        young = max(missing, lacking(m, cases[kind][cases[kind]["markt"] == "wachstum"]))  # dort fehlen mehr Firmen, für die Kleinen zählt das
        held = follow(m, buys)
        part = lambda keep, h=held, b=buys: judge(m, b, h[np.asarray(keep)[h["kauf"].to_numpy()]])
        small = (buys["klasse"] == SMALL).to_numpy()
        for label, v, gap in ((f"{name}, alle Größen", part(np.ones(len(buys), bool)), missing), (f"{name}, kleine Firmen", part(small), young)):
            word = verdict(v, gap)
            main.append(row(label, v, gap, word))
            raw[label] = v and v | {"puffer": buffer(v, gap), "fehlend": gap, "urteil": word}
        late, few = entries(m, cases[kind], later=5)[0], entries(m, cases[kind], most=20)[0]
        bought = m.days[buys["von"]]
        crash = (bought >= "2020-02-01") & (bought < "2020-05-01")
        more = {"ähnlicher Lauf davor": judge(m, buys, follow(m, buys, alike=True)), "eine Woche später": judge(m, late, follow(m, late)),
                "Depot aus 20 Fällen": judge(m, few, follow(m, few)), "ohne Februar bis April 2020": part(~crash),
                "Wachstumsmärkte": part((buys["markt"] == "wachstum").to_numpy()), "Hauptmarkt": part((buys["markt"] == "haupt").to_numpy())}
        shown += [row(f"{name}, {k}", v, young if k == "Wachstumsmärkte" else missing) for k, v in more.items()]
        raw |= {f"{name}, {k}": v for k, v in more.items()}
        raw[f"{name}, Verlauf"] = way = path(m, buys)
        notes = [*notes, f"{name}, Vorsprung vor Kosten nach " + ", ".join(f"{k} {pct(v)}" for k, v in way.items())]
    text = ["# Führungskräfte kaufen, Schweden, nach Kosten", "", *HEAD, *main, "", "## Nur gezeigt", "", *HEAD, *shown, "", *(f"- {n}" for n in notes)]
    return "\n".join(text) + "\n", raw


def main(folder: Path, what: str = "") -> None:
    m, notes = load(folder)
    cases, more = cases_of(folder)
    if what == "abdeckung":
        print("\n".join([*notes, *more, *coverage(m, cases)]))
        return
    text, raw = report(m, cases, [*notes, *more, *coverage(m, cases)])
    (folder / "insider.md").write_text(text)
    (folder / "insider.json").write_text(json.dumps(raw))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser(), *sys.argv[2:])
