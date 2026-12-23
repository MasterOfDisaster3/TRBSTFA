"""Der mathematische Berater: rechnet einmal am Tag für jede Aktie eine Einschätzung aus. Er entscheidet nichts.

Das Entscheidungsmodell schlägt sie in ORDNER/berater.json nur noch nach. Jede Aussage trägt im Feld „geprueft“, ob sie die Prüfung bestanden hat.

Aufruf: python berater.py ORDNER pruefen            Aussagen an ungesehenen Jahren prüfen (Prüfplan: README.md)
        python berater.py ORDNER [JJJJ-MM-TT]       Rat für alle Aktien schreiben

Einstellungen je Aktie stehen in ORDNER/einstellungen.json, zum Beispiel
{"standard": {}, "AAPL": {"gewichte": {"trend": 2}, "nur_eigene_vergangenheit": true}}
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import modell as md
from modell import FIRST_TEST, HORIZON, SPLIT_YEAR, STEP, num, pct

GROUPS = {  # wonach „ähnlich“ beurteilt wird
    "trend": ("rendite_12m_ohne_1m", "abstand_sma200", "rendite_60"),
    "ruecksetzer": ("rsi_2", "rsi_14", "rendite_5", "lage_60"),
    "schwankung": ("schwankung_60", "schwankung_verhaeltnis"),
    "volumen": ("volumen_verhaeltnis",),
    "wellen": ("schwung_laenge", "seit_wende"),
    "branche": ("rendite_20_gegen_branche",),
    "markt": ("markt_vix", "markt_abstand_200", "markt_breite"),
}
MARKET_SCALE = {"markt_vix": (20, 15), "markt_abstand_200": (0, 0.2), "markt_breite": (0.5, 0.5)}  # auf etwa -1 bis 1
DEFAULT = {"gewichte": {k: 1.0 for k in GROUPS}, "faelle": 200, "nur_eigene_vergangenheit": False,
           "auffaellig_ab": 4.0, "volumen_ab": 3.0}
LIMITS = {"faelle": (30, 500), "auffaellig_ab": (3.0, 8.0), "volumen_ab": (1.5, 10.0)}
PER = HORIZON // STEP  # jede vierte Woche: Zeiträume überlappen sich nicht


def settings(own: dict | None) -> dict:
    """Prüft Einstellungen, die ein Sprachmodell geschrieben hat. Unbekanntes und Werte außerhalb der Grenzen sind Fehler."""
    out = {**DEFAULT, "gewichte": dict(DEFAULT["gewichte"])}
    for k, v in (own or {}).items():
        if k == "gewichte":
            for g, w in v.items():
                if g not in GROUPS or not 0 <= float(w) <= 3:
                    raise ValueError(f"Gewicht {g} = {w}: erlaubt sind {', '.join(GROUPS)} mit 0 bis 3")
                out["gewichte"][g] = float(w)
        elif k in LIMITS:
            lo, hi = LIMITS[k]
            if not lo <= v <= hi:
                raise ValueError(f"{k} = {v}: erlaubt ist {lo} bis {hi}")
            out[k] = type(DEFAULT[k])(v)
        elif k == "nur_eigene_vergangenheit":
            out[k] = bool(v)
        else:
            raise ValueError(f"Unbekannte Einstellung: {k}")
    if not any(out["gewichte"].values()):
        raise ValueError("Mindestens ein Gewicht muss größer als 0 sein")
    return out


# ---------- Schwankung ----------

class Volatility:
    """Erwartete Tagesschwankung der nächsten 20 Handelstage aus den letzten 5, 20, 60 und 120 Tagen und dem VIX."""

    def __init__(self, panel: md.Panel):
        r2 = np.log(panel.close).diff() ** 2
        at = lambda f: np.log(np.maximum(f.to_numpy()[panel.weeks][panel.row_week, panel.row_stock], 1e-4))
        past = {n: at(r2.rolling(n, min_periods=max(n * 3 // 4, 4)).mean() ** 0.5) for n in (5, 20, 60, 120)}
        vix = np.log(panel.adj["^VIX"].to_numpy()[panel.weeks][panel.row_week])
        self.panel, self.last20 = panel, past[20]
        self.x = np.column_stack([np.ones(len(vix)), *past.values(), vix])
        self.y = at(r2.rolling(HORIZON, min_periods=15).mean().shift(-HORIZON) ** 0.5)
        self.ok = np.isfinite(self.x).all(axis=1)

    def fit(self, train, columns=slice(None)) -> np.ndarray:
        t = train & self.ok & np.isfinite(self.y)
        return np.linalg.lstsq(self.x[t][:, columns], self.y[t], rcond=None)[0]

    def predict(self, train, test, columns=slice(None)) -> np.ndarray:
        return self.x[test][:, columns] @ self.fit(train, columns)

    def check(self) -> dict:
        p, rows = self.panel, []
        for year, train, test in years(p):
            test = test & self.ok & np.isfinite(self.y)
            full, simple = self.predict(train, test), self.predict(train, test, [0, 2])  # simple: nur letzte 20 Tage
            rows.append(pd.DataFrame({"woche": p.row_week[test], "jahr": year, "voll": (self.y[test] - full) ** 2,
                                      "einfach": (self.y[test] - simple) ** 2, "grund": (self.y[test] - self.y[test].mean()) ** 2}))
        e = pd.concat(rows)
        weekly = e.groupby("woche")[["voll", "einfach"]].mean()
        yearly = e.groupby("jahr")[["voll", "einfach"]].mean()
        better, t = float((yearly["voll"] < yearly["einfach"]).mean()), md.nw_t((weekly["einfach"] - weekly["voll"]).to_numpy(), PER)
        return {"geprueft": bool(better >= 0.8 and t >= 2), "jahre_besser": better, "t": t,
                "fehler_kleiner": float(1 - e["voll"].mean() / e["einfach"].mean()), "erklaert": float(1 - e["voll"].mean() / e["grund"].mean())}


def years(panel: md.Panel):
    """(Jahr, Lernzeilen, Testzeilen): gelernt wird nur aus Ergebnissen, die vor Jahresbeginn feststanden."""
    for year in range(FIRST_TEST, int(panel.year.max()) + 1):
        first = int(np.searchsorted(panel.days, pd.Timestamp(f"{year}-01-01")))
        train, test = (panel.weeks + 1 + HORIZON < first)[panel.row_week], (panel.year == year)[panel.row_week]
        if test.any() and train.sum() >= 5000:
            yield year, train, test


# ---------- Ähnliche Lagen ----------

def situation(panel: md.Panel, weights: dict) -> np.ndarray:
    """Eine Zeile je Aktie und Woche. Jede Gruppe zählt gleich viel, egal wie viele Kennzahlen sie hat, mal ihrem Gewicht."""
    cols = []
    for group, names in GROUPS.items():
        for n in names:
            v = panel.x[:, panel.names.index(n)].astype(np.float32)
            if n in MARKET_SCALE:
                mid, width = MARKET_SCALE[n]
                v = np.clip(np.nan_to_num((v - mid) / width), -1.5, 1.5)
            cols.append(v * np.float32((weights[group] / len(names)) ** 0.5))
    return np.column_stack(cols)


def nearest(past: np.ndarray, now: np.ndarray, k: int, chunk: int = 500) -> tuple[np.ndarray, np.ndarray]:
    """Nummern und Abstände der k ähnlichsten Zeilen, die ähnlichste zuerst."""
    k = min(k, len(past))
    size, idx, dist = (past ** 2).sum(axis=1), [], []
    for i in range(0, len(now), chunk):
        q = now[i:i + chunk]
        d = size - 2 * (q @ past.T) + (q ** 2).sum(axis=1)[:, None]
        best = np.argpartition(d, k - 1, axis=1)[:, :k]
        near = np.take_along_axis(d, best, axis=1)
        order = np.argsort(near, axis=1)
        idx.append(np.take_along_axis(best, order, axis=1))
        dist.append(np.take_along_axis(near, order, axis=1))
    return np.concatenate(idx), np.sqrt(np.maximum(np.concatenate(dist), 0))


def excess(panel: md.Panel) -> np.ndarray:
    """Rendite nach 20 Handelstagen minus Durchschnitt aller Aktien derselben Woche, je Zeile."""
    v = panel.fwd[panel.row_week, panel.row_stock]
    return v - pd.Series(v).groupby(panel.row_week).transform("mean").to_numpy()


def check_similar(panel: md.Panel) -> dict:
    x, fourth = situation(panel, DEFAULT["gewichte"]), ((len(panel.weeks) - 1 - panel.row_week) % PER == 0)
    guess = np.full(panel.fwd.shape, np.nan)
    for _, train, test in years(panel):
        past, now = np.nonzero(train & fourth)[0], np.nonzero(test & fourth)[0]
        near, _ = nearest(x[past], x[now], DEFAULT["faelle"])
        guess[panel.row_week[now], panel.row_stock[now]] = panel.y[past][near].mean(axis=1)
    ic = md.ic_series(guess, panel.fwd)
    ok = np.isfinite(ic)
    ic, year = ic[ok], panel.year[ok]
    halves = [float(ic[m].mean()) for m in (year < SPLIT_YEAR, year >= SPLIT_YEAR)]
    t = md.nw_t(ic, 1)
    return {"geprueft": bool(t >= 2 and min(halves) > 0), "zusammenhang": float(ic.mean()), "t": t, "haelften": halves}


# ---------- Auffällige Tage ----------

def unusual(panel: md.Panel) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(Tagesbewegung in üblichen Tagesschwankungen, Volumen als Vielfaches des üblichen, übliche Tagesschwankung)."""
    ret = panel.close.pct_change(fill_method=None)
    usual = ret.rolling(60, min_periods=40).std().shift(1)
    return ret / usual, panel.volume / panel.volume.rolling(60, min_periods=40).median().shift(1), usual


def cluster_t(values: np.ndarray, clusters: np.ndarray) -> float:
    """t-Wert des Mittelwerts, nach Monaten gebündelt."""
    s = pd.Series(values - values.mean()).groupby(clusters).sum()
    return float(values.mean() * len(values) / np.sqrt((s ** 2).sum()))


def check_unusual(panel: md.Panel) -> dict:
    move, volume, usual = unusual(panel)
    ret, c = panel.close.pct_change(fill_method=None), panel.close
    after = (((ret ** 2).rolling(5).mean().shift(-6)) ** 0.5 / usual).to_numpy()  # Tage t+2 bis t+6: kaufbar erst nach t+1
    member = panel.member.to_numpy() & (panel.days.year >= FIRST_TEST)[:, None] & np.isfinite(after)
    event = member & (move.abs() >= DEFAULT["auffaellig_ab"]).to_numpy() & (volume >= DEFAULT["volumen_ab"]).to_numpy()
    normal = after[member & ~event].mean()
    month = np.broadcast_to(panel.days.to_period("M").astype(str).to_numpy()[:, None], event.shape)
    ratio = after[event] / normal
    out = {"faelle": int(event.sum()), "schwankung_danach": float(ratio.mean()), "t": cluster_t(ratio - 1, month[event])}
    out["geprueft"] = bool(out["schwankung_danach"] >= 1.25 and out["t"] >= 2)
    for name, side in (("sprung_nach_oben", move.to_numpy() > 0), ("sprung_nach_unten", move.to_numpy() < 0)):
        out[name] = {}
        for n in (5, 20):
            f = (c.shift(-1 - n) / c.shift(-1) - 1).where(panel.member)
            f = f.sub(f.mean(axis=1), axis=0).to_numpy()
            m = event & side & np.isfinite(f)
            out[name][f"tage_{n}"] = {"faelle": int(m.sum()), "gegen_durchschnitt": float(f[m].mean()), "t": cluster_t(f[m], month[m])}
    return out


# ---------- Rangliste ----------

def check_ranking(panel: md.Panel, folder: Path) -> dict:
    """Was aus Aktien wurde, die auf einem bestimmten Rangzehntel standen. Nur ungesehene Jahre."""
    saved = np.load(folder / "wertung.npz")
    score = pd.DataFrame(saved["score"], pd.DatetimeIndex(saved["tage"]), saved["aktien"]).reindex(
        index=panel.days[panel.weeks], columns=panel.close.columns)
    tenth = np.ceil(score.rank(axis=1, pct=True).to_numpy()[panel.row_week, panel.row_stock] * 10)
    t = pd.DataFrame({"zehntel": tenth, "plus": excess(panel)}).dropna()
    g = t.groupby("zehntel")["plus"]
    return {"geprueft": bool(json.loads((folder / "ergebnis.json").read_text())["bestanden"]),
            "zehntel": {int(k): {"besser_als_durchschnitt": float((v > 0).mean()), "gegen_durchschnitt": float(v.mean())} for k, v in g},
            "alle": float((t["plus"] > 0).mean())}


def check(folder: Path) -> str:
    panel, _ = md.load_panel(folder)
    proof = {}
    for name, run in (("schwankung", lambda: Volatility(panel).check()), ("aehnliche_lagen", lambda: check_similar(panel)),
                      ("auffaellig", lambda: check_unusual(panel)), ("rangliste", lambda: check_ranking(panel, folder))):
        md.say(f"Prüfe {name}")
        proof[name] = run()
    (folder / "beleg.json").write_text(json.dumps(proof, indent=1))
    s, a, u, r = proof["schwankung"], proof["aehnliche_lagen"], proof["auffaellig"], proof["rangliste"]
    yes = lambda d: "ja" if d["geprueft"] else "nein"
    out = ["# Berater: Prüfung der Aussagen", "", "| Aussage | Ergebnis | Bestanden |", "| --- | --- | --- |",
           f"| Schwankung der nächsten 20 Handelstage | Fehler {num(s['fehler_kleiner'] * 100, 0)} % kleiner als mit dem Wert der letzten 20 Tage, "
           f"in {num(s['jahre_besser'] * 100, 0)} % der Jahre besser, t = {num(s['t'])}, erklärt {num(s['erklaert'] * 100, 0)} % der Unterschiede | {yes(s)} |",
           f"| Ähnliche frühere Lagen | Zusammenhang {num(a['zusammenhang'], 3)}, t = {num(a['t'])}, Hälften {num(a['haelften'][0], 3)} und {num(a['haelften'][1], 3)} | {yes(a)} |",
           f"| Auffälliger Tag warnt vor Unruhe | {u['faelle']} Fälle, danach {num(u['schwankung_danach'])}-fache Schwankung, t = {num(u['t'])} | {yes(u)} |",
           f"| Rangliste | siehe bericht.md | {yes(r)} |", "", "## Nach einem auffälligen Tag, gegen den Durchschnitt aller Aktien", "",
           "| Richtung | Fälle | nach 5 Tagen | t-Wert | nach 20 Tagen | t-Wert |", "| --- | --- | --- | --- | --- | --- |"]
    for k, label in (("sprung_nach_oben", "Sprung nach oben"), ("sprung_nach_unten", "Sprung nach unten")):
        f, z = u[k]["tage_5"], u[k]["tage_20"]
        out.append(f"| {label} | {f['faelle']} | {pct(f['gegen_durchschnitt'], 2)} | {num(f['t'])} | {pct(z['gegen_durchschnitt'], 2)} | {num(z['t'])} |")
    out += ["", "## Rangzehntel und Ergebnis nach 20 Handelstagen", "", "| Zehntel | Besser als der Durchschnitt | Gegen den Durchschnitt |", "| --- | --- | --- |"]
    out += [f"| {k} | {num(v['besser_als_durchschnitt'] * 100)} % | {pct(v['gegen_durchschnitt'], 2)} |" for k, v in r["zehntel"].items()]
    text = "\n".join(out) + "\n"
    (folder / "berater.md").write_text(text)
    return text


# ---------- Rat ----------

def advise(folder: Path, day: str | None = None) -> dict:
    panel, _ = md.load_panel(folder, day)
    proof = json.loads((folder / "beleg.json").read_text())
    path = folder / "einstellungen.json"
    own = json.loads(path.read_text()) if path.exists() else {}
    last = len(panel.weeks) - 1
    known, now = panel.known[panel.row_week], np.nonzero(panel.row_week == last)[0]
    md.say(f"Rat für {len(now)} Aktien, Stand {panel.days[-1]:%d.%m.%Y}")
    score = np.mean([md.fit_predict(panel.x[known], panel.y[known], panel.x[now], s) for s in range(md.SEEDS)], axis=0)
    rank = pd.Series(score).rank(pct=True).to_numpy()
    vola = Volatility(panel)
    vol, formula = np.exp(vola.predict(known, now)), vola.fit(known)
    plus = excess(panel)
    past = np.nonzero(known & ((last - panel.row_week) % PER == 0) & np.isfinite(plus))[0]
    move, volume, _ = (f.iloc[-5:] for f in unusual(panel))
    names, spaces, advice = panel.close.columns, {}, {}
    base = float((plus[past] > 0).mean())
    for i, row in enumerate(now):
        j = panel.row_stock[row]
        s = settings({**own.get("standard", {}), **own.get(names[j], {})})
        key = tuple(s["gewichte"].values())
        if key not in spaces:
            spaces[key] = situation(panel, s["gewichte"])
        x = spaces[key]
        pool = past[panel.row_stock[past] == j] if s["nur_eigene_vergangenheit"] else past
        near, _ = nearest(x[pool], x[row:row + 1], s["faelle"])
        hit = pool[near[0]]
        res, seen = plus[hit], proof["rangliste"]["zehntel"][str(int(np.ceil(rank[i] * 10)))]
        odd = [{"tag": f"{d:%Y-%m-%d}", "bewegung_in_ueblichen_tagesschwankungen": round(float(move.at[d, names[j]]), 1),
                "volumen_vielfaches": round(float(volume.at[d, names[j]]), 1)}
               for d in move.index if abs(move.at[d, names[j]]) >= s["auffaellig_ab"] and volume.at[d, names[j]] >= s["volumen_ab"]]
        advice[names[j]] = {
            "rangliste": {"rang": round(float(rank[i]), 2), "richtung": None if not proof["rangliste"]["geprueft"] else "besser" if rank[i] > 0.8 else "schlechter" if rank[i] <= 0.2 else "neutral",
                          "wahrscheinlichkeit": round(seen["besser_als_durchschnitt"], 4), "gegen_durchschnitt": round(seen["gegen_durchschnitt"], 4),
                          "ueblich": round(proof["rangliste"]["alle"], 4), "geprueft": proof["rangliste"]["geprueft"]},
            "aehnliche_lagen": {
                "faelle": len(hit), "besser_als_durchschnitt": round(float((res > 0).mean()), 3), "ueblich": round(base, 3),
                "mitte": round(float(np.median(res)), 4), "schlechtestes_zehntel": round(float(np.quantile(res, 0.1)), 4),
                "bestes_zehntel": round(float(np.quantile(res, 0.9)), 4),
                "beispiele": [{"aktie": str(names[panel.row_stock[h]]), "tag": f"{panel.days[panel.weeks[panel.row_week[h]]]:%Y-%m-%d}",
                               "danach_gegen_durchschnitt": round(float(plus[h]), 4)} for h in hit[:3]],
                "geprueft": proof["aehnliche_lagen"]["geprueft"] and s == DEFAULT},
            "schwankung": {"ueblicher_tag": round(float(vol[i]), 4), "zwanzig_tage": round(float(vol[i] * HORIZON ** 0.5), 4),
                           "geprueft": proof["schwankung"]["geprueft"]},
            "ungewoehnlich": {"tage": odd, "geprueft": proof["auffaellig"]["geprueft"]},
            "eigene_einstellungen": s != DEFAULT,
        }
    return {"stand": f"{panel.days[-1]:%Y-%m-%d}", "horizont_tage": HORIZON,
            "hinweis": "Beratung, keine Entscheidung. geprueft=false heißt: Die Prüfung an ungesehenen Jahren hat keinen Nutzen gezeigt, also nicht "
                       "darauf stützen. Eigene Einstellungen sind ungeprüft. Ein auffälliger Tag ist kein Beweis für Manipulation: erst nach "
                       "einer Nachricht oder einem Firmentermin suchen, ohne Erklärung vorsichtig sein.",
            "schwankungsformel": {
                "rechnung": "ueblicher_tag = exp(konstante + Summe aus Faktor * ln(Schwankung der letzten n Tage) + vix * ln(VIX)). Schwankung der letzten "
                            "n Tage = Wurzel aus dem Mittel der quadrierten ln-Tagesrenditen, Schlusskurse um Splits und Dividenden bereinigt. VIX als Punktwert.",
                **dict(zip(("konstante", "tage_5", "tage_20", "tage_60", "tage_120", "vix"), (round(float(c), 5) for c in formula)))},
            "aktien": advice}


def main(folder: Path, what: str | None = None) -> None:
    if what == "pruefen":
        print(check(folder))
        return
    text = json.dumps(advise(folder, what), ensure_ascii=False, indent=1)
    (folder / "berater.json").write_text(text)
    md.say(f"Gespeichert: {folder / 'berater.json'}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser(), *sys.argv[2:3])
