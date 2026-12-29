"""Strategien zum Anzeigen: im Einsatz, in Prüfung, verworfen."""

import json

import pytest

from trbstfa import ideas, strategien
from trbstfa.app import AppData, app_payload, feed
from trbstfa.strategies import StrategySpec

RESULT = {"net_return_pct": 4.0, "buy_hold_pct": 30.0, "max_drawdown_pct": 2.5, "trades": 3, "fees_paid": 20.0, "sharpe": 1.0,
          "exposure_pct": 5.0, "win_rate_pct": 66.7, "max_losses_in_row": 1}


def entry(**more):
    return {"family": "rsi_reversion", "params": [2, 10, 50], "since": "2026-12-28T21:00:00+00:00", "test": RESULT, "train": RESULT,
            "test_buy_hold": {**RESULT, "net_return_pct": 9.0}, "robust_windows": [None, 3.0, -1.0, None],
            "widerlegt_wenn": {"verluste_in_folge": 3, "verlust_pct": -5.5}, **more}


def row(day, action, strategy=None, note="", regime="aufwaerts"):
    return {"time": f"2026-12-{day}T21:00:00+00:00", "symbol": "AAA", "regime": regime, "action": action, "strategy": strategy, "note": note}


@pytest.fixture
def state(tmp_path):
    folder = tmp_path / "state"
    folder.mkdir()

    def write(**files):
        for name, value in files.items():
            (folder / f"{name}.json").write_text(json.dumps(value))
        return folder
    return write


def test_everything_is_empty_before_the_first_run(state):
    got = strategien.overview(state())
    assert (got["aktiv"], got["verworfen"], got["pruefung"], got["ohne"], got["seit"], got["zuletzt"]) == ([], [], [], {}, None, None)
    assert got["ideen"] == {"geprueft": 0, "uebernommen": 0}


def test_active_strategy_shows_test_holding_doubt_and_paper(state):
    got = strategien.overview(state(repertoire={"AAA": {"aufwaerts": entry()}},
                                    runner={"regime_stats": {"AAA": {"aufwaerts": {"pnl": -2.0, "trades": 1, "return_pct": -0.2}}}}))
    s = got["aktiv"][0]
    assert (s["art"], s["test"]["netto_pct"], s["test"]["halten_pct"], s["test"]["durchgehend_pct"]) == ("Kurzer Rücksetzer", 4.0, 9.0, 30.0)
    assert s["zweifel"] == "Nur 3 Trades im Test. Das kann Zufall sein." and s["frueher"] == {"plus": 1, "von": 2}
    assert s["paper"] == {"trades": 1, "netto": -2.0} and s["widerlegt_wenn"] == "3 Verluste in Folge oder Verlust ab -5,5 %"
    assert s["stand"] == "erprobung" and s["beobachtet"] is None
    assert got["ohne"] == {"AAA": ["abwaerts", "seitwaerts", "volatil"]}


def test_a_well_tested_strategy_raises_no_doubt(state):
    many = {**RESULT, "trades": 40}
    got = strategien.overview(state(repertoire={"AAA": {"aufwaerts": entry(test=many, stand="bewaehrt"), "volatil": entry(stand="neuer Wert")}}))
    assert [(s["zweifel"] == "", s["stand"]) for s in got["aktiv"]] == [(True, "bewaehrt"), (False, "erprobung")]


def test_discarded_strategies_keep_their_name(state):
    """Das Labor schreibt beim Verwerfen keinen Namen, er ergibt sich aus der Zeile davor."""
    log = [row(20, "neu", "rsi_reversion(5, 20, 70)"), row(21, "behalten", "rsi_reversion(5, 20, 70)"),
           row(22, "verbessert", "sma_cross(20, 50)", "Ersetzt rsi_reversion(5, 20, 70)"),
           row(24, "verworfen", None, "Verworfen: Paper-Verlust -5.3 %"), row(25, "keine"), row(26, "verworfen", None, "Verworfen: besteht den Test nicht mehr")]
    folder = state(repertoire={"_history": log})
    gone, replaced = strategien.overview(folder)["verworfen"]  # die letzte Zeile hat keinen Vorgänger und bleibt weg
    assert (gone["kennung"], gone["grund"], gone["tage"], gone["ersetzt"]) == ("sma_cross(20, 50)", "Paper-Verlust -5,3 %", 2.0, None)
    assert (replaced["kennung"], replaced["tage"], replaced["ersetzt"]["art"]) == ("rsi_reversion(5, 20, 70)", 2.0, "Trendfolge")
    assert [f["code"] for f in feed(folder, {}) if f["title"] == "Strategie verworfen"] == [None, "sma_cross(20, 50)"]


def test_time_in_use_stays_open_when_the_start_is_unknown(state):
    log = [row(21, "behalten", "sma_cross(20, 50)"), row(22, "verworfen", "sma_cross(20, 50)", "Widerlegt: 3 Verlusttrades in Folge (Grenze 3)")]
    gone = strategien.overview(state(repertoire={"_history": log}))["verworfen"][0]
    assert gone["tage"] is None and gone["grund"] == "Widerlegt: 3 Verlusttrades in Folge (Grenze 3)"


def test_ideas_from_the_conversation_stay_on_the_own_machine(state):
    folder = state(repertoire={"AAA": {}}, runner={"relab_pending": {"AAA": {"since": "2026-12-28T22:00:00+00:00", "reason": ""}}},
                   ideas=[{"ideas": [{"strategy": "rsi_reversion(2, 10, 50)"}, {"strategy": "sma_cross(20, 50)"}]}])
    path = folder.parent / "data" / "ideen.jsonl"
    ideas.queue_idea(path, StrategySpec("rsi_reversion", (3, 12, 66)), "privater Grund")
    got = strategien.overview(folder, path)
    assert {(p["was"], p["grund"]) for p in got["pruefung"]} == {("aktie", "Neue Meldungen zur Firma"), ("idee", "privater Grund")}
    assert "privater Grund" not in json.dumps(app_payload(AppData(folder, [], lambda s: [], None)))
    ideas.finish_idea(path, ideas.chat_ideas(path)[0]["id"], [], 1)
    assert [p["was"] for p in strategien.overview(folder, path)["pruefung"]] == ["aktie"]


def test_newly_listed_stocks_follow_their_own_rules(state):
    assert strategien.overview(state(repertoire={"ANT": {}}, ipo={"ANT": {}}))["ohne"] == {}
