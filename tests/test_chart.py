"""Chart: Trades auf dem Ausführungskurs, Seite ohne Server, lokaler Server mit Zugriffsschutz."""

import json
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

import pytest

from trbstfa.chart import ASSETS, ChartData, ChartServer, export_html, fills_for, static_payload
from trbstfa.dashboard import build_dashboard
from trbstfa.fees import FeeModel
from trbstfa.journal import Journal
from trbstfa.models import Bar, Fill, Side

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
    buy, sell = fills_for("AAA", fills, bars, [{"symbol": "AAA", "pnl": 5.0, "cost": 250.0}], FeeModel())
    assert (buy["side"], sell["side"], sell["entry"]) == ("kauf", "verkauf", buy["id"])
    assert buy["price"] == pytest.approx(fills[0].price, abs=1e-4) and sell["price"] == pytest.approx(fills[1].price, abs=1e-4)
    assert buy["bar"][2] <= buy["price"] <= buy["bar"][1]
    assert sell["pnl_pct"] == 2.0


def test_fill_booked_at_candle_start_belongs_to_the_close(state):
    """Das Journal trägt beim Lauf nach Börsenschluss die Startzeit der Tageskerze, gehandelt wurde zum Schlusskurs."""
    buy, sell = data_for(state).info("AAA")["fills"]
    assert buy["at_close"] is True and sell["at_close"] is False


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
    chart = export_html(data_for(state), tmp_path / "chart.html").read_text()
    dash = build_dashboard(state, ["AAA", "BBB"], lambda s: make_bars(), tmp_path / "dash.html").read_text()
    for html in (chart, dash):
        assert EVIL not in html and "alert(1)" in html
        assert not re.search(r"__[A-Z_]+__", html.split("<script", 1)[0])
    js = (ASSETS / "chart.js").read_text()
    assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(", js)


def test_dashboard_survives_chart_failure(state, monkeypatch):
    monkeypatch.setattr("trbstfa.dashboard.static_payload", lambda *a: 1 / 0)
    html = build_dashboard(state, ["AAA"], lambda s: make_bars()).read_text()
    assert "Chart konnte nicht berechnet werden: ZeroDivisionError" in html


@pytest.mark.skipif(not shutil.which("node"), reason="node fehlt")
def test_javascript_parses():
    subprocess.run(["node", "--check", str(ASSETS / "chart.js")], check=True)


@pytest.fixture
def server(state, tmp_path):
    srv = ChartServer(data_for(state), tmp_path / "notizen.jsonl").start()
    yield srv
    srv.stop()


def call(server, path, body=None, **headers):
    request = urllib.request.Request(f"http://127.0.0.1:{server.port}{path}", None if body is None else json.dumps(body).encode(), headers)
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=10) as res:
            return res.status, res.read().decode()
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode()


def test_page_is_open_but_holds_no_data_and_no_token(server):
    status, html = call(server, "/")
    assert status == 200 and server.token not in html and "trade-1" not in html
    assert server.url("AAA").split("#")[0] == f"http://127.0.0.1:{server.port}/"


def test_api_needs_token_host_and_origin(server):
    ok = {"X-TRB-Token": server.token}
    assert call(server, "/api/overview", **ok)[0] == 200
    assert call(server, "/api/overview")[0] == 403
    assert call(server, "/api/overview", **{"X-TRB-Token": "falsch"})[0] == 403
    assert call(server, "/api/overview", **ok, Host="boese.example")[0] == 403
    assert call(server, "/api/overview", **ok, Origin="https://boese.example")[0] == 403
    assert call(server, "/api/notes", {"symbol": "AAA", "text": "x"})[0] == 403


def test_note_is_saved_with_place_and_context(server):
    ok = {"X-TRB-Token": server.token, "Content-Type": "application/json"}
    anchor = {"time": "2026-12-18", "price": 120.5, "timeframe": "1d", "kind": "trade", "ref": "trade-1"}
    status, body = call(server, "/api/notes", {"symbol": "AAA", "text": "Warum?", "anchor": anchor, "context": {"kurs_jetzt": 1}}, **ok)
    assert status == 201 and json.loads(body)["anchor"] == anchor
    notes = json.loads(call(server, "/api/notes?symbol=AAA", **ok)[1])
    assert [(n["text"], n["status"]) for n in notes] == [("Warum?", "offen")]
    assert json.loads(call(server, "/api/notes?symbol=BBB", **ok)[1]) == []
    assert call(server, "/api/notes", {"symbol": "ZZZ", "text": "x"}, **ok)[0] == 400
    assert call(server, "/api/notes", {"symbol": "AAA", "text": "  "}, **ok)[0] == 400


def test_api_delivers_frames_and_rejects_unknown(server):
    ok = {"X-TRB-Token": server.token}
    assert json.loads(call(server, "/api/symbol?symbol=AAA", **ok)[1])["fills"][0]["side"] == "kauf"
    assert json.loads(call(server, "/api/frame?symbol=AAA&tf=5m", **ok)[1])["tf"] == "5m"
    assert call(server, "/api/symbol?symbol=ZZZ", **ok)[0] == 404
    assert call(server, "/api/frame?symbol=AAA&tf=3d", **ok)[0] == 400
