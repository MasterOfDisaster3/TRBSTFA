"""Rundschau: misst bekannte Vermutungen über Aktienkurse einmal der Reihe nach, damit die KI nicht bei null anfängt.

    python forschung/rundschau/rundschau.py <Ordner für die Kurse> [Ergebnisdatei]

Rechnet nur auf den Entwicklungsjahren (vor werkstatt.GRENZE). Schreibt Ergebnisse, keine Kurse. Zwei Fragen:
1. Bewegt sich der Kurs nach einer Lage anders als sonst?
2. Überlebt ein Vorsprung den Weg in echte Trades, und wie viel hängt dabei an der Wahl des Stops? Das Ziel ist immer mindestens doppelt
   so weit weg wie der Stop.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

from trbstfa import rules, werkstatt as w
from trbstfa.data import fetch_long
from trbstfa.paper_runner import DEFAULT_WATCHLIST
from trbstfa.study import STUDY_UNIVERSE

MAX_STOP = 0.08


def g(name, **p):
    return {"groesse": name, **p}


def v(links, op, rechts):
    return {"links": links, "vergleich": op, "rechts": rechts}


KURS, TREND = g("kurs"), v(g("kurs"), ">", g("sma", n=200))
LAGEN = {
    "RSI 2 unter 10": v(g("rsi", n=2), "<", 10),
    "RSI 2 unter 10 im Aufwärtstrend": {"alle": [v(g("rsi", n=2), "<", 10), TREND]},
    "RSI 2 unter 10 im Abwärtstrend": {"alle": [v(g("rsi", n=2), "<", 10), {"nicht": TREND}]},
    "RSI 14 unter 30": v(g("rsi", n=14), "<", 30),
    "drei Tage über 5 % gefallen": v(g("veraenderung_pct", n=3), "<", -5),
    "drei Tage über 5 % gefallen, Volumen hoch": {"alle": [v(g("veraenderung_pct", n=3), "<", -5), v(g("volumen_verhaeltnis"), ">", 1.5)]},
    "ein Tag über 5 % Minus": v(g("veraenderung_pct", n=1), "<", -5),
    "ein Tag über 5 % Plus": v(g("veraenderung_pct", n=1), ">", 5),
    "Kurslücke nach unten über 3 %": v(g("kurs", feld="open"), "<", g("kurs", vor=1, mal=0.97)),
    "Kurslücke nach oben über 3 %": v(g("kurs", feld="open"), ">", g("kurs", vor=1, mal=1.03)),
    "neues Jahreshoch": v(g("abstand_hoch_pct", n=250), ">", 0),
    "neues Jahrestief": v(KURS, "<", g("tief", n=250)),
    "neues 20-Tage-Hoch": v(g("abstand_hoch_pct", n=20), ">", 0),
    "Jahresgewinn über 20 %, Rücksetzer im letzten Monat": {"alle": [v(g("veraenderung_pct", n=250), ">", 20), v(g("veraenderung_pct", n=20), "<", -5)]},
    "Halbjahr über 30 % gestiegen": v(g("veraenderung_pct", n=125), ">", 30),
    "Durchschnitt 50 kreuzt 200 nach oben": v(g("sma", n=50), "kreuzt_ueber", g("sma", n=200)),
    "Durchschnitt 50 kreuzt 200 nach unten": v(g("sma", n=50), "kreuzt_unter", g("sma", n=200)),
    "Kurs kreuzt Durchschnitt 50 nach oben": v(KURS, "kreuzt_ueber", g("sma", n=50)),
    "MACD kreuzt Signallinie nach oben": v(g("macd"), "kreuzt_ueber", g("macd", linie="signal")),
    "unter dem unteren Bollinger-Band": v(KURS, "<", g("bollinger", linie="unten")),
    "Volumen dreifach, Kurs steigt": {"alle": [v(g("volumen_verhaeltnis"), ">", 3), v(g("veraenderung_pct", n=1), ">", 0)]},
    "Volumen dreifach, Kurs fällt": {"alle": [v(g("volumen_verhaeltnis"), ">", 3), v(g("veraenderung_pct", n=1), "<", 0)]},
    "Kurs steigt über die Ichimoku-Wolke": {"alle": [v(KURS, "kreuzt_ueber", g("ichimoku", linie="senkou_a")), v(KURS, ">", g("ichimoku", linie="senkou_b"))]},
    "Rücksetzer auf Fibonacci 0,618 im Aufwärtstrend": {"alle": [v(KURS, "kreuzt_unter", g("fibonacci", x=0.618)), TREND]},
    "ruhige Phase (Schwankung halbiert)": v(g("atr", n=10), "<", g("atr", n=60, mal=0.6)),
    "Panik (Schwankung verdoppelt)": v(g("atr", n=5), ">", g("atr", n=60, mal=2)),
}
# Stop als Vielfaches der üblichen Tagesspanne (ATR 14), Ziel doppelt so weit. None: Stop und Ziel des Bots (levels.py)
STOPS = {"wie beim Bot": None, "2 Tagesspannen": 2.0, "3 Tagesspannen": 3.0, "4 Tagesspannen": 4.0}


def kauf_mit_spanne(a: w.Abschnitt, t: int, faktor: float):
    """Wie Abschnitt.kauf, aber mit Stop nach Tagesspanne."""
    spanne = a.reihen.wert("atr", n=14)[t]
    if spanne is None:
        return None
    einstand = a.closes[t + 1]
    stop, ziel = einstand - faktor * spanne, einstand + 2 * faktor * spanne
    if stop < einstand * (1 - MAX_STOP):
        return None
    tag, kurs = len(a.closes) - 1, a.closes[-1]
    for d in range(t + 2, len(a.closes)):
        if a.bars[d].low <= stop:
            tag, kurs = d, min(stop, a.bars[d].open)
            break
        if a.bars[d].high >= ziel:
            tag, kurs = d, max(ziel, a.bars[d].open)
            break
    reibung = (a.fees.spread_bps + a.fees.slippage_bps) / 10_000
    stueck = 10_000 / einstand
    bezahlt, erhalten = einstand * (1 + reibung) + a.fees.commission(stueck, einstand) / stueck, kurs * (1 - reibung) - a.fees.commission(stueck, kurs) / stueck
    return (erhalten / bezahlt - 1) * 100, tag, ""


def trades(teile: list[w.Abschnitt], node, faktor: float | None) -> dict:
    punkte, netto, vergleich, signale = [], [], defaultdict(float), 0
    for a in teile:
        wahr, t, tage = rules.trifft_zu(node, a.reihen), a.start, 0
        while t < len(a.closes) - 1:
            neu = wahr[t] is True and wahr[t - 1] is not True
            signale += neu
            k = (a.kauf(t) if faktor is None else kauf_mit_spanne(a, t, faktor)) if neu else None
            if k is None:
                t += 1
                continue
            ergebnis, verkauft, _ = k
            dauer = verkauft - t - 1
            tage += dauer
            netto.append(ergebnis)
            punkte.append((w._quartal(a.bars[t].time), ((1 + ergebnis / 100) / (1 + a.schnitt.ohne(t - w.ABSTAND, verkauft + 1)) ** dauer - 1) * 100))
            t = max(verkauft, t + 1)
        for q, x in a.quartale.items():
            vergleich[q] += x * tage
    if not punkte:
        return {"signale": signale, "trades": 0}
    mittel, p = w.beleg(punkte, vergleich)
    mitte = sorted(q for q, _ in punkte)[len(punkte) // 2]
    haelfte = lambda ts: round(sum(ts) / len(ts), 2) if ts else None
    return {"erste_haelfte_pct": haelfte([x for q, x in punkte if q < mitte]), "zweite_haelfte_pct": haelfte([x for q, x in punkte if q >= mitte]), "ab": f"{mitte[0]} Q{mitte[1] + 1}",
            "signale": signale, "trades": len(punkte), "netto_pct": round(sum(netto) / len(netto), 2), "vorsprung_pct": round(mittel, 2), "zufall_p": p and round(p, 4)}


def main() -> None:
    kurse, fehlt = w.laden(Path(sys.argv[1]), dict.fromkeys([*DEFAULT_WATCHLIST, *STUDY_UNIVERSE]), fetch_long, sekunden=600)
    werkstatt = w.Werkstatt(kurse, MAX_STOP)
    teile, out = werkstatt.abschnitte(), {}
    for name, lage in LAGEN.items():
        node = rules.bedingung(lage)
        out[name] = {"danach": werkstatt.vermutung(node)["danach"], "trades": {s: trades(teile, node, f) for s, f in STOPS.items()}}
    text = json.dumps({"zeitraum": werkstatt.zeitraum(teile), "ohne_kurse": fehlt, "lagen": out}, ensure_ascii=False, indent=1)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text, encoding="utf-8")
    for name, r in out.items():
        beste = min(r["danach"], key=lambda z: z["zufall_p"] if z["zufall_p"] is not None else 1, default={})
        print(f"{name:52} {beste.get('faelle', 0):5} Fälle, nach {beste.get('tage')} Tagen {beste.get('vorsprung_pct')} % (p {beste.get('zufall_p')}) | "
              + " | ".join(f"{s}: {x.get('trades')} von {x['signale']}, {x.get('vorsprung_pct')} % (p {x.get('zufall_p')}, {x.get('erste_haelfte_pct')}/{x.get('zweite_haelfte_pct')})" for s, x in r["trades"].items()))


if __name__ == "__main__":
    main()
