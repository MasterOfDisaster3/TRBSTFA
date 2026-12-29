"""Chart: Trades auf dem Ausführungskurs, Seite ohne Server, lokaler Server mit Zugriffsschutz."""

import json
import re
import shutil
import subprocess
from datetime import datetime, timedelta, timezone

import pytest

from trbstfa.chart import ASSETS, ChartData, fills_for, static_payload
from trbstfa.dashboard import build_dashboard
from trbstfa.journal import Journal
from trbstfa.models import Bar, Fill, Side
from trbstfa.trades import ratio, summary, trade_rows

NOW = datetime(2026, 12, 23, 9, 0, tzinfo=timezone.utc)
EVIL = "</script><script>alert(1)</script>"


def make_bars(n=320, minutes=None):
    """Tageskerzen bis zum 22.12.2026 oder Minutenkerzen des letzten Handelstags."""
    out = []
    end = datetime(2026, 12, 22, 14, 30, tzinfo=timezone.utc)
    for i in range(n):
        t = end - timedelta(days=n - 1 - i) if minutes is None else end + timedelta(minutes=minutes * i)
        close = 100 + (i % 40 if i % 80 < 40 else 40 - i % 40) + i * 0.05
        out.append(Bar(t, close - 0.4, close + 1.5, close - 1.5, close, 1000 + i))
    return out


@pytest.fixture
def state(tmp_path):
    folder = tmp_path / "state"
    folder.mkdir()
    bars = make_bars()
    journal = Journal(folder / "journal.sqlite")
    journal.record_fill(Fill(time=bars[-5].time, symbol="AAA", side=Side.BUY, quantity=2, price=bars[-5].close * 1.0005, fees=0.35,
                             currency="USD", fx_rate_to_eur=0.9, order_reason="Kaufsignal"))
    journal.record_fill(Fill(time=bars[-2].time + timedelta(hours=3), symbol="AAA", side=Side.SELL, quantity=2, price=bars[-2].high - 0.2,
                             fees=0.35, currency="USD", fx_rate_to_eur=0.9, order_reason="Verkaufssignal"))
    (folder / "runner.json").write_text(json.dumps({
        "start_date": "2026-12-01", "closed": [{"symbol": "AAA", "day": "2026-12-21", "pnl": 5.0, "cost": 250.0}],
        "news_log": [{"time": "2026-12-22T10:00:00+00:00", "symbol": "AAA", "decision": "halten", "by": "test", "reason": EVIL,
                      "headlines": [{"title": EVIL}]}]}))
    return folder


def data_for(state):
    return ChartData(state, ["AAA", "BBB"], lambda s: make_bars(), lambda s, interval: make_bars(78, 5), NOW)


def test_fill_keeps_exact_price_and_result(state):
    bars, fills = make_bars(), Journal(state / "journal.sqlite").fills()
    buy, sell = fills_for(trade_rows(state), bars)
    assert (buy["side"], sell["side"], sell["entry"]) == ("kauf", "verkauf", buy["id"])
    assert buy["price"] == pytest.approx(fills[0].price, abs=1e-4) and sell["price"] == pytest.approx(fills[1].price, abs=1e-4)
    assert buy["bar"][2] <= buy["price"] <= buy["bar"][1]
    assert sell["pnl_pct"] == 2.0


def test_fill_booked_at_candle_start_belongs_to_the_close(state):
    """Das Journal trägt beim Lauf nach Börsenschluss die Startzeit der Tageskerze, gehandelt wurde zum Schlusskurs."""
    buy, sell = data_for(state).info("AAA")["fills"]
    assert buy["at_close"] is True and sell["at_close"] is False


def test_ratio_is_reward_per_risk():
    assert ratio(100, 90, 120) == 2.0 and ratio(100, 90, 115) == 1.5
    assert ratio(100, None, 120) is None and ratio(100, 101, 120) is None and ratio(100, 90, 99) is None


def test_trades_show_stop_and_target_of_their_purchase(tmp_path):
    """Verkauftes Geschäft: aus runner.json. Gehaltenes ohne Aufzeichnung: aus der Risikostufe zurückgerechnet und so gekennzeichnet."""
    journal, t = Journal(tmp_path / "journal.sqlite"), datetime(2026, 12, 18, 15, 0, tzinfo=timezone.utc)
    for k, (side, price) in enumerate([(Side.BUY, 100), (Side.SELL, 105), (Side.BUY, 110)]):
        journal.record_fill(Fill(time=t + timedelta(days=k), symbol="AAA", side=side, quantity=1, price=price, fees=0.35, currency="USD",
                                 fx_rate_to_eur=0.9, order_reason="aufwaerts: rsi_reversion(5, 20, 70)"))
    (tmp_path / "runner.json").write_text(json.dumps({
        "risk_level": 5, "open": {"AAA": {"cost": 110}},
        "closed": [{"symbol": "AAA", "day": "2026-12-19", "pnl": 4.3, "cost": 100, "stop": 90, "target": 120, "versuch": True}]}))
    first, sold, held = trade_rows(tmp_path)
    assert (first["stop"], first["target"], first["ratio"], first["assumed"]) == (90, 120, 2.0, False)
    assert first["versuch"] and sold["versuch"] and "versuch" not in held
    assert sold["entry"] == first["id"] and sold["reached"] == 0.5 and sold["pnl"] == 4.3
    assert held["assumed"] and held["stop"] == pytest.approx(110 * 0.92, rel=1e-3) and held["ratio"] == pytest.approx(3.75, abs=0.05)
    assert summary([first, sold, held]) == {"realized": 4.3, "closed": 1, "wins": 1, "fees": 1.05, "avg_reached": 0.5, "profit_factor": None}


def test_payload_has_strict_json_and_all_drawings(state):
    payload = static_payload(data_for(state), ("1d", "5m"))
    json.dumps(payload, allow_nan=False)
    aaa = payload["symbols"]["AAA"]
    assert set(aaa["frames"]) == {"1d", "5m"} and [f["id"] for f in aaa["fills"]] == ["trade-1", "trade-2"]
    zones = aaa["frames"]["1d"]["zones"]
    assert zones["ok"] and {"levels", "fibonacci", "channel", "volume", "danger", "rsi", "swings", "waves", "elliott"} <= set(zones)
    assert len(aaa["frames"]["1d"]["regimes"]) == len(aaa["frames"]["1d"]["bars"]) == zones["count"]


def test_symbol_without_prices_is_left_out(state):
    def fetch(symbol):
        if symbol == "BBB":
            raise OSError("keine Kurse")
        return make_bars()
    payload = static_payload(ChartData(state, ["AAA", "BBB"], fetch, None, NOW))
    assert list(payload["symbols"]) == ["AAA"] == [r["symbol"] for r in payload["overview"]]


def test_news_text_cannot_break_out_of_the_page(state, tmp_path):
    html = build_dashboard(state, ["AAA", "BBB"], lambda s: make_bars(), tmp_path / "dash.html").read_text()
    assert EVIL not in html and "alert(1)" in html
    assert not re.search(r"__[A-Z_]+__", html.split("<script", 1)[0])
    for name in ("chart.js", "app.js"):
        assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(", (ASSETS / name).read_text())


def test_dashboard_survives_chart_failure(state, tmp_path, monkeypatch):
    monkeypatch.setattr("trbstfa.app.static_payload", lambda *a: 1 / 0)
    html = build_dashboard(state, ["AAA"], lambda s: make_bars(), tmp_path / "dash.html").read_text()
    assert "Chart konnte nicht berechnet werden: ZeroDivisionError" in html


@pytest.mark.skipif(not shutil.which("node"), reason="node fehlt")
@pytest.mark.parametrize("name", ["chart.js", "app.js"])
def test_javascript_parses(name):
    subprocess.run(["node", "--check", str(ASSETS / name)], check=True)


def test_asset_shows_its_strategy_with_the_exit_rule(state):
    from trbstfa.regime import REGIMES
    from trbstfa.view import SELL_RULE
    (state / "repertoire.json").write_text(json.dumps({"AAA": {r: {
        "family": "rsi_reversion", "params": [5, 20, 70], "test": {"net_return_pct": 4.0}, "test_buy_hold": {"net_return_pct": 2.0}} for r in REGIMES}}))
    assert data_for(state).symbol("AAA")["strategy"]["sell"] == SELL_RULE
