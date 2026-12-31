"""Kauft höchstens hundert der stärksten unter den kleinen Firmen in Australien und Kanada. (Prüfplan: README.md)

Aufruf: python uebersee.py ORDNER auswahl      Stufe 1, wählt in Europa, wie die Plätze vergeben werden (liest ORDNER/europa)
        python uebersee.py ORDNER abdeckung    Stufe 2, zählt nur, zeigt keine Rendite (liest ORDNER/uebersee)
        python uebersee.py ORDNER test         Stufe 2, liest ORDNER/uebersee und ORDNER/french
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / name) for name in ("landkarte", "nebenwerte")]
import nebenwerte as nw  # noqa: E402
from landkarte import num, pct  # noqa: E402

SLOTS, DRAWS, SEED = 100, 100, 20261230
PICK = "zufall"  # Ergebnis von Stufe 1 am 30.12.2026, sonst "staerkste", "schwaechste" oder "umsatz"
RULES = {"staerkste": "die stärksten zuerst", "schwaechste": "die am wenigsten gestiegenen zuerst", "umsatz": "die mit dem höchsten Umsatz zuerst"}
LANDS = {"AU": "Australien", "CA": "Kanada"}
HALF_SPREAD, FLOORS, ENOUGH = 0.008, (0.5, 0.2), 300
LEAST = {"AU": ("AUD", 6.0), "CA": ("CAD", 1.0)}  # Mindestgebühr je Order
DEPOTS, WORTH, HEAVY, DEAD = (5e3, 1e4, 2.5e4, 5e4, 1e5, 2.5e5, 5e5, 1e6), 0.01, 0.1, 12
READY, ALONG = 2.0, 95


def step(price: np.ndarray, land: np.ndarray) -> np.ndarray:
    """Kleinster Kursschritt an der Börse, in Landeswährung."""
    australia = np.where(price < 0.1, 0.001, np.where(price < 2, 0.005, 0.01))
    return np.where(land == "AU", australia, np.where(price < 0.5, 0.005, 0.01))


def rate(price: np.ndarray, land: np.ndarray) -> np.ndarray:
    """Gebühr des Brokers als Anteil der Order, ohne Mindestgebühr."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(land == "AU", 0.0008, np.fmin(0.005, 0.01 / price))


def stood(close: np.ndarray, split: np.ndarray) -> np.ndarray:
    """Der Kurs, der an dem Tag an der Börse stand. split: neue Aktien je alter am Tag der Umstellung, sonst 1."""
    later = np.append(split[1:], 1.0)[::-1].cumprod()[::-1]
    return close * later


def write_off(r: np.ndarray, can: np.ndarray, over: np.ndarray) -> np.ndarray:
    """Nach zwölf Monaten ohne Handel gilt eine Aktie als wertlos. over: verschwunden, dann zählt der letzte Kurs."""
    r, silent = r.copy(), np.zeros(r.shape[1], int)
    seen = np.zeros(r.shape[1], bool)
    for i in range(len(r)):
        seen |= can[i]
        silent = np.where(can[i], 0, silent + 1)
        r[i, seen & (silent == DEAD) & ~over[i]] = -1.0
    return r


def top_up(target: np.ndarray, cash: float, place: float, which: np.ndarray) -> np.ndarray:
    """Übriges Geld stockt die kleinsten Positionen auf einen vollen Platz auf, bis es verbraucht ist."""
    small = np.flatnonzero(which & (target < place))
    small = small[np.argsort(target[small], kind="stable")]
    gap = place - target[small]
    extra = np.zeros(len(target))
    extra[small] = np.clip(cash - (np.cumsum(gap) - gap), 0, gap)
    return extra


def trade(first: np.ndarray, buy: np.ndarray, keep: np.ndarray, can: np.ndarray, sell: np.ndarray, r: np.ndarray, cost: np.ndarray, stamp: np.ndarray,
          free: np.ndarray, slots: int | None = None, least: np.ndarray | None = None, turnover: np.ndarray | None = None) -> dict[str, np.ndarray]:
    """Rendite, gehandelter Anteil, Aktien und Geld je Monat. first: wer zuerst einen Platz bekommt. least: Aufschlag bis zur Mindestgebühr,
    (Mindestgebühr durch Depot, Gebührensatz). turnover: üblicher Tagesumsatz, dann sagt grenze je Order, ab welchem Depot sie zu groß wäre."""
    n = r.shape[1]
    w, out, limits = np.zeros(n), {k: np.zeros(len(r)) for k in ("rendite", "handel", "aktien", "geld", "weg")}, []
    for i in range(len(r)):
        stuck = (w > 0) & ~sell[i]
        held = ((w > 0) & keep[i]) | stuck
        new = buy[i] & (w == 0) & can[i]
        if slots:
            wanted = np.flatnonzero(new)
            new = np.zeros(n, bool)
            new[wanted[np.argsort(-first[i][wanted], kind="stable")][:max(0, slots - held.sum())]] = True
        count = max(held.sum() + new.sum(), 1)
        target = np.where(held, np.where(stuck, w, np.minimum(w, 3 / count)), 0.0)
        if new.any():
            target[new] = min(1.5 / count, max(0.0, 1 - target.sum()) / new.sum())
        if 1 - target.sum() > 0.5 / count:
            target += top_up(target, 1 - target.sum(), 1 / count, held & ~stuck & buy[i] & can[i])
        change, cash = target - w, 1 - target.sum()
        size = np.abs(change)
        orders = size > 1e-9
        fee = size @ cost[i] + np.maximum(change, 0) @ stamp
        if least is not None:
            fee += np.maximum(least[0] - least[1][i] * size, 0)[orders].sum()
        if turnover is not None:
            limits.append((HEAVY * turnover[i] / np.where(orders, size, np.nan))[orders])
        worth, money = target * (1 + np.nan_to_num(r[i])), cash * (1 + free[i])
        total = worth.sum() + money
        out["rendite"][i], out["handel"][i], out["aktien"][i], out["geld"][i] = (1 - fee) * total - 1, size.sum(), (target > 0).sum(), cash
        out["weg"][i] = ((w > 0) & (target == 0) & ~can[i]).sum()
        w = worth / total
    return out | ({"grenze": np.concatenate(limits)} if turnover is not None else {})


class Field:
    """Alles, was die Regel je Monat braucht. cost: Kosten je Order ohne Mindestgebühr, fees: Gebührensatz darin."""

    def __init__(self, p: nw.Panel, free: pd.Series, over: np.ndarray, cost: np.ndarray, fees: np.ndarray | None = None, least: np.ndarray | None = None,
                 allowed: np.ndarray | None = None):
        self.p, self.cost, self.fees, self.least = p, cost, fees, least
        self.member = p.eligible("klein") & (True if allowed is None else allowed)
        self.sell = p.can | over
        self.r = write_off(p.r, p.can, over)
        when = (p.months[:-1] + 1).to_timestamp("M").normalize()
        self.free = free.reindex(when).ffill().fillna(0.0).to_numpy()

    def run(self, first: np.ndarray | None = None, slots: int | None = SLOTS, lands: list[str] | None = None, strict: bool = False, depot: float | None = None,
            deduct: float = 0.0, detail: bool = False) -> dict | None:
        p, member = self.p, self.member if lands is None else self.member & np.isin(self.p.country, lands)
        rows = np.flatnonzero((p.months[:-1] >= pd.Period(nw.FIRST) - 1) & (member[:-1].sum(axis=1) >= nw.FEWEST))
        breaks = np.flatnonzero(np.diff(rows) > 1)
        rows = rows[breaks[-1] + 1 if len(breaks) else 0:]
        if len(rows) < 60:
            return None
        m, score = member[rows], p.score[rows]
        s = np.where(m, score, np.nan)
        top, half = (np.nanquantile(s, q, axis=1)[:, None] for q in (0.8, 0.5))
        turnover = p.x["turnover"][rows]
        with np.errstate(invalid="ignore"):
            buy, keep = m & (score >= top), (score >= (top if strict else half)) & (turnover >= nw.SIZES["klein"][0] / 2)
        order = {"staerkste": score, "schwaechste": -score, "umsatz": turnover}.get(first) if isinstance(first, str) else first
        order = np.zeros_like(score) if order is None else np.broadcast_to(order, score.shape)
        none, zero = np.zeros(score.shape[1]), np.zeros_like(score)
        common = (p.can[rows], self.sell[rows], self.r[rows])
        least = (self.least / depot, self.fees[rows]) if depot else None
        net = trade(order, buy, keep, *common, self.cost[rows], p.stamp, self.free[rows], slots, least, turnover if detail else None)
        gross = trade(order, buy, keep, *common, zero, none, self.free[rows], slots)["rendite"]
        base = trade(order, m, m, *common, zero, none, self.free[rows])["rendite"]
        when = p.months[rows] + 1
        out = nw.judge(net["rendite"] - deduct / 12, gross - deduct / 12, base, self.free[rows], net["handel"], when.year.to_numpy())
        with np.errstate(invalid="ignore"):
            spread = float(np.nanmedian(np.where(buy, p.x["spread"][rows], np.nan)))
        return out | {"aktien": float(net["aktien"].mean()), "geld": float(net["geld"].mean()), "weg": int(net["weg"].sum()), "zulaessig": float(m.sum(axis=1).mean()), "spanne": spread,
                      "von": str(when[0]), "bis": str(when[-1]), "netto": net["rendite"].tolist(), "basis": base.tolist()} | (
            {"zu_gross_ab": float(np.nanquantile(net["grenze"], 0.1))} if detail else {})


def orders(n: int) -> np.ndarray:
    """Hundert feste Zufallsreihenfolgen."""
    return np.random.default_rng(SEED).random((DRAWS, n))


def middle(draws: list[dict]) -> dict:
    """Das mittlere Depot nach Alpha, bei gerader Zahl das schwächere der beiden mittleren."""
    return sorted(draws, key=lambda v: v["alpha"])[(len(draws) - 1) // 2]


def pick(draws: list[dict], rules: dict[str, dict]) -> tuple[str, dict[str, int]]:
    """(Auswahl, geschlagene Zufallsdepots je Regel). Zufall, außer eine Regel schlägt mindestens 95 von 100 Zufallsdepots."""
    beaten = {k: int(sum(v["alpha"] > d["alpha"] for d in draws)) for k, v in rules.items()}
    good = [k for k in rules if beaten[k] >= 0.95 * len(draws)]
    return max(good, key=lambda k: rules[k]["alpha"]) if good else "zufall", beaten


def ended(there: np.ndarray) -> np.ndarray:
    """Wahr ab dem Monat, ab dem es nichts mehr gibt."""
    return there[::-1].cumsum(axis=0)[::-1] == 0


def europe(folder: Path) -> tuple[Field, list[str]]:
    x, country, months, notes = nw.load(folder)
    p = nw.Panel(x, country, months)
    return Field(p, nw.riskless(folder), ended(np.isfinite(x["adj"])), np.full(p.can.shape, nw.SIZES["klein"][2])), notes


HEAD = ["| | Alpha pro Jahr | t | bis 2015 und ab 2016 | ab 2019 (t) | vor Kosten | Handel im Jahr | Rendite | Vergleich | größter Rückgang | Aktien | Geld |",
        "| --- " * 12 + "|"]


def row(name: str, v: dict | None) -> str:
    if v is None:
        return f"| {name} | zu wenige Aktien |" + " |" * 10
    return (f"| {name} | {pct(v['alpha'])} | {num(v['t'])} | {pct(v['haelften'][0])} und {pct(v['haelften'][1])} | {pct(v['ab_2019'][0])} ({num(v['ab_2019'][1])}) | "
            f"{pct(v['vor_kosten'])} | {num(v['handel'])} | {pct(v['rendite'])} | {pct(v['vergleich'])} | {pct(v['rueckgang'])} | {v['aktien']:.0f} | {100 * v['geld']:.0f} % |")


def stage_one(folder: Path) -> tuple[str, dict]:
    f, notes = europe(folder)
    dice = orders(len(f.p.country))
    draws, wide = [f.run(d) for d in dice], f.run(slots=None)
    rules = {k: f.run(k) for k in RULES}
    word, beaten = pick(draws, rules)
    a = [v["alpha"] for v in draws]
    out = ["# Stufe 1: Welche hundert? Europa, kleine Firmen, nach Kosten", "", f"**Auswahl: {word}**", "", *HEAD, row("alle Aktien der Regel", wide),
           row("Zufall, mittleres Depot", middle(draws))]
    out += [row(RULES[k], v) for k, v in rules.items()]
    out += ["", f"Hundert Zufallsdepots: von {pct(min(a))} bis {pct(max(a))}, {sum(v > 0 for v in a)} im Plus.",
            "Geschlagene Zufallsdepots: " + ", ".join(f"{RULES[k]} {n}" for k, n in beaten.items()) + ".", "", *(f"- {n}" for n in notes)]
    return "\n".join(out) + "\n", {"auswahl": word, "geschlagen": beaten, "alle": wide, "zufall": draws, "regeln": rules}


def load(folder: Path) -> tuple[dict[str, np.ndarray], np.ndarray, pd.PeriodIndex, np.ndarray, dict[str, float], list[str]]:
    """(Felder je Monat und Aktie, Land, Monate, verschwunden, Euro je Landeswährung, Hinweise)"""
    base = folder / "uebersee"
    info, listed = (json.loads((base / name).read_text()) for name in ("aktien-mit-kursen.json", "aktien.json"))
    months, days = pd.period_range("2004-01", "2026-11", freq="M"), pd.date_range("2003-01-01", "2026-12-31")
    fx = {c: 1 / nw.read(base / "kurse" / f"EUR{c}=X.csv.gz")["close"].reindex(days, method="ffill").bfill() for c, _ in LEAST.values()}
    ends = (months + 1).to_timestamp() - pd.Timedelta(days=1)
    # Yahoo schreibt nach dem letzten Handel oft Zeilen mit gleichem Kurs weiter, deshalb zählt für das Ende der Handel und nicht der Kurs
    parts, land, gone, errors, short, on_step, seen = [], [], [], np.zeros(4, int), 0, 0, 0
    for s, v in info.items():
        d = nw.read(base / "kurse" / f"{s}.csv.gz")
        if len(d) < nw.WINDOW + 60:
            short += 1
            continue
        found, count = nw.features(d, fx[v["waehrung"]], months)
        price = stood(d["close"].to_numpy(), d["split"].to_numpy())
        smallest = step(price, np.array(v["land"]))
        on_step, seen = on_step + int((np.abs(price / smallest - np.rint(price / smallest)) < 0.02).sum()), seen + len(price)
        found["price"] = pd.Series(price, d.index).reindex(ends, method="ffill").to_numpy()
        parts.append(found)
        land.append(v["land"])
        gone.append(listed[s]["weg"])
        errors += count
    x = {k: np.column_stack([p[k] for p in parts]) for k in parts[0]}
    return x, np.array(land), months, ended(x["alive"] == 1) & np.array(gone), {c: float(f.iloc[-1]) for c, f in fx.items()}, [
        f"{len(parts)} Aktien mit Kursen, {short} mit zu kurzer Reihe", f"{errors[0]} Tage als Ausreißer entfernt, {errors[1]} bleibende Sprünge überbrückt, "
        f"{errors[2]} falsch verrechnete Ausschüttungen und {errors[3]} zu früh umgerechnete Tage berichtigt",
        f"{pct(on_step / seen)} der zurückgerechneten Kurse liegen auf einem Kursschritt der Börse"]


def enough(p: nw.Panel) -> tuple[float, dict[float, float]]:
    """(Mindestkurs, zulässige Aktien im Mittel je Mindestkurs)"""
    member, inside = p.eligible("klein"), p.months >= pd.Period(nw.FIRST) - 1
    with np.errstate(invalid="ignore"):
        count = {f: float((member & (p.x["price"] >= f))[inside].sum(axis=1).mean()) for f in FLOORS}
    return FLOORS[0] if count[FLOORS[0]] >= ENOUGH else FLOORS[1], count


def overseas(x: dict[str, np.ndarray], land: np.ndarray, months: pd.PeriodIndex, over: np.ndarray, euro: dict[str, float], free: pd.Series, half: float = HALF_SPREAD,
             **panel) -> Field:
    if panel.get("late"):
        x = x | {"alive": x["alive_late"]}
    p = nw.Panel(x, land, months, **panel)
    floor, _ = enough(p)
    price = pd.DataFrame(x["price"]).ffill().to_numpy()
    fees = rate(price, land)
    with np.errstate(invalid="ignore"):
        cost, allowed = np.nan_to_num(np.fmax(half, step(price, land) / 2 / price) + fees), x["price"] >= floor
    least = np.array([LEAST[c][1] * euro[LEAST[c][0]] for c in land])
    return Field(p, free, over, cost, np.nan_to_num(fees), least, allowed)


def verdict(v: dict, lands: dict[str, dict | None], late: dict, draws: list[dict]) -> str:
    """Der t-Wert ist der mittlere aller Zufallsdepots, denn schon Depots mit gleichem Alpha unterscheiden sich darin stark."""
    t = float(np.median([d["t"] for d in draws]))
    steady = min(*v["haelften"], v["ab_2019"][0], late["alpha"], *(l["alpha"] if l else -1.0 for l in lands.values())) > 0
    luck = sum(d["alpha"] > 0 for d in draws) >= ALONG * len(draws) / 100
    if t >= nw.PROVEN and min(v["haelften"]) > 0:
        return "auffällig" + (", reif für einen Versuch" if steady and luck else "")
    return "reif für einen Versuch" if t >= READY and steady and luck else "nein"


def worthwhile(by_depot: dict[float, float]) -> float | None:
    """Kleinste Depotgröße, ab der auch jede größere mindestens 1 % pro Jahr übrig lässt."""
    good = None
    for depot in sorted(by_depot, reverse=True):
        if by_depot[depot] < WORTH:
            break
        good = depot
    return good


def euros(x: float | None) -> str:
    return "keine" if x is None else f"{x:,.0f} Euro".replace(",", ".")


def stage_two(folder: Path) -> tuple[str, dict]:
    if PICK is None:
        raise SystemExit("Die Auswahl aus Stufe 1 ist noch nicht eingetragen.")
    *data, notes = load(folder)
    free = nw.riskless(folder)
    f = overseas(*data, free)
    same = f.run(slots=None, strict=True)
    asia = nw.tables(nw.text_of(nw.french_file(folder, r"asia_pacific_ex_japan_25.*prior_12_2")))
    honest = nw.french_excess(asia, free, same["von"], same["bis"])
    deduct = max(0.0, same["vor_kosten"] - honest)
    dice = list(orders(len(f.p.country))) if PICK == "zufall" else [PICK]
    several = lambda field=f, **more: [field.run(d, deduct=deduct, **more) for d in dice]
    draws = several(detail=True)
    main = middle(draws)
    group = lambda **more: None if (d := several(**more))[0] is None else middle(d)
    lands = {name: group(lands=[c]) for c, name in LANDS.items()}
    late = group(field=overseas(*data, free, late=True))
    depots = {d: group(depot=d) for d in DEPOTS}
    more = {"Kauf eine Woche später": late, "50 Aktien": group(slots=50), "200 Aktien": group(slots=200), "alle Aktien der Regel": f.run(slots=None, deduct=deduct),
            "doppelte Spanne": group(field=overseas(*data, free, half=2 * HALF_SPREAD)), "Monatsgewinne auf 100 % gekappt": group(field=overseas(*data, free, cap=1.0)),
            "30 % Abschlag auf Verschwundene": group(field=overseas(*data, free, loss=0.3))}
    word = verdict(main, lands, late, draws)
    a = [v["alpha"] for v in draws]
    from_size = worthwhile({d: v["alpha"] for d, v in depots.items()})
    out = ["# Kleine Firmen in Australien und Kanada, höchstens hundert Aktien, nach Kosten", "", f"**Urteil: {word}** ({main['von']} bis {main['bis']})", "",
           f"Eichung: die besten 20 % jeden Monat, vor Kosten: {pct(same['vor_kosten'])} pro Jahr. Bei French (Asien-Pazifik ohne Japan) mit allen Pleiten: {pct(honest)}. "
           f"Abschlag, unten überall schon abgezogen: {pct(-deduct)} pro Jahr.", "", *HEAD, row("hundert Aktien", main)]
    out += [row(k, v) for k, v in {**lands, **more}.items()]
    if len(draws) > 1:
        out += ["", f"Hundert Zufallsdepots: von {pct(min(a))} bis {pct(max(a))}, {sum(v > 0 for v in a)} im Plus. Mittlerer t-Wert {num(np.median([v['t'] for v in draws]))}.",
                f"Je Depot {np.mean([v['weg'] for v in draws]):.0f} Verkäufe zum letzten Kurs, weil die Aktie verschwand."]
    out += ["", "| Depot | Alpha pro Jahr | t |", "| --- | --- | --- |", *(f"| {euros(d)} | {pct(v['alpha'])} | {num(v['t'])} |" for d, v in depots.items()), "",
            f"Lohnend ab: {euros(from_size)}. Jede zehnte Order ist zu groß ab: {euros(main['zu_gross_ab'])}.",
            f"Geschätzte halbe Spanne: {pct(main['spanne'])}. Zulässige Aktien im Mittel: {main['zulaessig']:.0f}.", "", *(f"- {n}" for n in [*notes, *coverage(f)])]
    return "\n".join(out) + "\n", {"urteil": word, "haupt": main, "laender": lands, "weitere": more, "depots": {str(int(d)): v for d, v in depots.items()},
                                   "abschlag": deduct, "eichung": same, "zufall": a, "lohnend_ab": from_size}


def coverage(f: Field) -> list[str]:
    p, years = f.p, (2006, 2011, 2016, 2021, 2026)
    floor, count = enough(p)
    out = [f"Mindestkurs {num(floor)}: im Mittel zulässig " + ", ".join(f"{n:.0f} ab {num(k)}" for k, n in count.items())]
    for c, name in LANDS.items():
        out.append(f"{name}, zulässig: " + ", ".join(f"{y}: {f.member[p.months.year == y][:, p.country == c].sum(axis=1).mean():.0f}" for y in years))
    stopped = ended(p.can)[-1] & p.can.any(axis=0)
    lost = ((f.r == -1.0) & (p.r != -1.0)).any(axis=0)
    return out + [f"{stopped.sum()} Aktien werden im Dezember 2026 nicht mehr gehandelt, {lost.sum()} gelten nach zwölf Monaten ohne Handel als wertlos"]


def main(folder: Path, what: str) -> None:
    if what == "abdeckung":
        *data, notes = load(folder)
        print("\n".join([*notes, *coverage(overseas(*data, nw.riskless(folder)))]))
        return
    text, raw = stage_one(folder) if what == "auswahl" else stage_two(folder)
    (folder / f"uebersee-{what}.md").write_text(text)
    (folder / f"uebersee-{what}.json").write_text(json.dumps(raw))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser(), sys.argv[2])
