"""Strategien in einem Satz ohne Fachwörter: „Kauft, wenn die Aktie in den letzten Tagen stark verloren hat.“

Der Satz sagt, worum es geht, nicht jede Schwelle. Die genauen Werte stehen daneben (explain.strategy_text). Kennt er eine Größe
nicht, gibt es keinen Satz: Lieber die genaue Regel zeigen als eine falsche Übersetzung.
"""

from __future__ import annotations

from collections.abc import Callable

from . import rules, testbetrieb
from .explain import strategy_text
from .strategies import RULE, StrategySpec

BLOCKS = {RULE, "sma_cross", "breakout", "rsi_reversion", "trend_rsi"}  # was as_rule in die Regelsprache übersetzt
UP = {">", ">=", "kreuzt_ueber"}
FLIP = {">": "<", "<": ">", ">=": "<=", "<=": ">=", "=": "=", "kreuzt_ueber": "kreuzt_unter", "kreuzt_unter": "kreuzt_ueber"}


class _Unknown(Exception):
    pass


def sentence(spec: StrategySpec | None) -> str | None:
    """„Kauft, wenn die Aktie …“, sonst None."""
    clauses = when(spec)
    return f"Kauft, wenn die Aktie {clauses}" if clauses else None


def condition(spec: StrategySpec | None) -> tuple[str, str]:
    """(„wenn die Aktie …“, die genaue Regel). Ohne Satz steht die genaue Regel vorn und dahinter nichts."""
    if spec is None:
        return "", ""
    exact, clauses = strategy_text(spec.family, spec.params)[0], when(spec)
    exact = exact.partition(": ")[2] or exact
    return (f"wenn die Aktie {clauses}", exact) if clauses else (exact, "")


def when(spec: StrategySpec | None) -> str | None:
    """Nur die Bedingung, mit der Aktie als Subjekt: „in den letzten Tagen stark verloren hat und …“."""
    if spec is None or spec.family not in BLOCKS:
        return None
    try:
        found = list(dict.fromkeys(_clauses(rules.from_compact(testbetrieb.as_rule(spec)).einstieg)))
    except (_Unknown, rules.RuleError):
        return None
    return f"{', '.join(found[:-1])} und {found[-1]}" if len(found) > 1 else found[0]


def _clauses(node) -> list[str]:
    if isinstance(node, rules.Gruppe):
        if node.art != "alle":
            raise _Unknown
        return [c for part in node.teile for c in _clauses(part)]
    left, op, right = node.links, node.op, node.rechts
    if not isinstance(left, rules.Wert):
        left, op, right = right, FLIP[op], left
    if not isinstance(left, rules.Wert) or op == "=" or any(isinstance(w, rules.Wert) and (w.vor or w.mal != 1) for w in (left, right)):
        raise _Unknown
    p, up, crosses = dict(left.params), op in UP, op.startswith("kreuzt")
    if isinstance(right, rules.Wert):
        if (left.groesse, right.groesse) not in PAIRS and (right.groesse, left.groesse) in PAIRS:
            left, right, p, up = right, left, dict(right.params), not up
        build = PAIRS.get((left.groesse, right.groesse))
        text = build(p, dict(right.params), up, crosses) if build else None
    else:
        build = VALUES.get(left.groesse)
        text = build(p, right, up, crosses) if build else None
    if not text:
        raise _Unknown
    return [text]


# Zeiträume. Kerzen sind hier immer Handelstage.

def _span(n: int, dative: bool = False) -> str:
    """„10 Tage“, „6 Wochen“, „5 Monate“, im Dativ „10 Tagen“."""
    count, unit = (n, "Tag") if n <= 10 else (round(n / 5), "Woche") if n <= 42 else (round(n / 21), "Monat")
    return f"{count} {unit}{'' if count == 1 else 'n' if unit == 'Woche' else 'e' + 'n' * dative}"


def _last(n: int) -> str:
    return f"der letzten {_span(n)}"


def _number(x: float) -> str:
    return f"{abs(x):g}".replace(".", ",")


# Vergleiche mit einer Zahl

def _strength(n: int) -> str:
    return "in den letzten zwei, drei Tagen" if n <= 3 else "in den letzten Tagen" if n <= 9 else "in den letzten Wochen"


def _rsi(p: dict, x: float, up: bool, crosses: bool) -> str:
    if crosses:
        if (x > 50) == up and x != 50:  # über 70 oder unter 30 kommt sie nicht aus der Gegenrichtung
            raise _Unknown
        return f"nach {'schwachen' if up else 'starken'} Tagen wieder {'zulegt' if up else 'nachgibt'}"
    far = min(x, 100 - x)
    if (x > 50 and not up) or (x < 50 and up):  # nur das Extrem ausgeschlossen
        raise _Unknown
    if far > 40:
        return f"{_strength(p['n'])} mehr {'gewonnen als verloren' if up else 'verloren als gewonnen'} hat"
    word = "fast nur" if far <= 10 else "stark" if far <= 20 else "deutlich"
    return f"{_strength(p['n'])} {word} {'gewonnen' if up else 'verloren'} hat"


def _stochastic(p: dict, x: float, up: bool, crosses: bool) -> str:
    if crosses or (x > 40 and not up) or (x < 60 and up):
        raise _Unknown
    return f"nahe am {'Höchststand' if up else 'Tiefststand'} {_last(p['n'])} steht"


def _change(p: dict, x: float, up: bool, crosses: bool) -> str:
    if crosses:
        raise _Unknown
    if x == 0:
        return f"in den letzten {_span(p['n'], True)} {'gestiegen' if up else 'gefallen'} ist"
    rose = x > 0
    return f"in den letzten {_span(p['n'], True)} {'mehr als' if rose == up else 'höchstens'} {_number(x)} % {'gestiegen' if rose else 'gefallen'} ist"


def _volume(p: dict, x: float, up: bool, crosses: bool) -> str:
    if crosses:
        raise _Unknown
    if x == 1:
        return f"{'mehr' if up else 'weniger'} gehandelt wird als sonst"
    if x < 1 or not up:
        raise _Unknown
    return f"mindestens {_number(x)}-mal so viel gehandelt wird wie sonst" if x >= 2 else f"um {round((x - 1) * 100)} % mehr gehandelt wird als sonst"


def _below_high(p: dict, x: float, up: bool, crosses: bool) -> str:
    if crosses or x >= 0:
        raise _Unknown
    return f"{'höchstens' if up else 'mindestens'} {_number(x)} % unter ihrem Hoch {_last(p['n'])} steht"


def _macd_value(p: dict, x: float, up: bool, crosses: bool) -> str:
    if x != 0 or p["linie"] == "signal":
        raise _Unknown
    if p["linie"] == "histogramm":
        return f"{'gerade ' if crosses else ''}an Schwung {'gewinnt' if up else 'verliert'}"
    return f"zuletzt {'höher' if up else 'tiefer'} stand als in den Wochen davor"


VALUES: dict[str, Callable] = {"rsi": _rsi, "stochastik": _stochastic, "veraenderung_pct": _change, "volumen_verhaeltnis": _volume,
                               "abstand_hoch_pct": _below_high, "macd": _macd_value}


# Vergleiche zweier Größen

def _close(price: dict) -> None:
    if price["feld"] != "close":
        raise _Unknown


def _average(price: dict, line: dict, up: bool, crosses: bool) -> str:
    _close(price)
    if crosses:
        return f"{'über' if up else 'unter'} ihren Durchschnitt {_last(line['n'])} {'steigt' if up else 'fällt'}"
    return f"{'über' if up else 'unter'} ihrem Durchschnitt {_last(line['n'])} steht"


def _averages(a: dict, b: dict, up: bool, crosses: bool) -> str:
    if a["n"] > b["n"]:
        a, b, up = b, a, not up
    if a["n"] == b["n"]:
        raise _Unknown
    return f"in den letzten {_span(a['n'], True)} {'wieder ' if crosses else ''}{'höher' if up else 'tiefer'} stand als im Schnitt {_last(b['n'])}"


def _band(price: dict, band: dict, up: bool, crosses: bool) -> str:
    _close(price)
    if band["linie"] == "mitte":
        return _average(price, band, up, crosses)
    if crosses or (band["linie"] == "oben") != up:
        raise _Unknown
    return f"ungewöhnlich weit {'über' if up else 'unter'} ihrem Durchschnitt {_last(band['n'])} steht"


def _record(price: dict, extreme: dict, up: bool, high: bool) -> str:
    _close(price)
    if up != high:
        raise _Unknown
    return f"so {'hoch' if high else 'tief'} steht wie seit {_span(extreme['n'], True)} nicht"


def _swing(price: dict, fib: dict, up: bool, crosses: bool) -> str:
    _close(price)
    if not up:
        raise _Unknown
    upper = round(100 * (fib["x"] if fib["richtung"] == "vom_hoch" else 1 - fib["x"]))
    part = "obere Hälfte" if upper == 50 else f"oberen {upper} %"
    if crosses:
        return f"wieder in die {part} ihrer Kursspanne {_last(fib['n'])} steigt"
    return f"in {'der oberen Hälfte' if upper == 50 else f'den oberen {upper} %'} ihrer Kursspanne {_last(fib['n'])} steht"


def _momentum(a: dict, b: dict, up: bool, crosses: bool) -> str:
    if (a["linie"], b["linie"]) == ("signal", "linie"):
        up = not up
    elif (a["linie"], b["linie"]) != ("linie", "signal"):
        raise _Unknown
    return f"{'gerade ' if crosses else ''}an Schwung {'gewinnt' if up else 'verliert'}"


def _ichimoku(a: dict, b: dict, up: bool, crosses: bool) -> str:
    if (a["linie"], b["linie"]) == ("kijun", "tenkan"):
        up = not up
    elif (a["linie"], b["linie"]) != ("tenkan", "kijun"):
        raise _Unknown
    way = "oben" if up else "unten"
    return f"nach {way} dreht" if crosses else f"sich zuletzt nach {way} bewegt hat"


def _cloud(price: dict, line: dict, up: bool, crosses: bool) -> str:
    _close(price)
    if crosses or not line["linie"].startswith("senkou"):
        raise _Unknown
    return f"{'über' if up else 'unter'} ihrem mittleren Kurs vor einigen Wochen steht"


def _day(a: dict, b: dict, up: bool, crosses: bool) -> str:
    if (a["feld"], b["feld"]) == ("open", "close"):
        up = not up
    elif (a["feld"], b["feld"]) != ("close", "open"):
        raise _Unknown
    return f"an diesem Tag {'gestiegen' if up else 'gefallen'} ist"


PAIRS: dict[tuple[str, str], Callable] = {
    ("kurs", "sma"): _average, ("kurs", "ema"): _average, ("sma", "sma"): _averages, ("ema", "ema"): _averages,
    ("kurs", "bollinger"): _band, ("kurs", "hoch"): lambda a, b, up, _: _record(a, b, up, True), ("kurs", "tief"): lambda a, b, up, _: _record(a, b, up, False),
    ("kurs", "fibonacci"): _swing, ("macd", "macd"): _momentum, ("ichimoku", "ichimoku"): _ichimoku, ("kurs", "ichimoku"): _cloud, ("kurs", "kurs"): _day}
