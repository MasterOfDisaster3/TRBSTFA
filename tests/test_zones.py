"""Chartanalyse und geplante Handlungen."""

import json
import math
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from trbstfa.models import Bar, MarketSnapshot, Mode, Side
from trbstfa.paper_runner import RepertoireBrain
from trbstfa.plan import next_actions
from trbstfa.regime import REGIMES
from trbstfa.zones import analyse, atr_series, swings, volume_profile

T0 = datetime(2024, 1, 1, 14, 30, tzinfo=timezone.utc)


def bars_from(closes, volume=1000.0, spread=0.5):
    out, prev = [], closes[0]
    for i, c in enumerate(closes):
        out.append(Bar(T0 + timedelta(days=i), prev, max(prev, c) + spread, min(prev, c) - spread, c, volume))
        prev = c
    return out


def path(*points, step=1.0):
    """Gerade Strecken zwischen Wendepunkten."""
    out = [float(points[0])]
    for p in points[1:]:
        n = max(1, int(abs(p - out[-1]) / step))
        start = out[-1]
        out += [start + (p - start) * k / n for k in range(1, n + 1)]
    return out


def test_swings_finds_turning_points_and_marks_last_as_open():
    bars = bars_from(path(100, 130, 110, 150, 125))
    points = swings(bars, atr_series(bars), 2.5)
    assert [(p["kind"], round(p["price"])) for p in points[-4:]] == [("hoch", 130), ("tief", 110), ("hoch", 150), ("tief", 124)]
    assert [p["confirmed"] for p in points[-2:]] == [True, False]
    assert points[-2]["label"] == "HH"


def test_resistance_needs_repeated_turns():
    bars = bars_from(path(100, 130, 110, 130.4, 112, 129.8, 115, 122))
    top = next(l for l in analyse(bars)["levels"] if l["kind"] == "widerstand")
    assert top["touches"] == 3 and top["low"] <= 130.5 <= top["high"]
    assert "3-mal" in top["why"]


def test_fibonacci_levels_belong_to_wave():
    bars = bars_from(path(100, 105, 100, 200, 150))
    fib = analyse(bars)["fibonacci"]
    wave = fib["waves"][fib["chosen"]]
    a, b = wave["from"]["price"], wave["to"]["price"]
    assert wave["up"] and a < b
    for level in wave["levels"]:
        assert level["price"] == pytest.approx(b - (b - a) * level["f"], abs=0.001)
    assert wave["retraced"] == pytest.approx((b - 150) / (b - a), abs=0.001)
    assert "zurückgenommen" in fib["why"]


def test_volume_profile_points_to_busy_price():
    quiet, busy = bars_from([100 + i * 0.5 for i in range(60)]), bars_from([140.0] * 30, volume=20000.0)
    profile = volume_profile(quiet + busy, 1.0)
    assert 139 <= profile["poc"] <= 141 and max(profile["bins"]) == 1
    assert profile["nodes"][0]["low"] <= 140 <= profile["nodes"][0]["high"]


def test_channel_found_in_clean_trend_and_missing_in_noise():
    trend = [100 + 0.3 * i + 6 * math.sin(i / 5) for i in range(150)]
    channel = analyse(bars_from(trend))["channel"]
    assert channel["found"] and channel["direction"] == "aufwaerts" and min(channel["touches"]) >= 2
    assert channel["upper"][1] > trend[-1] > channel["lower"][1]
    assert not analyse(bars_from(path(100, 140, 90, 145, 80, 130)))["channel"]["found"]


def test_analysis_works_for_young_stock_and_without_volume():
    assert analyse(bars_from([10, 11]))["ok"] is False
    result = analyse(bars_from(path(80, 90, 74, 150, 137, step=4), volume=0.0))
    assert result["ok"] and result["volume"]["found"] is False
    json.dumps(result)


def test_custom_rsi_is_marked_and_keeps_standard_for_comparison():
    bars = bars_from(path(100, 130, 110, 150, 125, 160))
    own = analyse(bars, {"period": 5, "low": 20.0, "high": 50.0})["rsi"]
    assert own["custom"] and own["period"] == 5 and len(own["standard"]) == len(bars)
    assert analyse(bars)["rsi"]["custom"] is False


# ---- geplante Handlungen

def _state(tmp_path, repertoire, position=None, **runner):
    state = tmp_path / "state"
    state.mkdir(parents=True)
    (state / "repertoire.json").write_text(json.dumps({"TEST": repertoire}))
    (state / "broker.json").write_text(json.dumps({"cash": 5000, "positions": {"TEST": position} if position else {}}))
    (state / "runner.json").write_text(json.dumps({"risk_level": 5, **runner}))
    return state


ANY_REGIME = {r: {"family": "rsi_reversion", "params": [5, 20, 70]} for r in REGIMES}


def _series(room=True):
    """room: kein Widerstand über dem Kurs und Platz für einen Stop unter dem letzten Tief (Grundregel 2:1)."""
    closes = [100 + 0.1 * i + (0 if room else 0.8 * math.sin(i / 3)) for i in range(400)]
    bars = bars_from(closes)
    if room:
        bars[-4] = replace(bars[-4], low=bars[-4].low * 0.96)
    return closes, bars


NOW = T0 + timedelta(days=402)


def test_buy_trigger_matches_the_live_decision(tmp_path):
    closes, bars = _series()
    state = _state(tmp_path, ANY_REGIME)
    plan = next_actions(state, "TEST", bars, NOW)
    assert plan[0]["action"] == "halten" and plan[0]["now"]
    buy = next(p for p in plan if p["action"] == "kaufen")
    assert buy["direction"] == "unter" and buy["trigger_price"] < closes[-1]

    def live(price):
        brain = RepertoireBrain({"TEST": ANY_REGIME}, {})
        from trbstfa.risk_profile import profile
        brain.profile = profile(5)
        return brain.propose(MarketSnapshot("TEST", "USD", price, {"1d": bars + [Bar(NOW, price, price, price, price)]}), Mode.SINGLE_STOCK)

    proposal = live(buy["trigger_price"] * 0.999)
    assert proposal.side is Side.BUY and live(buy["trigger_price"] * 1.001) is None
    assert buy["blocked"] is None and buy["ratio"] >= 2 and buy["stop"] == pytest.approx(proposal.stop_loss)


def test_buy_signal_against_the_ratio_rule_is_shown_as_blocked(tmp_path):
    _, bars = _series(room=False)
    buy = next(p for p in next_actions(_state(tmp_path, ANY_REGIME), "TEST", bars, NOW) if p["action"] == "kaufen")
    assert "Kein sinnvoller Stop" in buy["blocked"] and buy["ratio"] is None

    _, bars = _series()  # Widerstand knapp über dem Kurs: weniger als 2:1
    bars[-20] = replace(bars[-20], high=bars[-1].close)
    state = _state(tmp_path / "b", ANY_REGIME)
    buy = next(p for p in next_actions(state, "TEST", bars, NOW) if p["action"] == "kaufen")
    assert "nächsten Widerstand" in buy["blocked"] and " zu 1, Stop " in buy["blocked"] and 0 < buy["ratio"] < 2


def test_position_bought_with_stop_and_target_ignores_the_signal(tmp_path):
    closes, bars = _series()
    state = _state(tmp_path, ANY_REGIME, {"quantity": 3, "avg_price": closes[-1], "stop_loss": 130.0, "take_profit": 160.0, "trail_pct": None},
                   open={"TEST": {"regime": "aufwaerts", "strategy": "rsi_reversion(5, 20, 70)", "ratio": 2.4}})
    plan = next_actions(state, "TEST", bars, NOW)
    assert [p["source"] for p in plan if p["action"] == "verkaufen"] == ["order", "order"]
    assert plan[0]["reason"] == "Im Portfolio, Verkauf am Stop oder am Ziel."


def test_refused_buy_names_the_rule(tmp_path):
    closes = [100 + 0.1 * i + 0.8 * math.sin(i / 3) for i in range(400)] + [136.0]
    plan = next_actions(_state(tmp_path, ANY_REGIME), "TEST", bars_from(closes), NOW)
    assert plan[0]["now"] and plan[0]["reason"].startswith("Kaufsignal, aber kein Kauf")


def test_missed_signal_is_not_announced_as_buy(tmp_path):
    """Der Bot kauft nur bei frischem Signal, der Chart sagt dann, dass er auf das nächste wartet."""
    up = [100 * 1.002 ** i * (1.004 if i % 2 else 1.0) for i in range(320)]
    low = up[-1] * 0.95
    closes = up + [up[-1] * f for f in (0.99, 0.98, 0.965, 0.95)] + [low * (1 + 0.0002 * i) for i in range(1, 6)]
    bars = bars_from(closes, spread=0.0)
    now = bars[-1].time + timedelta(days=1)
    first = next_actions(_state(tmp_path, ANY_REGIME), "TEST", bars, now)[0]
    assert first["now"] and first["action"] == "halten" and "Einstieg ist verpasst" in first["reason"]


def test_held_position_shows_standing_orders_and_no_buys(tmp_path):
    closes, bars = _series()
    price = closes[-1]
    state = _state(tmp_path, ANY_REGIME,
                   {"quantity": 3, "avg_price": price, "stop_loss": price * 0.92, "take_profit": price * 1.3, "trail_pct": 0.08})
    plan = next_actions(state, "TEST", bars, NOW)
    orders = [p for p in plan if p["source"] == "order"]
    assert {p["direction"] for p in orders} == {"unter", "ueber"} and all(p["action"] == "verkaufen" for p in orders)
    assert not any(p["action"] == "kaufen" for p in plan)


def test_blocked_buy_says_why(tmp_path):
    _, bars = _series()
    state = _state(tmp_path, ANY_REGIME,
                   news_block={"TEST": (NOW + timedelta(days=2)).date().isoformat()},
                   news_log=[{"symbol": "TEST", "decision": "kauf_pausieren", "reason": "Gewinnwarnung", "time": NOW.isoformat()}])
    buy = next(p for p in next_actions(state, "TEST", bars, NOW) if p["action"] == "kaufen")
    assert "Gewinnwarnung" in buy["blocked"]


def test_todays_unfinished_candle_is_replaced_not_added(tmp_path):
    from trbstfa.plan import _finished
    _, bars = _series()
    opened = bars[-1].time + timedelta(hours=1)
    assert len(_finished("TEST", bars, opened)) == len(bars) - 1
    assert len(_finished("TEST", bars, opened + timedelta(hours=8))) == len(bars)
