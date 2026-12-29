"""Strategien in einem Satz ohne Fachwörter."""

import random
import re

import pytest

from trbstfa import klartext, rules, testbetrieb
from trbstfa.strategies import RULE, StrategySpec, candidate_grid

CLOSE, JARGON = {"groesse": "kurs"}, re.compile(r"RSI|MACD|Ichimoku|Bollinger|Fibonacci|Stochastik|Kerze|Volumen|None|\d\.\d")


def own(*parts) -> StrategySpec:
    entry = [{"links": a, "vergleich": op, "rechts": b} for a, op, b in parts]
    rule = {"einstieg": {"alle": entry}, "ausstieg": {"links": CLOSE, "vergleich": "<", "rechts": 1}}
    return StrategySpec(RULE, (rules.compact(rules.from_compact(rule)),))


def size(name, **params) -> dict:
    return {"groesse": name, **params}


@pytest.mark.parametrize("spec, said", [
    (StrategySpec("rsi_reversion", (2, 10, 60)), "in den letzten zwei, drei Tagen fast nur verloren hat"),
    (StrategySpec("trend_rsi", (5, 20, 50, 200)), "in den letzten Tagen stark verloren hat und über ihrem Durchschnitt der letzten 10 Monate steht"),
    (StrategySpec("sma_cross", (10, 100)), "in den letzten 10 Tagen höher stand als im Schnitt der letzten 5 Monate"),
    (StrategySpec("breakout", (100, 20)), "so hoch steht wie seit 5 Monaten nicht"),
    (own((size("veraenderung_pct", n=10), "<", -12)), "in den letzten 10 Tagen mehr als 12 % gefallen ist"),
    (own((size("veraenderung_pct", n=10), ">", -12)), "in den letzten 10 Tagen höchstens 12 % gefallen ist"),
    (own((-12, ">", size("veraenderung_pct", n=10))), "in den letzten 10 Tagen mehr als 12 % gefallen ist"),
    (own((size("abstand_hoch_pct", n=250), "<", -7.5)), "mindestens 7,5 % unter ihrem Hoch der letzten 12 Monate steht"),
    (own((size("volumen_verhaeltnis", n=20), ">", 1.3)), "um 30 % mehr gehandelt wird als sonst"),
    (own((size("bollinger", n=10, linie="unten"), ">", CLOSE)), "ungewöhnlich weit unter ihrem Durchschnitt der letzten 10 Tage steht"),
    (own((CLOSE, ">", size("fibonacci", n=120, x=0.5)), (CLOSE, ">", size("fibonacci", n=120, x=0.5))), "in der oberen Hälfte ihrer Kursspanne der letzten 6 Monate steht"),
    (own((size("macd", linie="signal"), "<", size("macd"))), "an Schwung gewinnt"),
    (own((size("rsi", n=14), "kreuzt_ueber", 30)), "nach schwachen Tagen wieder zulegt"),
    (own((CLOSE, ">", size("kurs", feld="open"))), "an diesem Tag gestiegen ist"),
])
def test_the_sentence_says_what_the_rule_does(spec, said):
    assert klartext.sentence(spec) == f"Kauft, wenn die Aktie {said}"


@pytest.mark.parametrize("spec", [
    None, StrategySpec("short_rsi", (2, 90, 50)), own((size("rsi", n=14), "<", 80)), own((size("rsi", n=14), "kreuzt_ueber", 70)), own((size("rsi", n=14), "kreuzt_unter", 30)),
    own((size("wochentag"), "=", 5)),
    own(({**CLOSE, "vor": 3}, ">", size("sma", n=20))), own((CLOSE, "<", size("hoch", n=20)))])
def test_what_it_cannot_say_it_leaves_to_the_exact_rule(spec):
    assert klartext.sentence(spec) is None
    assert klartext.condition(spec)[1] == ""


def test_the_attempts_the_bot_invents_are_plain_sentences():
    rng, said = random.Random(4), []
    for _ in range(300):
        spec = testbetrieb.fresh(rng)
        said.append(klartext.sentence(testbetrieb.sharpen(spec, rng) if rng.random() < 0.5 else spec))
    assert sum(s is None for s in said) < 6 and not [s for s in said if s and JARGON.search(s)]
    assert all(klartext.sentence(s) for s in candidate_grid())
