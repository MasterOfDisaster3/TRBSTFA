"""Prüft, ob Quartalszahlen eine bessere Rangliste ergeben und was sich über den nächsten Bericht sagen lässt (Prüfplan: README.md).

Aufruf: python quartal.py ORDNER     (vorher berichte_kopie.py oder berichte_laden.py)
"""

from __future__ import annotations

import gzip
import json
import sys
import urllib.parse
from pathlib import Path

import numpy as np
import pandas as pd

import merkmale as mk
import modell as md
from berater import cluster_t
from laden import SECTOR_ETFS
from modell import COST, STEP, num, pct

NEEDED = 2.7  # t-Wert bei acht geprüften Aussagen
MATCH = 0.7   # so oft muss das Handelsvolumen den Berichtstag treffen, sonst zählt der Tag der Einreichung
STALE = 200   # Tage, nach denen ein Bericht als veraltet gilt
FIGURES = ("gewinn_ueberraschung", "umsatz_ueberraschung", "bruttogewinn_zu_vermoegen", "eigenkapitalrendite", "gewinn_ohne_geld",
           "eigenkapitalquote", "wachstum_vermoegen", "wachstum_umsatz", "marge_veraenderung")
VALUE = {"gewinn_zu_kurs": "gewinn", "cashflow_zu_kurs": "cashflow", "umsatz_zu_kurs": "umsatz", "buchwert_zu_kurs": "eigenkapital"}
PRICE = ("rendite_12m_ohne_1m", "schwankung_60")


def splits_after(splits: list[list], day: str) -> float:
    """Faktor, der eine am Tag day gemeldete Aktienzahl auf den heutigen Stand bringt."""
    return float(np.prod([f for d, f in splits if d > day]))


def raw_closes(folder: Path, panel: md.Panel) -> np.ndarray:
    """Schlusskurse, bereinigt um Splits, aber nicht um Dividenden (für den Börsenwert)."""
    read = lambda s: pd.read_csv(folder / "kurse" / f"{urllib.parse.quote(s)}.csv.gz", index_col="date", parse_dates=["date"])["close"]
    f = {s: (c := read(s))[~c.index.duplicated(keep="last")] for s in panel.close.columns}
    return pd.DataFrame(f).reindex(panel.days).ffill(limit=3)[list(panel.close.columns)].to_numpy()


def filing_days(reports: dict) -> dict:
    """Einreichungstage der Berichte im selben Aufbau wie die Berichtstage."""
    return {s: {"termine": [r["gemeldet"] for r in v["berichte"]]} for s, v in reports.items()}


def busiest_days(panel: md.Panel, reports: dict) -> dict:
    """Vermuteter Tag des Geschäftsergebnisses: der Tag mit dem ungewöhnlichsten Handelsvolumen zwischen Quartalsende und Einreichung.

    Gemessen am eigenen Median der 60 Tage davor und am Median aller Indexaktien. Bekannt ist er erst am Tag nach der Einreichung („ab“)."""
    v = panel.volume.where(panel.volume > 0)
    rel = v / v.shift(1).rolling(60, min_periods=40).median()
    rel = rel.div(rel.where(panel.member).median(axis=1), axis=0).to_numpy()
    out = {}
    for j, s in enumerate(panel.close.columns):
        found = {}
        for r in reports.get(s, {}).get("berichte", []):
            first = int(panel.days.searchsorted(pd.Timestamp(r["ende"]) + pd.Timedelta(days=7)))
            filed = int(panel.days.searchsorted(pd.Timestamp(r["gemeldet"])))
            span = rel[first:filed + 2, j]
            if filed + 1 < len(rel) and np.isfinite(span).any():
                found.setdefault(first + int(np.nanargmax(span)), filed + 1)
        out[s] = {"termine": [f"{panel.days[p]:%Y-%m-%d}" for p in found], "ab": list(found.values())}
    return out


def agreement(panel: md.Panel, guessed: dict, reports: dict) -> float:
    """Anteil der vermuteten Tage, die höchstens einen Handelstag neben einem gemeldeten Berichtstag liegen."""
    hits = []
    for s, g in guessed.items():
        real = np.searchsorted(panel.days, pd.DatetimeIndex(reports.get(s, {}).get("termine", [])))
        if len(real):
            hits += [abs(real - p).min() <= 1 for p in panel.days.searchsorted(pd.DatetimeIndex(g["termine"]))]
    return float(np.mean(hits)) if hits else 0.0


def reactions(panel: md.Panel, reports: dict) -> pd.DataFrame:
    """Je Berichtstag die Kursbewegung gegen den Durchschnitt, vom Schluss des Vortags bis zum Schluss des Folgetags."""
    c, mean, usual = panel.close.to_numpy(), market_mean(panel), usual_move(panel)
    member, rows = panel.member.to_numpy(), []
    for j, s in enumerate(panel.close.columns):
        dates = pd.DatetimeIndex(reports.get(s, {}).get("termine", []))
        known = reports.get(s, {}).get("ab") or [0] * len(dates)
        for d, p, ab in zip(dates, np.searchsorted(panel.days, dates), known):
            if 61 < p < len(c) - 1:
                move = c[p + 1, j] / c[p - 1, j] - 1 - (mean[p] + mean[p + 1])
                rows.append((j, d, p, move, move / usual[p - 1, j], bool(member[p, j]), max(p + 1, ab)))
    return pd.DataFrame(rows, columns=["aktie", "tag", "p", "bewegung", "z", "mitglied", "ab"]).dropna()


def market_mean(panel: md.Panel) -> np.ndarray:
    return panel.close.pct_change(fill_method=None).where(panel.member).mean(axis=1).fillna(0).to_numpy()


def usual_move(panel: md.Panel) -> np.ndarray:
    """Übliche Bewegung an zwei Tagen gegen den Durchschnitt, aus den 60 Tagen bis einschließlich dieses Tages."""
    own = panel.close.pct_change(fill_method=None).sub(market_mean(panel), axis=0)
    return (own.rolling(60, min_periods=40).std() * 2 ** 0.5).to_numpy()


def features(panel: md.Panel, reports: dict, splits: dict, raw: np.ndarray, moves: pd.DataFrame) -> dict[str, np.ndarray]:
    """Kennzahlen je Woche und Aktie. Ein Bericht zählt ab dem Handelstag nach der Einreichung."""
    today = panel.days[panel.weeks]
    names = [*FIGURES, *VALUE, "aktien_veraenderung", "reaktion", "tage_seit_bericht"]
    out = {n: np.full((len(today), len(panel.close.columns)), np.nan) for n in names}
    by_stock = {j: g.sort_values("p") for j, g in moves.groupby("aktie")}
    for j, s in enumerate(panel.close.columns):
        rows = reports.get(s, {}).get("berichte", [])
        if rows:
            filed = pd.DatetimeIndex([r["gemeldet"] for r in rows])
            k = np.searchsorted(filed, today, side="left") - 1  # gemeldet vor heute
            ok = k >= 0
            ok[ok] &= (today[ok] - filed[k[ok]]).days <= STALE
            at = lambda values: np.where(ok, np.array([np.nan if v is None else v for v in values], float)[np.maximum(k, 0)], np.nan)
            for n in FIGURES:
                out[n][:, j] = at([r[n] for r in rows])
            own = splits.get(s, [])
            shares = [r["aktien"] and r["aktien"] * splits_after(own, r["gemeldet"]) for r in rows]
            before = [r["aktien_vorjahr"] and r["aktien_vorjahr"] * splits_after(own, r["gemeldet_vorjahr"]) for r in rows]
            worth = at(shares) * raw[panel.weeks, j]
            worth[~((worth > 1e9) & (worth < 2e13))] = np.nan  # falsche Einheit oder andere Aktiengattung
            for n, amount in VALUE.items():
                out[n][:, j] = at([r[amount] for r in rows]) / worth
            out["aktien_veraenderung"][:, j] = at([a / b - 1 if a and b else None for a, b in zip(shares, before)])
        g = by_stock.get(j)
        if g is not None:
            k = np.searchsorted(g["ab"].to_numpy(), panel.weeks, side="right") - 1  # Folgetag ist vorbei
            age = panel.weeks - g["p"].to_numpy()[np.maximum(k, 0)]
            ok = (k >= 0) & (age <= STALE * 252 / 365)
            out["reaktion"][:, j] = np.where(ok, g["z"].to_numpy()[np.maximum(k, 0)], np.nan)
            out["tage_seit_bericht"][:, j] = np.where(ok, age, np.nan)
    return out


def use_reports(panel: md.Panel, new: dict[str, np.ndarray]) -> None:
    """Ersetzt die Kennzahlen des ersten Modells. Zeilen ohne aktuellen Bericht zählen weder im Training noch im Test noch im Vergleich."""
    m = panel.member.to_numpy()[panel.weeks]
    pick = lambda a: mk.rank_row(a, m)[panel.row_week, panel.row_stock]
    old = [panel.names.index(n) for n in (*PRICE, *(f"branche_{e}" for e in SECTOR_ETFS))]
    panel.x = np.column_stack([*(pick(a) for a in new.values()), panel.x[:, old]])
    panel.names = [*new, *(panel.names[i] for i in old)]
    filled = sum(np.isfinite(a).astype(int) for a in new.values())
    panel.use = (filled >= len(new) / 2)[panel.row_week, panel.row_stock]


def check_ranking(panel: md.Panel, new: dict) -> tuple[list[str], bool]:
    md.say("Rangliste aus Firmenzahlen")
    score = panel.walk_forward(log=md.say)
    has, lag = np.isfinite(score), md.HORIZON // STEP
    model, double = md.portfolio(panel, score), md.portfolio(panel, score, cost=2 * COST)
    ew = md.portfolio(panel, np.where(has, 0.0, np.nan), top=None)
    mom = md.portfolio(panel, np.where(has, panel.on_weeks(panel.raw["rendite_12m_ohne_1m"]), np.nan))
    spy = panel.adj["SPY"].pct_change(fill_method=None).reindex(model.index)
    lines = {"Modell, 20 Aktien": model, "Durchschnitt derselben Aktien": ew, "Einfache Rangliste nach Kursanstieg": mom, "SPY (S&P 500)": spy}
    st = {k: md.stats(v) for k, v in lines.items()}
    a, t, beta = md.alpha(model.to_numpy(), ew.to_numpy())
    a2, t2, _ = md.alpha(double.to_numpy(), ew.to_numpy())
    yearly = lambda r: (1 + r).groupby(r.index.year).prod() - 1
    diff = yearly(model) - yearly(ew)
    early = model.index.year < md.SPLIT_YEAR
    halves = [md.alpha(model[m].to_numpy(), ew[m].to_numpy())[0] for m in (early, ~early)]
    sharpe = [st[k]["sharpe"] for k in ("Modell, 20 Aktien", "SPY (S&P 500)", "Einfache Rangliste nach Kursanstieg")]
    checks = [(f"Alpha nach Kosten > 0 mit t ≥ {num(NEEDED, 1)}", a > 0 and t >= NEEDED, f"{pct(a)} pro Jahr, t = {num(t)}, Beta {num(beta)}"),
              ("Sharpe Ratio höher als SPY und einfache Rangliste", sharpe[0] > max(sharpe[1:]), " gegen ".join([num(sharpe[0]), f"{num(sharpe[1])} und {num(sharpe[2])}"])),
              ("Beide Hälften und mindestens 60 % der Jahre positiv", min(halves) > 0 and (diff > 0).mean() >= 0.6,
               f"Alpha {pct(halves[0])} und {pct(halves[1])}, {int((diff > 0).sum())} von {len(diff)} Jahren"),
              ("Alpha auch bei doppelten Kosten > 0", a2 > 0, f"{pct(a2)} pro Jahr, t = {num(t2)}")]
    ok = all(c[1] for c in checks)
    md.say("Gegenproben")
    ic = md.ic_series(score, panel.fwd)
    mixed = [float(np.nanmean(md.ic_series(panel.walk_forward(seeds=1, shuffle=k), panel.fwd))) for k in range(5)]
    out = [f"## Frage 1, Rangliste aus Firmenzahlen: {'bestanden' if ok else 'nicht bestanden'}", "",
           f"Test {model.index[0]:%d.%m.%Y} bis {model.index[-1]:%d.%m.%Y}, {int(has.any(axis=0).sum())} Aktien, {panel.x.shape[1]} Kennzahlen, "
           f"{int(panel.use.sum())} Zeilen, {md.engine()}.", "", "| Prüfung | Ergebnis | Bestanden |", "| --- | --- | --- |"]
    out += [f"| {name} | {text} | {'ja' if good else 'nein'} |" for name, good, text in checks]
    out += ["", "| Depot nach Kosten | Rendite pro Jahr | Schwankung | Sharpe Ratio | Größter Rückgang |", "| --- | --- | --- | --- | --- |"]
    out += [f"| {k} | {pct(s['rendite'])} | {num(s['schwankung'] * 100, 1)} % | {num(s['sharpe'])} | {pct(-s['rueckgang'])} |" for k, s in st.items()]
    share = pd.Series(panel.use).groupby(panel.year[panel.row_week]).mean()
    out += ["", "| Jahr | Modell | Durchschnitt | Differenz | Aktien mit aktuellem Bericht |", "| --- | --- | --- | --- | --- |"]
    out += [f"| {y} | {pct(yearly(model)[y])} | {pct(yearly(ew)[y])} | {pct(diff[y])} | {num(share.get(y, 0) * 100, 0)} % |" for y in diff.index]
    out += ["", f"Rangkorrelation mit der Rendite nach 60 Handelstagen: {num(np.nanmean(ic), 3)}, t = {num(md.nw_t(ic, lag))}. Mit vermischten Ergebnissen, fünf Läufe: "
            f"{num(min(mixed), 3)} bis {num(max(mixed), 3)}. Vor Kosten schlägt das Modell {num(md.luck(score, panel.fwd) * 100, 1)} % von 500 zufälligen Ranglisten.", "",
            "| Einzelne Kennzahl | Zusammenhang | t-Wert |", "| --- | --- | --- |"]
    single = {k: md.ic_series(np.where(has, v, np.nan), panel.fwd) for k, v in new.items()}
    out += [f"| {k} | {num(np.nanmean(v), 3)} | {num(md.nw_t(v, lag))} |" for k, v in sorted(single.items(), key=lambda kv: -abs(md.nw_t(kv[1], lag)))]
    return out, ok


def next_date(past: list[pd.Timestamp]) -> pd.Timestamp | None:
    """Erwarteter nächster Berichtstag: der früheste Vorjahrestermin plus 364 Tage, der mindestens 30 Tage nach dem letzten Bericht liegt."""
    return min((d for d in (p + pd.Timedelta(days=364) for p in past[-6:]) if d > past[-1] + pd.Timedelta(days=30)), default=None)


def check_dates(panel: md.Panel, moves: pd.DataFrame) -> tuple[list[str], dict]:
    md.say("Berichtstage")
    rows = []
    for _, g in moves.sort_values("tag").groupby("aktie"):
        dates, size = list(g["tag"]), g["z"].abs().to_numpy()
        for k in range(4, len(dates)):
            guess = next_date(dates[:k])
            miss = np.nan if guess is None else abs(np.busday_count(guess.date(), dates[k].date()))
            rows.append((dates[k], g["mitglied"].iloc[k], miss, size[max(0, k - 8):k].mean(), size[k]))
    e = pd.DataFrame(rows, columns=["tag", "mitglied", "fehler", "frueher", "jetzt"])
    e = e[e["mitglied"] & (e["tag"].dt.year >= md.FIRST_TEST)]
    hit = float((e["fehler"] <= 5).mean())
    c, usual, mean = panel.close, usual_move(panel), market_mean(panel)
    two = (c / c.shift(2) - 1).sub(mean + np.concatenate([[0], mean[:-1]]), axis=0).to_numpy()[1:]  # Zeile p: Schluss p-1 bis p+1
    z = np.abs(two[1:] / usual[:-2])  # Zeile q gehört zu p = q + 1
    normal = panel.member.to_numpy()[1:-1] & (panel.days[1:-1].year >= md.FIRST_TEST)[:, None] & np.isfinite(z)
    for j, p in zip(moves["aktie"], moves["p"]):
        normal[max(p - 3, 0):p + 2, j] = False  # Fenster, die den Bericht berühren
    ratio = e["jetzt"].to_numpy() / z[normal].mean()
    month = e["tag"].dt.to_period("M").astype(str).to_numpy()
    size, t_size = float(ratio.mean()), cluster_t(ratio - 1, month)
    known = e.dropna()
    ic = known.groupby(known["tag"].dt.to_period("Q"))[["frueher", "jetzt"]].apply(
        lambda g: g["frueher"].rank().corr(g["jetzt"].rank()) if len(g) >= 30 else np.nan).dropna()
    t_ic = md.nw_t(ic.to_numpy(), 2)
    result = {"termin": hit >= 0.8, "unruhe": bool(size >= 1.5 and t_size >= NEEDED), "sprunggroesse": bool(ic.mean() > 0 and t_ic >= NEEDED)}
    yes = lambda k: "ja" if result[k] else "nein"
    third = pd.cut(known.groupby(known["tag"].dt.to_period("Q"))["frueher"].rank(pct=True), [0, 1 / 3, 2 / 3, 1.01], labels=["wenig", "mittel", "viel"])
    out = ["## Frage 2, Berichtstage", "", f"{len(e)} Berichte seit {md.FIRST_TEST}.", "", "| Aussage | Ergebnis | Bestanden |", "| --- | --- | --- |",
           f"| Termin aus dem Vorjahr | {num(hit * 100, 0)} % auf fünf Handelstage genau, Abweichung in der Mitte: {num(e['fehler'].median(), 0)} | {yes('termin')} |",
           f"| Mehr Unruhe rund um den Bericht | {num(size)}-fache Bewegung, t = {num(t_size)} | {yes('unruhe')} |",
           f"| Sprunggröße je Aktie | Zusammenhang {num(ic.mean(), 3)}, t = {num(t_ic)} | {yes('sprunggroesse')} |", "",
           "| Sprung bei den letzten acht Berichten, gemessen an der üblichen Schwankung | Bewegung beim nächsten Bericht |", "| --- | --- |"]
    out += [f"| {k} | {num(g['jetzt'].mean() / z[normal].mean())}-fach |" for k, g in known.groupby(third, observed=True)]
    return out, result


def main(folder: Path) -> None:
    md.HORIZON, md.FIRST_TEST, md.SPLIT_YEAR = 60, 2015, 2021  # länger halten, kürzere Datenreihe
    panel, _ = md.load_panel(folder)
    with gzip.open(folder / "berichte.json.gz", "rt") as fh:
        reports = json.load(fh)
    splits = json.loads((folder / "splits.json").read_text())
    moves = reactions(panel, reports)
    guessed = busiest_days(panel, reports)
    hit = agreement(panel, guessed, reports)
    source, days = ("Tag mit dem ungewöhnlichsten Volumen", guessed) if hit >= MATCH else ("Tag der Einreichung", filing_days(reports))
    note = f"Kursreaktion auf den letzten Bericht: {source}. Das Volumen trifft den gemeldeten Berichtstag in {num(hit * 100, 0)} % der Fälle."
    md.say(note)
    new = features(panel, reports, splits, raw_closes(folder, panel), reactions(panel, days))
    use_reports(panel, new)
    dates, result = check_dates(panel, moves)
    ranking, ok = check_ranking(panel, new)
    text = "\n".join(["# Quartalszahlen", "", note, "", *ranking, "", *dates]) + "\n"
    (folder / "quartal.md").write_text(text)
    (folder / "quartal.json").write_text(json.dumps({"rangliste": bool(ok), **result}, indent=1, default=bool))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
