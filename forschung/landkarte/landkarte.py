"""Wo lohnt sich die Suche nach einer Strategie? Fertige Renditen aus der Forschung, nur Kaufseite, nach Kosten. (Prüfplan: README.md)

Aufruf: python landkarte.py ORDNER [nur-abdeckung]
Liest ORDNER/jkp und ORDNER/french. Mit nur-abdeckung zählt es nur und rechnet keine Rendite.
"""

from __future__ import annotations

import io
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

REGIONS = {"USA": ["usa"], "Europa": ["gbr", "fra", "deu", "che", "swe", "ita", "esp", "nld"], "Japan": ["jpn"], "Übrige": ["can", "aus", "hkg", "sgp"]}
COST = {"USA": 0.0017, "Europa": 0.0030, "Japan": 0.0020, "Übrige": 0.0030}  # je Order
FIRST, SPLIT, YEARS, BEST, FEWEST = 2006, 2016, 10, 10, 10  # FEWEST: Aktien je Gruppe
PROVEN, TRACE, LAG = 3.3, 2.0, 12
TURNOVER = {"schnell": 7.0, "mittel": 2.0, "langsam": 0.5}  # Anteil des Depots, der im Jahr ausgetauscht wird
FAST = re.compile(r"21d|^ret_1_0$|^seas_")
MEDIUM = re.compile(r"^ret_(3|6|9|12)_|^resff3|^prc_highprc|^niq_|^saleq_|^ocfq|^ni_inc8q|^ocf_at_chg1|^mispricing_perf|252d")


def speed(name: str) -> str:
    return "schnell" if FAST.search(name) else "mittel" if MEDIUM.search(name) else "langsam"


def alpha(r: np.ndarray, market: np.ndarray, lag: int = LAG) -> tuple[float, float, float]:
    """(Alpha pro Jahr, t-Wert, Beta) aus Monatsrenditen."""
    ok = np.isfinite(r) & np.isfinite(market)
    r, x = r[ok], np.column_stack([np.ones(ok.sum()), market[ok]])
    if len(r) < 36:
        return np.nan, np.nan, np.nan
    inv = np.linalg.inv(x.T @ x)
    coef = inv @ x.T @ r
    u = (r - x @ coef)[:, None] * x
    s = u.T @ u
    for k in range(1, lag + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lag + 1)) * (g + g.T)
    return coef[0] * 12, float(coef[0] / np.sqrt((inv @ s @ inv)[0, 0])), float(coef[1])


def drag(names, cost: float) -> pd.Series:
    """Kosten je Monat und Signal."""
    return pd.Series({n: TURNOVER[speed(n)] * 2 * cost / 12 for n in names})


def region(long_side: dict[str, pd.DataFrame], market: pd.DataFrame, countries: list[str]) -> tuple[pd.DataFrame, pd.Series]:
    """Mittel der Länder je Monat und Signal. Ein Land zählt nur mit, wenn auch sein Markt da ist."""
    index = market.index
    names = sorted(set().union(*(long_side[c].columns for c in countries)))
    total, count = np.zeros((len(index), len(names))), np.zeros((len(index), len(names)))
    for c in countries:  # Abstand zum eigenen Markt mitteln, damit fehlende Länder das Ergebnis nicht verschieben
        a = long_side[c].reindex(index=index, columns=names).sub(market[c], axis=0).to_numpy()
        total, count = total + np.nan_to_num(a), count + np.isfinite(a)
    m = market[countries].mean(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return pd.DataFrame(total / np.where(count, count, np.nan), index, names).add(m, axis=0), m


def verdict(r: pd.Series, market: pd.Series) -> dict:
    keep = (r.index.year >= FIRST) & r.notna().to_numpy()
    r, m = r[keep], market[keep]
    early = r.index.year < SPLIT
    a, t, beta = alpha(r.to_numpy(), m.to_numpy())
    halves = [alpha(r[k].to_numpy(), m[k].to_numpy())[0] for k in (early, ~early)]
    late = alpha(r[~early].to_numpy(), m[~early].to_numpy())[1]
    return {"alpha": a, "t": t, "beta": beta, "haelften": halves, "abstand": float((r - m).mean() * 12), "t_ab_2016": late,
            "von": f"{r.index[0]:%m.%Y}" if len(r) else "", "bis": f"{r.index[-1]:%m.%Y}" if len(r) else ""}


def word(v: dict, regions_ahead: bool) -> str:
    steady = min(v["haelften"]) > 0 and v["alpha"] > 0
    return "belegt" if steady and v["t"] >= PROVEN else "Spur" if steady and v["t"] >= TRACE and regions_ahead else "nein"


def known(index: pd.DatetimeIndex, published: dict[str, int], names) -> pd.DataFrame:
    """Wahr ab dem Jahr nach der Veröffentlichung."""
    return pd.DataFrame(index.year.to_numpy()[:, None] > np.array([published[n] for n in names]), index, names)


def chosen(net: pd.DataFrame, market: pd.Series, published: dict[str, int]) -> pd.Series:
    """Jedes Jahr die zehn schon veröffentlichten Signale mit dem höchsten t-Wert der zehn Jahre davor, im Mittel über das nächste Jahr."""
    out = []
    for year in range(FIRST, net.index.year.max() + 1):
        past = (net.index.year >= year - YEARS) & (net.index.year < year)
        ts = {n: alpha(net[n].to_numpy()[past], market.to_numpy()[past])[1] for n in net if published[n] < year and net[n][past].notna().sum() >= 96}
        best = sorted((n for n in ts if np.isfinite(ts[n])), key=ts.get, reverse=True)[:BEST]
        if len(best) == BEST:
            out.append(net.loc[net.index.year == year, best].mean(axis=1))
    return pd.concat(out) if out else pd.Series(dtype=float, index=pd.DatetimeIndex([]))


def signals(long_side: dict[str, pd.DataFrame], market: pd.DataFrame, themes: dict[str, str], published: dict[str, int]) -> dict:
    """Fragen 1 bis 3. Jedes Signal zählt erst ab dem Jahr nach seiner Veröffentlichung."""
    out = {"alle": {}, "auswahl": {}, "themen": {}, "vor_kosten": {}, "einzeln": {}}
    for name, countries in REGIONS.items():
        gross, m = region(long_side, market, countries)
        full = gross.sub(drag(gross.columns, COST[name]), axis=1)
        gross, net = (x.where(known(x.index, published, x.columns)) for x in (gross, full))
        out["alle"][name] = verdict(net.mean(axis=1), m)
        out["vor_kosten"][name] = verdict(gross.mean(axis=1), m)
        out["auswahl"][name] = verdict(pick := chosen(full, m, published), m.reindex(pick.index))
        by = pd.Series({n: themes.get(n) for n in net}).dropna()
        out["themen"][name] = {k: verdict(net[list(g.index)].mean(axis=1), m) for k, g in by.groupby(by)}
        out["einzeln"][name] = {n: verdict(net[n], m) for n in net if net[n][net.index.year >= FIRST].notna().sum() >= 96}
    ahead = lambda table, key=None: sum((v[key] if key else v)["alpha"] > 0 for v in table.values() if not key or key in v) >= 3
    for part in ("alle", "auswahl"):
        for v in out[part].values():
            v["urteil"] = word(v, ahead(out[part]))
    for per in out["themen"].values():
        for k, v in per.items():
            v["urteil"] = word(v, ahead(out["themen"], k))
    return out


def by_size(groups: dict[tuple[str, str], pd.DataFrame]) -> dict:
    """Frage 4. groups: (Region, Merkmal) -> 25 Spalten (Größe 1 bis 5, Merkmal 1 bis 5), Renditen in Prozentpunkten durch 100."""
    out = {}
    for (area, signal), g in groups.items():
        best = 1 if signal == "Investitionen" else 5  # wenig Investitionen sind die gute Seite
        for size, label in ((5, "groß"), (2, "klein"), (1, "winzig")):
            row = g[[(size, k) for k in range(1, 6)]]
            cost = COST["USA" if area == "USA" else "Europa"] * (1 if size == 5 else 2)
            turnover = TURNOVER["mittel" if signal == "Kursanstieg" else "langsam"]
            out[area, signal, label] = verdict(row[(size, best)] - turnover * 2 * cost / 12, row.mean(axis=1))
    for (area, signal, label), v in out.items():
        twin = [w for (a, s, k), w in out.items() if s == signal and k == label]
        v["urteil"] = "nur gezeigt" if label == "winzig" else word(v, len(twin) > 1 and all(w["alpha"] > 0 for w in twin))
    return out


def pct(x: float) -> str:
    return "–" if not np.isfinite(x) else f"{100 * x:+.1f} %".replace(".", ",")


def num(x: float) -> str:
    return "–" if not np.isfinite(x) else f"{x:.2f}".replace(".", ",")


def line(name: str, v: dict) -> str:
    return (f"| {name} | {pct(v['alpha'])} | {num(v['t'])} | {pct(v['haelften'][0])} und {pct(v['haelften'][1])} | {num(v['t_ab_2016'])} | "
            f"{pct(v['abstand'])} | {num(v['beta'])} | {v['urteil']} |")


def report(s: dict, sizes: dict) -> str:
    head = ["| Alpha pro Jahr | t | bis 2015 und ab 2016 | t ab 2016 | Abstand zum Markt | Beta | Urteil |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    top = lambda first: [f"| {first} {head[0]}", head[1]]
    some = next(iter(s["alle"].values()))
    out = ["# Landkarte", "", f"{some['von']} bis {some['bis']}, nur Kaufseite, nach Kosten.", "", "## 1. Alle Signale zusammen", "", *top("Region")]
    out += [line(k, v) for k, v in s["alle"].items()]
    out += ["", "Vor Kosten: " + ", ".join(f"{k} {pct(v['alpha'])} (t {num(v['t'])})" for k, v in s["vor_kosten"].items()) + "."]
    out += ["", "## 2. Jedes Jahr die zehn besten der zehn Jahre davor", "", *top("Region"), *(line(k, v) for k, v in s["auswahl"].items())]
    out += ["", "## 3. Themen", ""]
    for r, per in s["themen"].items():
        out += [f"### {r}", "", *top("Thema"), *(line(k, v) for k, v in sorted(per.items(), key=lambda x: -np.nan_to_num(x[1]["t"], nan=-9))), ""]
    if sizes:
        out += ["## 4. Größe", "", *top("Region, Merkmal, Firmen"), *(line(", ".join(k), v) for k, v in sizes.items()), ""]
    out += ["## Einzelne Signale (nur Hinweise, zählen nicht als Aussagen)", ""]
    for r, per in s["einzeln"].items():
        t = np.array([v["t"] for v in per.values()])
        best = sorted(per, key=lambda n: per[n]["t"], reverse=True)[:8]
        out.append(f"- **{r}:** {len(per)} Signale, {(t > 2).sum()} mit t über 2, {(t < -2).sum()} unter -2. Vorn: "
                   + ", ".join(f"{n} ({pct(per[n]['alpha'])}, t {num(per[n]['t'])}, ab 2016 {num(per[n]['t_ab_2016'])})" for n in best) + ".")
    return "\n".join(out) + "\n"


def table(path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(path) as z:
        return pd.read_csv(io.BytesIO(z.read(next(n for n in z.namelist() if n.endswith(".csv")))))


def load_signals(folder: Path) -> tuple[dict[str, pd.DataFrame], pd.DataFrame, dict[str, str], dict[str, int]]:
    """(Kaufseite je Land, Märkte, Thema je Signal, Jahr der Veröffentlichung je Signal). signale.csv: name, jahr, daten_bis, thema."""
    info = pd.read_csv(folder / "signale.csv").set_index("name")
    published = info["jahr"].fillna(info["daten_bis"] + 5).astype(int).to_dict()
    sides, market = {}, {}
    for land in sum(REGIONS.values(), []):
        sign = table(folder / f"faktoren_{land}.zip").groupby("name")["direction"].first()
        d = table(folder / f"portfolios_{land}.zip")
        d = d[d["pf"].astype(int) == np.where(d["name"].map(sign) > 0, 3, 1)]
        d = d[(d["n"] >= FEWEST) & d["name"].isin(info.index)]
        month = pd.to_datetime(d["date"]) + pd.offsets.MonthEnd(0)
        sides[land] = d.assign(monat=month).pivot(index="monat", columns="name", values="ret")
        m = table(folder / f"markt_{land}.zip")
        market[land] = pd.Series(m["ret"].to_numpy(), pd.to_datetime(m["date"]) + pd.offsets.MonthEnd(0))
    return sides, pd.DataFrame(market).loc["1990":], info["thema"].to_dict(), published


def french(text: str) -> pd.DataFrame:
    """Erste Tabelle einer Datei: Monatsrenditen nach Börsenwert gewichtet, Spalten nach Größe und Merkmal."""
    rows = []
    for l in text.splitlines():
        cells = [c.strip() for c in l.split(",")]
        if re.fullmatch(r"\d{6}", cells[0]) and len(cells) == 26:
            rows.append(cells)
        elif rows:
            break
    d = pd.DataFrame(rows).astype(float)
    days = pd.to_datetime(d[0].astype(int).astype(str), format="%Y%m") + pd.offsets.MonthEnd(0)
    values = d.drop(columns=0).to_numpy()
    return pd.DataFrame(np.where(values <= -99, np.nan, values) / 100, pd.DatetimeIndex(days), pd.MultiIndex.from_product([range(1, 6), range(1, 6)]))


def load_sizes(folder: Path) -> dict[tuple[str, str], pd.DataFrame]:
    out = {}
    for path in sorted(folder.rglob("*")):
        name = path.name.lower()
        if "25_portfolios" not in name or path.suffix.lower() not in (".csv", ".zip") or "daily" in name:
            continue
        kind = "Kursanstieg" if "prior" in name else "Ertragskraft" if "_op" in name else "Investitionen" if "_inv" in name else "Bewertung"
        if path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as z:
                text = z.read(z.namelist()[0]).decode("latin-1")
        else:
            text = path.read_text(encoding="latin-1")
        out["Europa" if "europe" in name else "USA", kind] = french(text)
    return out


def coverage(sides: dict[str, pd.DataFrame], market: pd.DataFrame, themes: dict[str, str], published: dict[str, int], sizes: dict) -> str:
    """Zählt nur, zeigt keine Rendite."""
    out = [f"{len(themes)} Signale, {len(set(themes.values()))} Themen: " + ", ".join(f"{k} {v}" for k, v in pd.Series(themes).value_counts().items()),
           "veröffentlicht bis: " + ", ".join(f"{y}: {sum(p < y for p in published.values())}" for y in (2006, 2011, 2016, 2021)),
           "Tempo: " + ", ".join(f"{k} {v}" for k, v in pd.Series({n: speed(n) for n in themes}).value_counts().items())]
    for land, d in sides.items():
        out.append(f"{land}: Signale je Monat " + ", ".join(f"{y}: {d.loc[str(y)].notna().sum(axis=1).mean():.0f}" for y in (1996, 2006, 2016, 2025))
                   + f", Markt {market[land].first_valid_index():%m.%Y} bis {market[land].last_valid_index():%m.%Y}, Lücken {int(market[land].loc['1996':].isna().sum())}")
    out += [f"{a}, {k}: {d.index[0]:%m.%Y} bis {d.index[-1]:%m.%Y}, leer {int(d.isna().sum().sum())}" for (a, k), d in sizes.items()]
    return "\n".join(out)


def main(folder: Path, only_coverage: bool = False) -> None:
    sides, market, themes, published = load_signals(folder / "jkp")
    sizes = load_sizes(folder / "french")
    if len(sizes) != 8:
        raise SystemExit(f"Erwartet 8 Tabellen von French, gefunden: {sorted(sizes)}")
    if only_coverage:
        return print(coverage(sides, market, themes, published, sizes))
    s, z = signals(sides, market, themes, published), by_size(sizes)
    text = report(s, z)
    (folder / "landkarte.md").write_text(text)
    (folder / "landkarte.json").write_text(json.dumps({**s, "groesse": {", ".join(k): v for k, v in z.items()}}, indent=1, default=float))
    print(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser(), "nur-abdeckung" in sys.argv[2:])
