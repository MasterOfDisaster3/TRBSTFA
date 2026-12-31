"""Fondsmanager des Jahres nachkaufen und weitere Fonds mit bekannter Strategie. Prüfplan: README.md, Nachtrag 11.

    python fondsmanager.py laden ORDNER      # Kurse nach ORDNER/trader/fonds2, langsam und nur auf dem eigenen Rechner
    python fondsmanager.py pruefen ORDNER    # Namen, Beginn, Lücken, Sprünge, Ausschüttungen, ohne Renditen
    python fondsmanager.py preise ORDNER [ERGEBNIS.md]       # ebenso: fonds. Beide mit bereinigten Kursen, sie entscheiden
    python fondsmanager.py preise-roh ORDNER [ERGEBNIS.md]   # ebenso: fonds-roh. Kurse wie geladen, nur zur Ansicht
"""

from __future__ import annotations

import csv
import gzip
import json
import sys
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import modell as md  # noqa: E402
import trader as tr  # noqa: E402

MONATE = (36, 12, 60)           # Haltedauer nach dem Preis: die erste entscheidet, die anderen nur zur Ansicht
MARKT = {"USA": "VFINX", "Ausland": "VGTSX"}
PAUSE, AB = 3.0, datetime(1985, 1, 1, tzinfo=timezone.utc)


def lies_liste(name: str) -> list[dict]:
    return json.loads((HERE / name).read_text())


def alle_kuerzel() -> list[str]:
    preise = [f for x in lies_liste("fondsmanager.json") for f in x["fonds"]]
    return list(dict.fromkeys(["SPY", "^IRX", *MARKT.values(), *preise, *(f["kuerzel"] for f in lies_liste("fonds2.json"))]))


# ---------- Laden und prüfen ----------

def laden(ordner: Path) -> None:
    import laden as quelle
    quelle.START = AB
    ordner.mkdir(parents=True, exist_ok=True)
    datei = ordner / "stand.json"
    stand = json.loads(datei.read_text()) if datei.exists() else {}
    for k in alle_kuerzel():
        ziel = ordner / f"{urllib.parse.quote(k)}.csv.gz"
        if ziel.exists() or k in stand:
            continue
        try:
            zeilen = quelle.fetch(k)
        except Exception as e:  # noqa: BLE001 - Ablehnung beendet alles, ein unbekanntes Kürzel nur diesen Fonds
            code = getattr(e, "code", None)
            if code in (401, 403, 429, 999):
                raise SystemExit(f"Yahoo lehnt ab ({code}), aufgehört bei {k}. Später noch einmal starten, Geladenes bleibt.") from None
            stand[k] = f"{type(e).__name__} {code or ''}".strip()
        else:
            if zeilen:
                with gzip.open(ziel, "wt", newline="") as fh:
                    w = csv.writer(fh)
                    w.writerow(["date", "open", "high", "low", "close", "adj", "volume"])
                    w.writerows(zeilen)
            stand[k] = len(zeilen)
        datei.write_text(json.dumps(stand, indent=1))
        print(k, stand[k], flush=True)
        time.sleep(PAUSE)


def pruefen(ordner: Path) -> None:
    """Nichts über den Erfolg: Beginn, Ende, Lücken gegen den Handelskalender, einzelne große Sprünge, Jahre ohne Ausschüttung."""
    tage = tr.lies(ordner / f"{MARKT['USA']}.csv.gz").index
    for k in alle_kuerzel():
        datei = ordner / f"{urllib.parse.quote(k)}.csv.gz"
        if not datei.exists():
            print(f"{k}: keine Kurse")
            continue
        d = pd.read_csv(datei, index_col="date", parse_dates=["date"])
        d = d[~d.index.duplicated(keep="last")]
        if len(d) < 2:
            print(f"{k}: zu wenig Kurse")
            continue
        soll = tage[(tage >= d.index[0]) & (tage <= d.index[-1])]
        c, zahlung = d["adj"], (d["adj"] / d["close"]).pct_change().abs()
        sprung = c.pct_change().abs()
        zurueck = (c.pct_change() * c.pct_change().shift(-1) < -0.0064)  # ein Tag hin, am nächsten zurück, je mehr als 8 %
        jahre = sorted(set(d.index.year) - set(d.index[zahlung > 1e-4].year))
        print(f"{k}: {d.index[0]:%d.%m.%Y} bis {d.index[-1]:%d.%m.%Y}, Lücken {len(soll.difference(d.index))}, gleiche Kurse in Folge höchstens "
              f"{int((c.diff() == 0).astype(int).groupby((c.diff() != 0).cumsum()).sum().max())}, größter Sprung {sprung.max():.1%} am {sprung.idxmax():%d.%m.%Y}, "
              f"hin und zurück {[f'{t:%d.%m.%Y}' for t in c.index[zurueck.fillna(False)]]}, Jahre ohne Ausschüttung {len(jahre)}: {jahre[:6]}")


def kurse(ordner: Path, roh: bool = False) -> pd.DataFrame:
    """Kurse mit Ausschüttungen auf dem Kalender des Vergleichsfonds, höchstens drei fehlende Tage überbrückt."""
    tage = tr.lies(ordner / f"{MARKT['USA']}.csv.gz").index
    tage = tage[tage <= tr.FONDS_BIS]
    close = pd.DataFrame({k: tr.lies(p, tage)["close"] for k in alle_kuerzel()
                          if k != "^IRX" and (p := ordner / f"{urllib.parse.quote(k)}.csv.gz").exists()})
    return (close if roh else bereinigt(close, json.loads((HERE / "kursfehler.json").read_text()))).ffill(limit=3)


def bereinigt(close: pd.DataFrame, fehler: dict[str, dict[str, list[str]]]) -> pd.DataFrame:
    """Tage mit falsch verrechneter Ausschüttung bekommen die Rendite des Vergleichsfonds, alles danach verschiebt sich mit. Liste: kursfehler.json, vor der ersten Rendite."""
    close = close.copy()
    if "BTAL" in close:
        close.loc["2015-04-29", "BTAL"] = np.nan        # 12,96 zwischen zweimal 19,29
    if "ARBFX" in close:
        close.loc[:"2004-01-01", "ARBFX"] = np.nan      # 2000 bis 2002 Sprünge bis 20 %, für einen Übernahmefonds unmöglich
    for gebiet, liste in fehler.items():
        markt = close[MARKT[gebiet]].pct_change(fill_method=None)
        for k, tage in liste.items():
            for tag in pd.to_datetime(tage):
                if k in close and tag in close.index:
                    r = close[k].pct_change(fill_method=None)[tag]
                    close.loc[tag:, k] *= (1 + markt[tag]) / (1 + r)
    return close


# ---------- Fondsmanager des Jahres ----------

def januarende(tage: pd.DatetimeIndex, jahr: int) -> pd.Timestamp | None:
    """Letzter Handelstag im Januar: Der Preis wird im Lauf des Januars bekannt gegeben."""
    t = tage[(tage.year == jahr) & (tage.month == 1)]
    return t[-1] if len(t) and tage[-1] > t[-1] else None


def jahrgang(close: pd.DataFrame, fonds: list[str], markt: str, von: pd.Timestamp, bis: pd.Timestamp) -> pd.Series | None:
    """Tagesrenditen: am Schluss von `von` zu gleichen Teilen gekauft und bis `bis` liegen gelassen. Endet ein Fonds vorher, geht sein Geld in den Vergleichsfonds."""
    da = [f for f in fonds if f in close and pd.notna(close[f].get(von))]
    if not da or pd.isna(close[markt].get(von)):
        return None
    stueck = close.loc[von:bis, da + ([] if markt in da else [markt])]
    r = stueck[da].pct_change(fill_method=None).iloc[1:]
    m = stueck[markt].pct_change(fill_method=None).iloc[1:]
    wert = (1 + r.apply(lambda s: s.fillna(m)).fillna(0)).cumprod().mean(axis=1)
    return (wert / wert.shift(1, fill_value=1.0)) - 1


def folgen(close: pd.DataFrame, liste: list[dict], gebiet: str, monate: int) -> tuple[pd.Series, list[dict]]:
    """(Tagesrendite des Depots aus allen laufenden Jahrgängen zu gleichen Teilen, je Jahrgang eine Zeile)."""
    markt, spalten, zeilen = MARKT[gebiet], {}, []
    for x in (x for x in liste if x["gebiet"] == gebiet):
        von = januarende(close.index, x["jahr"] + 1)
        if von is None:
            continue
        bis = min(von + pd.DateOffset(months=monate), close.index[-1])
        r = jahrgang(close, x["fonds"], markt, von, bis)
        zeile = {"jahr": x["jahr"], "manager": x["manager"], "fonds": [f for f in x["fonds"] if f in close and pd.notna(close[f].get(von))]}
        if r is not None:
            spalten[x["jahr"]] = r
            m = close[markt].pct_change(fill_method=None).reindex(r.index)
            jahre = len(r) / 252
            zeile |= {"nachher": float((1 + r).prod() ** (1 / jahre) - (1 + m).prod() ** (1 / jahre)), "vorher": vorher(close, zeile["fonds"], markt, x["jahr"])}
        zeilen.append(zeile)
    return pd.DataFrame(spalten).mean(axis=1).dropna().sort_index(), zeilen


def vorher(close: pd.DataFrame, fonds: list[str], markt: str, jahr: int) -> float | None:
    """Vorsprung pro Jahr in den drei Kalenderjahren bis zum Preis, nur zur Ansicht."""
    d = close.loc[f"{jahr - 3}-12-15":f"{jahr}-12-31"]
    anfang = d.index[d.index.year == jahr - 3]
    if not len(anfang):
        return None
    d = d.loc[anfang[-1]:]
    da = [f for f in fonds if pd.notna(d[f].iloc[0])]
    if not da or pd.isna(d[markt].iloc[0]):
        return None
    return float((d[da].iloc[-1] / d[da].iloc[0]).mean() ** (1 / 3) - (d[markt].iloc[-1] / d[markt].iloc[0]) ** (1 / 3))


def messen(r: pd.Series, markt: pd.Series, zins: pd.Series, depot: bool = False) -> dict:
    """`markt` sind die Tagesrenditen des Vergleichsfonds. Fehlen einem Fonds Kurse, zählt der Vergleich über dieselbe Lücke. Ein Depot ohne laufenden
    Jahrgang ist dagegen nicht investiert, solche Tage zählen für beide nicht."""
    m, z = markt.fillna(0).reindex(r.index), zins.reindex(r.index).fillna(0)
    if not depot:
        ueber_luecken = (1 + markt.fillna(0)).cumprod().reindex(r.index).pct_change()
        m = ueber_luecken.fillna(m)
    halb = len(r) // 2
    a, t, beta = tr.wochen_alpha(r, m, z)
    e = {"rendite": tr.verlauf(r.to_numpy())[0], "markt": tr.verlauf(m.to_numpy())[0], "rueckgang": tr.verlauf(r.to_numpy())[1], "alpha": a, "t": t, "beta": beta,
         "haelften": [tr.wochen_alpha(r.iloc[s], m.iloc[s], z.iloc[s])[0] for s in (slice(None, halb), slice(halb, None))], "von": r.index[0], "bis": r.index[-1]}
    return e | {"urteil": tr.urteil(e)}


def bericht_preise(close: pd.DataFrame, zins: pd.Series, liste: list[dict]) -> str:
    p, n, out = md.pct, md.num, []
    for gebiet, markt in MARKT.items():
        out.append(f"## Fondsmanager des Jahres, {gebiet}, gegen {markt}\n\n| Haltedauer | Zeitraum | pro Jahr | Vergleich | Alpha (t) | Beta | erste, zweite Hälfte | Urteil |\n|" + " --- |" * 8)
        for monate in MONATE:
            r, zeilen = folgen(close, liste, gebiet, monate)
            e = messen(r, close[markt].pct_change(fill_method=None), zins, depot=True)
            out.append(f"| {monate} Monate | {e['von']:%m/%Y} bis {e['bis']:%m/%Y} | {p(e['rendite'])} | {p(e['markt'])} | {p(e['alpha'])} ({n(e['t'])}) | {n(e['beta'])} | "
                       f"{p(e['haelften'][0])}, {p(e['haelften'][1])} | {e['urteil'] if monate == MONATE[0] else 'zur Ansicht'} |")
            if monate == MONATE[0]:
                einzeln = zeilen
        out.append("\n| Preis für | Manager | Fonds mit Kursen | Vorsprung pro Jahr, drei Jahre davor | drei Jahre danach |\n|" + " --- |" * 5)
        for x in einzeln:
            danach, davor = x.get("nachher"), x.get("vorher")
            out.append(f"| {x['jahr']} | {x['manager']} | {', '.join(x['fonds']) or 'keine'} | {'' if davor is None else p(davor)} | {'' if danach is None else p(danach)} |")
        beide = [(x["vorher"], x["nachher"]) for x in einzeln if x.get("vorher") is not None and x.get("nachher") is not None]
        danach = [x["nachher"] for x in einzeln if "nachher" in x]
        out.append(f"\nMit Kursen davor und danach {len(beide)} Jahrgänge: im Schnitt {p(np.mean([a for a, _ in beide]))} davor, {p(np.mean([b for _, b in beide]))} danach. "
                   f"{sum(b > 0 for b in danach)} von {len(danach)} lagen danach vorn.\n")
    return "\n".join(out)


# ---------- Fonds mit bekannter Strategie ----------

def bericht_fonds(close: pd.DataFrame, zins: pd.Series, liste: list[dict]) -> str:
    """Wie Abschnitt 3 des Ergebnisses, dazu beide Hälften und ein Urteil je Fonds und Gruppe."""
    p, n = md.pct, md.num
    spy = close["SPY"].pct_change(fill_method=None)
    reihen = {f["kuerzel"]: close[f["kuerzel"]].loc[spy.first_valid_index():].dropna().pct_change().iloc[1:] for f in liste if f["kuerzel"] in close}
    reihen = {k: r for k, r in reihen.items() if len(r) >= 250}
    e = {k: messen(r, spy, zins) for k, r in reihen.items()}
    zeile = lambda x: (f"{x['von']:%m/%Y} | {p(x['rendite'])} | {p(x['markt'])} | {p(x['alpha'])} ({n(x['t'])}) | {n(x['beta'])} | {p(x['haelften'][0])}, {p(x['haelften'][1])} | "  # noqa: E731
                       f"{p(x['rueckgang'])} | {x['urteil']} |")
    out = [f"## Weitere Fonds mit bekannter Strategie, bis {close.index[-1]:%d.%m.%Y}\n\n{sum(x['rendite'] > x['markt'] for x in e.values())} von {len(e)} schlugen den S&P 500 seit ihrem ersten Tag."]
    for g in dict.fromkeys(f["gruppe"] for f in liste):
        drin = [f for f in liste if f["gruppe"] == g and f["kuerzel"] in e]
        if not drin:
            continue
        korb = pd.DataFrame({f["kuerzel"]: reihen[f["kuerzel"]] for f in drin}).loc["2005":].mean(axis=1).dropna()
        out.append(f"### {g}\n\n| Strategie | Fonds | seit | pro Jahr | S&P 500 | Alpha (t) | Beta | erste, zweite Hälfte | größter Rückgang | Urteil |\n|" + " --- |" * 10 + "\n"
                   + "\n".join(f"| {f['strategie']} | {f['name']} ({f['kuerzel']}) | {zeile(e[f['kuerzel']])}" for f in sorted(drin, key=lambda f: -e[f["kuerzel"]]["t"]))
                   + f"\n| **alle zusammen, seit 2005** | {len(drin)} Fonds | {zeile(messen(korb, spy, zins))}")
    fehlt = [f["kuerzel"] for f in liste if f["kuerzel"] not in e]
    return "\n\n".join(out) + (f"\n\nOhne brauchbare Kurse: {', '.join(fehlt)}\n" if fehlt else "\n")


def main() -> None:
    was, folder, *ziel = sys.argv[1:]
    ordner = Path(folder).expanduser() / "trader" / "fonds2"
    if was in ("laden", "pruefen"):
        return {"laden": laden, "pruefen": pruefen}[was](ordner)
    close = kurse(ordner, roh=was.endswith("-roh"))
    zins = pd.Series(tr.zins_je_tag(ordner / "%5EIRX.csv.gz", close.index), close.index)
    text = bericht_preise(close, zins, lies_liste("fondsmanager.json")) if was.startswith("preise") else bericht_fonds(close, zins, lies_liste("fonds2.json"))
    print(text)
    if ziel:
        Path(ziel[0]).write_text(text)


if __name__ == "__main__":
    main()
