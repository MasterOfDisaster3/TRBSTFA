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
    assert [(s["stand"], s["pausiert_weil"]) for s in got["aktiv"]] == [("pausiert", "9355 Trades seit 2003, je Trade 0,40 % schlechter als der Markt"), ("erprobung", None)]
    assert got["pruefung"][0]["strategien"] == 1
    assert [g["einsatz"] for g in got["gelernt"]] == ["Verwendet er nicht mehr"]


def test_a_paused_strategy_without_a_written_reason_still_shows(state):
    assert strategien.overview(state(repertoire={"AAA": {"aufwaerts": entry(stand="pausiert")}}))["aktiv"][0]["pausiert_weil"] == ""


def test_experiments_are_private_and_sorted_by_what_came_of_them(state, tmp_path):
    folder, path = state(repertoire={"AAA": {"aufwaerts": entry()}}), tmp_path / "data" / "versuche.jsonl"
    first = versuchsbuch.eintragen(path, "bedingung", "Nach drei roten Tagen steigt der Kurs", "RSI(2) < 10", ["a"], "nicht besser als Zufall",
                                   {"tage": 5, "faelle": 1840, "danach_pct": 0.31, "sonst_pct": 0.28, "vorsprung_pct": 0.03, "zufall_p": 0.41}, "aufwaerts")
    versuchsbuch.lehre(path, first["id"], "Drei rote Tage allein sagen nichts voraus.")
    versuchsbuch.eintragen(path, "bedingung", "Zu seltenes Muster", "RSI(2) < 1", ["b"], "zu wenige Fälle", {})
    versuchsbuch.eintragen(path, "schlusspruefung", "Rücksetzer mit Volumen", "rsi_reversion(4, 18, 70)", ["c"], "bestanden",
                           {"trades": 311, "netto_je_trade_pct": 0.42, "vorsprung_je_trade_pct": 0.31, "zufall_p": 0.004, "bestanden": True})
    got = strategien.overview(folder, versuche=path)["versuche"]
    assert (got["anzahl"], got["fazit"]) == (2, "3 Ideen geprüft: 1 funktioniert nicht, 2 sind noch offen.")
    assert [(g["stand"], len(g["zeilen"])) for g in got["gruppen"]] == [("offen", 2), ("durchgefallen", 1)]
    newest, rare, old = [v for g in got["gruppen"] for v in g["zeilen"]]
    assert newest["urteil"] == "Bestanden" and newest["zahlen"] == [
        ["Geprüfte Käufe", "311"], ["Ergebnis je Kauf nach Kosten", "+0,42 %"], ["Verglichen mit dem Markt", "0,31 % besser"],
        ["Könnte es bloß Glück sein?", *strategien.luck(0.004)]]
    assert rare["zahlen"] == [] and old["lehre"] == "Drei rote Tage allein sagen nichts voraus."
    assert ["Geprüfte Fälle", "1.840"] in old["zahlen"] and ["Kursänderung nach 5 Tagen", "+0,31 %"] in old["zahlen"]
    assert old["zahlen"][-1][:2] == ["Könnte es bloß Glück sein?", "Gut möglich"] and "in 41 von 100 Fällen" in old["zahlen"][-1][2]
    payload = app_payload(AppData(folder, [], lambda s: []))
    assert payload["strategien"]["versuche"] is None and "drei roten Tagen" not in json.dumps(payload, ensure_ascii=False)


def test_an_idea_shows_how_many_variants_came_before(state, tmp_path):
    path = tmp_path / "data" / "ideen.jsonl"
    ideas.queue_idea(path, StrategySpec("rsi_reversion", (4, 18, 70)), "Rücksetzer mit Volumen", versuche=12, zufall_p=0.03)
    idea = strategien.overview(state(), path)["pruefung"][0]
    assert (idea["versuche"], idea["glueck"][0]) == (12, "Möglich") and "in 3 von 100 Fällen" in idea["glueck"][1]


def test_luck_never_contradicts_its_own_number():
    assert "weniger als 1 von 100" in strategien.luck(0.004)[1]
    for p, word, often in ((0.05, "Eher nicht", "in 5 von"), (0.052, "Möglich", "in 6 von"), (0.25, "Möglich", "in 25 von"), (0.251, "Gut möglich", "in 26 von"),
                           (0.999, "Gut möglich", "in 99 von")):
        assert strategien.luck(p, confirmed=True)[0] == word and often in strategien.luck(p)[1]
    assert strategien.luck(0.01)[0] == "Möglich"  # noch auf keiner neuen Aktie bestätigt


def verdict(kind="strategie", judged="", new=None, **z):
    z = {"trades": 400, "netto_je_trade_pct": 0.4, "vorsprung_je_trade_pct": 0.3, "zufall_p": 0.1, **z, **({"gegenprobe": {"aktien": 301, "trades": 900, **new}} if new else {})}
    return strategien._verdict({"art": kind, "massstab": versuchsbuch.MASSSTAB, "urteil": judged, "zahlen": z})


def test_every_idea_gets_a_verdict_that_says_why():
    good = {"vorsprung_je_trade_pct": 0.2, "zufall_p": 0.2}
    for (group, text), stand, said in (
            (verdict(), strategien.OPEN, "Nicht bewiesen. Solche Käufe waren etwas besser"), (verdict(new=good), strategien.OPEN, "kann aber auch Glück sein"),
            (verdict("bedingung", zufall_p=0.01), strategien.OPEN, "Danach stiegen die Kurse etwas stärker"),
            (verdict(zufall_p=0.01, new={**good, "zufall_p": 0.04}), strategien.OPEN, "Vielversprechend, aber nicht bewiesen. Auch auf 301 neuen Aktien"),
            (verdict(zufall_p=0.01, new={**good, "zufall_p": 0.04, "trades": 12}), strategien.OPEN, "kann aber auch Glück sein"),
            (verdict(new={**good, "zufall_p": 0.77}), strategien.FAILED, "Wohl nur Glück. Durch reinen Zufall kommt man in 77 von 100"),
            (verdict(zufall_p=0.61, new=good), strategien.FAILED, "in 61 von 100"),  # der schlechtere der beiden Werte zählt
            (verdict(new={**good, "zufall_p": 0.9, "trades": 12}), strategien.OPEN, "Nicht bewiesen"),  # zwölf Trades sagen nichts
            (verdict(new={**good, "vorsprung_je_trade_pct": -0.1}), strategien.FAILED, "Auf 301 neuen Aktien war der Vorteil wieder weg"),
            (verdict(vorsprung_je_trade_pct=-0.1), strategien.FAILED, "nicht mehr, als der Markt"), (verdict(netto_je_trade_pct=-0.1), strategien.FAILED, "trotzdem Geld"),
            (verdict("bedingung", "Vorsprung kleiner als die Kosten"), strategien.FAILED, "kleiner als die Kosten"),
            (verdict(trades=12, zufall_p=None), strategien.OPEN, "zu selten"),
            (verdict("schlusspruefung", bestanden=True), strategien.OPEN, "Schlussprüfung bestanden"),
            (verdict("schlusspruefung", bestanden=False, trades=4), strategien.FAILED, "zu wenige Trades"),
            (verdict("schlusspruefung", bestanden=True, zufall_p=0.4), strategien.FAILED, "Wohl nur Glück")):
        assert group == stand and said in text, (group, text)


def test_a_later_check_has_the_last_word():
    row = {"art": "strategie", "massstab": versuchsbuch.MASSSTAB, "urteil": "", "zahlen": {"trades": 400, "vorsprung_je_trade_pct": 0.3, "zufall_p": 0.01}}
    for passed, stand in ((False, strategien.FAILED), (True, strategien.OPEN)):
        assert strategien._verdict({**row, "nachpruefung": {"bestanden": passed, "text": "Ab 2024 geprüft."}}) == (stand, "Ab 2024 geprüft.")
    assert strategien._verdict({**row, "nachpruefung": None})[1].startswith("Nicht bewiesen")


def test_an_idea_is_titled_with_what_was_learned(tmp_path):
    path = tmp_path / "versuche.jsonl"
    for n, said in enumerate(("", "Nach drei Verlusttagen steigen Aktien nicht stärker als sonst.")):
        row = versuchsbuch.eintragen(path, "bedingung", f"RSI(2) unter 10, Spiegelbild {n}", "RSI(2) < 10", [str(n)], "", {})
        versuchsbuch.lehre(path, row["id"], "p 0,41, nicht weiter verfolgen", said)
    simple, exact = strategien.experiments(path)["gruppen"][0]["zeilen"]
    versuchsbuch.nachpruefen(path, simple["id"], False, "An anderen Aktien war davon nichts zu sehen.")
    assert [(g["stand"], g["zeilen"][0]["fazit"]) for g in strategien.experiments(path)["gruppen"]][1] == (strategien.FAILED, "An anderen Aktien war davon nichts zu sehen.")
    assert (simple["titel"], simple["vermutung"]) == ("Nach drei Verlusttagen steigen Aktien nicht stärker als sonst.", "RSI(2) unter 10, Spiegelbild 1")
    assert (exact["titel"], exact["vermutung"], exact["lehre"]) == ("RSI(2) unter 10, Spiegelbild 0", "", "p 0,41, nicht weiter verfolgen")


def test_an_idea_says_whether_the_bot_uses_it(state, tmp_path):
    folder, path, own = state(), tmp_path / "data" / "versuche.jsonl", tmp_path / "data" / "ideen.jsonl"
    third = StrategySpec("sma_cross", (10, 40))
    for spec, regime in ((PULLBACK, "aufwaerts"), (SLOW, "abwaerts"), (third, "volatil"), (third, "aufwaerts")):
        numbers = {"trades": 400, "netto_je_trade_pct": 0.4, "vorsprung_je_trade_pct": 0.3, "zufall_p": 0.77, "strategie": spec.label()}
        versuchsbuch.eintragen(path, "strategie", spec.label(), "", [spec.label() + regime], "", numbers, regime)
    attempts(folder, (PULLBACK, "aufwaerts", "denker"), seen={f"{PULLBACK.label()}|aufwaerts": {"trades": 3, "vorsprung_pct": 0.4}}, gone=[
        ((SLOW, "abwaerts", "neu"), {"stand": "verworfen", "bis": "2026-12-30", "trades": 40, "grund": "40 Trades auf dem Papier, je Trade -0.71 % gegen den Markt"})])
    ideas.queue_idea(own, third, "Grund", experiment=True, marktlage="volatil")
    tried, failed = strategien.overview(folder, own, path)["versuche"]["gruppen"]
    assert [v["einsatz"] for v in tried["zeilen"]] == [
        "Startet nach dem nächsten Tagesabschluss.", "Läuft seit 29.12. im Paper-Trading. 3 Trades bisher, je Trade 0,40 % besser als der Markt."]
    assert "Wohl nur Glück" in tried["zeilen"][0]["fazit"]  # auch wer läuft, bekommt das ehrliche Urteil
    assert [v["fazit"].partition(".")[0].partition(":")[0] for v in failed["zeilen"]] == ["Wohl nur Glück", "Im Paper-Trading ausprobiert und aussortiert"]
    assert not any(v["einsatz"] for v in failed["zeilen"])


def test_figures_explain_themselves():
    z = {"tage": 5, "faelle": 90, "danach_pct": -0.2, "vorsprung_pct": -0.4, "zufall_p": 0.9, "kontrolle": {"abstand_je_jahr_pct": 1.2, "zufall_p": 0.01}}
    names = {row[0]: row[1:] for row in strategien._figures(z)}
    assert names["Verglichen mit dem Markt"] == ["0,40 % schlechter"] and "Könnte es bloß Glück sein?" not in names
    assert names["Liegt es am vermuteten Grund?"][0] == "Wohl ja" and "1,20 % besser" in names["Liegt es am vermuteten Grund?"][1]
    for control in ({"abstand_je_jahr_pct": -0.3, "zufall_p": 0.8}, {"abstand_je_jahr_pct": 0.3, "zufall_p": None}):
        assert strategien._figures({"kontrolle": control})[-1][1] == "Nicht belegt"


def test_technical_verdicts_are_put_plainly():
    plain = strategien._plain
    assert plain("Hält auch auf 12 neuen Aktien, Abstand zur Kontrolle größer als Zufall") == "Hält auch auf 12 neuen Aktien, und es liegt wohl wirklich am vermuteten Grund"
    assert plain("Auffälliger Vorsprung, bei 40 Versuchen aber nicht belegt") == "Auffälliger Vorsprung, kann bei 40 Versuchen aber ein Glückstreffer sein"
    assert plain("104 Trades seit 2003, -0.41 % je Trade gegen den Markt (Schnitt des Bausteins)") == \
        "104 Trades seit 2003, je Trade 0,41 % schlechter als der Markt (Durchschnitt ähnlicher Strategien)"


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
    assert running["kaufen"] == "wenn die Aktie in den letzten Tagen stark verloren hat" and running["genau"] == "RSI über 4 Tage fällt unter 18 (überverkauft)" and running["herkunft"] == "Idee der KI" and running["seit"]
    assert (dropped["stand"], dropped["grund"]) == ("verworfen", "40 Trades auf dem Papier, je Trade 0,71 % schlechter als der Markt")
    assert (waiting["titel"], waiting["marktlage"], waiting["stand"]) == ("Ruhiger Trend", "volatil", "wartet")
    assert len({t["id"] for t in got["testbetrieb"]}) == 3
    assert got["pruefung"] == []  # Versuche laufen ohne Laborprüfung
    payload = app_payload(AppData(folder, [], lambda s: []))
    assert [t["titel"] for t in payload["strategien"]["testbetrieb"]] == [
        "Kauft, wenn die Aktie in den letzten Tagen stark verloren hat", "Kauft, wenn die Aktie in den letzten 3 Wochen höher stand als im Schnitt der letzten 3 Monate"]
    assert not any(word in json.dumps(payload, ensure_ascii=False) for word in ("privater Grund", "noch ein Grund", "Ruhiger Trend"))


def test_a_sharpened_rule_names_where_it_comes_from(state):
    folder, rule = state(), testbetrieb.sharpen(PULLBACK, random.Random(3))
    attempts(folder, (rule, "volatil", "geschaerft"))
    book = json.loads((folder / "lernbuch.json").read_text())
    next(iter(book["versuche"].values()))["aus"] = PULLBACK.label()
    (folder / "lernbuch.json").write_text(json.dumps(book))
    row = strategien.overview(folder)["testbetrieb"][0]
    assert (row["herkunft"], row["aus"]) == ("Abwandlung", "Rücksetzer 4/18/70") and row["titel"].startswith("Kauft, wenn die Aktie")
    assert "Eigene Regel" not in row["titel"] + row["kaufen"] + row["genau"]


def test_attempts_that_read_the_same_are_numbered(state):
    folder = state()
    attempts(folder, *[(StrategySpec("rsi_reversion", (2, 10, out)), regime, "neu") for out, regime in ((60, "volatil"), (70, "volatil"), (60, "abwaerts"))])
    assert sorted(t["variante"] for t in strategien.overview(folder)["testbetrieb"]) == ["", "Variante 1 von 2", "Variante 2 von 2"]


def test_lessons_say_when_a_strategy_buys(state):
    change = lambda exit_, symbol: {"zeit": "2026-12-28T21:00:00+00:00", "strategie": f"rsi_reversion(2, 10, {exit_})|aufwaerts", "stand": "pausiert",
                                    "beleg": "9355 Trades seit 2003", "anzahl": 9355, "symbole": [symbol]}
    trade = {"id": "AAA:1", "symbol": "AAA", "kauf": "2026-12-18", "verkauf": "2026-12-24", "netto_pct": 1.98, "markt_pct": None, "gebuehren": 1.0, "pnl": 9.0}
    got = strategien.overview(state(lernbuch={"aenderungen": [change(50, "AAA"), change(70, "BBB")], "trades": [trade]}))["gelernt"]
    lesson = next(g for g in got if g["strategie"])
    assert lesson["text"] == "Im Aufwärtstrend zu kaufen, wenn die Aktie in den letzten zwei, drei Tagen fast nur verloren hat, lohnt sich nicht."
    assert (lesson["varianten"], lesson["symbole"]) == (2, ["AAA", "BBB"]) and len(got) == 3  # derselbe Satz steht einmal da
    assert any(g["beleg"].startswith("Gekauft 18.12., verkauft 24.12.") for g in got)  # Daten behalten ihren Punkt


def test_a_reason_cut_off_by_the_model_ends_with_a_whole_sentence(state):
    cut = "Azure wächst langsamer als erwartet und verliert Kunden an Google. " * 4 + "Die Tatsache, dass der Abstand kleiner wurde, deutet auf wettbewerbsr"
    reasons = {"AAA": cut[:300].ljust(300, "x"), "BBB": "Kurz und ohne Punkt", "CCC": "lang " * 60 + "abgebr"}
    got = strategien.overview(state(runner={"relab_pending": {s: {"since": "2026-12-28T21:00:00+00:00", "reason": r} for s, r in reasons.items()}}))["pruefung"]
    said = {p["symbol"]: p["grund"] for p in got}
    assert said["AAA"].endswith("Kunden an Google.") and said["BBB"] == "Kurz und ohne Punkt" and said["CCC"].endswith("lang …")


def test_only_the_latest_discarded_attempts_are_listed(state):
    folder = state()
    attempts(folder, gone=[((StrategySpec("sma_cross", (5, n)), "volatil", "neu"), {"stand": "verworfen", "bis": "2026-12-30", "trades": 0, "grund": ""})
                           for n in range(20, 20 + strategien.MAX_GONE + 5)])
    assert len(strategien.overview(folder)["testbetrieb"]) == strategien.MAX_GONE
