"""App: Kontodaten, lokaler Server, Gespräch."""

import json
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from test_chart import NOW, make_bars, state  # noqa: F401  (state ist eine Fixture)
from trbstfa.app import AppData, AppServer, account, export_app, feed, thin_curve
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

    def send(self, text, sichtbar="", gesprochen=False):
        try:
            self.calls.append((text, sichtbar, *(["gesprochen"] if gesprochen else [])))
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


def test_recording_goes_to_the_whisper_of_this_machine(server, monkeypatch):
    from trbstfa.assistant import transcribe
    seen = []

    class Engine:
        name = "whisper-large-v3"
        warm = lambda self: seen.append("warm")
        transcribe = lambda self, path: seen.append(Path(path).suffix) or "Wie steht es?"
    ok = {"X-TRB-Token": server.token}
    monkeypatch.setattr(transcribe, "engine", lambda: None)
    assert json.loads(call(server, "/api/account", **ok)[1])["transcribe"] is False
    assert call(server, "/api/transcribe", {}, **ok)[0] == 501
    assert json.loads(call(server, "/api/sprache", **ok)[1])["hoeren"] is False
    monkeypatch.setattr(transcribe, "engine", Engine)
    assert json.loads(call(server, "/api/account", **ok)[1])["transcribe"] is True
    assert json.loads(call(server, "/api/sprache", **ok)[1]) == {"hoeren": True, "text": "whisper-large-v3 auf diesem Rechner"}
    assert json.loads(call(server, "/api/sprache/bereit", {}, **ok)[1]) == {"ok": True, "text": "whisper-large-v3 auf diesem Rechner", "hinweis": ""}
    for kind in ("audio/wav", "audio/webm;codecs=opus"):
        assert json.loads(call(server, "/api/transcribe", {}, **ok, **{"Content-Type": kind})[1]) == {"text": "Wie steht es?"}
    assert [s for s in seen if s != "warm"] == [".wav", ".webm"]
    call(server, "/api/chat/send", {"text": "Hallo", "gesprochen": True}, **ok)
    assert ("Hallo", "", "gesprochen") in server.chat.calls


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


def test_changes_by_the_thinker_show_only_on_the_own_machine(server, state, tmp_path):  # noqa: F811
    from trbstfa import tuning, universe
    universe.change(universe.default_path(state), "ausschliessen", ["BBB"], "Wunsch: keine Waffen")
    tuning.set_value(tuning.default_path(state), "mathe.gewicht", 0.8, "Schwankt mehr als gedacht", symbol="AAA")
    rows = [f for f in json.loads(call(server, "/api/account", **{"X-TRB-Token": server.token})[1])["feed"] if f["kind"] == "ki"]
    assert {(r["symbol"], r["title"]) for r in rows} == {("BBB", "Aktie ausgeschlossen"), ("AAA", "Positionsgröße")}
    assert "keine Waffen" in str(rows)
    html = export_app(server.data, tmp_path / "seite.html").read_text(encoding="utf-8")
    assert "keine Waffen" not in html and "Schwankt mehr" not in html


def test_strategies_need_the_token_and_arrive_complete(server):
    assert call(server, "/api/strategien")[0] == 403
    status, body, *_ = call(server, "/api/strategien", **{"X-TRB-Token": server.token})
    assert status == 200 and {"aktiv", "pruefung", "verworfen", "ohne", "gelernt"} <= set(json.loads(body))
    assert json.loads(body)["versuche"] == {"anzahl": 0, "bestanden": 0, "zeilen": []}


def test_news_do_not_push_the_lab_out_of_the_history(state):  # noqa: F811
    (state / "repertoire.json").write_text(json.dumps({"_history": [{"time": "2026-12-01T21:00:00+00:00", "symbol": "AAA", "regime": "volatil",
                                                                     "action": "neu", "strategy": "sma_cross(20, 50)", "note": ""}]}))
    news = [{"time": f"2026-12-{d:02}T{h:02}:00:00+00:00", "symbol": "AAA", "decision": "halten"} for d in range(2, 20) for h in range(24)]
    rows = feed(state, {"news_log": news})
    assert rows[-1]["kind"] == "labor" and len(rows) == 101


def test_curve_stays_small_but_keeps_recent_detail():
    from datetime import timedelta
    points = [(NOW - timedelta(minutes=5 * k), 10_000.0 + k) for k in range(12 * 24 * 90)][::-1]
    curve = thin_curve(points, NOW)
    assert len(curve) < 3000 and curve[-1] == [int(NOW.timestamp()), 10_000.0]
    assert curve == sorted(curve) and curve[-2][0] - curve[-3][0] == 300


def test_profile_page_changes_settings_and_never_returns_a_key(server, tmp_path, monkeypatch):
    monkeypatch.setenv("TRBSTFA_KEYSTORE", str(tmp_path / "schluessel.json"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr("trbstfa.vault.test", lambda access, value: True)
    ok = {"X-TRB-Token": server.token, "Content-Type": "application/json"}
    post = lambda action, body: json.loads(call(server, f"/api/profile/{action}", body, **ok)[1])
    read = lambda: json.loads(call(server, "/api/profile", **ok)[1])

    assert call(server, "/api/profile")[0] == 403 and call(server, "/api/profile/name", {"name": "x"})[0] == 403
    assert post("name", {"name": "Test"})["ok"] and read()["profil"]["name"] == "Test"

    assert post("handel", {"werte": {"horizont_tage": 90}})["ok"] and read()["handel"]["horizont_tage"] == 90
    first = post("handel", {"werte": {"risikostufe": 8}, "risiko": "ja"})  # nur ein echtes true gilt als Bestätigung
    assert not first["ok"] and first["warnung"] and read()["handel"]["risikostufe"] != 8
    assert post("handel", {"werte": {"risikostufe": 8}, "risiko": True})["ok"] and read()["handel"]["risikostufe"] == 8

    key = "sk-ant-api03-" + "geheim" * 6 + "WXYZ"
    answer = call(server, "/api/profile/schluessel", {"id": "anthropic", "wert": key}, **ok)[1]
    entry = next(z for z in read()["zugaenge"] if z["id"] == "anthropic")
    assert json.loads(answer)["ok"] and entry["gesetzt"] and entry["ende"] == "WXYZ"
    assert "geheim" not in answer + json.dumps(read())
    assert post("schluessel-loeschen", {"id": "anthropic"})["ok"]
    assert not next(z for z in read()["zugaenge"] if z["id"] == "anthropic")["gesetzt"]

    assert call(server, "/api/profile/handel", {}, **ok)[0] == 400 and call(server, "/api/profile/quatsch", {"a": 1}, **ok)[0] == 404


def test_exported_page_contains_no_profile(state, tmp_path):  # noqa: F811
    """Das tägliche Dashboard ist öffentlich: weder Name noch Zugänge noch Gedächtnis dürfen darin stehen."""
    from trbstfa.app import app_payload
    data = AppData(state, ["AAA"], lambda s: make_bars(), None, NOW)
    payload = app_payload(data)
    assert not {"profile", "profil", "zugaenge", "gedaechtnis"} & set(payload)
    assert "betrieb" not in payload["account"]  # nennt Ordner auf dem Rechner


def test_app_says_which_bot_is_running(server):
    now = json.loads(call(server, "/api/account", **{"X-TRB-Token": server.token})[1])
    assert set(now["betrieb"]) == {"ort", "wo", "seit", "fassung", "aktuell", "bots", "hinweise"} and now["mitteilungen"]["liste"] == []


class FakeEngines:
    """Steht für assistant.anbieter.Anbieter."""

    def __init__(self): self.calls = []
    def lesen(self): return {"rollen": [{"id": "gespraech", "name": "Gespräch", "reihenfolge": ["lokal"]}], "anbieter": []}

    def __getattr__(self, name):
        def record(*args):
            self.calls.append((name, *args))
            return {"ok": True, "text": "Erledigt.", "hinweis": ""}
        return record


def test_providers_are_switched_sorted_and_installed(server):
    ok = {"X-TRB-Token": server.token}
    server.engines = None
    assert json.loads(call(server, "/api/account", **ok)[1])["ki"] is False and call(server, "/api/ki", **ok)[0] == 404
    server.engines = FakeEngines()
    assert json.loads(call(server, "/api/account", **ok)[1])["ki"] is True
    assert call(server, "/api/ki")[0] == 403 and call(server, "/api/ki/aktion", {"id": "x", "aktion": "installieren"})[0] == 403
    assert json.loads(call(server, "/api/ki", **ok)[1])["rollen"][0]["id"] == "gespraech"
    for action, body in (("anbieter", {"id": "lokal", "an": "ja"}), ("anbieter", {"id": "lokal", "an": True}), ("modell", {"id": "lokal", "modell": "m"}),
                         ("reihenfolge", {"rolle": "gespraech", "ids": ["b", "a"]}), ("aktion", {"id": "claude-code", "aktion": "installieren"})):
        assert json.loads(call(server, f"/api/ki/{action}", body, **ok)[1])["ok"]
    assert server.engines.calls == [("schalten", "lokal", False), ("schalten", "lokal", True), ("modell", "lokal", "m"),
                                    ("reihenfolge", "gespraech", ["b", "a"]), ("aktion", "claude-code", "installieren")]
    assert call(server, "/api/ki/anbieter", {"an": True}, **ok)[0] == 400 and call(server, "/api/ki/quatsch", {"a": 1}, **ok)[0] == 404
