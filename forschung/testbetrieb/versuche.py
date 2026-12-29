"""Setzt sich bei frei zusammengesetzten Regeln fort, was vorn liegt? Prüfplan in README.md."""

from __future__ import annotations

import gzip
import csv
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from urllib.parse import quote

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "forschung" / "gewinnziel"), str(ROOT / "forschung" / "lernen")]
from auswahl import COST, MAX_STOP, market  # noqa: E402
from trbstfa import rules, testbetrieb  # noqa: E402
from trbstfa.levels import Planner  # noqa: E402
from trbstfa.models import Bar  # noqa: E402
from trbstfa.regime import REGIMES, classify  # noqa: E402
from trbstfa.strategies import candidate_grid  # noqa: E402

SEED, FRESH, GROUP, END, BATCH = 2026, 300, 17, "2023-12-31", 60
FIRST, SPLIT, BACK, LEADERS = 2008, 2016, 5, 8
UTC = timezone.utc


def pool_of_rules(count: int = FRESH) -> tuple[list, int]:
    """Eltern, danach gleich viele Kinder in derselben Reihenfolge."""
    rng, parents = random.Random(SEED), list(candidate_grid())
    known = set(parents)
    while len(parents) < len(candidate_grid()) + count:
        spec = testbetrieb.fresh(rng)
        if spec not in known:
            known.add(spec)
            parents.append(spec)
    children = []
    for parent in parents:
        while True:
            try:
                child = testbetrieb.sharpen(parent, rng)
            except rules.RuleError:
                continue
            if child not in known:
                break
        known.add(child)
        children.append(child)
    return parents + children, len(parents)


def one_stock(stock, specs, level, quarter):
    """Summe des Vorsprungs und Zahl der Trades je (Regel, Marktlage, Quartal des Kaufs, Verkauf erst im nächsten Jahr)."""
    dates, o, h, l, c, v, member, pos = stock
    bars = [Bar(datetime.fromisoformat(d).replace(tzinfo=UTC), *x) for d, *x in zip(dates, *(a.tolist() for a in (o, h, l, c, v)))]
    planner, regimes = Planner.of(bars, MAX_STOP), classify([b.close for b in bars])
    n = len(bars)
    lage = np.array([REGIMES.index(r) if r else -1 for r in regimes])
    allowed = (np.arange(n) >= 240) & (np.arange(n) < n - 1) & member & (lage >= 0)
    results, found = {}, {}

    def result(t):
        if t not in results:
            trade = planner._trade(t)
            if trade and trade[0] < n:
                buy, sell = pos[t + 1], pos[trade[0]]
                edge = trade[1] / c[t + 1] - 1 - COST - (level[sell] / level[buy] - 1)
                results[t] = trade[0], edge, int(quarter[buy]), int(quarter[sell] // 4 > quarter[buy] // 4)
            else:
                results[t] = (trade[0], None, 0, 0) if trade else None
        return results[t]
    for k, spec in enumerate(specs):
        if k % BATCH == 0:  # sonst wachsen die Zwischenspeicher auf mehrere Gigabyte
            shared, planner._signals = rules.Reihen(bars), {}
        on = np.array(spec.on(bars, shared)) == 1
        fresh = on & allowed
        fresh[1:] &= ~(on[:-1] & (lage[:-1] == lage[1:]))
        free = [0] * len(REGIMES)
        for t in np.flatnonzero(fresh):
            r = lage[t]
            if t < free[r]:
                continue
            trade = result(int(t))
            if trade is None:
                continue
            free[r] = trade[0]
            if trade[1] is not None:
                cell = found.setdefault((k, int(r), trade[2], trade[3]), [0.0, 0])
                cell[0] += trade[1]
                cell[1] += 1
    return [(*key, s, m) for key, (s, m) in found.items()]


def compare(a, b) -> tuple[float, float, int]:
    """a, b: (Summe, Zahl) je Marktlage und Quartal. Mittlerer Unterschied je Trade, t-Wert über Quartale, Quartale."""
    (sa, na), (sb, nb) = a, b
    both = (na > 0) & (nb > 0)
    w = np.where(both, na * nb / np.maximum(na + nb, 1), 0.0)
    d = np.where(both, sa / np.maximum(na, 1) - sb / np.maximum(nb, 1), 0.0)
    weight, total = w.sum(0), (w * d).sum(0)
    used = weight > 0
    q = int(used.sum())
    if q < 2:
        return 0.0, 0.0, q
    mean = total.sum() / weight.sum()
    rest = (total - weight * mean)[used]
    return float(mean), float(mean / (np.sqrt((rest ** 2).sum() * q / (q - 1)) / weight.sum())), q


def against_market(a) -> tuple[float, float, int]:
    s, n = a[0].sum(0), a[1].sum(0)
    used = n > 0
    q = int(used.sum())
    if q < 2:
        return 0.0, 0.0, 0
    mean = s.sum() / n.sum()
    rest = (s - n * mean)[used]
    return float(mean), float(mean / (np.sqrt((rest ** 2).sum() * q / (q - 1)) / n.sum())), int(n.sum())


class Table:
    """Summe und Zahl je Aktiengruppe, Regel, Marktlage und Quartal ab Jahr `base`."""

    def __init__(self, groups: int, specs: int, base: int, quarters: int):
        self.base = base
        self.s = np.zeros((groups, specs, len(REGIMES), quarters, 2), np.float32)
        self.n = np.zeros_like(self.s, np.int32)

    def add(self, group: int, rows) -> None:
        for k, r, q, late, s, m in rows:
            self.s[group, k, r, q - self.base * 4, late] += s
            self.n[group, k, r, q - self.base * 4, late] += m

    def year(self, y: int) -> slice:
        return slice((y - self.base) * 4, (y - self.base + 1) * 4)

    def past(self, y: int, back: int, groups=slice(None)) -> tuple[np.ndarray, np.ndarray]:
        """Vorsprung und Zahl je Regel und Marktlage aus den `back` Jahren vor y, ohne Trades, die am 1. Januar noch liefen."""
        old, last = slice((y - back - self.base) * 4, (y - 1 - self.base) * 4), self.year(y - 1)
        s, n = (x[groups][:, :, :, old].sum((0, 3, 4)) + x[groups][:, :, :, last, 0].sum((0, 3)) for x in (self.s, self.n))
        return np.where(n > 0, s / np.maximum(n, 1), np.nan), n

    def future(self, y: int, groups=slice(None)) -> tuple[np.ndarray, np.ndarray]:
        """Je Regel, Marktlage und Quartal des Jahres y."""
        return tuple(x[groups][:, :, :, self.year(y)].sum((0, 4), dtype=float) for x in (self.s, self.n))


def picked(future, masks):
    """Summe der Regeln, die masks (Regel, Marktlage) auswählt."""
    return tuple((x * masks[:, :, None]).sum(0) for x in future)


def join(parts):
    return tuple(np.concatenate([p[i] for p in parts], axis=1) for i in (0, 1))


def study(table: Table, parents: int, years) -> dict[str, dict[int, tuple]]:
    """Je Gruppe und Jahr: Summe und Zahl der Trades im Folgejahr."""
    out: dict[str, dict[int, tuple]] = {}
    specs = table.s.shape[1]
    child = np.arange(specs) >= parents
    for y in years:
        future = table.future(y)
        mean, n = table.past(y, BACK)
        ok = n >= 100
        front, back, family = (np.zeros((specs, len(REGIMES)), bool) for _ in range(3))
        for r in range(len(REGIMES)):
            order = [k for k in np.argsort(np.nan_to_num(mean[:, r], nan=-9)) if ok[k, r]]
            tenth = max(len(order) // 10, 1)
            back[order[:tenth], r], front[order[-tenth:], r] = True, True
            family[[k + parents for k in order[::-1] if k < parents][:LEADERS], r] = True
        out.setdefault("vorn", {})[y] = picked(future, front)
        out.setdefault("hinten", {})[y] = picked(future, back)
        out.setdefault("alle", {})[y] = picked(future, ok)
        out.setdefault("kinder_vorn", {})[y] = picked(future, family)
        out.setdefault("kinder_alle", {})[y] = picked(future, np.repeat(child[:, None], len(REGIMES), 1))
        mean, n = table.past(y, 1)
        out.setdefault("behalten_600", {})[y] = picked(future, (n >= 30) & (mean >= 0))
        out.setdefault("verworfen_600", {})[y] = picked(future, (n >= 30) & (mean < 0))
        kept, gone = [], []
        for g in range(table.s.shape[0]):
            mean, n = table.past(y, 1, [g])
            own = table.future(y, [g])
            rest = tuple(a - b for a, b in zip(future, own))
            kept.append(picked(rest, (n >= 30) & (mean >= 0)))
            gone.append(picked(rest, (n >= 30) & (mean < 0)))
        out.setdefault("behalten_17", {})[y] = tuple(sum(p[i] for p in kept) for i in (0, 1))
        out.setdefault("verworfen_17", {})[y] = tuple(sum(p[i] for p in gone) for i in (0, 1))
    return out


QUESTIONS = (("1 Fortsetzung", "vorn", "hinten"), ("1 Fortsetzung", "vorn", "alle"), ("2 Schärfen", "kinder_vorn", "kinder_alle"),
             ("3 Aussortieren, 17 Aktien", "behalten_17", "verworfen_17"), ("3 Aussortieren, alle Aktien", "behalten_600", "verworfen_600"))


def answers(found: dict, split: int = SPLIT):
    for title, a, b in QUESTIONS:
        parts = []
        for part in (lambda y: True, lambda y: y < split, lambda y: y >= split):
            years = [y for y in found[a] if part(y)]
            parts.append(compare(join([found[a][y] for y in years]), join([found[b][y] for y in years])))
        yield title, a, b, parts, parts[0][0] > 0 and parts[0][1] >= 3 and parts[1][0] > 0 and parts[2][0] > 0


def report(found: dict, split: int = SPLIT) -> None:
    print("| Frage | Unterschied je Trade | t | bis 2015 | ab 2016 | Urteil |\n| --- | ---: | ---: | ---: | ---: | --- |")
    for title, a, b, parts, ok in answers(found, split):
        print(f"| {title}: {a} gegen {b} | {parts[0][0]:+.2%} | {parts[0][1]:.1f} | {parts[1][0]:+.2%} | {parts[2][0]:+.2%} | "
              f"{'bestätigt' if ok else 'nicht bestätigt'} |")
    print("\n| Gruppe | Trades | Vorsprung gegen den Markt | t |\n| --- | ---: | ---: | ---: |")
    for name, years in found.items():
        mean, t, n = against_market(join(list(years.values())))
        print(f"| {name} | {n} | {mean:+.2%} | {t:.1f} |", flush=True)


def volumes(folder: Path, symbol: str, dates) -> np.ndarray:
    with gzip.open(folder / "kurse" / f"{quote(symbol, safe='')}.csv.gz", "rt", newline="") as fh:
        found = {r["date"]: float(r["volume"] or 0) for r in csv.DictReader(fh)}
    return np.array([found[d] for d in dates])


def main(folder: Path) -> None:
    from gewinnziel import load
    calendar, loaded = load(folder)
    level = market([s[1:] for s in loaded], len(calendar))
    quarter = np.array([int(d[:4]) * 4 + (int(d[5:7]) - 1) // 3 for d in calendar])
    stocks = []
    for symbol, dates, o, h, l, c, member, pos in loaded:
        keep = dates <= END
        if keep.sum() >= 260 and member[keep].any():
            stocks.append(tuple(x[keep] for x in (dates, o, h, l, c, volumes(folder, symbol, dates), member, pos)))
    specs, parents = pool_of_rules()
    random.Random(SEED).shuffle(stocks)
    base = int(calendar[0][:4])
    table = Table(len(stocks) // GROUP + 1, len(specs), base, (int(END[:4]) - base + 1) * 4)
    print(f"{len(stocks)} Aktien, {len(specs)} Regeln, {calendar[0]} bis {END}", flush=True)
    with ProcessPoolExecutor() as pool:
        work = pool.map(partial(one_stock, specs=specs, level=level, quarter=quarter), stocks, chunksize=2)
        for i, rows in enumerate(work):
            table.add(i // GROUP, rows)
            if i % 100 == 99:
                print(f"{i + 1} Aktien fertig", flush=True)
    print(f"{int(table.n.sum())} Trades", flush=True)
    report(study(table, parents, range(FIRST, int(END[:4]) + 1)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
