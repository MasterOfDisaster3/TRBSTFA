"""Regelsprache: kein Blick in die Zukunft, Rechnungen gegen einfache Vergleichsfassungen, Prüfung, Logik."""

import math
import random
import statistics
import time
from datetime import date, datetime, timedelta

import pytest

from trbstfa import rules
from trbstfa.models import Bar
from trbstfa.strategies import StrategySpec, _sma


def make_bars(n, seed=1, gaps=True):
    rng, price, out = random.Random(seed), 100.0, []
    for i in range(n):
        open_ = price * (1 + rng.gauss(0, 0.005))
        price = open_ * (1 + rng.gauss(0, 0.02))
        high, low = max(open_, price) * (1 + rng.random() * 0.01), min(open_, price) * (1 - rng.random() * 0.01)
        volume = 0.0 if gaps and rng.random() < 0.03 else float(rng.randint(1_000, 1_000_000))
        out.append(Bar(datetime(2020, 1, 1) + timedelta(i), open_, high, low, price, volume))
    return out


def flat_bars(n, price=57.3, volume=1000.0):
    return [Bar(datetime(2020, 1, 1) + timedelta(i), price, price, price, price, volume) for i in range(n)]


def W(name, **kw):
    return {"groesse": name, **kw}


def V(links, op, rechts):
    return {"links": links, "vergleich": op, "rechts": rechts}


def rule(einstieg, ausstieg, name="test"):
    return rules.validate({"name": name, "einstieg": einstieg, "ausstieg": ausstieg})


def variants():
    """Jede Größe mit jeder Auswahl."""
    for g in rules.REGISTRY.values():
        yield g.name, {}
        for p in g.parameter:
            for choice in p.auswahl[1:]:
                yield g.name, {p.name: choice}


def close_to(got, want):
    assert len(got) == len(want)
    for i, (a, b) in enumerate(zip(got, want)):
        assert (a is None) == (b is None), (i, a, b)
        if a is not None:
            assert a == pytest.approx(b, rel=1e-9, abs=1e-9), i


# Kein Blick in die Zukunft

CUTS = [0, 1, 2, 3, 9, 14, 15, 26, 27, 52, 77, 78, 79, 120, 199, 251, 333]


GEMELDET = [b.time.date() for i, b in enumerate(make_bars(350)) if i % 23 == 0]


TAGE = [b.time.date() for b in make_bars(350)]
ANDRANG = {tag: i * 7 % 31 for i, tag in enumerate(TAGE)}


def with_market(bars):
    """Kerzen samt einem Gesamtmarkt, der täglich ein halbes Promille steigt, einer Marktbreite ab dem Tag n und Meldungen alle 23 Tage."""
    return rules.Reihen(bars, [1.0005 ** i for i in range(len(bars))], lambda n: {b.time.date(): 40.0 + i % 7 for i, b in enumerate(bars) if i >= n - 1},
                        {"bericht": GEMELDET[::3], "meldung": GEMELDET, "vorstand": [(tag, i % 4) for i, tag in enumerate(GEMELDET)],
                         "inhalt": {name: GEMELDET[i % 3::3] for i, name in enumerate(rules.INHALTE)}, "andrang": ANDRANG},
                        lambda: {"stand": [1.0003 ** i for i in range(len(bars))], "berichte": [(tag, i % 5 - 2.0) for i, tag in enumerate(TAGE)]})


@pytest.mark.parametrize("name,params", list(variants()))
def test_values_never_use_later_bars(name, params):
    bars = make_bars(350, seed=7)
    full = with_market(bars).wert(name, **params)
    for k in CUTS:
        assert with_market(bars[:k]).wert(name, **params) == full[:k], k


def random_value(rng):
    g = rng.choice(list(rules.REGISTRY.values()))
    out = {"groesse": g.name, "vor": rng.choice((0, 0, 1, 5)), "mal": rng.choice((1, 1, 0.97, 1.03))}
    for p in g.parameter:
        if p.auswahl:
            out[p.name] = rng.choice(p.auswahl)
        elif p.name == "x":
            out[p.name] = rng.random()
        elif p.name == "schwelle":
            out[p.name] = rng.uniform(20, 80)
        elif p.name != "k":
            out[p.name] = rng.randint(2, 40)
    if g.name == "macd":
        out["langsam"] = out["schnell"] + rng.randint(1, 30)
    return out


def random_condition(rng, depth=1):
    kind = rng.choice(("v", "v", "alle", "eine", "nicht")) if depth < 3 else "v"
    if kind == "v":
        left = random_value(rng)
        right = random_value(rng) if rng.random() < 0.5 else W("kurs") if rng.random() < 0.5 else rng.uniform(0, 100)
        return V(left, rng.choice(rules.VERGLEICHE), right)
    if kind == "nicht":
        return {"nicht": random_condition(rng, depth + 1)}
    return {kind: [random_condition(rng, depth + 1) for _ in range(2)]}


def test_random_rules_never_use_later_bars():
    rng, bars, active = random.Random(11), make_bars(400, seed=3), 0
    for _ in range(150):
        r = rule(random_condition(rng), random_condition(rng))
        full = rules.signal(r, bars, with_market(bars))
        active += 0 < sum(full) < len(full)
        for k in [*CUTS, *(rng.randrange(len(bars)) for _ in range(8))]:
            assert rules.signal(r, bars[:k], with_market(bars[:k])) == full[:k], (rules.text(r), k)
    assert active > 50  # sonst prüft der Test nichts


# Jede Größe gegen eine einfache, unabhängige Rechnung

BARS = make_bars(300, seed=5)
C, H, L, Vol = ([getattr(b, f) for b in BARS] for f in ("close", "high", "low", "volume"))


def calc(name, **params):
    return rules.Reihen(BARS).wert(name, **params)


def naive(f, first):
    return [None if i < first else f(i) for i in range(len(BARS))]


def naive_ema(values, n):
    out, ema, seen = [], None, []
    for v in values:
        if v is not None:
            seen.append(v)
            if len(seen) == n:
                ema = sum(seen) / n
            elif len(seen) > n:
                ema = v * 2 / (n + 1) + ema * (1 - 2 / (n + 1))
        out.append(ema)
    return out


def test_price_and_averages():
    for field in rules.FELDER:
        close_to(calc("kurs", feld=field), [getattr(b, field) for b in BARS])
    close_to(calc("sma", n=20), naive(lambda i: sum(C[i - 19:i + 1]) / 20, 19))
    close_to(calc("sma", n=5, feld="volume"), naive(lambda i: sum(Vol[i - 4:i + 1]) / 5, 4))
    close_to(calc("ema", n=10), naive_ema(C, 10))


def test_rsi_and_memory():
    def rsi_at(i, n=14):
        changes = [C[k] - C[k - 1] for k in range(1, i + 1)]
        up = sum(max(c, 0) for c in changes[:n]) / n
        down = sum(max(-c, 0) for c in changes[:n]) / n
        for c in changes[n:]:
            up, down = (up * (n - 1) + max(c, 0)) / n, (down * (n - 1) + max(-c, 0)) / n
        return 100 - 100 / (1 + up / down) if down else 100.0

    values = naive(rsi_at, 14)
    close_to(calc("rsi"), values)
    for side, hit in (("unter", lambda v: v < 40), ("ueber", lambda v: v > 40)):
        def since(i):
            last = [k for k in range(14, i + 1) if hit(values[k])]
            return i - last[-1] if last else i + 1
        close_to(calc("rsi_kerzen_seit", schwelle=40.0, richtung=side), naive(since, 14))


def test_atr_macd_bollinger():
    tr = [H[0] - L[0]] + [max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1])) for i in range(1, len(BARS))]
    close_to(calc("atr", n=14), naive(lambda i: sum(tr[i - 13:i + 1]) / 14, 13))
    line = [None if b is None else a - b for a, b in zip(naive_ema(C, 12), naive_ema(C, 26))]
    sig = naive_ema(line, 9)
    close_to(calc("macd"), line)
    close_to(calc("macd", linie="signal"), sig)
    close_to(calc("macd", linie="histogramm"), [None if s is None else a - s for a, s in zip(line, sig)])
    for name, factor in (("oben", 2), ("mitte", 0), ("unten", -2)):
        want = naive(lambda i: statistics.fmean(C[i - 19:i + 1]) + factor * statistics.pstdev(C[i - 19:i + 1]), 19)
        close_to(calc("bollinger", linie=name), want)


def test_extremes_change_volume():
    close_to(calc("hoch", n=20), naive(lambda i: max(H[i - 20:i]), 20))
    close_to(calc("tief", n=7), naive(lambda i: min(L[i - 7:i]), 7))
    close_to(calc("hoch", n=20, feld="close"), naive(lambda i: max(C[i - 20:i]), 20))
    close_to(calc("veraenderung_pct", n=10), naive(lambda i: (C[i] / C[i - 10] - 1) * 100, 10))
    close_to(calc("volumen_verhaeltnis", n=5), naive(lambda i: Vol[i] / (sum(Vol[i - 5:i]) / 5), 5))
    close_to(calc("abstand_hoch_pct", n=30), naive(lambda i: (C[i] / max(H[i - 30:i]) - 1) * 100, 30))


def test_stochastic():
    raw = naive(lambda i: (C[i] - min(L[i - 13:i + 1])) / (max(H[i - 13:i + 1]) - min(L[i - 13:i + 1])) * 100, 13)
    k = naive(lambda i: sum(raw[i - 2:i + 1]) / 3, 15)
    close_to(calc("stochastik"), k)
    close_to(calc("stochastik", linie="d"), naive(lambda i: sum(k[i - 2:i + 1]) / 3, 17))


def test_ichimoku():
    def mid(i, n):
        return (max(H[i - n + 1:i + 1]) + min(L[i - n + 1:i + 1])) / 2

    close_to(calc("ichimoku"), naive(lambda i: mid(i, 9), 8))
    close_to(calc("ichimoku", linie="kijun"), naive(lambda i: mid(i, 26), 25))
    close_to(calc("ichimoku", linie="senkou_a"), naive(lambda i: (mid(i - 26, 9) + mid(i - 26, 26)) / 2, 51))
    close_to(calc("ichimoku", linie="senkou_b"), naive(lambda i: mid(i - 26, 52), 77))


def test_fibonacci():
    close_to(calc("fibonacci", n=60, x=0.382),
             naive(lambda i: max(H[i - 60:i]) - 0.382 * (max(H[i - 60:i]) - min(L[i - 60:i])), 60))
    close_to(calc("fibonacci", n=60, x=0.382, richtung="vom_tief"),
             naive(lambda i: min(L[i - 60:i]) + 0.382 * (max(H[i - 60:i]) - min(L[i - 60:i])), 60))


# Dieselben Signale wie die festen Strategien

def breakout_rule(entry, exit_):
    return rule(V(W("kurs"), ">", W("hoch", n=entry, feld="close")),
                V(W("kurs"), "<", W("tief", n=exit_, feld="close")))


def rsi_rule(period, buy, sell):
    return rule(V(W("rsi", n=period), "<", buy), V(W("rsi", n=period), ">", sell))


def trend_rule(period, buy, sell, trend):
    pulled_back = V(W("rsi_kerzen_seit", n=period, schwelle=buy), "<",
                    W("rsi_kerzen_seit", n=period, schwelle=sell, richtung="ueber"))
    inside = {"alle": [pulled_back, V(W("kurs"), ">", W("sma", n=trend))]}
    return rule(inside, {"nicht": inside})


@pytest.mark.parametrize("family,params,build", [
    ("breakout", (20, 10), breakout_rule), ("breakout", (55, 20), breakout_rule),
    ("rsi_reversion", (2, 10, 70), rsi_rule), ("rsi_reversion", (14, 30, 50), rsi_rule),
    ("trend_rsi", (2, 20, 70, 100), trend_rule), ("trend_rsi", (5, 30, 50, 50), trend_rule),
])
def test_same_signals_as_fixed_strategies(family, params, build):
    for seed in range(8):
        bars = make_bars(600, seed=seed)
        want = StrategySpec(family, params).build()([b.close for b in bars])
        assert rules.signal(build(*params), bars) == want
        assert any(want)


@pytest.mark.parametrize("fast,slow", [(5, 30), (20, 100), (50, 200)])
def test_same_signals_as_sma_cross(fast, slow):
    cross = rule(V(W("sma", n=fast), ">", W("sma", n=slow)), V(W("sma", n=fast), "<=", W("sma", n=slow)))
    for seed in range(8):
        bars = make_bars(600, seed=seed)
        closes = [b.close for b in bars]
        want = StrategySpec("sma_cross", (fast, slow)).build()(closes)
        f, s = _sma(closes, fast), _sma(closes, slow)
        for i, (a, b) in enumerate(zip(rules.signal(cross, bars), want)):
            assert a == b or f[i] == pytest.approx(s[i], rel=1e-9)


# Kreuzen und dreiwertige Logik

def price_bars(closes):
    return [Bar(datetime(2020, 1, 1) + timedelta(i), c, c, c, c, 1.0) for i, c in enumerate(closes)]


def evaluate(condition, bars):
    return rules._auswerten(rule(condition, condition).einstieg, rules.Reihen(bars))


def test_crossing():
    bars = price_bars([9, 10, 11, 12, 10, 9, 10, 11])
    assert evaluate(V(W("kurs"), "kreuzt_ueber", 10), bars) == [None, False, True, False, False, False, False, True]
    assert evaluate(V(W("kurs"), "kreuzt_unter", 10), bars) == [None, False, False, False, False, True, False, False]


def test_unknown_stays_unknown():
    bars = price_bars([1, 2, 3, 4])
    unknown = V(W("sma", n=3), ">", 0)
    yes, no = V(W("kurs"), ">", 0), V(W("kurs"), "<", 0)
    assert evaluate(unknown, bars) == [None, None, True, True]
    assert evaluate({"nicht": unknown}, bars) == [None, None, False, False]
    assert evaluate({"alle": [unknown, no]}, bars)[0] is False
    assert evaluate({"alle": [unknown, yes]}, bars)[0] is None
    assert evaluate({"eine": [unknown, yes]}, bars)[0] is True
    assert evaluate({"eine": [unknown, no]}, bars)[0] is None


def test_unknown_never_enters_and_does_not_exit():
    bars = price_bars([1, 2, 3, 4])
    never = rule({"nicht": V(W("sma", n=50), ">", 0)}, V(W("kurs"), "<", 0))
    assert rules.signal(never, bars) == [0, 0, 0, 0]
    stays = rule(V(W("kurs"), ">", 0), {"nicht": V(W("sma", n=50), ">", 0)})
    assert rules.signal(stays, bars) == [1, 1, 1, 1]


def test_shift_and_factor():
    bars = price_bars([10, 20, 30])
    assert evaluate(V(W("kurs", vor=1, mal=2), "<=", W("kurs")), bars) == [None, True, False]


# Fehlermeldungen

GOOD = V(W("kurs"), ">", 1)


def deep(levels):
    node = GOOD
    for _ in range(levels - 1):
        node = {"nicht": node}
    return node


@pytest.mark.parametrize("einstieg,start", [
    ({"alle": [GOOD, V(W("rsi", n=1), ">", 1)]}, "einstieg.alle[1].links.n: 1 liegt außerhalb"),
    ({"alle": [GOOD, V(W("rsj"), ">", 1)]}, "einstieg.alle[1].links.groesse: unbekannte Größe 'rsj'"),
    (V(W("rsi", tage=3), ">", 1), "einstieg.links: unbekannter Schlüssel „tage“"),
    (V(W("rsi", n=2.5), ">", 1), "einstieg.links.n: ganze Zahl"),
    (V(W("rsi", n=True), ">", 1), "einstieg.links.n: Zahl erwartet"),
    (V(W("kurs"), ">", True), "einstieg.rechts: Zahl erwartet"),
    (V(W("kurs"), ">", float("nan")), "einstieg.rechts: Zahl muss endlich"),
    (V(W("kurs"), ">", float("inf")), "einstieg.rechts: Zahl muss endlich"),
    (V(W("kurs"), ">", 10 ** 400), "einstieg.rechts: Zahl ist zu groß"),
    (V(W("kurs"), ">", "1"), "einstieg.rechts: Zahl erwartet"),
    (V(W("kurs", vor=-1), ">", 1), "einstieg.links.vor: -1 liegt außerhalb"),
    (V(W("kurs", mal=False), ">", 1), "einstieg.links.mal: Zahl erwartet"),
    (V(W("kurs", feld="x"), ">", 1), "einstieg.links.feld: erlaubt sind"),
    (V(W("kurs"), "==", 1), "einstieg.vergleich: erlaubt sind"),
    (V(1, ">", 2), "einstieg: mindestens eine Seite"),
    ({"links": 1, "rechts": 2}, "einstieg: „vergleich“ fehlt"),
    ({"alle": []}, "einstieg.alle: Liste"),
    ({"alle": [GOOD], "eine": [GOOD]}, "einstieg: unbekannter Schlüssel „eine“"),
    ({"nicht": [GOOD]}, "einstieg.nicht: Bedingung erwartet"),
    (V(W("macd", schnell=30), ">", 0), "einstieg.links: schnell muss kleiner"),
    (deep(5), "einstieg.nicht.nicht.nicht.nicht: zu tief"),
    ({"alle": [GOOD] * 13}, "einstieg.alle[12]: höchstens 12"),
])
def test_error_messages_name_the_place(einstieg, start):
    with pytest.raises(rules.RuleError) as error:
        rule(einstieg, GOOD)
    assert str(error.value).startswith(start), str(error.value)


def test_limits_and_outer_shape():
    rule(deep(4), {"alle": [GOOD] * 11})
    for bad in (None, [], {"name": "x", "einstieg": GOOD}, {"name": "", "einstieg": GOOD, "ausstieg": GOOD},
                {"name": "x", "einstieg": GOOD, "ausstieg": GOOD, "code": "import os"}):
        with pytest.raises(rules.RuleError):
            rules.validate(bad)
    with pytest.raises(rules.RuleError, match="ausstieg: höchstens 12"):
        rule({"alle": [GOOD] * 12}, GOOD)


# Kennung, Text, Vorlauf, Katalog

def test_id_ignores_name_order_and_spelled_out_defaults():
    a = rule({"alle": [V(W("rsi"), "<", 30), GOOD]}, GOOD, name="A")
    b = rule({"alle": [{"rechts": 1.0, "vergleich": ">", "links": {"feld": "close", "groesse": "kurs"}},
                       V(W("rsi", n=14, vor=0, mal=1.0), "<", 30.0)]}, GOOD, name="B")
    assert rules.rule_id(a) == rules.rule_id(b) != rules.rule_id(rule(GOOD, GOOD))
    assert len(rules.rule_id(a)) == 13
    assert rules.validate(a.as_dict()) == a


def test_text_is_one_german_sentence():
    r = rule({"alle": [V(W("rsi"), "<", 30), {"eine": [V(W("kurs"), "kreuzt_ueber", W("sma", n=200)),
                                                      V(W("volumen_verhaeltnis"), ">=", 1.5)]}]},
             {"nicht": V(W("kurs", vor=2, mal=0.97), "<", W("ichimoku", linie="senkou_b"))}, name="Mix")
    assert rules.text(r) == (
        "Mix: Kaufen, wenn RSI 14 liegt unter 30 und (Schlusskurs kreuzt nach oben durch Durchschnitt 200 oder "
        "Volumenverhältnis 20 liegt mindestens bei 1,5); verkaufen, wenn nicht (0,97 × Schlusskurs vor 2 Kerzen "
        "liegt unter Ichimoku Senkou B (9/26/52, Versatz 26)).")


@pytest.mark.parametrize("name,params", list(variants()))
def test_warmup_matches_first_value(name, params):
    value = W(name, **params)
    r = rule(V(value, ">", 0), GOOD)
    values = with_market(make_bars(400, gaps=False)).wert(name, **params)
    if name == "handelstag_im_monat":  # hängt davon ab, wo im Monat die Kerzen beginnen, höchstens 23 Handelstage
        assert (rules.warmup(r), values[30], values[31]) == (24, None, 1)
        return
    assert rules.warmup(r) == next(i for i, v in enumerate(values) if v is not None) + 1
    assert rules.warmup(rule(V({**value, "vor": 3}, "kreuzt_ueber", 0), GOOD)) == rules.warmup(r) + 4
    rules.text(r)


def test_calendar_and_daily_moves():
    days = [datetime(2026, 11, 25) + timedelta(i) for i in range(60)]
    bars = [Bar(d, 100 + i, 120 + i, 90, 101 + i + (i % 3), 1.0) for i, d in enumerate(d for d in days if d.weekday() < 5)]
    r, at = rules.Reihen(bars), {b.time.date().isoformat(): i for i, b in enumerate(bars)}
    value = lambda name, day, **kw: r.wert(name, **kw)[at[day]]
    assert [value("monat", d) for d in ("2026-11-30", "2027-01-04")] == [11, 1]
    assert value("wochentag", "2026-12-04") == 5
    assert [value("tage_bis_monatsende", d) for d in ("2026-12-30", "2026-12-31", "2026-11-30")] == [1, 0, 0]
    assert [value("handelstag_im_monat", d) for d in ("2026-11-30", "2026-12-01", "2026-12-04")] == [None, 1, 4]
    i, opens, closes = 20, [b.open for b in bars], [b.close for b in bars]
    moves = [(b / a - 1) * 100 for a, b in zip(closes, closes[1:])]
    assert r.wert("nacht_tag_pct", n=5)[i] == pytest.approx(sum((opens[k] / closes[k - 1] - 1) * 100 for k in range(i - 4, i + 1)))
    assert r.wert("nacht_tag_pct", n=5, teil="tag")[i] == pytest.approx(sum((closes[k] / opens[k] - 1) * 100 for k in range(i - 4, i + 1)))
    assert r.wert("schwankung_pct", n=10)[i] == pytest.approx(statistics.pstdev(moves[i - 10:i]))
    assert (r.wert("sprungtag_pct", n=10)[i], r.wert("sprungtag_pct", n=10, richtung="verlust")[i]) == (max(moves[i - 10:i]), min(moves[i - 10:i]))
    assert r.wert("gewinntage_pct", n=10)[i] == pytest.approx(100 * sum(m > 0 for m in moves[i - 10:i]) / 10)


def test_market_values_need_the_market():
    """Ohne Gesamtmarkt bleibt die Antwort offen, statt still etwas Falsches zu liefern."""
    bars, bedingung = make_bars(80), V(W("gegen_markt_pct", n=10), "<", 0)
    assert set(rules.trifft_zu(rules.bedingung(bedingung), rules.Reihen(bars))) == {None}
    own, market = (with_market(bars).wert(name, n=10)[50] for name in ("veraenderung_pct", "markt_veraenderung_pct"))
    assert with_market(bars).wert("gegen_markt_pct", n=10)[50] == pytest.approx(own - market)
    assert market == pytest.approx((1.0005 ** 10 - 1) * 100)
    assert rules.braucht_markt(rule({"nicht": bedingung}, GOOD)) and rules.braucht_markt(rule(GOOD, {"alle": [GOOD, bedingung]}))
    assert not rules.braucht_markt(rule(GOOD, GOOD))


def test_filings_and_insider_purchases():
    """Zählt ab dem Tag der Veröffentlichung, am Wochenende ab dem nächsten Handelstag. Was niemand weiß, bleibt offen."""
    days = [d for d in (datetime(2024, 1, 1) + timedelta(i) for i in range(28)) if d.weekday() < 5]
    bars, tag = [Bar(d, 10, 11, 9, 10, 1.0) for d in days], lambda t: date(2024, 1, t)
    r = rules.Reihen(bars, meldungen={"bericht": [tag(10)], "meldung": [date(2023, 12, 20), tag(4), tag(13), tag(14)],
                                      "vorstand": [(date(2023, 12, 1), 0), (tag(9), 1), (tag(11), 1), (tag(13), 2)]})
    at = {d.day: i for i, d in enumerate(days)}
    value = lambda name, day, **kw: r.wert(name, **kw)[at[day]]
    assert [value("tage_seit_bericht", d) for d in (9, 10, 11, 15)] == [None, 0, 1, 3]
    assert [value("tage_seit_meldung", d) for d in (1, 3, 4, 12, 15, 16)] == [None, None, 0, 6, 0, 1]  # vom 20. Dezember an zu zählen wäre geraten
    assert [value("vorstand_kaeufe", d, n=5) for d in (5, 8, 9, 12, 15, 17, 18, 19, 22)] == [None, 0, 1, 1, 2, 2, 1, 1, 0]
    kinds = rules.Reihen(bars, meldungen={"meldung": [tag(2), tag(9)], "inhalt": {"spitze": [tag(9)], "umbau": []}})
    assert [kinds.wert("tage_seit_meldung", inhalt=k)[at[10]] for k in ("alle", "spitze", "umbau")] == [1, 1, rules.NIE]
    assert [kinds.wert("tage_seit_meldung", inhalt="spitze")[at[d]] for d in (1, 8, 9)] == [None, rules.NIE, 0]
    assert set(rules.Reihen(bars, meldungen={"meldung": [tag(2)]}).wert("tage_seit_meldung", inhalt="spitze")) == {None}
    ohne = rules.Reihen(make_bars(300), meldungen={"bericht": [], "meldung": [], "vorstand": []})
    assert set(ohne.wert("vorstand_kaeufe")) == {None}
    still = rules.Reihen(make_bars(300), meldungen={"meldung": GEMELDET[:1]}).wert("tage_seit_meldung")
    assert (still[130], still[131]) == (130, None)
    plunge = V(W("tage_seit_meldung"), "<=", 1)
    assert set(rules.trifft_zu(rules.bedingung({"nicht": plunge}), rules.Reihen(bars))) == {None}  # unbekannt ist nicht „keine Meldung“
    assert rules.braucht_markt(rule(plunge, GOOD)) and rules.felder(rules.bedingung(plunge)) == {"meldungen"}


def test_competitors():
    bars = make_bars(60)
    tage, stand = [b.time.date() for b in bars], [None] * 5 + [1.01 ** i for i in range(55)]
    r = rules.Reihen(bars, branche=lambda: {"stand": stand, "berichte": [(tage[20], 4.0), (tage[22], -2.0)]})
    branche, gegen, eigen = (r.wert(name, n=10) for name in ("branche_veraenderung_pct", "gegen_branche_pct", "veraenderung_pct"))
    assert branche[14] is None and branche[15] == pytest.approx((1.01 ** 10 - 1) * 100) and gegen[30] == pytest.approx(eigen[30] - branche[30])
    assert r.wert("branchenberichte_pct", n=5)[19:28] == [None, 4, 4, 1, 1, 1, -2, -2, None]
    luecke = rules.Reihen(bars, branche=lambda: {"stand": [None if i == 21 else x for i, x in enumerate(stand)], "berichte": [(tage[20], 4.0)]})
    assert luecke.wert("branchenberichte_pct", n=5)[20:23] == [4, None, 4]  # an einem Tag mit zu wenigen Wettbewerbern unbekannt
    fiel = V(W("gegen_branche_pct", n=5), "<", -3)
    assert set(rules.Reihen(bars).wert("gegen_branche_pct")) == {None} and rules.braucht_markt(rule(fiel, GOOD))
    assert "branche" in rules.felder(rules.bedingung(fiel))


def test_busy_reporting_days():
    """Rang unter den 250 Tagen davor, ohne den Tag selbst. Bevor die Daten beginnen, ist der Andrang unbekannt und nicht null."""
    bars = make_bars(330)
    tage = [b.time.date() for b in bars]
    zahl = {tage[i]: i % 10 for i in range(20, 330)}
    rang = rules.Reihen(bars, meldungen={"andrang": zahl}).wert("berichtsandrang_pct")
    assert set(rang[:270]) == {None} and rang[270:280] == [100 * sum(i % 10 < k for i in range(20 + k, 270 + k)) / 250 for k in range(10)]


def test_exactly_equal():
    """„Im Februar“ schreibt jeder als monat = 2."""
    bars = make_bars(300)
    im_februar = rules.trifft_zu(rules.bedingung(V(W("monat"), "=", 2)), rules.Reihen(bars))
    assert im_februar == [b.time.month == 2 for b in bars] and any(im_februar)
    assert "genau bei 2" in rules.text(rule(V(W("monat"), "=", 2), GOOD))


def test_catalog_and_register():
    names = {c["groesse"] for c in rules.catalog()}
    assert {"kurs", "sma", "ema", "rsi", "atr", "macd", "bollinger", "hoch", "tief", "veraenderung_pct",
            "volumen_verhaeltnis", "stochastik", "ichimoku", "fibonacci", "abstand_hoch_pct"} <= names
    assert all(c["beschreibung"] for c in rules.catalog())
    g = rules.Groesse("spanne", "Hoch minus Tief", (), lambda r: [b.high - b.low for b in r.bars], lambda p: 1)
    rules.register(g)
    try:
        assert rules.signal(rule(V(W("spanne"), ">", 0), GOOD), BARS)[0] == 1
        assert any(c["groesse"] == "spanne" for c in rules.catalog())
        with pytest.raises(ValueError):
            rules.register(g)
    finally:
        del rules.REGISTRY["spanne"]


# Randfälle

def test_constant_price_never_crosses():
    bars = flat_bars(600)
    for name, params in variants():
        if name in ("rsi_kerzen_seit", "monat", "wochentag", "handelstag_im_monat", "tage_bis_monatsende"):  # hängt nicht am Kurs
            continue
        for op in ("kreuzt_ueber", "kreuzt_unter"):
            for other in (W("kurs"), W("sma", n=7), W("ema", n=33), 0):
                assert not any(evaluate(V(W(name, **params), op, other), bars)), (name, params, op, other)


@pytest.mark.parametrize("seed", range(5))
def test_no_phantom_cross_after_price_stops_moving(seed):
    """Nach bewegtem Verlauf steht der Kurs: Durchschnitte dürfen sich nicht wegen Rundungsresten kreuzen."""
    moving = make_bars(200, seed=seed)
    bars = moving + flat_bars(1500, price=moving[-1].close)
    for a, b in ((W("sma", n=10), W("sma", n=50)), (W("sma", n=3), W("kurs")), (W("bollinger", linie="oben"), W("kurs"))):
        for op in ("kreuzt_ueber", "kreuzt_unter", ">"):
            assert not any(evaluate(V(a, op, b), bars)[260:]), (a, op, b)
    hist = evaluate(V(W("macd", linie="histogramm"), "kreuzt_ueber", 0), bars)
    assert sum(map(bool, hist[260:])) <= 1  # höchstens das echte Kreuzen beim Auslaufen


def test_zero_volume_and_flat_range_are_unknown():
    bars = flat_bars(60, volume=0.0)
    assert rules.Reihen(bars).wert("volumen_verhaeltnis") == [None] * 60
    assert rules.Reihen(bars).wert("stochastik") == [None] * 60


@pytest.mark.parametrize("n", [0, 1, 2, 5])
def test_very_short_series(n):
    bars = make_bars(n)
    for name, params in variants():
        r = rule(V(W(name, **params, vor=3), "kreuzt_ueber", W("kurs")), GOOD)
        assert len(rules.signal(r, bars)) == n


def test_five_years_run_fast():
    bars = make_bars(1260)
    r = rule({"eine": [V(W("sma", n=200), ">", W("ema", n=50)), V(W("bollinger", n=200, linie="oben"), "<", W("kurs")),
                       V(W("fibonacci", n=500), "kreuzt_ueber", W("kurs")), V(W("hoch", n=500), "<", W("kurs")),
                       V(W("tief", n=500), ">", W("kurs")), V(W("stochastik", n=500, linie="d"), "<", 20)]},
             {"eine": [V(W("ichimoku", senkou=500, linie="senkou_b"), ">", W("kurs")),
                       V(W("macd", linie="histogramm"), "<", 0), V(W("rsi_kerzen_seit"), "<", 3),
                       V(W("atr", n=500), ">", W("volumen_verhaeltnis", n=500)),
                       V(W("abstand_hoch_pct", n=500), "<", -5), V(W("veraenderung_pct", n=500), ">", 5)]})
    best = math.inf
    for _ in range(3):
        start = time.perf_counter()
        rules.signal(r, bars)
        best = min(best, time.perf_counter() - start)
    assert best < 0.1, best
