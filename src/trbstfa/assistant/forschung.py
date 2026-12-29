"""Werkzeuge, mit denen der Denker selbst forscht: Vermutung nachmessen, Strategie entwickeln, zur Prüfung geben, daraus lernen.

Gerechnet wird in werkstatt.py, festgehalten im Versuchsbuch. Die Prüfjahre bekommt er nur über `vormerken` zu sehen, je Strategie einmal.
"""

from __future__ import annotations

import json
import os
import time
from collections import Counter
from datetime import datetime, timezone

from .. import gegenprobe, rules, settings, testbetrieb, view, werkstatt
from ..data import fetch_long
from ..explain import strategy_text
from ..ideas import chat_ideas, choose, queue_idea, waiting
from ..risk_profile import profile
from ..schedule import evaluation_text
from ..strategies import RULE, StrategySpec
from ..study import STUDY_UNIVERSE
from . import versuchsbuch as buch
from .home import Home

LESART = ("Entwickelt wird nur mit Kursen vor {jahr}, die Jahre danach bleiben der Schlussprüfung beim Vormerken vorbehalten. vorsprung: was es mehr "
          "brachte als der Markt in denselben Tagen, der übliche Abstand der Aktie zum Markt abgezogen. zufall_p: Wahrscheinlichkeit, dass so ein Vorsprung ganz ohne Idee "
          "entsteht. Bei {n} Versuchen überzeugt erst ein Wert unter {grenze:.4f}.")
OHNE_KAUF = (" signale_ohne_kauf: Das Ziel war nicht doppelt so weit weg wie der Stop, oder der Kurs lag weniger als 1 % über dem Stop unter dem "
             "Tief der letzten zehn Tage.")
NEUE = (" gegenprobe: dieselbe Rechnung auf Aktien, die ich beim Entwickeln nie einzeln zu sehen bekomme, über viel mehr Jahre. Sie wiegt schwerer. "
        "Hält etwas nur hier und dort nicht, war es Zufall.")
NACHLADEN = 300  # Sekunden, bis fehlende Kurse noch einmal versucht werden


KI = "TRBSTFA_KI"


class Forschung:
    def __init__(self, home: Home, bars: view.Bars):
        self.home, self.bars = home, bars
        self.ki = os.environ.get(KI, "")  # wer gerade forscht, damit sich die Modelle vergleichen lassen (forscher.py)
        self._neue: tuple[object, gegenprobe.Gegenprobe | None] | None = None
        self._alle: tuple[object, float, list[str], werkstatt.Werkstatt] | None = None

    # Kurse

    def _werkstatt(self, symbol: str | None = None) -> tuple[werkstatt.Werkstatt, list[str]]:
        """Ohne Aktie: die beobachteten Aktien und dazu ein breiter Querschnitt, damit eine Regel nicht nur zu einer Handvoll passt."""
        max_stop = profile(settings.read(self.home.config).risk_level).stop_pct
        laden = lambda symbole: werkstatt.laden(self.home.data / "werkstatt", symbole, self.bars.fetch or fetch_long)
        if symbol:
            kurse, fehlt = laden([symbol])
            return werkstatt.Werkstatt(kurse, max_stop, umfeld={**self._werkstatt()[0].kurse, **kurse}), fehlt
        symbole = list(dict.fromkeys([*view.snapshot(self.home.state).watchlist, *STUDY_UNIVERSE]))
        key = (datetime.now(timezone.utc).date(), max_stop, *symbole)
        if self._alle is None or self._alle[0] != key:
            kurse, fehlt = laden(symbole)
            self._alle = key, time.monotonic(), fehlt, werkstatt.Werkstatt(kurse, max_stop)
        elif self._alle[2] and time.monotonic() - self._alle[1] > NACHLADEN:
            kurse, fehlt = laden(self._alle[2])
            if kurse:
                self._alle = key, time.monotonic(), fehlt, werkstatt.Werkstatt({**self._alle[3].kurse, **kurse}, max_stop)
            else:
                self._alle = key, time.monotonic(), fehlt, self._alle[3]
        return self._alle[3], self._alle[2]

    def _gegenprobe(self) -> gegenprobe.Gegenprobe | None:
        """Neue Aktien zum Nachrechnen, falls auf diesem Rechner welche liegen."""
        w, _ = self._werkstatt()
        if self._neue is None or self._neue[0] != w.max_stop:
            self._neue = w.max_stop, gegenprobe.laden(self.home.data / gegenprobe.ORDNER, w.kurse, w.max_stop)
        return self._neue[1]

    def _neu_gerechnet(self, spec: StrategySpec, lage: str | None, versuche: int) -> tuple[dict, werkstatt.Ergebnis | None]:
        """Eine Strategie auf den neuen Aktien, als Zeile für die KI."""
        g = self._gegenprobe()
        if g is None:
            return {}, None
        e = g.bewerten(spec, lage)
        zeile = {"aktien": len(g), "zeitraum": g.zeitraum(g.abschnitte()).partition(",")[0], **e.zeile()}
        if e.trades:
            zeile |= {"vorsprung_je_zeitfenster_pct": g.je_zeitfenster(e, g.abschnitte()),
                      "urteil": werkstatt.urteil(e.netto, e.vorsprung, e.p, len(e.trades), versuche)}
        return zeile, e

    def _lesart(self, versuche: int) -> str:
        return LESART.format(jahr=werkstatt.GRENZE.year, n=versuche, grenze=werkstatt.SIGNIFIKANT / versuche)

    # Werkzeuge

    def bedingung_pruefen(self, a: dict) -> object:
        node, lage = rules.bedingung(a["bedingung"]), a.get("marktlage")
        w, fehlt = self._werkstatt(a.get("symbol"))
        ergebnis = w.vermutung(node, lage)
        kennung = buch.kennung(buch.BEDINGUNG, rules.bedingung_json(node), lage, a.get("symbol"))
        n = buch.anzahl(self.home.versuche, [kennung])
        beste = min((z for z in ergebnis["danach"] if z["zufall_p"] is not None), key=lambda z: z["zufall_p"], default=None)
        urteil = "zu wenige Fälle für ein Urteil" if beste is None else (  # hier vor Kosten gerechnet, die muss der Vorsprung erst verdienen
            "Vorsprung kleiner als die Kosten" if 0 < beste["vorsprung_pct"] <= _kosten(w) else
            werkstatt.urteil(beste["danach_pct"], beste["vorsprung_pct"], beste["zufall_p"], beste["faelle"], n * len(werkstatt.HORIZONTE)))
        neu = {}
        if beste and not a.get("symbol") and (g := self._gegenprobe()):
            neu = {"aktien": len(g), **g.vermutung(node, lage)}
            dort = next((z for z in neu["danach"] if z["tage"] == beste["tage"]), None)
            if dort:
                urteil = gegenprobe.urteil(urteil, beste["vorsprung_pct"], beste["zufall_p"], dort["vorsprung_pct"], dort["zufall_p"], len(g),
                                           n * len(werkstatt.HORIZONTE), _kosten(w))
        row = self._eintragen(buch.BEDINGUNG, a["vermutung"], rules.bedingung_text(node), [kennung], urteil,
                              {**(beste or {}), **({"gegenprobe": {"aktien": len(g), **dort}} if neu and dort else {})}, lage)
        return {"versuch": row["id"], "bedingung": row["was"], **ergebnis, **({"gegenprobe": neu} if neu else {}), "urteil": urteil,
                "kosten_je_trade_pct": _kosten(w),
                "lesart": f"danach_pct: Kursänderung ab dem Schluss des Folgetags, ohne Stop, Ziel und Kosten. {self._lesart(n)}{NEUE if neu else ''}",
                **({"ohne_kurse": fehlt} if fehlt else {})}

    def _eintragen(self, *zeile) -> dict:
        return buch.eintragen(self.home.versuche, *zeile, ki=self.ki)

    def _messen(self, w: werkstatt.Werkstatt, a: dict, specs: list[tuple[dict, StrategySpec]]) -> tuple[werkstatt.Ergebnis, dict, list[dict], int]:
        """Rechnet alle Varianten auf den Entwicklungsjahren und trägt sie als einen Versuch ein. Gibt die beste zurück."""
        lage, symbol = a.get("marktlage"), a.get("symbol")
        kennungen = [buch.kennung(buch.STRATEGIE, spec.label(), lage, symbol) for _, spec in specs]
        n = buch.anzahl(self.home.versuche, kennungen)
        ergebnisse = [(belegung, w.bewerten(spec, lage)) for belegung, spec in specs]
        belegt = [e for _, e in ergebnisse if e.p is not None]
        beste = min(belegt, key=lambda e: e.p) if belegt else max((e for _, e in ergebnisse), key=lambda e: len(e.trades))
        urteil = werkstatt.urteil(beste.netto, beste.vorsprung, beste.p, len(beste.trades), n)
        neu, dort = self._neu_gerechnet(beste.spec, lage, n) if not symbol else ({}, None)
        if dort and dort.trades:
            urteil = gegenprobe.urteil(urteil, beste.vorsprung, beste.p, dort.vorsprung, dort.p, neu["aktien"], n)
        was = _kaufregel(beste.spec) + (f" (beste von {len(specs)} Varianten)" if len(specs) > 1 else "") + (f", nur {symbol}" if symbol else "")
        row = self._eintragen(buch.STRATEGIE, a.get("vermutung") or a.get("warum", ""), was, kennungen, urteil,
                              {**beste.zeile(), "strategie": beste.spec.label(), **({"gegenprobe": neu} if neu else {})}, lage)
        return beste, row, [{**belegung, **e.zeile()} for belegung, e in ergebnisse], n

    def testen(self, a: dict) -> object:
        vorlage = {"baustein": a.get("baustein"), "parameter": a.get("parameter"), "regel": a.get("regel")}
        specs, fehler = {}, None
        for belegung, v in werkstatt.varianten(vorlage, a.get("varianten")):
            try:
                specs.setdefault(choose(v["baustein"], v["parameter"], v["regel"]), belegung)
            except ValueError as exc:  # im Raster darf eine Kombination sinnlos sein, etwa schnell > langsam
                fehler = fehler or exc
        if not specs:
            raise fehler
        w, fehlt = self._werkstatt(a.get("symbol"))
        beste, row, tabelle, n = self._messen(w, a, [(b, s) for s, b in specs.items()])
        lage, kauf = a.get("marktlage"), strategy_text(beste.spec.family, beste.spec.params)
        out = {"versuch": row["id"], "strategie": beste.spec.title(), "kauf": kauf[0], "neues_signal_erst_nach": kauf[1], "verkauf": view.SELL_RULE,
               "zeitraum": w.zeitraum(w.abschnitte()), "kosten_je_trade_pct": _kosten(w), "ergebnis": {**beste.zeile(), **w.genauer(beste, lage)},
               **({"gegenprobe": row["zahlen"]["gegenprobe"]} if "gegenprobe" in row["zahlen"] else {}), "urteil": row["urteil"]}
        if len(tabelle) > 1:
            gut = sum(z.get("vorsprung_je_trade_pct", 0) > 0 for z in tabelle)
            out |= {"varianten": tabelle, "varianten_mit_vorsprung": f"{gut} von {len(tabelle)}. Taugt die Idee, tragen auch die Nachbarn der besten Variante."}
        elif teile := werkstatt.ohne_teile(beste.spec):
            out["ohne_diese_bedingung"] = {text: w.bewerten(spec, lage).zeile() for text, spec in teile}
        if a.get("symbol"):
            out["achtung"] = "Eine einzelne Aktie beweist nichts. Ohne symbol rechne ich über alle Aktien."
        return {**out, "lesart": self._lesart(n) + OHNE_KAUF + (NEUE if "gegenprobe" in out else ""), **({"ohne_kurse": fehlt} if fehlt else {})}

    def vormerken(self, a: dict) -> object:
        """Erst die Entwicklungsjahre, dann einmal die Prüfjahre, dann das Labor. Durchgefallenes geht nur auf Wunsch des Anwenders weiter."""
        spec, lage = choose(a.get("baustein"), a.get("parameter"), a.get("regel")), a.get("marktlage")
        if waiting(self.home.ideas, spec):
            raise ValueError("Genau diese Idee ist schon vorgemerkt")
        ergebnis = self._schlusspruefung(spec, lage, a)
        if not ergebnis["zahlen"]["bestanden"] and not a.get("trotzdem"):
            raise ValueError(f"Nicht vorgemerkt, Schlussprüfung nicht bestanden: {ergebnis['urteil']} ({_zahlen(ergebnis['zahlen'])}). Halte die Lehre mit "
                             f"lehre_festhalten fest (Versuch {ergebnis['id']}). Im Paper-Trading ausprobieren geht trotzdem, mit "
                             "experiment_starten. Dieselbe Regel leicht zu verbiegen, bis sie besteht, wäre Selbstbetrug: Jede Abwandlung ist eine neue "
                             "Prüfung und muss mehr leisten")
        row = queue_idea(self.home.ideas, spec, a["warum"], _widerlegt(a), _name(a), buch.anzahl(self.home.versuche),
                         ergebnis["zahlen"].get("zufall_p"), mehr={"ki": self.ki} if self.ki else None)
        return {"vorgemerkt": row["name"] or spec.title(), "schlusspruefung": {"versuch": ergebnis["id"], "urteil": ergebnis["urteil"],
                                                                              **{k: v for k, v in ergebnis["zahlen"].items() if k != "strategie"}},
                "gilt_als_widerlegt": row["widerlegt_wenn"],
                "was_jetzt_passiert": f"Das Labor testet sie beim nächsten Tagesabschluss ({evaluation_text(datetime.now(timezone.utc))}) an allen "
                                      "beobachteten Aktien und Marktlagen. Besteht sie, handelt der Bot sie ab dann im Paper-Trading. Sonst nicht."}

    def experiment_starten(self, a: dict) -> object:
        """Ohne Beweis ausprobieren. Die verdeckten Jahre bleiben dabei zu: Was zählt, sind Kurse, die noch niemand kennt."""
        spec, lage = choose(a.get("baustein"), a.get("parameter"), a.get("regel")), a.get("marktlage")
        if waiting(self.home.ideas, spec, lage, experiment=True):
            raise ValueError("Genau dieses Experiment wartet schon auf den Start")
        neu, dort = self._neu_gerechnet(spec, lage, buch.anzahl(self.home.versuche))
        if dort and not a.get("trotzdem") and self._gegenprobe().schadet(dort):
            raise ValueError(f"Nicht gestartet: Auf {neu['aktien']} neuen Aktien ({neu['zeitraum']}) ist sie deutlich schlechter als Kaufen an einem "
                             f"beliebigen Tag ({_zahlen(neu)}). Das wissen wir also schon. Probier etwas aus, dessen Ausgang offen ist")
        row = queue_idea(self.home.ideas, spec, a["vermutung"], None, _name(a), buch.anzahl(self.home.versuche), experiment=True, marktlage=lage,
                         mehr={**({"ki": self.ki} if self.ki else {}), **({"gegenprobe": neu} if neu else {})})
        return {"experiment": row["name"] or spec.title(), "marktlage": lage or "alle", **({"gegenprobe": neu} if neu else {}),
                "gilt_als_widerlegt": testbetrieb.WIDERLEGT,
                "was_jetzt_passiert": f"Der Bot nimmt es beim nächsten Tagesabschluss auf ({evaluation_text(datetime.now(timezone.utc))}) und probiert es "
                                      "im Paper-Trading aus, solange dort keine bewährte Strategie dran ist. Wie es läuft, steht im Versuchsbuch."}

    def _schlusspruefung(self, spec: StrategySpec, lage: str | None, a: dict) -> dict:
        kennung = buch.kennung(buch.PRUEFUNG, spec.label(), lage)
        frueher = buch.pruefungen(self.home.versuche)
        if schon := next((v for v in frueher if kennung in v["kennungen"]), None):
            return schon
        w, _ = self._werkstatt()
        if any(buch.kennung(buch.STRATEGIE, spec.label(), lage, None) in v["kennungen"] for v in buch.alle(self.home.versuche)):
            davor = w.bewerten(spec, lage)
        else:
            davor, *_ = self._messen(w, {**a, "symbol": None}, [({}, spec)])
        if (davor.netto <= 0 or davor.vorsprung <= 0) and not a.get("trotzdem"):
            raise ValueError(f"Nicht vorgemerkt: Schon in den Entwicklungsjahren {werkstatt.urteil(davor.netto, davor.vorsprung, 1.0, werkstatt.MIN_TRADES, 1)} "
                             f"({_zahlen(davor.zeile())}). Die Schlussprüfung bleibt dafür zu")
        neu, dort = self._neu_gerechnet(spec, lage, buch.anzahl(self.home.versuche))
        if dort and dort.trades and dort.vorsprung <= 0 and not a.get("trotzdem"):
            raise ValueError(f"Nicht vorgemerkt: Auf {neu['aktien']} neuen Aktien ({neu['zeitraum']}) trägt sie nicht ({_zahlen(neu)}). "
                             "Die Schlussprüfung bleibt dafür zu")
        e = w.bewerten(spec, lage, pruefen=True)
        bestanden = len(e.trades) >= werkstatt.MIN_PRUEFTRADES and e.netto > 0 and e.vorsprung > 0
        urteil = werkstatt.urteil(e.netto, e.vorsprung, e.p, len(e.trades), len(frueher) + 1, werkstatt.MIN_PRUEFTRADES)
        return self._eintragen(buch.PRUEFUNG, a["warum"], _kaufregel(spec), [kennung], urteil,
                               {**e.zeile(), "bestanden": bestanden, "strategie": spec.label()}, lage)

    def ideen(self) -> list[dict]:
        """Was aus den vorgemerkten Strategien geworden ist, bis hin zum Paper-Trading."""
        heute: dict[StrategySpec, list] = {}
        for symbol, lagen in view.load(self.home.state / "repertoire.json", {}).items():
            if not symbol.startswith("_"):
                for lage, e in lagen.items():
                    heute.setdefault(StrategySpec.of(e), []).append({"aktie": symbol, "marktlage": lage, "seit": e.get("since", "")[:10],
                                                                     **{k: e[k] for k in ("stand", "beobachtet") if e.get(k)}})
        return [{"strategie": i.get("name") or StrategySpec.of(i).title(), "warum": i["why"],
                 **({"experiment": True, "marktlage": i.get("marktlage", "alle")} if i.get("experiment") else {}),
                 "ergebnis": "wartet auf den nächsten Laborlauf" if not i["result"] else "läuft im Testbetrieb, siehe experimente" if i.get("experiment")
                 else {"uebernommen_fuer": i["result"]["uebernommen_fuer"]},
                 "heute_im_einsatz": heute.get(StrategySpec.of(i), [])} for i in chat_ideas(self.home.ideas)[-10:]]

    def experimente(self, suche: str = "") -> dict:
        """Was der Bot im Paper-Trading gerade ausprobiert, mit meinen eigenen Ideen unter ihrem Namen."""
        namen = {StrategySpec.of(i).label(): (i.get("name"), i["why"]) for i in chat_ideas(self.home.ideas)}
        zeilen = []
        for v in testbetrieb.uebersicht(self.home.state):
            name, warum = namen.get(v["label"], (None, None))
            zeilen.append({"versuch": name or v["titel"], **({"meine_vermutung": warum} if warum else {}), "kennung": v["label"],
                           **{k: v[k] for k in ("marktlage", "herkunft", "stand", "seit", "trades", "laufend", "netto_pct", "vorsprung_pct", "kaeufe", "grund")
                              if v[k] not in (None, 0)}})
        if suche:
            return {"treffer": [z for z in zeilen if suche in json.dumps(z, ensure_ascii=False).casefold()][:12]}
        kurz = lambda zz: [{k: x for k, x in z.items() if k != "kennung"} for z in zz]
        laufend, weg = [z for z in zeilen if z["stand"] != "verworfen"], [z for z in zeilen if z["stand"] == "verworfen"]
        mit_trades = [z for z in laufend if z.get("trades")]
        return {"laufen_je_marktlage": dict(Counter(z["marktlage"] for z in laufend)), "verworfen": len(weg),
                "von_mir": kurz(z for z in laufend if z["herkunft"] == "denker")[:12], "liegen_vorn": mit_trades[:6],
                "liegen_hinten": kurz(mit_trades[6:])[-4:], "zuletzt_verworfen": kurz(weg[:6]),
                "lesehilfe": "trades und vorsprung_pct zählen auf dem Papier über alle beobachteten Aktien, kaeufe im Paper-Depot. Unter so vielen "
                             "Versuchen liegt immer einer durch Glück vorn. Unter 30 Trades sagt ein Vorsprung fast nichts. kennung ist die ganze Regel, mit suche für jeden Versuch."}

    def versuchsbuch(self, a: dict) -> object:
        from . import forscher  # erst hier: Die Anbieter brauchen ihrerseits diese Werkzeuge
        eintraege, n = buch.alle(self.home.versuche)[::-1], buch.anzahl(self.home.versuche)
        suche = str(a.get("suche") or "").casefold()
        if suche:
            eintraege = [v for v in eintraege if suche in f"{v['id']} {v['vermutung']} {v['was']} {v['urteil']} {v['lehre']}".casefold()]
        zeigen = lambda v: {"versuch": v["id"], "tag": v["time"][:10], "art": v["art"], "vermutung": v["vermutung"], "was": v["was"],
                            **({"marktlage": v["marktlage"]} if v.get("marktlage") else {}), "urteil": v["urteil"],
                            **({"achtung": "nach dem alten, zu milden Maßstab gerechnet, Zahlen nicht vergleichbar"} if buch.veraltet(v) else {}),
                            "zahlen": {k: x for k, x in v["zahlen"].items() if suche or k != "strategie"}, "lehre": v["lehre"] or "noch keine festgehalten"}
        return {"versuche_bisher": n, "eintraege": [zeigen(v) for v in eintraege[:12]],
                "aeltere_lehren": [v["lehre"] for v in eintraege[12:] if v["lehre"]][:15],
                "experimente": self.experimente(suche), "wer_forscht": forscher.vergleich(self.home),
                **({} if suche else {"vorgemerkte_strategien": self.ideen(), "aus_der_forschung": list(buch.BEKANNT)})}

    def lehre_festhalten(self, a: dict) -> object:
        buch.lehre(self.home.versuche, a["versuch"], a["lehre"])
        return "Festgehalten. Die letzten Lehren stehen am Anfang jedes Gesprächs und jedes Rundgangs, alle im Versuchsbuch."


def _kaufregel(spec: StrategySpec) -> str:
    return rules.conditions(rules.from_compact(spec.params[0]))[0] if spec.family == RULE else spec.title()


def _widerlegt(a: dict) -> dict:
    return {"verluste_in_folge": a.get("widerlegt_nach_verlusten", 3), "verlust_pct": a.get("widerlegt_ab_verlust_pct", -5)}


def _name(a: dict) -> str:
    regel = a.get("regel")
    return str(regel.get("name", "")) if isinstance(regel, dict) else ""


def _kosten(w: werkstatt.Werkstatt) -> float:
    """Kauf und Verkauf zusammen, in Prozent eines Trades über 10.000 $."""
    return round(w.kosten(), 2)


def _zahlen(z: dict) -> str:
    if not z.get("trades"):
        return "kein einziger Trade"
    zahl = lambda x: settings.number(x, 2)
    return f"{z['trades']} Trades, netto {zahl(z['netto_je_trade_pct'])} % je Trade, Vorsprung {zahl(z['vorsprung_je_trade_pct'])} %"
