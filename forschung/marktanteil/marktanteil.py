"""Wie viel Geld soll gerade im Markt sein? Rechnet den Prüfplan aus README.md.

    python marktanteil.py ORDNER            alle Regeln, Ergebnis als Tabelle und als ergebnis.json im Ordner
    python marktanteil.py ORDNER pruefen    nur die Kursreihen ansehen (Zeitraum, Lücken, große Sprünge)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HAUPT = "SPY"
LAENDER = "EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWT EWU EWW EWY EWZ".split()
ANSICHT = "QQQ IWM XLB XLE XLF XLI XLK XLP XLU XLV XLY IEF TLT LQD GLD DBC VNQ".split()
REGELN = ("schwankung", "trend", "beide")
TAKTE = ("monat", "woche")
VORLAUF = 756          # drei Jahre, bevor die übliche Schwankung feststeht
SCHWELLE = 0.10        # umgeschichtet wird erst ab dieser Abweichung
KOSTEN, KOSTEN_GROSS = 0.0017, 0.0005
PROBEN = 2000
GRENZE = np.datetime64("2012-01-01")
# Sprung nach unten schon zur Eröffnung, ohne dass sich andere Länder bewegen oder der Kurs zurückkommt: vermutlich Sonderausschüttungen.
# Gezählt wird an diesen Tagen nur die Bewegung von der Eröffnung bis zum Schluss.
AUSSCHUETTUNG = {("EWD", "2000-08-24"), ("EWM", "2015-12-21"), ("EWT", "2022-12-13")}


def laden(folder: Path, symbol: str) -> tuple[np.ndarray, np.ndarray]:
    """Tage und Schlusskurse aus den Dateien von Twelve Data."""
    rows: dict[str, tuple[float, float]] = {}
    for part in ("alt", "mitte", "neu"):
        path = folder / "roh" / f"{symbol}-{part}.json"
        if path.exists():
            for line in json.loads(path.read_text())["result"].strip().split("\n")[1:]:
                cells = line.split(";")
                rows[cells[0][:10]] = float(cells[1]), float(cells[4])
    days = sorted(rows)
    close = np.array([rows[d][1] for d in days])
    for i, day in enumerate(days):
        if (symbol, day) in AUSSCHUETTUNG:
            close[:i] *= rows[day][0] / rows[days[i - 1]][1]
    return np.array(days, "datetime64[D]"), close


def entscheidungstage(days: np.ndarray, takt: str) -> np.ndarray:
    """Letzter Handelstag jedes Monats oder jeder Woche. Der letzte Tag der Reihe zählt nicht, sein Monat kann noch laufen."""
    unit = days.astype("datetime64[M]") if takt == "monat" else (days.astype("int64") + 3) // 7
    return np.flatnonzero(unit[1:] != unit[:-1])


def zielanteile(days: np.ndarray, close: np.ndarray, regel: str) -> np.ndarray:
    """Gewünschter Anteil nach jedem Handelsschluss, nur aus Kursen bis zu diesem Tag."""
    n = len(close)
    r2 = np.r_[0.0, np.diff(np.log(close)) ** 2]
    total = np.cumsum(r2)
    vol = np.full(n, np.nan)
    vol[20:] = np.sqrt((total[20:] - total[:-20]) / 20)
    usual = np.full(n, np.nan)
    usual[20:] = np.cumsum(vol[20:]) / np.arange(1, n - 19)
    ruhe = np.minimum(1.0, usual / vol)
    ends = entscheidungstage(days, "monat")
    trend = np.full(n, np.nan)
    for i in range(n):
        k = np.searchsorted(ends, i, side="right")
        if k >= 10:
            trend[i] = float(close[i] > close[ends[k - 10:k]].mean())
    return {"schwankung": ruhe, "trend": trend, "beide": ruhe * trend}[regel]


def anteile(days: np.ndarray, close: np.ndarray, regel: str, takt: str) -> tuple[np.ndarray, np.ndarray]:
    """Anteil, der an der Rendite jedes Tages teilnimmt, und der an dem Tag umgeschichtete Betrag. Erst ab dem Vorlauf."""
    target = zielanteile(days, close, regel)
    w, moved, now = np.full(len(close), np.nan), np.zeros(len(close)), None
    marks = [d for d in entscheidungstage(days, takt) if d >= VORLAUF and d + 2 < len(close)]
    for d in marks:
        if now is None or abs(target[d] - now) > SCHWELLE:
            if now is not None:
                moved[d + 1] = abs(target[d] - now)
            now = target[d]
            w[d + 2:] = now  # umgeschichtet zum Schluss von d + 1, die Rendite zählt ab dem Tag danach
    return w, moved


def rueckgang(r: np.ndarray) -> float:
    """Größter Rückgang vom Höchststand, positiv."""
    wealth = np.cumprod(np.r_[1.0, 1 + r])
    return float(1 - (wealth / np.maximum.accumulate(wealth)).min())


def newey_west(x: np.ndarray, lag: int = 63) -> float:
    s = x - x.mean()
    var = s @ s + 2 * sum((1 - k / (lag + 1)) * (s[k:] @ s[:-k]) for k in range(1, lag + 1))
    return float(x.mean() / np.sqrt(var) * len(x)) if var > 0 else 0.0


def markt(days: np.ndarray, close: np.ndarray, regel: str, takt: str) -> dict:
    """Alles, was die Auswertung für einen Markt braucht, ab dem ersten Tag mit Anteil."""
    w, moved = anteile(days, close, regel, takt)
    use = ~np.isnan(w)
    r = np.r_[0.0, close[1:] / close[:-1] - 1]
    return {"days": days[use], "r": r[use], "w": w[use], "moved": moved[use]}


def vergleich(m: dict, kosten: float = KOSTEN, teil: slice | np.ndarray = slice(None)) -> dict:
    r, w, moved = m["r"][teil], m["w"][teil], m["moved"][teil]
    rule, fixed = w * r - kosten * moved, w.mean() * r
    years = len(r) / 252
    growth = lambda x: float(np.prod(1 + x) ** (1 / years) - 1)
    return {"anteil": float(w.mean()), "gewinn": float((rule - fixed).mean() * 252), "verhaeltnis": rueckgang(rule) / rueckgang(fixed),
            "rueckgang": rueckgang(rule), "rueckgang_halten": rueckgang(r), "umschichtungen": float((moved > 0).sum() / years),
            "gegen_halten": growth(rule) - growth(r), "jahre": years}


def zufall(ms: list[dict], proben: int = PROBEN, seed: int = 1) -> tuple[float, float]:
    """p für Rückgang und Zeitgewinn: dieselben Anteile, um eine zufällige Spanne verschoben, für alle Märkte gleich."""
    rng = np.random.default_rng(seed)
    base = [rueckgang(m["w"].mean() * m["r"]) for m in ms]

    def score(shift: float | None) -> tuple[float, float]:
        ratio, gain = [], []
        for m, b in zip(ms, base):
            k = 0 if shift is None else 252 + int(shift * (len(m["r"]) - 504))
            rule = np.roll(m["w"], k) * m["r"] - KOSTEN * np.roll(m["moved"], k)
            ratio.append(np.log(rueckgang(rule) / b))
            gain.append((rule - m["w"].mean() * m["r"]).mean())
        return float(np.mean(ratio)), float(np.mean(gain))

    real = score(None)
    random = np.array([score(u) for u in rng.random(proben)])
    return (float((1 + (random[:, 0] <= real[0]).sum()) / (1 + proben)), float((1 + (random[:, 1] >= real[1]).sum()) / (1 + proben)))


def gemeinsam(ms: list[dict]) -> tuple[float, float]:
    """Mittlerer Zeitgewinn pro Jahr über alle Märkte und sein t-Wert. Jeder Tag zählt einmal, egal wie viele Märkte es schon gab."""
    days = np.unique(np.concatenate([m["days"] for m in ms]))
    total, count = np.zeros(len(days)), np.zeros(len(days))
    for m in ms:
        at = np.searchsorted(days, m["days"])
        total[at] += (m["w"] - m["w"].mean()) * m["r"] - KOSTEN * m["moved"]
        count[at] += 1
    x = total / count
    return float(x.mean() * 252), newey_west(x)


def auswerten(reihen: dict, regel: str, takt: str, proben: int = PROBEN) -> dict:
    alle = {s: markt(*reihen[s], regel, takt) for s in reihen}
    einzeln = {s: vergleich(m) for s, m in alle.items()}
    land = [alle[s] for s in LAENDER if s in alle]
    ratio = np.array([einzeln[s]["verhaeltnis"] for s in LAENDER if s in alle])
    halves = [float(np.median([vergleich(m, teil=(m["days"] < GRENZE) == early)["verhaeltnis"] for m in land])) for early in (True, False)]
    gain, t = gemeinsam(land)
    p_risk, p_gain = zufall(land, proben)
    spy = einzeln[HAUPT]
    frage1 = [spy["verhaeltnis"] <= 0.85, bool(np.median(ratio) <= 0.85 and (ratio < 1).sum() >= 15), max(halves) < 1, p_risk <= 0.008, gain >= -0.005]
    frage2 = [gain > 0 and t >= 2.7, p_gain <= 0.008, spy["gewinn"] > 0]
    return {"regel": regel, "takt": takt, "spy": spy, "laender_verhaeltnis": float(np.median(ratio)), "laender_besser": int((ratio < 1).sum()),
            "laender": len(land), "haelften": halves, "zeitgewinn": gain, "t": t, "p_rueckgang": p_risk, "p_gewinn": p_gain,
            "zeitgewinn_grosse_orders": float(np.mean([vergleich(m, KOSTEN_GROSS)["gewinn"] for m in land])),
            "frage1": frage1, "frage2": frage2, "einzeln": einzeln}


def pruefen(reihen: dict) -> None:
    for s, (days, close) in reihen.items():
        r = close[1:] / close[:-1] - 1
        gaps = np.diff(days).astype(int)
        big = [f"{days[i + 1]} {r[i]:+.0%}" for i in np.flatnonzero(abs(r) > 0.15)]
        print(f"{s:4} {days[0]} bis {days[-1]} {len(days)} Tage, größte Lücke {gaps.max()} Tage, ohne Bewegung {(r == 0).mean():.1%}, Sprünge: {', '.join(big[:8])}")


def main() -> None:
    folder = Path(sys.argv[1])
    reihen = {}
    for s in [HAUPT, *LAENDER, *ANSICHT]:
        days, close = laden(folder, s)
        if len(close) > VORLAUF + 504:
            reihen[s] = (days, close)
    if sys.argv[2:] == ["pruefen"]:
        return pruefen(reihen)
    out = [auswerten(reihen, regel, takt) for regel in REGELN for takt in TAKTE]
    (folder / "ergebnis.json").write_text(json.dumps(out, indent=1, default=bool))
    for e in out:
        s = e["spy"]
        print(f"{e['regel']:10} {e['takt']:5} SPY Anteil {s['anteil']:.0%} Rückgang {s['rueckgang']:.0%} (Halten {s['rueckgang_halten']:.0%}) x{s['verhaeltnis']:.2f} "
              f"Zeitgewinn {s['gewinn']:+.1%} gegen Halten {s['gegen_halten']:+.1%} | Länder x{e['laender_verhaeltnis']:.2f} besser {e['laender_besser']}/{e['laender']} "
              f"Hälften {e['haelften'][0]:.2f} {e['haelften'][1]:.2f} p {e['p_rueckgang']:.4f} | Zeitgewinn {e['zeitgewinn']:+.2%} t {e['t']:.1f} p {e['p_gewinn']:.3f} "
              f"| Frage 1 {sum(e['frage1'])}/5 Frage 2 {sum(e['frage2'])}/3 | Umschichtungen {s['umschichtungen']:.1f}/Jahr")


if __name__ == "__main__":
    main()
