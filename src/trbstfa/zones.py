"""Chartanalyse ohne Oberfläche: Swings, Widerstände, Fibonacci, Trendkanal, Volumen, Gefahrenzonen, RSI.

analyse(bars) liefert ein dict, das Chart, Terminal und Sprachmodell gemeinsam verwenden. So sehen alle
dieselben Werte. Jedes Element hat eine feste id und unter "why" einen Satz, warum es eingezeichnet ist.

Alle Maße hängen an der üblichen Schwankung (ATR, mittlere Spanne der letzten 14 Kerzen), nicht an festen
Prozentwerten: So passen dieselben Regeln auf ruhige und wilde Aktien und auf jeden Zeitrahmen.

Die Analyse beschreibt den bisherigen Verlauf. Der letzte Swing ist immer vorläufig ("confirmed": False),
und Swings werden erst einige Kerzen später bestätigt. Für Backtests ist sie deshalb nicht geeignet.
"""

from __future__ import annotations

import math

from . import channels
from .models import Bar
from .strategies import _rsi, _sma

FIB_LEVELS = (0.0, 0.236, 0.382, 0.5, 0.618, 0.786, 1.0)
SMALL, MEDIUM, LARGE = 2.5, 6.0, 14.0  # Umkehr ab so vielen ATR zählt als Swing (kleine, mittlere, große Welle)
MIN_LEG = {"klein": 3.0, "mittel": 5.0, "gross": 10.0}  # Mindestgröße der Fibonacci-Welle in ATR
WAVE_NAME = {"klein": "Kleine", "mittel": "Mittlere", "gross": "Große"}
PROFILE_BINS = 48
STANDARD_RSI = {"period": 14, "low": 30.0, "high": 70.0}


def de(value: float, digits: int = 2) -> str:
    """Zahl in deutscher Schreibweise: 1.234,56"""
    return f"{value:,.{digits}f}".replace(",", "\0").replace(".", ",").replace("\0", ".")


def _r(value: float | None, digits: int = 4):
    return None if value is None or not math.isfinite(value) else round(value, digits)


def atr_series(bars: list[Bar], n: int = 14) -> list[float]:
    """Mittlere wahre Spanne je Kerze. Am Anfang über die bis dahin vorhandenen Kerzen."""
    out, window = [], []
    for i, b in enumerate(bars):
        prev = bars[i - 1].close if i else b.open
        window.append(max(b.high - b.low, abs(b.high - prev), abs(b.low - prev)))
        if len(window) > n:
            window.pop(0)
        out.append(sum(window) / len(window))
    return out


def swings(bars: list[Bar], atr: list[float], factor: float) -> list[dict]:
    """Hoch- und Tiefpunkte: Ein Punkt zählt, sobald der Kurs sich danach um factor x ATR entfernt hat."""
    if len(bars) < 3:
        return []
    hi = lo = 0
    direction, out = 0, []

    def add(i: int, kind: str, confirmed: bool = True):
        out.append({"i": i, "kind": kind, "price": bars[i].high if kind == "hoch" else bars[i].low,
                    "confirmed": confirmed})

    for i in range(1, len(bars)):
        need = factor * atr[i]
        if bars[i].high > bars[hi].high:
            hi = i
        if bars[i].low < bars[lo].low:
            lo = i
        if direction >= 0 and hi < i and bars[hi].high - bars[i].low >= need:
            add(hi, "hoch")
            direction, lo, hi = -1, i, i
        elif direction <= 0 and lo < i and bars[i].high - bars[lo].low >= need:
            add(lo, "tief")
            direction, hi, lo = 1, i, i
        elif direction > 0:
            lo = i
        elif direction < 0:
            hi = i
    if direction > 0:
        add(max(range(out[-1]["i"], len(bars)), key=lambda k: bars[k].high), "hoch", False)
    elif direction < 0:
        add(min(range(out[-1]["i"], len(bars)), key=lambda k: bars[k].low), "tief", False)
    if len(out) > 1 and out[-1]["i"] == out[-2]["i"]:
        out.pop()
    last: dict[str, float] = {}
    for s in out:
        before = last.get(s["kind"])
        if before is not None:
            s["label"] = {("hoch", True): "HH", ("hoch", False): "LH", ("tief", True): "HL", ("tief", False): "LL"}[
                (s["kind"], s["price"] > before)]
        last[s["kind"]] = s["price"]
    return out


LABEL_TEXT = {"HH": "höheres Hoch", "LH": "tieferes Hoch", "HL": "höheres Tief", "LL": "tieferes Tief"}


def structure_text(points: list[dict]) -> str:
    labels = [s["label"] for s in points if s.get("label")][-4:]
    if len(labels) < 2:
        return "Noch zu wenige Swings für eine Aussage zur Struktur."
    up, down = sum(x in ("HH", "HL") for x in labels), sum(x in ("LH", "LL") for x in labels)
    seen = ", ".join(LABEL_TEXT[x] for x in labels)
    if up >= 3:
        return f"Aufwärtsstruktur: {seen}."
    if down >= 3:
        return f"Abwärtsstruktur: {seen}."
    return f"Keine klare Richtung: {seen}."


def levels(bars: list[Bar], points: list[dict], atr: float, keep: int = 3) -> list[dict]:
    """Widerstände und Unterstützungen: Kursbereiche, an denen der Kurs mehrmals gedreht hat."""
    n, price = len(bars), bars[-1].close
    avg_vol = sum(b.volume for b in bars) / n if n else 0
    turns = sorted((s for s in points if s["confirmed"]), key=lambda s: s["price"])
    clusters: list[list[dict]] = []
    for s in turns:
        if clusters and s["price"] - clusters[-1][0]["price"] <= 0.8 * atr:
            clusters[-1].append(s)
        else:
            clusters.append([s])
    found = []
    for c in clusters:
        lo, hi = c[0]["price"], c[-1]["price"]
        pad = max(0.0, 0.25 * atr - (hi - lo)) / 2
        score = 0.0
        for s in c:
            vol = min(bars[s["i"]].volume / avg_vol, 3.0) if avg_vol else 1.0
            score += (0.4 + 0.6 * math.exp(-(n - 1 - s["i"]) / 120)) * (0.7 + 0.3 * vol)
        both = len({s["kind"] for s in c}) == 2
        found.append({"low": lo - pad, "high": hi + pad, "mid": sum(s["price"] for s in c) / len(c),
                      "touches": len(c), "first": min(s["i"] for s in c), "last": max(s["i"] for s in c),
                      "score": score * (1.25 if both else 1.0), "both": both, "turns": sorted(s["i"] for s in c)})
    out = []
    for kind, side in (("widerstand", [x for x in found if x["mid"] >= price]),
                       ("unterstuetzung", [x for x in found if x["mid"] < price])):
        # Mehrfach bestätigte zuerst; ein einzelner Wendepunkt zählt nur, wenn sonst nichts da ist
        multi = [x for x in side if x["touches"] >= 2]
        near = sorted(multi, key=lambda x: abs(x["mid"] - price))[:keep + 2]
        chosen = sorted(near, key=lambda x: -x["score"] / (1 + abs(x["mid"] - price) / (10 * atr)))[:keep]
        extreme = (max if kind == "widerstand" else min)(side, key=lambda x: x["mid"], default=None)
        if extreme and extreme not in chosen and len(chosen) < keep:
            chosen.append(extreme)
        chosen.sort(key=lambda x: abs(x["mid"] - price))
        for rank, x in enumerate(chosen, 1):
            name = "Widerstand" if kind == "widerstand" else "Unterstützung"
            span = de(x["low"]) if x["high"] - x["low"] < 0.005 else f"{de(x['low'])}–{de(x['high'])}"
            why = (f"Der Kurs hat zwischen {span} {x['touches']}-mal gedreht."
                   if x["touches"] > 1 else f"{'Höchster' if kind == 'widerstand' else 'Tiefster'} Wendepunkt im Ausschnitt bei {de(x['mid'])}.")
            if x["both"]:
                why += " Der Bereich war schon Widerstand und Unterstützung, das macht ihn bedeutender."
            if x["low"] <= price <= x["high"]:
                why += " Der Kurs steht gerade in diesem Bereich."
            out.append({"id": f"{kind}-{rank}", "kind": kind, "name": f"{name} {rank}",
                        "low": _r(x["low"]), "high": _r(x["high"]), "mid": _r(x["mid"]), "touches": x["touches"],
                        "first": x["first"], "last": x["last"], "turns": x["turns"], "both": x["both"],
                        "score": _r(x["score"], 2),
                        "distance_pct": _r((x["mid"] / price - 1) * 100, 2), "why": why})
    return out


def _leg(points: list[dict], bars: list[Bar], atr: float, min_size: float) -> dict | None:
    """Welle, an der Fibonacci gerade etwas aussagt: eines der letzten beiden Beine, groß genug und noch gültig.

    Vorrang hat das Bein, das der Kurs zu 23,6 bis 78,6 % zurückgenommen hat, sonst das jüngste."""
    price, found = bars[-1].close, []
    for k in (len(points) - 1, len(points) - 2):
        if k < 1:
            continue
        a, b = points[k - 1], points[k]
        size = abs(b["price"] - a["price"])
        if size < min_size * atr:
            continue
        back = (b["price"] - price) / (b["price"] - a["price"])
        if -0.02 <= back <= 1.0:
            found.append({"a": a, "b": b, "size_atr": size / atr, "retraced": back})
    return next((x for x in found if 0.236 <= x["retraced"] <= 0.786), found[0] if found else None)


def fibonacci(bars: list[Bar], points: dict[str, list[dict]], atr: float) -> dict:
    """Fibonacci in der kleinen, mittleren und großen Welle, dazu die Auswahl mit Begründung.

    Gewählt wird die kleinste Welle, die gerade interessant ist: Der Kurs hat 23,6 bis 78,6 % von ihr
    zurückgenommen. Ist das bei keiner so, gilt die größte."""
    waves: dict[str, dict] = {}
    seen = set()
    for name in ("klein", "mittel", "gross"):
        leg = _leg(points[name], bars, atr, MIN_LEG[name])
        if not leg or (leg["a"]["i"], leg["b"]["i"]) in seen:
            continue
        seen.add((leg["a"]["i"], leg["b"]["i"]))
        a, b = leg["a"]["price"], leg["b"]["price"]
        zone = sorted(b - (b - a) * f for f in (0.5, 0.618))
        waves[name] = {
            "id": f"fibonacci-{name}", "from": {"i": leg["a"]["i"], "price": _r(a)}, "to": {"i": leg["b"]["i"], "price": _r(b)},
            "up": b > a, "size_atr": _r(leg["size_atr"], 1), "size_pct": _r((b / a - 1) * 100, 1),
            "retraced": _r(leg["retraced"], 3),
            "levels": [{"f": f, "price": _r(b - (b - a) * f)} for f in FIB_LEVELS],
            "zone": {"id": f"retracement-{name}", "low": _r(zone[0]), "high": _r(zone[1])},
        }
    if not waves:
        return {"waves": {}, "chosen": None, "why": "Keine Welle ist groß genug für ein sinnvolles Fibonacci."}
    hot = [n for n, w in waves.items() if 0.236 <= w["retraced"] <= 0.786]
    chosen = hot[0] if hot else list(waves)[-1]
    w = waves[chosen]
    sign = "+" if w["size_pct"] > 0 else "−"
    why = (f"{WAVE_NAME[chosen]} Welle gewählt: {'Anstieg' if w['up'] else 'Rückgang'} von {de(w['from']['price'])} auf "
           f"{de(w['to']['price'])} ({sign}{de(abs(w['size_pct']), 1)} %). ")
    back = de(max(w["retraced"], 0) * 100, 0)
    if hot:
        why += f"Der Kurs hat davon {back} % zurückgenommen und steht damit in dem Bereich, in dem Rücksetzer oft enden."
        smaller = [WAVE_NAME[n].lower() for n in waves if list(waves).index(n) < list(waves).index(chosen)]
        if smaller:
            one = len(smaller) == 1
            why += (f" Die {' und die '.join(smaller)} Welle {'ist' if one else 'sind'} gerade nicht interessant, weil der Kurs "
                    f"nahe am Anfang oder Ende {'dieser Welle' if one else 'dieser Wellen'} steht.")
    else:
        why += f"Bisher sind {back} % davon zurückgenommen, die Marken darunter sind also noch offen."
    return {"waves": waves, "chosen": chosen, "why": why}


CHANNEL_WORD = {"aufwaerts": "Aufwärtskanal", "abwaerts": "Abwärtskanal"}
CHANNEL_SIZE = ("klein", "mittel", "gross")
BROKEN_FOR = 90  # so viele Kerzen lang bleibt ein gebrochener Kanal sichtbar


def trend_channels(bars: list[Bar], offset: int, atr: float) -> dict:
    """Trendkanäle für die Anzeige: alle laufenden, je Größe ohne laufenden der zuletzt gebrochene, dazu erwartete Kontakte.

    Gerechnet wird in channels.py mit allen Kerzen, damit große Kanäle nicht am Rand des Ausschnitts abreißen. Positionen beziehen
    sich auf den Ausschnitt und dürfen vor ihm liegen (negativ). Der größte laufende Kanal ist der Hauptkanal."""
    n, found = len(bars), channels.analyse(bars)
    day = lambda i: f"{bars[i].time:%d.%m.}"
    price, items = bars[-1].close, []
    for size in CHANNEL_SIZE:
        rows = [c for c in found["kanaele"] if c["groesse"] == size]
        if rows and (rows[-1]["ende"] is None or (rows[-1]["grund"] != "veraltet" and n - 1 - rows[-1]["ende"] <= BROKEN_FOR)):
            items.append(rows[-1])
    running = [c for c in items if c["ende"] is None]
    out = []
    for c in items:
        main, word, end = bool(running) and c is running[-1], CHANNEL_WORD[c["richtung"]], c["ende"]
        low, high = c["unten"][1], c["oben"][1]
        row = {"id": f"kanal-{c['groesse']}", "size": c["groesse"], "direction": c["richtung"], "running": end is None, "main": main,
               "from": c["beginn"] - offset, "to": c["bis"] - offset, "known": c["bekannt_ab"] - offset, "broken": c["grund"] or None,
               "lower": [_r(x) for x in c["unten"]], "upper": [_r(x) for x in c["oben"]], "middle": [_r((x + y) / 2) for x, y in zip(c["unten"], c["oben"])],
               "touches": [len(c["beruehrt_oben"]), len(c["beruehrt_unten"])]}
        touched = f"untere Linie {row['touches'][1]}-mal, obere Linie {row['touches'][0]}-mal berührt"
        if end is None:
            pos = (price - low) / (high - low)
            where = "über der oberen Linie" if pos > 1 else "unter der unteren Linie" if pos < 0 else \
                "im oberen Drittel" if pos > 0.67 else "im unteren Drittel" if pos < 0.33 else "in der Mitte"
            row |= {"name": ("Hauptkanal aufwärts" if c["richtung"] == "aufwaerts" else "Hauptkanal abwärts") if main and len(running) > 1 else
                    word if main else f"Innerer {word}", "position": _r(pos, 2), "break_low": _r(low - channels.BREAK * atr), "break_high": _r(high + channels.BREAK * atr)}
            row["why"] = (f"{word} seit {day(c['beginn'])}, {touched}. Der Kurs steht {where}. Gebrochen ist der Kanal mit einem Schluss "
                          f"unter {de(row['break_low'])} oder über {de(row['break_high'])}.")
        else:
            row["name"] = f"Gebrochener {word}"
            row["why"] = (f"{word} seit {day(c['beginn'])}, {touched}. Am {day(end)} gebrochen: Der Schluss lag mit {de(bars[end].close)} "
                          + (f"unter der unteren Linie bei {de(low)}." if c["grund"] == "unten" else f"über der oberen Linie bei {de(high)}.")
                          + " Ein neuer Kanal entsteht, sobald drei neue Wendepunkte zusammenpassen.")
        out.append(row)
    names = {row["size"]: row["name"] for row in out}
    contacts = []
    for k in found["kontakte"]:
        ahead = k["kerze"] - (n - 1)
        contacts.append({"id": f"kontakt-{k['klein']}", "small": f"kanal-{k['klein']}", "big": f"kanal-{k['gross']}", "i": round(k["kerze"] - offset, 1),
                         "ahead": round(ahead), "price": _r(k["kurs"]), "line": k["linie"],
                         "why": f"Laufen beide so weiter, trifft der Kanal „{names[k['klein']]}“ in etwa {max(1, round(ahead))} Kerzen bei {de(k['kurs'])} auf die "
                                f"{'untere' if k['linie'] == 'unten' else 'obere'} Linie von „{names[k['gross']]}“. Das ist eine Verlängerung der Linien, keine Vorhersage des Kurses."})
    return {"items": out, "contacts": contacts}


def main_channel(found: dict) -> dict:
    """Der maßgebliche Kanal in einem Feld, mit der Begründung aller: für Terminal und Werkzeuge der KI."""
    items = found["items"]
    if not items:
        return {"found": False, "why": "Zurzeit kein Trendkanal: Die letzten Wendepunkte passen nicht in zwei parallele Linien."}
    best = next((c for c in items if c["main"]), items[-1])
    rest = [c["why"] for c in items if c is not best] + [k["why"] for k in found["contacts"]]
    return {**best, "found": True, "why": " ".join([best["why"], *rest])}


def volume_profile(bars: list[Bar], atr: float, window: int = 250) -> dict:
    """Wie viel wurde bei welchem Kurs gehandelt? Jede Kerze verteilt ihr Volumen gleichmäßig auf ihre Spanne."""
    part = bars[-window:]
    lo, hi, total = min(b.low for b in part), max(b.high for b in part), sum(b.volume for b in part)
    if not total or hi <= lo:
        return {"found": False, "why": "Keine Volumendaten vorhanden.", "nodes": [], "bins": []}
    step = (hi - lo) / PROFILE_BINS
    bins = [0.0] * PROFILE_BINS
    for b in part:
        a, z = int(min((b.low - lo) / step, PROFILE_BINS - 1)), int(min((b.high - lo) / step, PROFILE_BINS - 1))
        for k in range(a, z + 1):
            bins[k] += b.volume / (z - a + 1)
    peak = max(range(PROFILE_BINS), key=bins.__getitem__)
    a = z = peak
    inside = bins[peak]
    while inside < 0.7 * total and (a > 0 or z < PROFILE_BINS - 1):  # 70 % des Volumens rund um die Spitze
        below, above = bins[a - 1] if a > 0 else -1.0, bins[z + 1] if z < PROFILE_BINS - 1 else -1.0
        if above >= below:
            z, inside = z + 1, inside + above
        else:
            a, inside = a - 1, inside + below
    smooth = [sum(bins[max(0, k - 1):k + 2]) / len(bins[max(0, k - 1):k + 2]) for k in range(PROFILE_BINS)]
    peaks = [k for k in range(PROFILE_BINS) if smooth[k] == max(smooth[max(0, k - 4):k + 5]) and smooth[k] >= 0.55 * max(smooth)]
    peaks = sorted(sorted(peaks, key=lambda k: -smooth[k])[:3])
    nodes, taken = [], set()
    for k in sorted(peaks, key=lambda k: -smooth[k]):
        if k in taken:
            continue
        x = y = k
        while x > 0 and x - 1 not in taken and smooth[x - 1] >= 0.8 * smooth[k]:
            x -= 1
        while y < PROFILE_BINS - 1 and y + 1 not in taken and smooth[y + 1] >= 0.8 * smooth[k]:
            y += 1
        taken.update(range(x - 1, y + 2))
        low, high, share = lo + x * step, lo + (y + 1) * step, sum(bins[x:y + 1]) / total * 100
        nodes.append({"id": f"volumen-{len(nodes) + 1}", "low": _r(low), "high": _r(high), "share_pct": _r(share, 1),
                      "why": f"Zwischen {de(low)} und {de(high)} liefen {de(share, 0)} % des Volumens der letzten {len(part)} Kerzen. "
                             "Hier halten viele Marktteilnehmer Positionen, der Kurs bremst dort oft ab."})
    top = max(bins)
    return {"found": True, "low": _r(lo), "step": _r(step, 6), "bins": [_r(v / top, 3) for v in bins], "window": len(part),
            "poc": _r(lo + (peak + 0.5) * step), "value_area": [_r(lo + a * step), _r(lo + (z + 1) * step)], "nodes": nodes,
            "why": f"Am meisten gehandelt wurde um {de(lo + (peak + 0.5) * step)}. 70 % des Volumens lagen zwischen "
                   f"{de(lo + a * step)} und {de(lo + (z + 1) * step)}."}


def volume_spikes(bars: list[Bar], factor: float = 2.0) -> list[dict]:
    out = []
    for i in range(20, len(bars)):
        avg = sum(b.volume for b in bars[i - 20:i]) / 20
        if avg and bars[i].volume >= factor * avg:
            out.append({"i": i, "factor": _r(bars[i].volume / avg, 1), "up": bars[i].close >= bars[i].open})
    return out


def gaps(bars: list[Bar], atr: list[float], lookback: int = 120) -> list[dict]:
    """Kurslücken, die seither nicht geschlossen wurden (nur auf Tageskerzen sinnvoll)."""
    out = []
    for i in range(max(1, len(bars) - lookback), len(bars)):
        a, b = bars[i - 1], bars[i]
        rest = bars[i + 1:]
        if b.low > a.high:
            low, high, up = a.high, min([b.low] + [x.low for x in rest]), True
        elif b.high < a.low:
            low, high, up = max([b.high] + [x.high for x in rest]), a.low, False
        else:
            continue
        if high - low >= 0.4 * atr[i]:
            out.append({"i": i, "low": low, "high": high, "up": up})
    return out


def rsi_block(bars: list[Bar], small: list[dict], setting: dict | None = None) -> dict:
    """RSI in der Einstellung der Strategie, dazu der Standard (14, 30/70) als Vergleich und auffällige Punkte."""
    s = {**STANDARD_RSI, **(setting or {})}
    closes = [b.close for b in bars]
    own = _rsi(closes, s["period"])
    std = own if s["period"] == 14 else _rsi(closes, 14)
    custom = (s["period"], s["low"], s["high"]) != (14, 30.0, 70.0)
    points = []
    for i in range(1, len(bars)):
        a, b = own[i - 1], own[i]
        if a is None or b is None:
            continue
        if b < s["low"] <= a:
            points.append({"i": i, "kind": "ueberverkauft", "value": _r(b, 1), "price": _r(closes[i]),
                           "text": f"RSI {s['period']} fällt unter {s['low']:g} (überverkauft)"})
        elif b > s["high"] >= a:
            points.append({"i": i, "kind": "ueberkauft", "value": _r(b, 1), "price": _r(closes[i]),
                           "text": f"RSI {s['period']} steigt über {s['high']:g}"})
    for kind in ("hoch", "tief"):  # Divergenz: Kurs und RSI (14) laufen auseinander
        same = [p for p in small if p["kind"] == kind and std[p["i"]] is not None]
        for p, q in zip(same, same[1:]):
            r0, r1 = std[p["i"]], std[q["i"]]
            if kind == "hoch" and q["price"] > p["price"] and r1 < r0 - 3 and r0 > 55:
                points.append({"i": q["i"], "from": p["i"], "kind": "divergenz_oben", "value": _r(r1, 1), "price": _r(q["price"]),
                               "text": "Kurs macht ein höheres Hoch, der RSI 14 nicht: Der Anstieg verliert Kraft (bärische Divergenz)"})
            if kind == "tief" and q["price"] < p["price"] and r1 > r0 + 3 and r0 < 45:
                points.append({"i": q["i"], "from": p["i"], "kind": "divergenz_unten", "value": _r(r1, 1), "price": _r(q["price"]),
                               "text": "Kurs macht ein tieferes Tief, der RSI 14 nicht: Der Rückgang verliert Kraft (bullische Divergenz)"})
    return {"id": "rsi", "period": s["period"], "low": s["low"], "high": s["high"], "custom": custom,
            "values": [_r(v, 1) for v in own], "standard": [_r(v, 1) for v in std] if custom else None,
            "now": _r(own[-1], 1), "now14": _r(std[-1], 1), "points": sorted(points, key=lambda p: p["i"])}


def elliott(points: list[dict]) -> dict:
    """Deutung der letzten Wellen nach den drei Grundregeln von Elliott. Eine Zählung ist nie eindeutig."""
    note = "Das ist eine Deutung, keine Messung. Andere Zählungen sind möglich."
    for count in (6, 5):
        for end in (len(points), len(points) - 1):
            p = points[max(0, end - count):end]
            if len(p) < count:
                continue
            sign = 1 if p[1]["price"] > p[0]["price"] else -1
            v = [sign * x["price"] for x in p]
            w1, w3 = v[1] - v[0], v[3] - v[2]
            ok = v[2] > v[0] and v[3] > v[1] and v[4] > v[1]  # 2 nicht unter Start, 3 über 1, 4 nicht in 1
            if count == 6:
                w5 = v[5] - v[4]
                ok = ok and v[5] > v[3] and w3 >= min(w1, w5)  # 3 ist nie die kürzeste
            if ok:
                names = ["0", "1", "2", "3", "4", "5"][:count]
                state = "vollständig (1 bis 5)" if count == 6 else "bis Welle 4 gelaufen, Welle 5 offen"
                return {"found": True, "id": "elliott", "labels": [{"i": x["i"], "price": x["price"], "kind": x["kind"], "label": m}
                                                                    for x, m in zip(p, names)],
                        "why": f"Mögliche Elliott-Zählung, {'aufwärts' if sign > 0 else 'abwärts'}, {state}. "
                               f"Die drei Grundregeln sind erfüllt. {note}"}
    return {"found": False, "labels": [], "why": "Keine Elliott-Zählung: Die letzten Swings erfüllen die drei Grundregeln nicht."}


def _danger(bars, lv, channel, gap_list, rsi, atr) -> list[dict]:
    price, out = bars[-1].close, []
    supports = sorted((x for x in lv if x["kind"] == "unterstuetzung"), key=lambda x: -x["mid"])
    floor = min(b.low for b in bars)
    if supports:
        first = supports[0]
        below = supports[1]["high"] if len(supports) > 1 else floor
        if first["low"] - below >= 1.5 * atr:
            what = "die nächste Unterstützung" if len(supports) > 1 else "das Tief des Ausschnitts"
            out.append({"id": "gefahr-luftloch", "name": "Luftloch", "low": _r(below), "high": first["low"],
                        "why": f"Fällt der Kurs unter {de(first['low'])}, kommt {what} erst bei {de(below)}. "
                               f"Das wären {de((1 - below / price) * 100, 1)} % unter dem aktuellen Kurs."})
    for g in sorted((g for g in gap_list if g["high"] < price), key=lambda g: -g["high"])[:1]:
        out.append({"id": "gefahr-luecke", "name": "Offene Kurslücke", "low": _r(g["low"]), "high": _r(g["high"]), "from": g["i"],
                    "why": f"Zwischen {de(g['low'])} und {de(g['high'])} wurde nicht gehandelt. Solche Lücken werden oft später geschlossen."})
    above = [x for x in lv if x["kind"] == "widerstand" and x["low"] - price <= atr and x["touches"] >= 3]
    if above:
        x = above[0]
        out.append({"id": "gefahr-abprall", "name": "Abprallgefahr", "low": x["low"], "high": x["high"],
                    "why": f"Der Kurs steht dicht unter einem Widerstand, an dem er {x['touches']}-mal gedreht hat. Käufe direkt darunter "
                           "haben wenig Platz nach oben" + (", und der RSI 14 ist mit " + de(rsi["now14"], 0) + " schon hoch." if (rsi["now14"] or 0) > 65 else ".")})
    return out


def _signals(bars: list[Bar]) -> list[dict]:
    """Weitere Indikatorpunkte: Kreuzungen der Durchschnitte 50/200 und neue Jahreshochs/-tiefs."""
    closes = [b.close for b in bars]
    f, s, out = _sma(closes, 50), _sma(closes, 200), []
    for i in range(1, len(bars)):
        if None not in (s[i - 1], s[i]):
            if f[i] > s[i] and f[i - 1] <= s[i - 1]:
                out.append({"i": i, "kind": "golden_cross", "price": _r(s[i]), "text": "50er-Durchschnitt kreuzt den 200er nach oben (Golden Cross)"})
            elif f[i] < s[i] and f[i - 1] >= s[i - 1]:
                out.append({"i": i, "kind": "death_cross", "price": _r(s[i]), "text": "50er-Durchschnitt kreuzt den 200er nach unten (Death Cross)"})
    return out


def analyse(bars: list[Bar], rsi_setting: dict | None = None, timeframe: str = "1d", visible: int = 400) -> dict:
    """Alle Einzeichnungen für die letzten `visible` Kerzen.

    bars: Kerzen, älteste zuerst; mehr als `visible` helfen den langen Durchschnitten beim Einschwingen.
    rsi_setting: {"period", "low", "high"} der aktiven Strategie, sonst Standard 14/30/70.
    Alle Felder "i", "from", "to", "first", "last" sind Positionen in den letzten `visible` Kerzen (offset im Ergebnis)."""
    if len(bars) < 10:
        return {"ok": False, "why": "Zu wenige Kerzen für eine Analyse."}
    offset = max(0, len(bars) - visible)
    rsi_all = rsi_block(bars, [], rsi_setting)
    signals = [{**s, "i": s["i"] - offset} for s in _signals(bars) if s["i"] >= offset]
    part = bars[offset:]
    atr = atr_series(bars)[offset:]
    now = atr[-1]
    fine = SMALL if len(part) >= 60 else 1.5  # junge Aktien: feiner messen, sonst gibt es kaum Swings
    small, medium, large = swings(part, atr, fine), swings(part, atr, MEDIUM), swings(part, atr, LARGE)
    lv = levels(part, small, now)
    found = trend_channels(bars, offset, now)
    channel = main_channel(found)
    rsi = rsi_block(part, small, rsi_setting)
    rsi["values"] = rsi_all["values"][offset:]  # mit voller Vorgeschichte gerechnet, wie in der Strategie
    rsi["standard"] = rsi_all["standard"][offset:] if rsi_all["standard"] else None
    rsi["now"], rsi["now14"] = rsi_all["now"], rsi_all["now14"]
    rsi["points"] = sorted([{**p, "i": p["i"] - offset} for p in rsi_all["points"] if p["i"] >= offset]
                           + [p for p in rsi["points"] if p["kind"].startswith("divergenz")], key=lambda p: p["i"])
    gap_list = gaps(part, atr) if timeframe == "1d" else []
    fib = fibonacci(part, {"klein": small, "mittel": medium, "gross": large}, now)
    volume = volume_profile(part, now)
    for x in lv:  # Zusammentreffen mehrerer Gründe macht einen Bereich wichtiger
        extra = [f"Fibonacci {de(l['f'] * 100, 1)} %" for name, w in fib["waves"].items() if name == fib["chosen"]
                 for l in w["levels"] if 0 < l["f"] < 1 and x["low"] - 0.3 * now <= l["price"] <= x["high"] + 0.3 * now]
        extra += ["hohes Volumen" for node in volume["nodes"][:3] if node["low"] <= x["mid"] <= node["high"]][:1]
        x["confluence"] = extra
        if extra:
            x["why"] += " Dazu trifft hier zusammen: " + ", ".join(extra) + "."
    return {"ok": True, "timeframe": timeframe, "offset": offset, "count": len(part), "price": _r(part[-1].close), "atr": _r(now),
            "swings": small, "waves": medium, "structure": structure_text(small), "levels": lv, "fibonacci": fib,
            "channel": channel, "channels": found["items"], "contacts": found["contacts"], "volume": volume, "spikes": volume_spikes(part, 2.0 if timeframe == "1d" else 3.0), "danger": _danger(part, lv, channel, gap_list, rsi, now),
            "rsi": rsi, "signals": signals, "elliott": elliott(medium if len(medium) >= 5 else small)}
