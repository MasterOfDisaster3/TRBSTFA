"""Werkstatt der KI: erkennt sie Zufall als Zufall, findet sie einen echten Vorteil, bleiben die Prüfjahre verdeckt?"""

import json
import math
import random
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import fmean
from unittest import mock

from test_assistant import Script, home_in

from trbstfa import ideas, rules, testbetrieb, view, werkstatt
from trbstfa.assistant import forschung, present, prompt, thinker, versuchsbuch
from trbstfa.assistant.session import Text, ToolCall
from trbstfa.assistant.tools import Toolbox
from trbstfa.backtest import run
from trbstfa.fees import FeeModel
from trbstfa.models import Bar
from trbstfa.strategies import StrategySpec

GEFALLEN = {"links": {"groesse": "veraenderung_pct", "n": 3}, "vergleich": "<", "rechts": -4}


def markt(seed: int, vorteil: float = 0.0, aktien: int = 12, bis: datetime | None = None, tage: int = 2515, gleichlauf: float = 0.009,
          erholung: float = 0.0) -> dict[str, list[Bar]]:
    """Zufallskurse mit gemeinsamem Markt. vorteil: So viel steigt eine Aktie am Tag nach drei schwachen Tagen zusätzlich (nur bis `bis`).
    erholung: So viel steigen alle zusammen, wenn der Markt drei schwache Tage hatte."""
    r, day, days = random.Random(seed), datetime(2016, 12, 29, 14, 30, tzinfo=timezone.utc), []
    while len(days) < tage:
        if day.weekday() < 5:
            days.append(day)
        day += timedelta(days=1)
    gemeinsam = [r.gauss(0.0003, gleichlauf) for _ in days]
    for t in range(8, len(days)):
        gemeinsam[t] += erholung if any(sum(gemeinsam[k - 3:k]) < -0.02 for k in range(t - 4, t + 1)) else 0.0
    out = {}
    for i in range(aktien):
        c, schluss, bars, eigen = 100.0, [], [], r.uniform(0.01, 0.018)
        for t, tag in enumerate(days):
            schub = vorteil if t > 8 and (bis is None or tag < bis) and any(schluss[k] / schluss[k - 3] - 1 < -0.04 for k in range(t - 5, t)) else 0.0
            o, c = c, c * math.exp(gemeinsam[t] + r.gauss(0, eigen) + schub)
            bars.append(Bar(tag, o, max(o, c) * 1.003, min(o, c) * 0.997, c, 1e6))
            schluss.append(c)
        out[f"S{i}"] = bars
    return out


def regel(schwelle=-4, extra=None) -> dict:
    kauf = {"links": {"groesse": "veraenderung_pct", "n": 3}, "vergleich": "<", "rechts": schwelle}
    return {"name": "Drei schwache Tage", "einstieg": {"alle": [kauf, extra]} if extra else kauf,
            "ausstieg": {"links": {"groesse": "veraenderung_pct", "n": 3}, "vergleich": ">", "rechts": 0}}


class MeasureTest(unittest.TestCase):
    def test_pure_chance_does_not_look_like_skill(self):
        """Ohne Muster darf „p unter 5 %“ nur in etwa jedem zwanzigsten Fall vorkommen, sonst lernt die KI Unsinn."""
        ps = []
        for seed in range(12):
            w = werkstatt.Werkstatt(markt(seed, aktien=8), 0.08)
            for grenze in (-6, -4, -2):
                node = rules.bedingung({**GEFALLEN, "rechts": grenze})
                ps += [z["zufall_p"] for z in w.vermutung(node)["danach"]]
        self.assertGreater(len(ps), 100)
        self.assertLess(sum(p < 0.05 for p in ps) / len(ps), 0.12)
        self.assertTrue(0.3 < sum(p < 0.5 for p in ps) / len(ps) < 0.7)

    def test_calendar_and_market_conditions_are_measured_fairly(self):
        """Sie treffen viele Aktien am selben Tag. Zählte jede Aktie als eigener Beleg, sähe Zufall wie ein Fund aus."""
        v = lambda groesse, op, rechts, **p: {"links": {"groesse": groesse, **p}, "vergleich": op, "rechts": rechts}
        lagen = [v("gegen_markt_pct", "<", -5, n=10), v("gegen_markt_pct", ">", 5, n=20),
                 {"alle": [v("marktbreite_pct", "<", 40, n=20), v("gegen_markt_pct", ">", 0, n=5)]},
                 {"alle": [v("tage_bis_monatsende", "<=", 2), v("abstand_hoch_pct", "<", -5, n=60)]},
                 {"alle": [v("monat", ">=", 11), v("gegen_markt_pct", "<", -8, n=60)]}]
        ps = []
        for seed in range(8):
            w = werkstatt.Werkstatt(markt(seed, aktien=24), 0.08)
            for lage in lagen:
                ps += [z["zufall_p"] for z in w.vermutung(rules.bedingung(lage))["danach"] if z["zufall_p"] is not None]
        self.assertGreater(len(ps), 120)
        self.assertLess(sum(p < 0.05 for p in ps) / len(ps), 0.12)
        self.assertTrue(0.3 < sum(p < 0.5 for p in ps) / len(ps) < 0.7, sum(p < 0.5 for p in ps) / len(ps))

    def test_market_breadth(self):
        kurse = markt(5, aktien=22, tage=700)
        breite = werkstatt.Markt(kurse).breite(50)
        tag = kurse["S0"][400].time.date()
        drueber = [bars[400].close > sum(b.close for b in bars[351:401]) / 50 for bars in kurse.values()]
        self.assertAlmostEqual(breite[tag], 100 * sum(drueber) / 22)
        self.assertNotIn(kurse["S0"][48].time.date(), breite)
        self.assertEqual(werkstatt.Markt(dict(list(kurse.items())[:5])).breite(50), {})  # fünf Aktien sind kein Markt

    def test_competitors_are_the_other_firms_of_the_group(self):
        kurse = markt(8, tage=600)
        namen = list(kurse)
        gruppen = {s: "A" if i < 5 else "B" for i, s in enumerate(namen[:-1])} | {namen[-2]: "C"}
        bericht = kurse[namen[1]][300].time.date()
        b = werkstatt.Branchen(gruppen, lambda: kurse, {namen[1]: {"bericht": [bericht]}, namen[7]: {"bericht": [bericht]}})
        eigene = kurse[namen[0]]
        branche, tage = b.fuer(namen[0], eigene), [k.time.date() for k in eigene]
        renditen = [fmean(kurse[s][t].close / kurse[s][t - 1].close - 1 for s in namen[1:5]) for t in range(1, 600)]
        self.assertAlmostEqual(branche["stand"][-1], math.prod(1 + x for x in renditen))
        self.assertIsNone(branche["stand"][0])  # am ersten Tag gibt es noch keine Rendite
        (tag, reaktion), = branche["berichte"]  # die eigene Branche, nicht die andere
        self.assertEqual(tag, tage[301])  # bekannt erst, wenn der Tag danach vorbei ist
        k, gesamt = kurse[namen[1]], werkstatt.Markt({s: kurse[s] for s in gruppen}).verlauf(kurse[namen[1]], kurse[namen[1]])
        self.assertAlmostEqual(reaktion, (k[301].close / k[299].close - gesamt[301] / gesamt[299]) * 100)
        self.assertEqual(b.fuer(namen[1], eigene)["berichte"], [])  # der eigene Bericht zählt nicht
        self.assertIsNone(b.fuer(namen[-1], eigene))  # Branche unbekannt
        self.assertIsNone(b.fuer(namen[-2], eigene))  # zu wenige Wettbewerber

    def test_who_joins_later_does_not_change_the_past(self):
        """Werte eines Tages bleiben gleich, wenn alle Kurse danach fehlen, auch wenn später weitere Wettbewerber dazukommen."""
        kurse = markt(9, tage=700, aktien=8)
        gruppen, eigene, schnitt = dict.fromkeys(list(kurse)[:-1], "A") | {"S7": "C"}, kurse["S0"], kurse["S0"][400].time
        for s, ab in (("S4", 250), ("S5", 450), ("S6", 450)):
            kurse[s] = kurse[s][ab:]
        gemeldet = {s: {"bericht": [b.time.date() for b in bars[20::40]]} for s, bars in kurse.items()}

        def werte(bis):
            pool = {s: k for s, bars in kurse.items() if (k := [b for b in bars if b.time <= bis])}
            b = werkstatt.Branchen(gruppen, lambda: pool, gemeldet)
            r = rules.Reihen(pool["S0"], branche=lambda: b.fuer("S0", pool["S0"]))
            return [r.wert(name, n=20)[:380] for name in ("branche_veraenderung_pct", "gegen_branche_pct", "branchenberichte_pct")]
        voll, gekuerzt = werte(eigene[-1].time), werte(schnitt)
        for a, b in zip(voll, gekuerzt):
            self.assertTrue(any(x is not None for x in a))
            self.assertEqual(a, b)

    def test_before_its_first_day_the_market_is_unknown(self):
        """Sonst sähe es aus, als hätte der Markt sich dort nicht bewegt."""
        kurse = markt(5, aktien=3, tage=700)
        frueh, spaet = kurse["S0"], {s: bars[400:] for s, bars in kurse.items()}
        m = werkstatt.Markt(spaet)
        verlauf = m.seit_beginn(frueh, m.verlauf(frueh, []))
        self.assertEqual({x is None for x in verlauf[:400]}, {True})
        self.assertNotIn(None, verlauf[401:])
        veraenderung = rules.Reihen(frueh, verlauf).wert("markt_veraenderung_pct", n=20)
        self.assertEqual((veraenderung[420], veraenderung[421] is None), (None, False))

    def test_the_bot_gets_no_rule_it_cannot_see(self):
        braucht = {**regel(), "einstieg": {"links": {"groesse": "gegen_markt_pct", "n": 5}, "vergleich": "<", "rechts": -5}}
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(ValueError, "Gesamtmarkt"):
            ideas.queue_idea(Path(folder) / "i.jsonl", ideas.choose(rule=braucht), "Schwäche", experiment=True)
        self.assertGreater(len(werkstatt.Werkstatt(markt(1, aktien=6), 0.08).bewerten(ideas.choose(rule=braucht)).trades), 30)

    def test_the_control_tells_whether_the_reason_matters(self):
        """Der eingebaute Vorteil folgt auf jeden Kursverlust. Gegen „nicht gefallen“ fällt er auf, der Freitag trägt nichts dazu bei."""
        w = werkstatt.Werkstatt(markt(1, vorteil=0.004, gleichlauf=0.003), 0.08)
        freitag = lambda op: rules.bedingung({"alle": [GEFALLEN, {"links": {"groesse": "wochentag"}, "vergleich": op, "rechts": 5}]})
        echt = w.vermutung(rules.bedingung(GEFALLEN), kontrolle=rules.bedingung({"nicht": GEFALLEN}))["gegen_kontrolle"][0]
        self.assertGreater(echt["abstand_je_jahr_pct"], 0.5)  # die Kontrolle beginnt oft kurz nach einem Verlust und bekommt etwas davon ab
        self.assertLess(echt["zufall_p"], 0.01)
        self.assertEqual(echt["jahre"], echt["jahre_im_plus"])
        scheinbar = w.vermutung(freitag("="), kontrolle=freitag("<"))
        self.assertLess(scheinbar["danach"][0]["zufall_p"], 0.05)
        self.assertGreater(scheinbar["gegen_kontrolle"][0]["zufall_p"], 0.05)
        self.assertNotIn("gegen_kontrolle", w.vermutung(rules.bedingung(GEFALLEN)))

    def test_a_real_edge_is_found(self):
        w = werkstatt.Werkstatt(markt(1, vorteil=0.004, gleichlauf=0.003), 0.08)
        nach_fuenf = w.vermutung(rules.bedingung(GEFALLEN))["danach"][0]
        self.assertGreater(nach_fuenf["vorsprung_pct"], 1)
        self.assertLess(nach_fuenf["zufall_p"], 0.001)
        e = w.bewerten(ideas.choose(rule=regel()))
        self.assertGreater(e.vorsprung, 0.5)
        self.assertLess(e.p, 0.05)

    def test_a_rebound_of_the_whole_market_is_no_find(self):
        """Nach einem Einbruch erholen sich alle. Wer dann irgendeine Aktie kauft, hat den Markt gekauft und kein Muster entdeckt."""
        w = werkstatt.Werkstatt(markt(3, erholung=0.004), 0.08)
        nach_fuenf = w.vermutung(rules.bedingung(GEFALLEN))["danach"][0]
        self.assertGreater(nach_fuenf["danach_pct"], 1)
        self.assertLess(abs(nach_fuenf["vorsprung_pct"]), 0.3)
        self.assertGreater(nach_fuenf["zufall_p"], 0.05)

    def test_a_single_stock_is_measured_against_the_others(self):
        kurse = markt(3)
        allein, alle = werkstatt.Werkstatt({"S0": kurse["S0"]}, 0.08, umfeld=kurse), werkstatt.Werkstatt(kurse, 0.08)
        self.assertEqual(allein.abschnitte()[0].markt, alle.abschnitte()[0].markt)
        self.assertEqual(set(werkstatt.Werkstatt({"S0": kurse["S0"]}, 0.08).abschnitte()[0].markt), {1.0})

    def test_trades_are_the_ones_of_the_backtest(self):
        a = werkstatt.Werkstatt(markt(5, aktien=1), 0.08).abschnitte()[0]
        spec = StrategySpec("rsi_reversion", (2, 30, 50))
        trades = a.trades(spec)
        wert = math.prod(1 + t.netto / 100 for t in trades)
        positionen, fills = a.planer.positions([s if i >= a.start else 0 for i, s in enumerate(a.signal(spec))])
        r = run(a.closes, positionen, a.start, len(a.closes), FeeModel(), fills=fills, fractional=True)
        self.assertGreater(len(trades), 10)
        self.assertAlmostEqual((wert - 1) * 100, r.net_return_pct, delta=0.3)

    def test_development_never_sees_the_sealed_years(self):
        kurse = markt(4, aktien=3)
        anders = {s: [b if b.time < werkstatt.GRENZE else Bar(b.time, 1, 1, 1, 1, 1) for b in bars] for s, bars in kurse.items()}
        for spec in (StrategySpec("sma_cross", (10, 50)), ideas.choose(rule=regel())):
            a, b = (werkstatt.Werkstatt(k, 0.08).bewerten(spec) for k in (kurse, anders))
            self.assertEqual(a.trades, b.trades)
            self.assertTrue(all(t.tag < werkstatt.GRENZE for t in a.trades))
            self.assertTrue(all(t.tag >= werkstatt.GRENZE for t in werkstatt.Werkstatt(kurse, 0.08).bewerten(spec, pruefen=True).trades))

    def test_variants_fill_the_placeholders(self):
        got = werkstatt.varianten({"parameter": ["$n", 20, "$hoch"]}, {"n": [2, 3], "hoch": [60, 70]})
        self.assertEqual([v["parameter"] for _, v in got], [[2, 20, 60], [2, 20, 70], [3, 20, 60], [3, 20, 70]])
        for vorlage, werte in (({"a": "$n"}, {}), ({"a": 1}, {"n": [1]}), ({"a": "$n"}, {"n": []}), ({"a": "$n"}, {"n": list(range(31))})):
            with self.assertRaises(ValueError):
                werkstatt.varianten(vorlage, werte)

    def test_prices_are_kept_and_survive_an_outage(self):
        with tempfile.TemporaryDirectory() as folder:
            bars, calls = markt(1, aktien=1, tage=5)["S0"], []
            holen = lambda s: calls.append(s) or bars
            self.assertEqual(werkstatt.laden(Path(folder), ["A", "A"], holen), ({"A": bars}, []))
            aus = mock.Mock(side_effect=OSError("kein Netz"))
            self.assertEqual(werkstatt.laden(Path(folder), ["A", "B"], aus, tage=0), ({"A": bars}, ["B"]))
            self.assertEqual(werkstatt.laden(Path(folder), ["C"], holen, sekunden=0), ({}, ["C"]))
            self.assertEqual(calls, ["A"])


class ToolTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = home_in(folder.name)

    def box(self, kurse):
        patch = mock.patch.object(forschung, "STUDY_UNIVERSE", list(kurse))
        patch.start()
        self.addCleanup(patch.stop)
        return Toolbox(self.home, view.Bars(self.home.state, lambda s: kurse[s]))

    def call(self, box, name, **args):
        text, ok = box.call(name, args)
        return (json.loads(text) if ok and text.startswith("{") else text), ok

    def test_from_the_idea_to_the_lab_with_a_lesson(self):
        box = self.box(markt(2, vorteil=0.008, gleichlauf=0.003))
        got, ok = self.call(box, "bedingung_pruefen", bedingung=GEFALLEN, vermutung="Notverkäufe werden aufgeholt")
        self.assertTrue(ok, got)
        self.assertIn("deutlicher Vorsprung", got["urteil"])
        platz = regel("$s")
        got, ok = self.call(box, "strategie_testen", regel=platz, varianten={"s": [-3, -4, -5]}, vermutung="Notverkäufe werden aufgeholt")
        self.assertTrue(ok, got)
        self.assertEqual([v["s"] for v in got["varianten"]], [-3, -4, -5])
        self.assertTrue(got["varianten_mit_vorsprung"].startswith("3 von 3"))
        self.assertEqual(versuchsbuch.anzahl(self.home.versuche), 4)
        nutzlos = {"links": {"groesse": "rsi", "n": 14}, "vergleich": "<", "rechts": 100}
        got, _ = self.call(box, "strategie_testen", regel=regel(extra=nutzlos), vermutung="mit RSI besser?")
        self.assertEqual(len(got["ohne_diese_bedingung"]), 2)
        self.assertEqual(got["ohne_diese_bedingung"]["RSI 14 liegt unter 100"]["trades"], got["ergebnis"]["trades"])
        got, ok = self.call(box, "strategie_vormerken", regel=regel(), warum="Notverkäufe")
        self.assertTrue(ok, got)
        self.assertTrue(got["schlusspruefung"]["bestanden"])
        idee = ideas.chat_ideas(self.home.ideas)[0]
        self.assertEqual(idee["versuche"], versuchsbuch.anzahl(self.home.versuche))
        self.assertLess(idee["zufall_p"], 0.05)
        self.assertFalse(self.call(box, "strategie_vormerken", regel=regel(), warum="noch einmal")[1])
        self.assertTrue(self.call(box, "lehre_festhalten", lehren=[{"versuch": got["schlusspruefung"]["versuch"], "lehre": "Panik wird aufgeholt", "einfach": "Nach Panik geht es hinauf."}])[1])
        self.assertFalse(self.call(box, "lehre_festhalten", lehren=[{"versuch": "gibtsnicht", "lehre": "x", "einfach": "x"}])[1])
        self.assertIn("Panik wird aufgeholt", prompt.situation(self.home))
        log, _ = self.call(box, "versuchsbuch")
        self.assertIn("Vorsprung", log["eintraege"][0])
        eintrag = self.call(box, "versuchsbuch", suche="Panik wird")[0]["eintraege"][0]
        self.assertEqual((eintrag["lehre"], eintrag["art"]), ("Panik wird aufgeholt", "schlusspruefung"))
        self.assertIn("fürs Labor", log["warten_auf_den_start"][0])
        self.assertIn("regel(", self.call(box, "versuchsbuch", suche="Notverkäufe")[0]["eintraege"][0]["zahlen"]["strategie"])
        self.assertEqual(list(self.home.state.iterdir()), [])  # state ist öffentlich, dort landet davon nichts

    def test_a_reason_the_price_does_not_show(self):
        """Nach einem Sturz geht es ohne Meldung aufwärts, mit Meldung nicht. Ohne die Meldungen fände das niemand."""
        r, kurse, gemeldet = random.Random(5), markt(5, tage=1700), {}
        for s, bars in kurse.items():
            gemeldet[s], mal, schub = [bars[0].time.date().isoformat()], 1.0, {}
            for t, b in enumerate(bars):
                if t % 41 == 30:
                    mal *= 0.9
                    if r.random() < 0.5:
                        gemeldet[s].append(b.time.date().isoformat())
                    else:
                        schub |= dict.fromkeys(range(t + 2, t + 12), 1.004)
                mal *= schub.get(t, 1.0)
                bars[t] = Bar(b.time, *(x * mal for x in (b.open, b.high, b.low, b.close)), b.volume)
        sturz = {"links": {"groesse": "veraenderung_pct", "n": 1}, "vergleich": "<", "rechts": -7}
        neu = {"links": {"groesse": "tage_seit_meldung"}, "vergleich": "<=", "rechts": 1}
        frage = dict(bedingung={"alle": [sturz, {"nicht": neu}]}, kontrolle={"alle": [sturz, neu]}, vermutung="Ohne Grund gefallen, also Not eines Verkäufers")
        text, ok = self.call(self.box(kurse), "bedingung_pruefen", **frage)
        self.assertFalse(ok)
        self.assertIn("keine Meldungen", text)
        (self.home.data / "meldungen.json").write_text(json.dumps({s: {"bericht": [], "meldung": m, "vorstand": []} for s, m in gemeldet.items()}))
        out, ok = self.call(self.box(kurse), "bedingung_pruefen", **frage)
        self.assertTrue(ok, out)
        zehn = next(z for z in out["danach"] if z["tage"] == 10)
        self.assertGreater(zehn["vorsprung_pct"], 1)
        self.assertLess(zehn["zufall_p"], 0.01)
        self.assertGreater(next(z for z in out["gegen_kontrolle"] if z["tage"] == 10)["abstand_je_jahr_pct"], 1)

    def test_another_control_counts_as_another_try(self):
        box, frage = self.box(markt(4, tage=1300)), dict(bedingung=GEFALLEN, vermutung="Drei schwache Tage")
        kontrolle = lambda tag: {"alle": [GEFALLEN, {"links": {"groesse": "wochentag"}, "vergleich": "=", "rechts": tag}]}
        versuch = lambda tag: self.call(box, "bedingung_pruefen", **frage, kontrolle=kontrolle(tag))[0]["versuch"]
        erster, zweiter = versuch(1), versuch(2)
        self.assertNotEqual(erster, zweiter)
        self.assertEqual([versuch(1), versuch(2)], [erster, zweiter])
        self.assertEqual(versuchsbuch.anzahl(self.home.versuche), 2)

    def test_an_edge_that_ended_fails_the_final_check_once(self):
        box = self.box(markt(3, vorteil=0.006, bis=werkstatt.GRENZE, gleichlauf=0.003))
        text, ok = self.call(box, "strategie_vormerken", regel=regel(), warum="hielt nur früher")
        self.assertFalse(ok)
        self.assertIn("Schlussprüfung nicht bestanden", text)
        self.assertEqual(ideas.chat_ideas(self.home.ideas), [])
        self.call(box, "strategie_vormerken", regel=regel(), warum="noch einmal")
        self.assertEqual(len(versuchsbuch.pruefungen(self.home.versuche)), 1)  # dieselbe Strategie bekommt keinen zweiten Blick
        self.assertTrue(self.call(box, "strategie_vormerken", regel=regel(), warum="Fabians Wunsch", trotzdem=True)[1])

    def test_a_weak_strategy_does_not_open_the_sealed_years(self):
        box = self.box(markt(2, aktien=6))
        text, ok = self.call(box, "strategie_vormerken", baustein="breakout", parameter=[20, 10], warum="Ausbruch")
        self.assertFalse(ok)
        self.assertIn("Schlussprüfung bleibt dafür zu", text)
        self.assertEqual(versuchsbuch.pruefungen(self.home.versuche), [])

    def test_an_experiment_needs_no_proof_and_leaves_the_sealed_years_closed(self):
        box = self.box({})
        text, ok = self.call(box, "experiment_starten", regel=regel(), marktlage="abwaerts", vermutung="Notverkäufe")
        self.assertEqual((ok, "lässt sich nicht sagen" in text), (False, True), text)  # ohne Kurse weiß niemand, ob es bloß Zufall wäre
        self.enterContext(mock.patch.object(forschung.Forschung, "_hoechstens_ein_viertel", return_value=None))
        got, ok = self.call(box, "experiment_starten", regel=regel(), marktlage="abwaerts", vermutung="Notverkäufe", trotzdem=True)
        self.assertTrue(ok, got)
        self.assertIn(f"nach {testbetrieb.WEAK_TRADES} Trades", got["gilt_als_widerlegt"])  # genau das, was der Testbetrieb auch tut
        self.assertTrue(self.call(box, "experiment_starten", regel=regel(), marktlage="volatil", vermutung="Notverkäufe", trotzdem=True)[1])
        self.assertFalse(self.call(box, "experiment_starten", regel=regel(), marktlage="volatil", vermutung="Notverkäufe", trotzdem=True)[1])
        rows = ideas.chat_ideas(self.home.ideas)
        self.assertEqual([(r["experiment"], r["marktlage"], r["zufall_p"]) for r in rows], [(True, "abwaerts", None), (True, "volatil", None)])
        self.assertEqual(versuchsbuch.pruefungen(self.home.versuche), [])

    def test_the_ai_reads_how_its_experiments_are_doing(self):
        self.enterContext(mock.patch.object(forschung.Forschung, "_hoechstens_ein_viertel", return_value=None))
        box, day, book = self.box({}), "2026-12-29", {}
        self.call(box, "experiment_starten", regel=regel(), marktlage="abwaerts", vermutung="Notverkäufe", trotzdem=True)
        idee = ideas.chat_ideas(self.home.ideas)[0]
        spec, other = StrategySpec.of(idee), StrategySpec("rsi_reversion", (2, 10, 60))
        testbetrieb.add_ideas(book, [(spec, idee["marktlage"])], "denker", day)
        testbetrieb.add_ideas(book, [(other, "volatil"), (other, "aufwaerts")], "modell", day)
        seen = {"trades": 31, "laufend": 2, "netto_pct": 0.5, "vorsprung_pct": 0.2, "t": None, "quartale": 1}
        book["beobachtet"] = {testbetrieb.key_of(spec.label(), "abwaerts"): seen, testbetrieb.key_of(other.label(), "volatil"): {**seen, "vorsprung_pct": -0.4}}
        testbetrieb.judge(book, day)
        (self.home.state / "lernbuch.json").write_text(json.dumps(book), encoding="utf-8")
        got = self.call(box, "versuchsbuch")[0]["experimente"]
        self.assertEqual(got["laufen_je_marktlage"], {"abwaerts": 1, "aufwaerts": 1})
        self.assertEqual(len(got["von_mir"]), 1)
        self.assertIn("(abwaerts): 31 Trades, 0,20 % gegen den Markt", got["von_mir"][0])
        self.assertIn("31 Trades auf dem Papier", got["zuletzt_verworfen"][0])
        hits = self.call(box, "versuchsbuch", suche="notverk")[0]["experimente"]["treffer"]
        self.assertEqual([(z["kennung"], z["meine_vermutung"], z["trades"]) for z in hits], [(spec.label(), "Notverkäufe", 31)])

    def test_missing_prices_are_explained(self):
        box = Toolbox(self.home, view.Bars(self.home.state, mock.Mock(side_effect=OSError("kein Netz"))))
        text, ok = self.call(box, "strategie_testen", baustein="sma_cross", parameter=[5, 20], vermutung="x")
        self.assertEqual((ok, "zu wenige Kurse" in text), (False, True))


class ResearchRoundTest(unittest.TestCase):
    def test_round_reads_the_log_and_continues_where_it_stopped(self):
        with tempfile.TemporaryDirectory() as folder:
            home = home_in(folder)
            for _ in range(2):
                provider = Script([ToolCall("1", "versuchsbuch", {})], [Text("Nichts bestanden. Als Nächstes Volumen.")])
                report = thinker.run(home, provider, auftrag="forschen")
                self.assertNotIn("fehler", report)
            erste = next(text for kind, text in provider.history if kind == "user")
            self.assertIn("Zeit zum Forschen", erste)
            self.assertIn("Als Nächstes Volumen.", erste)
            self.assertNotIn("Als Nächstes Volumen.", thinker._task(home))
            self.assertEqual(present.interventions(home)[0]["title"], "Forschung")
            self.assertIn("forschen", present.JOBS)


if __name__ == "__main__":
    unittest.main()
