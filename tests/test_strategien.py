"""Strategien zum Anzeigen: im Einsatz, in Prüfung, verworfen."""

import json
import random

import pytest

from trbstfa import ideas, strategien, testbetrieb
from trbstfa.app import AppData, app_payload, feed
from trbstfa.assistant import versuchsbuch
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


def test_paused_strategies_tell_why_and_do_not_count_as_in_use(state):
    change = {"zeit": "2026-12-28T21:00:00+00:00", "strategie": "rsi_reversion(2, 10, 50)|aufwaerts", "stand": "pausiert",
              "beleg": "9355 Trades seit 2003, -0,40 % je Trade gegen den Markt", "anzahl": 9355, "symbole": ["AAA"]}
    got = strategien.overview(state(repertoire={"AAA": {"aufwaerts": entry(stand="pausiert"), "volatil": entry()}}, lernbuch={"aenderungen": [change]},
                                    runner={"relab_pending": {"AAA": {"since": "2026-12-28T21:00:00+00:00", "reason": "Neue Zahlen"}}}))
    assert [(s["stand"], s["pausiert_weil"]) for s in got["aktiv"]] == [("pausiert", change["beleg"]), ("erprobung", None)]
    assert got["pruefung"][0]["strategien"] == 1


def test_a_paused_strategy_without_a_written_reason_still_shows(state):
    assert strategien.overview(state(repertoire={"AAA": {"aufwaerts": entry(stand="pausiert")}}))["aktiv"][0]["pausiert_weil"] == ""


def test_experiments_are_private_and_newest_first(state, tmp_path):
    folder, path = state(repertoire={"AAA": {"aufwaerts": entry()}}), tmp_path / "data" / "versuche.jsonl"
    first = versuchsbuch.eintragen(path, "bedingung", "Nach drei roten Tagen steigt der Kurs", "RSI(2) < 10", ["a"], "nicht besser als Zufall",
                                   {"tage": 5, "faelle": 1840, "danach_pct": 0.31, "sonst_pct": 0.28, "vorsprung_pct": 0.03, "zufall_p": 0.41}, "aufwaerts")
    versuchsbuch.lehre(path, first["id"], "Drei rote Tage allein sagen nichts voraus.")
    versuchsbuch.eintragen(path, "bedingung", "Zu seltenes Muster", "RSI(2) < 1", ["b"], "zu wenige Fälle", {})
    versuchsbuch.eintragen(path, "schlusspruefung", "Rücksetzer mit Volumen", "rsi_reversion(4, 18, 70)", ["c"], "bestanden",
                           {"trades": 311, "netto_je_trade_pct": 0.42, "vorsprung_je_trade_pct": 0.31, "zufall_p": 0.004, "bestanden": True})
    got = strategien.overview(folder, versuche=path)["versuche"]
    assert (got["anzahl"], got["bestanden"], [v["art"] for v in got["zeilen"]]) == (2, 1, ["schlusspruefung", "bedingung", "bedingung"])
    newest, rare, old = got["zeilen"]
    assert newest["urteil"] == "Bestanden" and newest["zahlen"] == [
        ["Geprüfte Käufe", "311"], ["Nach Kosten je Kauf", "+0,42 %"], ["Vorsprung je Kauf", "+0,31 %"], ["So gut auch per Zufall", "in unter 1 % der Fälle"]]
    assert rare["zahlen"] == [] and old["lehre"] == "Drei rote Tage allein sagen nichts voraus."
    assert ["Kurs nach 5 Tagen", "+0,31 %"] in old["zahlen"] and ["So gut auch per Zufall", "in 41 % der Fälle"] in old["zahlen"]
    payload = app_payload(AppData(folder, [], lambda s: []))
    assert payload["strategien"]["versuche"] is None and "drei roten Tagen" not in json.dumps(payload, ensure_ascii=False)


def test_an_idea_shows_how_many_variants_came_before(state, tmp_path):
    path = tmp_path / "data" / "ideen.jsonl"
    ideas.queue_idea(path, StrategySpec("rsi_reversion", (4, 18, 70)), "Rücksetzer mit Volumen", versuche=12, zufall_p=0.03)
    idea = strategien.overview(state(), path)["pruefung"][0]
    assert (idea["versuche"], idea["zufall"]) == (12, "in 3 % der Fälle")


def attempts(folder, *rows, gone=(), seen=None, runner=None):
    """lernbuch.json mit Versuchen aus dem Testbetrieb: (Strategie, Marktlage, Herkunft)."""
    make = lambda spec, regime, origin, **more: {"family": spec.family, "params": list(spec.params), "marktlage": regime, "herkunft": origin,
                                                 "seit": "2026-12-29", "stand": "laeuft", **more}
    pool = {f"{r[0].label()}|{r[1]}": make(*r) for r in rows}
    (folder / "lernbuch.json").write_text(json.dumps({"versuche": pool, "verworfen": [make(*r, **more) for r, more in gone], "beobachtet": seen or {}}))
    (folder / "runner.json").write_text(json.dumps(runner or {}))


PULLBACK, SLOW = StrategySpec("rsi_reversion", (4, 18, 70)), StrategySpec("sma_cross", (15, 60))


def test_attempts_show_names_and_reasons_only_on_the_own_machine(state, tmp_path):
    folder, path = state(), tmp_path / "data" / "ideen.jsonl"
    attempts(folder, (PULLBACK, "aufwaerts", "denker"), gone=[((SLOW, "abwaerts", "neu"), {"stand": "verworfen", "bis": "2026-12-30", "trades": 40,
             "netto_pct": -0.5, "vorsprung_pct": -0.71, "grund": "40 Trades auf dem Papier, je Trade -0.71 % gegen den Markt"})],
             seen={f"{PULLBACK.label()}|aufwaerts": {"trades": 3, "laufend": 1, "netto_pct": 0.5, "vorsprung_pct": 0.4}},
             runner={"open": {"AAA": {"strategy": PULLBACK.label(), "regime": "aufwaerts", "versuch": True}}})
    ideas.queue_idea(path, PULLBACK, "privater Grund", name="Rücksetzer mit Volumen", experiment=True)
    ideas.finish_idea(path, ideas.chat_ideas(path)[0]["id"], [], 0)
    ideas.queue_idea(path, SLOW, "noch ein Grund", name="Ruhiger Trend", experiment=True, marktlage="volatil")
    got = strategien.overview(folder, path)
    running, dropped, waiting = got["testbetrieb"]
    assert (running["titel"], running["warum"], running["trades"], running["laufend"], running["kaeufe"]) == ("Rücksetzer mit Volumen", "privater Grund", 3, 1, 1)
    assert running["kaufen"] == "RSI über 4 Tage fällt unter 18 (überverkauft)" and running["herkunft"] == "Idee der KI" and running["seit"]
    assert (dropped["stand"], dropped["grund"]) == ("verworfen", "40 Trades auf dem Papier, je Trade -0,71 % gegen den Markt")
    assert (waiting["titel"], waiting["marktlage"], waiting["stand"]) == ("Ruhiger Trend", "volatil", "wartet")
    assert len({t["id"] for t in got["testbetrieb"]}) == 3
    assert got["pruefung"] == []  # Versuche laufen ohne Laborprüfung
    payload = app_payload(AppData(folder, [], lambda s: []))
    assert [t["titel"] for t in payload["strategien"]["testbetrieb"]] == ["Rücksetzer 4/18/70", "Trendfolge 15/60"]
    assert not any(word in json.dumps(payload, ensure_ascii=False) for word in ("privater Grund", "noch ein Grund", "Ruhiger Trend"))


def test_a_sharpened_rule_names_where_it_comes_from(state):
    folder, rule = state(), testbetrieb.sharpen(PULLBACK, random.Random(3))
    attempts(folder, (rule, "volatil", "geschaerft"))
    book = json.loads((folder / "lernbuch.json").read_text())
    next(iter(book["versuche"].values()))["aus"] = PULLBACK.label()
    (folder / "lernbuch.json").write_text(json.dumps(book))
    row = strategien.overview(folder)["testbetrieb"][0]
    assert row["herkunft"] == "Geschärft aus Rücksetzer 4/18/70" and "Eigene Regel" not in row["titel"] + row["kaufen"]


def test_only_the_latest_discarded_attempts_are_listed(state):
    folder = state()
    attempts(folder, gone=[((StrategySpec("sma_cross", (5, n)), "volatil", "neu"), {"stand": "verworfen", "bis": "2026-12-30", "trades": 0, "grund": ""})
                           for n in range(20, 20 + strategien.MAX_GONE + 5)])
    assert len(strategien.overview(folder)["testbetrieb"]) == strategien.MAX_GONE
