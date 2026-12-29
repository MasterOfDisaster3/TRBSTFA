"""Testbetrieb: Solange keine Strategie bewährt ist, probiert der Bot im Paper-Trading verschiedenste Versuche aus.

Ein Versuch ist eine Strategie für eine Marktlage. Vier Quellen:
- geschaerft: eine vorhandene Strategie, enger gefasst durch eine Zusatzbedingung oder einen anderen Wert. Wer vorn liegt,
  wird nicht bevorzugt: Das bringt nachweislich nichts (forschung/testbetrieb).
- neu: frei zusammengesetzt aus den Größen der Regelsprache (rules.py)
- modell und denker: Ideen des Sprachmodells und des Denkers

Alle laufen jeden Tag auf dem Papier auf jeder überwachten Aktie mit, gemessen am Markt in denselben Tagen (lernen.py). Kauft der Bot, nimmt
er den Versuch, mit dem er am seltensten gekauft hat. Grundregel 2:1, Positionsgröße, Cash-Reserve und Verlustgrenze gelten wie sonst.
Hinein kommt nur, was in den Jahren vor 2024 bei höchstens einem Viertel auch Glück gewesen sein kann (glueck.py).
Schwache Versuche fallen heraus, dafür kommen andere nach. Ein Versuch, der gut liegt, ist noch lange nicht bewiesen: Unter Hunderten
sieht immer einer gut aus. „Bewährt“ wird er erst nach den strengen Regeln in lernen.py.
"""

from __future__ import annotations

import json
import random
from collections import Counter
from pathlib import Path

from . import rules
from .lernen import MIN_TRADES as ENOUGH
from .lernen import REFUTED_T, needed_t, pct, shadow_trades, spec_title, summary, verdict
from .levels import LOOKBACK, LOW_DAYS, Planner, plan_trade
from .models import Bar
from .regime import REGIMES, classify
from .strategies import MAX_SIGNAL_AGE, RULE, StrategySpec, candidate_grid, signal_age

SLOTS = 24             # Versuche je Marktlage aus geschärften und neuen Regeln
MAX_DRAFTS = 500       # so viele Entwürfe je Marktlage und Tag. An der Glücksgrenze scheitern je nach Marktlage 50 bis 93 von 100
MAX_IDEAS = 40         # Ideen der KI zusätzlich, je Quelle
MIN_PAST_TRADES = 3    # so oft muss ein Entwurf auf den überwachten Aktien gekauft haben, sonst liefert er auch künftig nichts
WEAK_TRADES = 30       # ab hier fällt ein Versuch, der schlechter liegt als der Markt
STALE_DAYS = 60        # ohne Ergebnis Platz machen
FEW_TRADES = 5         # weniger sind in dieser Zeit kein Ergebnis
MAX_MARKED = 8         # so viele Versuchsaktien kommen höchstens für einen Tag in die laufende Überwachung
# Nur an rund jedem fünften Tag erlaubt 2:1 bei einer Aktie überhaupt einen Kauf. Mit neun Aktien probiert der Bot deshalb kaum etwas aus.
# Diese großen Aktien aus allen Branchen prüft er einmal am Tag nach Börsenschluss, live überwacht werden nur die mit einem Kaufsignal.
AKTIEN = ("AVGO", "TSLA", "NFLX", "DIS", "HD", "MCD", "WMT", "PG", "COST", "LLY", "JNJ", "UNH", "V", "BRK-B", "BAC", "CVX", "COP", "CAT", "GE",
          "BA", "LIN", "FCX", "NEE", "DUK", "PLD", "AMT")
AI = ("denker", "modell")
WIDERLEGT = (f"Es fliegt heraus, sobald es nach {WEAK_TRADES} Trades auf dem Papier schlechter liegt als der Markt, früher bei klarem Rückstand. "
             f"Auch wenn es in {STALE_DAYS} Tagen keine {FEW_TRADES} Trades bringt.")


# Entwerfen

def _n(rng: random.Random, *options):
    return rng.choice(options)


def _is(name: str, **params) -> dict:
    return {"groesse": name, **params}


def _cmp(left, op: str, right) -> dict:
    return {"links": left, "vergleich": op, "rechts": right}


CLOSE = _is("kurs")


def _trigger(rng: random.Random) -> tuple[dict, dict]:
    """Kaufauslöser und das Gegenstück, nach dem er wieder scharf ist."""
    n, long = _n(rng, 10, 20, 30, 50), _n(rng, 40, 60, 90, 120)
    rsi, k = _is("rsi", n=_n(rng, 2, 3, 5, 7, 14)), _is("stochastik", n=_n(rng, 5, 9, 14, 21))
    macd = {"schnell": _n(rng, 5, 8, 12), "langsam": _n(rng, 21, 26, 35), "signal": _n(rng, 5, 9)}
    line = _is(_n(rng, "sma", "ema"), n=n)
    fib = _is("fibonacci", n=long, x=_n(rng, 0.382, 0.5, 0.618))
    ichi = {"tenkan": _n(rng, 7, 9, 12), "kijun": _n(rng, 22, 26, 34)}
    drop, days = _n(rng, 3, 5, 8, 12), _n(rng, 2, 3, 5, 10)
    band = _n(rng, 1.5, 2.0, 2.5)
    options = [
        (_cmp(rsi, "<", _n(rng, 10, 20, 30)), _cmp(rsi, ">", _n(rng, 55, 65, 75))),
        (_cmp(rsi, "kreuzt_ueber", 50), _cmp(rsi, "<", 45)),
        (_cmp(k, "<", _n(rng, 10, 20)), _cmp(k, ">", 80)),
        (_cmp(CLOSE, "<", _is("bollinger", n=n, k=band, linie="unten")), _cmp(CLOSE, ">", _is("bollinger", n=n, k=band))),
        (_cmp(CLOSE, ">", _is("bollinger", n=n, k=band, linie="oben")), _cmp(CLOSE, "<", _is("bollinger", n=n, k=band))),
        (_cmp(CLOSE, ">", _is("hoch", n=long)), _cmp(CLOSE, "<", _is("tief", n=n))),
        (_cmp(CLOSE, "kreuzt_ueber", line), _cmp(CLOSE, "<", line)),
        (_cmp(_is("macd", **macd), "kreuzt_ueber", _is("macd", **macd, linie="signal")),
         _cmp(_is("macd", **macd), "<", _is("macd", **macd, linie="signal"))),
        (_cmp(_is("ichimoku", **ichi), "kreuzt_ueber", _is("ichimoku", **ichi, linie="kijun")),
         _cmp(_is("ichimoku", **ichi), "<", _is("ichimoku", **ichi, linie="kijun"))),
        (_cmp(CLOSE, "kreuzt_ueber", fib), _cmp(CLOSE, "<", _is("tief", n=n))),
        (_cmp(_is("veraenderung_pct", n=days), "<", -drop), _cmp(_is("veraenderung_pct", n=days), ">", drop / 2)),
        (_cmp(_is("veraenderung_pct", n=days), ">", drop), _cmp(_is("veraenderung_pct", n=days), "<", 0)),
        (_cmp(_is("volumen_verhaeltnis", n=n), ">", _n(rng, 1.5, 2.0, 3.0)), _cmp(_is("volumen_verhaeltnis", n=n), "<", 1)),
    ]
    return rng.choice(options)


def _filter(rng: random.Random) -> dict:
    """Zusatzbedingung: Umfeld, in dem der Auslöser gelten soll."""
    trend = _is("sma", n=_n(rng, 50, 100, 200))
    return rng.choice([
        _cmp(CLOSE, ">", trend), _cmp(CLOSE, "<", trend),
        _cmp(CLOSE, ">", _is("ichimoku", linie=_n(rng, "senkou_a", "senkou_b"))),
        _cmp(_is("volumen_verhaeltnis"), ">", _n(rng, 1.0, 1.3, 1.6)),
        _cmp(_is("abstand_hoch_pct", n=_n(rng, 60, 120, 250)), ">", _n(rng, -5, -10, -20)),
        _cmp(_is("abstand_hoch_pct", n=_n(rng, 60, 120, 250)), "<", _n(rng, -10, -20, -30)),
        _cmp(_is("veraenderung_pct", n=_n(rng, 60, 120, 250)), ">", _n(rng, 0, 10, 20)),
        _cmp(_is("rsi", n=14), _n(rng, ">", "<"), 50),
        _cmp(_is("macd", linie="histogramm"), ">", 0),
        _cmp(CLOSE, ">", _is("kurs", feld="open")),
        _cmp(CLOSE, ">", _is("fibonacci", n=_n(rng, 60, 120), x=0.5)),
    ])


def _spec(entry: dict, exit_: dict) -> StrategySpec:
    return StrategySpec(RULE, (rules.compact(rules.from_compact({"einstieg": entry, "ausstieg": exit_})),))


def fresh(rng: random.Random) -> StrategySpec:
    trigger, exit_ = _trigger(rng)
    return _spec({"alle": [trigger] + [_filter(rng) for _ in range(rng.choice((0, 1, 1, 2)))]}, exit_)


def as_rule(spec: StrategySpec) -> dict:
    """Ein fester Baustein in der Regelsprache, damit er sich mit allem anderen verbinden lässt."""
    if spec.family == RULE:
        # Ausführlich: In der kurzen Fassung fehlen Standardwerte, eine MACD-Regel hätte dann keine einzige Zahl zum Verstellen.
        return {k: v for k, v in rules.from_compact(spec.params[0]).as_dict().items() if k != "name"}
    p = spec.params
    if spec.family == "sma_cross":
        fast, slow = _is("sma", n=p[0]), _is("sma", n=p[1])
        return {"einstieg": _cmp(fast, ">", slow), "ausstieg": _cmp(fast, "<=", slow)}
    if spec.family == "breakout":
        return {"einstieg": _cmp(CLOSE, ">", _is("hoch", n=p[0], feld="close")), "ausstieg": _cmp(CLOSE, "<", _is("tief", n=p[1], feld="close"))}
    rsi = _is("rsi", n=p[0])
    entry = _cmp(rsi, "<", p[1])
    if spec.family == "trend_rsi":
        entry = {"alle": [entry, _cmp(CLOSE, ">", _is("sma", n=p[3]))]}
    return {"einstieg": entry, "ausstieg": _cmp(rsi, ">", p[2])}


def _numbers(node, found: list) -> list:
    """Alle Stellen mit einer verstellbaren Zahl."""
    items = node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else ()
    for key, value in items:
        if isinstance(value, (dict, list)):
            _numbers(value, found)
        elif isinstance(value, (int, float)) and value and key not in ("vor", "mal"):
            found.append((node, key))
    return found


def sharpen(spec: StrategySpec, rng: random.Random) -> StrategySpec:
    """Zusatzbedingung dazu, eine weg oder ein Wert anders."""
    rule = as_rule(spec)
    entry = rule["einstieg"] = rule["einstieg"] if "alle" in rule["einstieg"] else {"alle": [rule["einstieg"]]}
    parts = entry["alle"]
    move = rng.choice(["dazu", "dazu", "wert", "wert"] + (["weg"] if len(parts) > 1 else []))
    if move == "weg":
        parts.pop(rng.randrange(1, len(parts)))
    elif move == "dazu" and len(parts) < 4:
        parts.append(_filter(rng))
    else:
        node, key = rng.choice(_numbers(rule, []))
        value = node[key] * rng.choice((0.6, 0.8, 1.25, 1.6))
        node[key] = max(round(value), 2) if isinstance(node[key], int) and value > 0 else round(value, 2)
    return _spec(rule["einstieg"], rule["ausstieg"])


# Vorrat pflegen

def key_of(label: str, regime: str) -> str:
    return f"{label}|{regime}"


def watched(book: dict) -> dict[tuple[StrategySpec, str], str]:
    """Was lernen.watch zusätzlich beobachten soll: (Strategie, Marktlage) und seit wann."""
    return {(StrategySpec.of(e), e["marktlage"]): e["seit"] for e in book.get("versuche", {}).values()}


def add_ideas(book: dict, ideas: list[tuple], origin: str, today: str) -> None:
    """Ideen der KI, (Strategie, Marktlage) und falls schon gerechnet die Glückszahl. Sie laufen in ihrer Marktlage mit, ohne Angabe in allen.
    Die ältesten machen Platz. Kein Name und kein Grund: Der Ordner ist öffentlich."""
    pool, known = book.setdefault("versuche", {}), _known(book)
    for spec, only, *p in ideas:
        for regime in [only] if only in REGIMES else REGIMES:
            if key_of(spec.label(), regime) not in known:
                pool[key_of(spec.label(), regime)] = _entry(spec, regime, origin, today, p=p[0] if p else None)
    mine = [k for k, e in pool.items() if e["herkunft"] == origin and e["stand"] == "laeuft"]
    for key in mine[:-MAX_IDEAS * len(REGIMES)]:
        _drop(book, key, "Platz für neuere Ideen", today)


def _entry(spec: StrategySpec, regime: str, origin: str, today: str, parent: str | None = None, p: float | None = None) -> dict:
    return {"family": spec.family, "params": list(spec.params), "marktlage": regime, "herkunft": origin, "seit": today, "stand": "laeuft",
            **({"aus": parent} if parent else {}), **({"zufall_p": p} if p is not None else {})}


def _known(book: dict) -> set[str]:
    return set(book.get("versuche", {})) | {key_of(StrategySpec.of(e).label(), e["marktlage"]) for e in book.get("verworfen", [])}


def _drop(book: dict, key: str, reason: str, today: str) -> None:
    gone = book["versuche"].pop(key)
    seen = book.get("beobachtet", {}).get(key) or {}
    book.setdefault("verworfen", []).append({**gone, "stand": "verworfen", "grund": reason, "bis": today,
                                             **{k: seen.get(k) for k in ("trades", "netto_pct", "vorsprung_pct")}})
    del book["verworfen"][:-1000]


def _days(a: str, b: str) -> int:
    from datetime import date
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def judge(book: dict, today: str) -> None:
    """Bewährte behalten, schwache und ergebnislose aussortieren."""
    for key, e in list(book.get("versuche", {}).items()):
        seen = book.get("beobachtet", {}).get(key)
        n = seen["trades"] if seen else 0
        if seen and seen["t"] is not None and n >= ENOUGH and seen["t"] >= needed_t(seen["quartale"]):
            e["stand"] = "bewaehrt"
        elif seen and (n >= WEAK_TRADES and seen["vorsprung_pct"] < 0 or seen["t"] is not None and seen["t"] <= REFUTED_T):
            _drop(book, key, f"{n} Trades auf dem Papier, je Trade {pct(seen['vorsprung_pct'])} gegen den Markt", today)
        elif _days(e["seit"], today) >= STALE_DAYS and n < FEW_TRADES:
            _drop(book, key, f"In {STALE_DAYS} Tagen nur {n} Trades, daraus lernt man nichts", today)
        else:
            e["stand"] = "laeuft"


def _parents(book: dict, regime: str) -> list[StrategySpec]:
    """Woraus geschärft wird: laufende Versuche und alle Bausteine, die nicht widerlegt sind. Alle gleich oft."""
    seen = book.get("beobachtet", {})
    running = [StrategySpec.of(e) for e in book.get("versuche", {}).values() if e["marktlage"] == regime]
    base = [s for s in candidate_grid() if verdict(s, regime, seen.get(key_of(s.label(), regime)))[0] != "pausiert"]
    return list(dict.fromkeys(running + (base or candidate_grid())))


class Past:
    """Handelt ein Entwurf überhaupt? Kurse vor dem Start sagen, wie oft, und ob er schon damals klar schlechter war als der Markt."""

    def __init__(self, series: dict[str, list[Bar]], market: list[Bar], max_stop: float):
        self.stocks = [(Planner.of(b, max_stop), classify([x.close for x in b])) for b in series.values()]
        self.days = {b.time.date().isoformat(): b.close for b in market}

    def trades(self, spec: StrategySpec, regime: str) -> int:
        """Zahl der früheren Trades, 0 für nachweislich schlechte Entwürfe."""
        rows = []
        for planner, regimes in self.stocks:
            for r, bought, _, net, sold, running in shadow_trades(spec, planner, [x if x == regime else None for x in regimes], "0000"):
                a, b = self.days.get(bought), self.days.get(sold)
                if a and b:
                    rows.append((bought, net, net - (b / a - 1) * 100, running))
            planner.forget(spec)
        t = summary(rows)["t"] if rows else None
        return len(rows) if t is None or t > REFUTED_T else 0


def gate(book: dict, luck, today: str) -> None:
    """Wirft hinaus, was die Glücksgrenze reißt. Bewährtes hat seinen Beweis schon nach dem Start erbracht."""
    from .glueck import erlaubt, text
    for key, e in list(book.get("versuche", {}).items()):
        if e["stand"] == "bewaehrt":
            continue
        if "zufall_p" not in e:
            if not luck.bereit():
                continue  # ungeprüft wird nicht gekauft (Choice), geprüft wird morgen
            e["zufall_p"] = luck.p(StrategySpec.of(e), e["marktlage"])
        if not erlaubt(e["zufall_p"]):
            _drop(book, key, text(e["zufall_p"]), today)


def refill(book: dict, past: Past, luck, today: str, seed: str) -> None:
    """Füllt freie Plätze, abwechselnd geschärft und neu. Gleicher Tag und Stand ergeben dieselben Entwürfe, auf dem Mac wie in der Vertretung."""
    from .glueck import erlaubt
    if not luck.bereit():
        return
    pool, known, rng = book.setdefault("versuche", {}), _known(book), random.Random(seed)
    count = book["entwuerfe"] = {}
    for regime in REGIMES:
        free = SLOTS - sum(e["marktlage"] == regime and e["herkunft"] not in AI for e in pool.values())
        parents, drafts = _parents(book, regime), 0
        taken, tested = 0, 0
        while taken < free and drafts < MAX_DRAFTS:
            drafts += 1
            parent = rng.choice(parents) if taken % 2 == 0 else None
            try:
                spec = sharpen(parent, rng) if parent else fresh(rng)
            except rules.RuleError:
                continue  # verstellter Wert liegt außerhalb der Grenzen
            key = key_of(spec.label(), regime)
            if key in known:
                continue
            known.add(key)
            tested, p = tested + 1, luck.p(spec, regime)
            if erlaubt(p) and past.trades(spec, regime) >= MIN_PAST_TRADES:
                pool[key] = _entry(spec, regime, "geschaerft" if parent else "neu", today, parent.label() if parent else None, p)
                taken += 1
        count[regime] = {"geprueft": tested, "aufgenommen": taken}


def evolve(book: dict, series: dict[str, list[Bar]], market: list[Bar], max_stop: float, today: str, luck) -> None:
    """Einmal je Tag nach der Beobachtung."""
    judge(book, today)
    gate(book, luck, today)
    refill(book, Past(series, market, max_stop), luck, today, f"{today}:{len(book.get('verworfen', []))}")


# Kaufen

class Choice:
    """Welcher Versuch ist bei dieser Aktie heute dran?"""

    def __init__(self, book: dict, runner: dict):
        self.pool, self.seen = book.get("versuche", {}), book.get("beobachtet", {})
        self.bought = purchases(runner)

    def candidates(self, regime: str | None) -> list[StrategySpec]:
        """Gibt es für die Marktlage Bewährtes, gilt nur das. Sonst zuerst, was am seltensten gekauft wurde, danach der bessere Vorsprung.
        Was die Glücksgrenze reißt oder noch nicht daran gemessen wurde, bleibt außen vor."""
        from .glueck import erlaubt
        mine = [(k, e) for k, e in self.pool.items() if e["marktlage"] == regime and (e["stand"] == "bewaehrt" or erlaubt(e.get("zufall_p")))]
        proven = [(k, e) for k, e in mine if e["stand"] == "bewaehrt"]

        def rank(item):
            seen = self.seen.get(item[0]) or {}
            return self.bought[item[0]], -(seen.get("vorsprung_pct") or 0.0), item[0]
        return [StrategySpec.of(e) for _, e in sorted(proven or mine, key=rank)]

    def pick(self, bars: list[Bar], regimes: list) -> StrategySpec | None:
        shared = rules.Reihen(bars)
        for spec in self.candidates(regimes[-1]):
            signal = spec.on(bars, shared)
            if signal[-1] == 1 and signal_age(signal, regimes) <= MAX_SIGNAL_AGE:
                return spec
        return None


def mark(book: dict, runner: dict, series: dict[str, list[Bar]], max_stop: float) -> None:
    """Versuchsaktien, bei denen heute ein Versuch kaufen würde und 2:1 passt. Sie werden bis zum nächsten Abschluss mit überwacht."""
    choice, found = Choice(book, runner), []
    for symbol, bars in series.items():
        plan = plan_trade([b.high for b in bars[-LOOKBACK:]], [b.low for b in bars[-LOW_DAYS:]], bars[-1].close, max_stop)
        if not plan or plan.refusal:
            continue
        regimes = classify([b.close for b in bars])
        if spec := choice.pick(bars, regimes):
            found.append((choice.bought[key_of(spec.label(), regimes[-1])], symbol))
    book["vorgemerkt"] = [symbol for _, symbol in sorted(found)[:MAX_MARKED]]


def marked(state: Path | str) -> list[str]:
    try:
        return list(json.loads((Path(state) / "lernbuch.json").read_text(encoding="utf-8")).get("vorgemerkt") or [])
    except (OSError, ValueError, AttributeError):
        return []


def purchases(runner: dict) -> Counter:
    """Käufe im Paper-Depot je Versuch, verkaufte und gehaltene."""
    deals = [*runner.get("closed", []), *runner.get("open", {}).values()]
    return Counter(key_of(d.get("strategy"), d.get("regime")) for d in deals if d.get("strategy"))


# Anzeigen

def uebersicht(state: Path | str) -> list[dict]:
    """Alle Versuche für App, Terminal und Denker: laufende zuerst, nach Vorsprung, danach die verworfenen, neueste zuerst."""
    state = Path(state)

    def read(name):
        try:
            return json.loads((state / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
    book, bought = read("lernbuch.json"), purchases(read("runner.json"))

    def row(key: str, e: dict, seen: dict) -> dict:
        spec = StrategySpec.of(e)
        return {"label": spec.label(), "titel": spec_title(key), "marktlage": e["marktlage"], "herkunft": e["herkunft"], "aus": e.get("aus"),
                "seit": e["seit"], "trades": seen.get("trades") or 0, "laufend": seen.get("laufend") or 0, "netto_pct": seen.get("netto_pct"),
                "vorsprung_pct": seen.get("vorsprung_pct"), "kaeufe": bought[key], "zufall_p": e.get("zufall_p"), "stand": e["stand"], "grund": e.get("grund")}
    active = [row(k, e, book.get("beobachtet", {}).get(k) or {}) for k, e in book.get("versuche", {}).items()]
    active.sort(key=lambda r: (r["stand"] != "bewaehrt", r["trades"] == 0, -(r["vorsprung_pct"] or 0.0)))
    return active + [row(key_of(StrategySpec.of(e).label(), e["marktlage"]), e, e) for e in reversed(book.get("verworfen", []))]
