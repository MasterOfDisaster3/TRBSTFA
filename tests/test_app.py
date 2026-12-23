"""App: Kontodaten, lokaler Server, Gespräch."""

import json
import urllib.error
import urllib.request

import pytest

from test_chart import NOW, make_bars, state  # noqa: F401  (state ist eine Fixture)
from trbstfa.app import AppData, AppServer, account, thin_curve
from trbstfa.assistant.home import Home


class FakeChat:
    """Steht für assistant.web.Chat."""

    def __init__(self):
        self.calls, self.closed = [], False

    def start(self): self.calls.append("start")
    def stop_all(self): self.calls.append("stop_all")
    def stop(self): self.calls.append("stop")
    def neu(self): self.calls.append("neu")
    def status(self): return {"verbunden": True, "vorschlag": None}
    def verlauf(self): return []
    def befehle(self): return [{"id": "rundgang", "name": "Rundgang"}]
    def waehle(self, id): return {"ok": True, "text": id, "hinweis": ""}

    def entscheide(self, ja, risiko_bestaetigt=False, id=""):
        self.calls.append((ja, risiko_bestaetigt, id))
        return {"ok": True, "text": "Übernommen.", "hinweis": ""}

    def send(self, text, sichtbar=""):
        try:
            self.calls.append((text, sichtbar))
            yield {"art": "text", "text": "Grüß dich"}
            if text == "Fehler":
                raise RuntimeError("kaputt")
            yield {"art": "fertig", "hinweis": ""}
        finally:
            self.closed = True


@pytest.fixture
def server(state):  # noqa: F811
    data = AppData(state, ["AAA", "BBB"], lambda s: make_bars(), lambda s, interval: make_bars(78, 5), NOW)
    srv = AppServer(Home(state.parent / "config.toml", state), data, port=0, chat=FakeChat()).start()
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
    assert server.url() == f"http://127.0.0.1:{server.port}/#token={server.token}"
    assert server.url("chart", "AAA", "trade-1").endswith("&area=chart&symbol=AAA&focus=trade-1")


def test_api_needs_token_host_and_origin(server):
    ok = {"X-TRB-Token": server.token}
    server.last_seen = 0
    for path in ("/api/account", "/api/market", "/api/chat"):
        assert call(server, path)[0] == 403
    assert call(server, "/api/account", **{"X-TRB-Token": "falsch"})[0] == 403
    assert call(server, "/api/account", **ok, Host="boese.example")[0] == 403
    assert call(server, "/api/account", **ok, Origin="https://boese.example")[0] == 403
    assert call(server, "/api/notes", {"symbol": "AAA", "text": "x"})[0] == 403
    assert call(server, "/api/chat/send", {"text": "x"})[0] == 403
    assert server.last_seen == 0
    assert call(server, "/api/account", **ok)[0] == 200 and server.last_seen > 0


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
    assert set(json.loads(call(server, "/api/plans", **ok)[1])) == {"AAA", "BBB"}
    assert [w["symbol"] for w in json.loads(call(server, "/api/market", **ok)[1])["watch"]] == ["AAA", "BBB"]
    assert call(server, "/api/symbol?symbol=ZZZ", **ok)[0] == 404
    assert call(server, "/api/frame?symbol=AAA&tf=3d", **ok)[0] == 400


def test_chat_streams_and_is_always_released(server):
    ok = {"X-TRB-Token": server.token, "Content-Type": "application/json"}
    lines = lambda text: [json.loads(x) for x in call(server, "/api/chat/send", {"text": text, "sichtbar": "Aktie AAA"}, **ok)[1].splitlines()]
    assert lines("Hallo") == [{"art": "text", "text": "Grüß dich"}, {"art": "fertig", "hinweis": ""}]
    assert ("Hallo", "Aktie AAA") in server.chat.calls and server.chat.closed
    assert lines("Fehler")[-1] == {"art": "fehler", "text": "RuntimeError: kaputt", "hinweis": ""}
    assert json.loads(call(server, "/api/chat", **ok)[1])["befehle"][0]["id"] == "rundgang"


def test_proposal_needs_a_real_yes_and_its_id(server):
    """Nur ein echtes true gilt als Ja, und die Kennung des gezeigten Vorschlags geht immer mit."""
    ok = {"X-TRB-Token": server.token, "Content-Type": "application/json"}
    call(server, "/api/chat/entscheide", {"ja": "ja", "risiko": 1, "id": "abc"}, **ok)
    call(server, "/api/chat/entscheide", {"ja": True, "risiko": True, "id": "abc"}, **ok)
    assert [c for c in server.chat.calls if isinstance(c, tuple)] == [(False, False, "abc"), (True, True, "abc")]


def test_account_shows_start_free_money_and_return(state):  # noqa: F811
    (state / "broker.json").write_text(json.dumps({"cash": 9000.0, "positions": {"AAA": {
        "quantity": 10, "avg_price": 100.0, "stop_loss": 92.0, "take_profit": 130.0}}, "last_prices": {"AAA": 120.0}}))
    a = account(state, NOW)
    assert (a["start"], a["start_date"], a["cash"], a["invested"], a["total"]) == (10_000.0, "2026-12-01", 9000.0, 1200.0, 10_200.0)
    assert a["pnl"] == pytest.approx(200) and a["return_pct"] == pytest.approx(2.0)
    assert a["trades"][0]["side"] == "verkauf" and a["stats"]["realized"] == 5.0
    json.dumps(a, allow_nan=False)


def test_curve_stays_small_but_keeps_recent_detail():
    from datetime import timedelta
    points = [(NOW - timedelta(minutes=5 * k), 10_000.0 + k) for k in range(12 * 24 * 90)][::-1]
    curve = thin_curve(points, NOW)
    assert len(curve) < 3000 and curve[-1] == [int(NOW.timestamp()), 10_000.0]
    assert curve == sorted(curve) and curve[-2][0] - curve[-3][0] == 300
