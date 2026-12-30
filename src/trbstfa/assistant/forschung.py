"""Werkzeuge, mit denen der Denker selbst forscht: Vermutung nachmessen, Strategie entwickeln, zur Prüfung geben, daraus lernen.

Gerechnet wird in werkstatt.py, festgehalten im Versuchsbuch. Die Prüfjahre bekommt er nur über `vormerken` zu sehen, je Strategie einmal.
"""

from __future__ import annotations

import json
import os
import re
import textwrap
import time
from collections import Counter
from datetime import datetime, timezone

from .. import gegenprobe, rules, settings, testbetrieb, view, werkstatt
from ..data import fetch_long
from ..explain import strategy_text
from ..ideas import chat_ideas, choose, queue_idea, waiting, withdraw_idea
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
GEGEN_KONTROLLE = (" gegen_kontrolle: Abstand zwischen meiner Lage und der Kontrolle, jedes Jahr zählt einmal. Ist er nicht mehr als Zufall, war es nicht der "
                   "Grund, den ich vermutet habe. Nach Kursverlusten liegen auf den neuen Aktien auch Kontrollen nach 60 Tagen oft vorn, weil dort "
                   "viele Firmen fehlen, die sich nie erholt haben.")
FRUEHER = (" fruehere_jahre: dieselbe Rechnung auf Branchen vor 2003, als wären sie Aktien. Verschwundene Firmen sind dabei. Andere Jahre wiegen am schwersten, "
           "wenn der Grund den ganzen Markt oder ganze Branchen trifft. Gilt er nur für einzelne Firmen, muss sich dort nichts zeigen: Branchen laufen kurzfristig "
           "eher weiter, einzelne Aktien kehren eher um.")
NICHT_MESSBAR = "nicht messbar, vor 2003 gibt es nur Schlusskurse"
NACHLADEN = 300  # Sekunden, bis fehlende Kurse noch einmal versucht werden
PLATZ = 8500  # Zeichen fürs Versuchsbuch. Darüber schnitte tools.py mitten heraus, und die KI suchte zweimal am selben Ort


KI = "TRBSTFA_KI"


class Forschung:
    def __init__(self, home: Home, bars: view.Bars):
        self.home, self.bars = home, bars
        self.ki = os.environ.get(KI, "")  # wer gerade forscht, damit sich die Modelle vergleichen lassen (forscher.py)
        self._neue: tuple[object, gegenprobe.Gegenprobe | None] | None = None
        self._frueher: gegenprobe.Gegenprobe | None | bool = False  # False: noch nicht geladen
        self._gemeldet: dict | None = None
        self._gruppen: dict[str, str] = {}
        self._alle: tuple[object, float, list[str], werkstatt.Werkstatt] | None = None

    # Kurse

    def _werkstatt(self, symbol: str | None = None) -> tuple[werkstatt.Werkstatt, list[str]]:
        """Ohne Aktie: die beobachteten Aktien und dazu ein breiter Querschnitt, damit eine Regel nicht nur zu einer Handvoll passt."""
        max_stop = profile(settings.read(self.home.config).risk_level).stop_pct
        laden = lambda symbole: werkstatt.laden(self.home.data / "werkstatt", symbole, self.bars.fetch or fetch_long)
        if self._gemeldet is None:
            self._gemeldet, gruppen = werkstatt.meldungen(self.home.data / "meldungen.json"), self.home.data / "branchen.json"
            self._gruppen = json.loads(gruppen.read_text(encoding="utf-8")) if gruppen.exists() else {}

        def bauen(*a, **k) -> werkstatt.Werkstatt:
            w = werkstatt.Werkstatt(*a, **k)
            w.markt.meldungen = self._gemeldet
            if self._gruppen:
                w.markt.branchen = werkstatt.Branchen(self._gruppen, self._wettbewerber, self._gemeldet)
            return w
        if symbol:
            kurse, fehlt = laden([symbol])
            return bauen(kurse, max_stop, umfeld={**self._werkstatt()[0].kurse, **kurse}), fehlt
        symbole = list(dict.fromkeys([*view.snapshot(self.home.state).watchlist, *STUDY_UNIVERSE]))
        key = (datetime.now(timezone.utc).date(), max_stop, *symbole)
        if self._alle is None or self._alle[0] != key:
            kurse, fehlt = laden(symbole)
            self._alle = key, time.monotonic(), fehlt, bauen(kurse, max_stop)
        elif self._alle[2] and time.monotonic() - self._alle[1] > NACHLADEN:
            kurse, fehlt = laden(self._alle[2])
            if kurse:
                self._alle = key, time.monotonic(), fehlt, bauen({**self._alle[3].kurse, **kurse}, max_stop)
            else:
                self._alle = key, time.monotonic(), fehlt, self._alle[3]
        return self._alle[3], self._alle[2]

    def _gegenprobe(self) -> gegenprobe.Gegenprobe | None:
        """Neue Aktien zum Nachrechnen, falls auf diesem Rechner welche liegen."""
        w, _ = self._werkstatt()
        if self._neue is None or self._neue[0] != w.max_stop:
            self._neue = w.max_stop, gegenprobe.laden(self.home.data / gegenprobe.ORDNER, w.kurse, w.max_stop)
            if self._neue[1]:
                self._neue[1].markt.meldungen, self._neue[1].markt.branchen = self._gemeldet, w.markt.branchen
        return self._neue[1]

    def _wettbewerber(self) -> dict:
        """Alle Aktien mit Kursen, die eigenen allein ergäben kaum eine Branche. Indexaktien zählen erst ab ihrer Aufnahme (umfeld),
        vorher wusste niemand, dass sie dazukommen."""
        g = self._gegenprobe()
        return {**(g.umfeld if g else {}), **self._werkstatt()[0].kurse}

    def _frueher_gerechnet(self, lage: str | None, *nodes) -> dict | str | None:
        """Dieselbe Vermutung samt Kontrolle in den Jahren vor der Gegenprobe. None ohne Daten, ein Satz, wenn sie mehr als Schlusskurse braucht."""
        if self._frueher is False:
            self._frueher = gegenprobe.laden(self.home.data / gegenprobe.FRUEHER, (), mindestens=gegenprobe.MIN_BRANCHEN)
        if self._frueher is None:
            return None
        if not set().union(*(rules.felder(n) for n in nodes if n)) <= gegenprobe.SCHLUSSKURSE:
            return NICHT_MESSBAR
        return {"branchen": len(self._frueher), **self._frueher.vermutung(nodes[0], lage, nodes[1])}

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
        kontrolle = rules.bedingung(a["kontrolle"]) if a.get("kontrolle") else None
        w, fehlt = self._werkstatt(a.get("symbol"))
        gebraucht = {f for n in (node, kontrolle) if n for f in rules.felder(n)}
        for feld, da, was in (("meldungen", self._gemeldet, "Meldungen"), ("branche", self._gruppen, "Branchen")):
            if feld in gebraucht and not da:
                raise ValueError(f"Auf diesem Rechner liegen keine {was}, diese Größe lässt sich hier nicht messen")
        ergebnis = w.vermutung(node, lage, kontrolle)
        teile = buch.BEDINGUNG, rules.bedingung_json(node), lage, a.get("symbol")
        kennung = buch.kennung(*teile)
        schon = self._schon(kennung)
        if schon and kontrolle and schon["zahlen"].get("kontrolle", {}).get("was") != rules.bedingung_text(kontrolle):
            kennung = buch.kennung(*teile, rules.bedingung_json(kontrolle))  # zählt mit, sonst ließe sich eine passende Kontrolle suchen
            schon = self._schon(kennung)
        n = buch.anzahl(self.home.versuche, [kennung])
        beste = _auffaelligste(ergebnis)
        urteil = "zu wenige Fälle oder zu wenige Quartale für ein Urteil" if beste is None else (  # hier vor Kosten gerechnet, die muss der Vorsprung erst verdienen
            "Vorsprung kleiner als die Kosten" if 0 < beste["vorsprung_pct"] <= _kosten(w) else
            werkstatt.urteil(beste["danach_pct"], beste["vorsprung_pct"], beste["zufall_p"], beste["faelle"], n * len(werkstatt.HORIZONTE)))
        neu, dort = {}, {}
        if not a.get("symbol") and (g := self._gegenprobe()):
            neu = {"aktien": len(g), **g.vermutung(node, lage, kontrolle)}
        tage = (beste or _auffaelligste(neu) or {}).get("tage")  # seltene Lagen gibt es hier zu wenige, auf den vielen neuen Aktien aber genug
        if dort := _bei(neu, "danach", tage):
            urteil = gegenprobe.urteil(urteil, beste["vorsprung_pct"] if beste else 0.0, beste and beste["zufall_p"], dort["vorsprung_pct"], dort["zufall_p"],
                                       len(g), n * len(werkstatt.HORIZONTE), _kosten(w))
        if abstand := _bei(neu or ergebnis, "gegen_kontrolle", tage):
            urteil += ", Abstand zur Kontrolle größer als Zufall" if _belegt(abstand, "abstand_je_jahr_pct") else ", nicht belegt besser als die Kontrolle"
        frueher = None if a.get("symbol") else self._frueher_gerechnet(lage, node, kontrolle)
        tage = tage or (_auffaelligste(frueher) or {}).get("tage") if isinstance(frueher, dict) else tage
        damals = _bei(frueher, "danach", tage) if isinstance(frueher, dict) else {}
        if damals:
            dagegen = _bei(frueher, "gegen_kontrolle", tage)
            zu_sehen = _belegt(damals, "vorsprung_pct") and (not kontrolle or _belegt(dagegen, "abstand_je_jahr_pct"))
            damals |= {"abstand_je_jahr_pct": dagegen["abstand_je_jahr_pct"]} if dagegen else {}
            urteil += f", in Branchen vor 2003 nach {tage} Tagen {'' if zu_sehen else 'nicht '}zu sehen"
        row = schon or self._eintragen(buch.BEDINGUNG, a["vermutung"], rules.bedingung_text(node), [kennung], urteil,
                                       {**(beste or {}), **({"gegenprobe": {"aktien": len(g), **dort}} if dort else {}),
                                        **({"kontrolle": {"was": rules.bedingung_text(kontrolle), **abstand}} if kontrolle else {}),
                                        **({"frueher": damals} if damals else {})}, lage)
        return {"versuch": row["id"], **_hinweis(schon), "bedingung": row["was"], **({"kontrolle": rules.bedingung_text(kontrolle)} if kontrolle else {}),
                **ergebnis, **({"gegenprobe": neu} if neu else {}), **({"fruehere_jahre": frueher} if frueher else {}),
                "urteil": urteil, "kosten_je_trade_pct": _kosten(w),
                "lesart": f"danach_pct: Kursänderung ab dem Schluss des Folgetags, ohne Stop, Ziel und Kosten. {self._lesart(n)}{NEUE if neu else ''}"
                          f"{GEGEN_KONTROLLE if kontrolle else ''}{FRUEHER if damals else ''}",
                **({"ohne_kurse": fehlt} if fehlt else {})}

    def _schon(self, kennung: str) -> dict | None:
        """Derselbe Versuch von früher, falls er mit dem heutigen Maßstab gerechnet wurde."""
        return next((v for v in buch.alle(self.home.versuche) if kennung in v["kennungen"] and not buch.veraltet(v)), None)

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
        schon = next((v for s in specs if (v := self._schon(buch.kennung(buch.STRATEGIE, s.label(), a.get("marktlage"), a.get("symbol"))))), None)
        beste, row, tabelle, n = self._messen(w, a, [(b, s) for s, b in specs.items()])
        lage, kauf = a.get("marktlage"), strategy_text(beste.spec.family, beste.spec.params)
        out = {"versuch": row["id"], "strategie": beste.spec.title(), "kauf": kauf[0], "neues_signal_erst_nach": kauf[1], "verkauf": view.SELL_RULE,
               "zeitraum": w.zeitraum(w.abschnitte()), "kosten_je_trade_pct": _kosten(w), "ergebnis": {**beste.zeile(), **w.genauer(beste, lage)},
               **({} if a.get("symbol") else {f"erwartete_trades_in_{testbetrieb.STALE_DAYS}_tagen": self._erwartet(w, beste)}),
               **({"gegenprobe": row["zahlen"]["gegenprobe"]} if "gegenprobe" in row["zahlen"] else {}), "urteil": row["urteil"]}
        if len(tabelle) > 1:
            gut = sum(z.get("vorsprung_je_trade_pct", 0) > 0 for z in tabelle)
            out |= {"varianten": tabelle, "varianten_mit_vorsprung": f"{gut} von {len(tabelle)}. Taugt die Idee, tragen auch die Nachbarn der besten Variante."}
        elif teile := werkstatt.ohne_teile(beste.spec):
            out["ohne_diese_bedingung"] = {text: w.bewerten(spec, lage).zeile() for text, spec in teile}
        if a.get("symbol"):
            out["achtung"] = "Eine einzelne Aktie beweist nichts. Ohne symbol rechne ich über alle Aktien."
        return {**out, **_hinweis(schon, beste.spec.label()), "lesart": self._lesart(n) + OHNE_KAUF + (NEUE if "gegenprobe" in out else ""), **({"ohne_kurse": fehlt} if fehlt else {})}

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
        if (alt := self._schon(buch.kennung(buch.STRATEGIE, spec.label(), lage, None))) and (n := alt["nachpruefung"]) and not n["bestanden"]:
            raise ValueError(f"Nicht gestartet: Sie wurde später nach festem Plan nachgeprüft und fiel durch. {n['text']} Im Versuchsbuch steht sie als {alt['id']}")
        hier, e = self._nachgerechnet(spec, lage, a)
        erwartet = self._erwartet(self._werkstatt()[0], e) if e else None
        neu, dort = self._neu_gerechnet(spec, lage, buch.anzahl(self.home.versuche))
        if dort and not a.get("trotzdem") and self._gegenprobe().schadet(dort):
            raise ValueError(f"Nicht gestartet: Auf {neu['aktien']} neuen Aktien ({neu['zeitraum']}) liegt sie nach Kosten belegt hinter dem Markt "
                             f"({_zahlen(neu)}). Das wissen wir also schon. Probier etwas aus, dessen Ausgang offen ist"
                             + (f". Im Versuchsbuch steht sie als {hier['id']}" if hier else ""))
        if erwartet is not None and erwartet < testbetrieb.FEW_TRADES and not a.get("trotzdem"):
            raise ValueError(f"Nicht gestartet: Sie kauft zu selten. In {testbetrieb.STALE_DAYS} Tagen kämen etwa {settings.number(erwartet)} Trades zusammen, "
                             f"unter {testbetrieb.FEW_TRADES} fliegt ein Experiment ohne Ergebnis heraus. Nimm eine häufigere Lage: weniger Bedingungen, "
                             "mildere Schwellen oder alle Marktlagen")
        zufall = self._hoechstens_ein_viertel(e, dort, hier)
        row = queue_idea(self.home.ideas, spec, a["vermutung"], None, _name(a), buch.anzahl(self.home.versuche), zufall, experiment=True, marktlage=lage,
                         mehr={**({"ki": self.ki} if self.ki else {}), **({"gegenprobe": neu} if neu else {})})
        return {"experiment": row["name"] or spec.title(), "kennung": row["id"], "marktlage": lage or "alle",
                **({"versuch": hier["id"], "entwicklungsjahre": _zahlen(hier["zahlen"])} if hier else {}), **({"gegenprobe": neu} if neu else {}),
                **({f"erwartete_trades_in_{testbetrieb.STALE_DAYS}_tagen": erwartet} if erwartet is not None else {}),
                "gilt_als_widerlegt": testbetrieb.WIDERLEGT,
                "was_jetzt_passiert": f"Beim nächsten Tagesabschluss ({evaluation_text(datetime.now(timezone.utc))}) prüft der Bot die Grenze von "
                                      f"{werkstatt.MAX_GLUECK * 100:.0f} % noch einmal für jede Marktlage einzeln. Wo es besteht, probiert er es im Paper-Trading "
                                      "aus, solange dort keine bewährte Strategie dran ist. Wie es läuft, steht im Versuchsbuch. "
                                      "Bis dahin kann ich es mit idee_zurueckziehen zurücknehmen."}

    @staticmethod
    def _hoechstens_ein_viertel(e: werkstatt.Ergebnis | None, dort: werkstatt.Ergebnis | None, hier: dict) -> float:
        """Der schlechtere Zufallswert aus eigenen und neuen Aktien. Über der Grenze gibt es keine Ausnahme, auch der Tagesabschluss macht keine."""
        zufall = {wo: x.p for wo, x in (("auf den eigenen Aktien", e), ("auf den neuen Aktien", dort))
                  if x and x.p is not None and len(x.trades) >= werkstatt.MIN_TRADES}
        if zufall and max(zufall.values()) <= werkstatt.MAX_GLUECK:
            return max(zufall.values())
        stand = " und ".join(f"{round(p * 100)} % {wo}" for wo, p in zufall.items())
        raise ValueError(f"Nicht gestartet: {f'So gut wäre auch der Zufall, mit {stand}' if zufall else 'Ob es Zufall ist, lässt sich nicht sagen, dafür fehlen Kurse oder Trades'}. "
                         f"Der Anwender will höchstens {werkstatt.MAX_GLUECK * 100:.0f} % auf beiden, das gilt auch mit trotzdem. Denk die Idee neu, statt Schwellen "
                         "zu verschieben, bis es passt" + (f". Im Versuchsbuch steht sie als {hier['id']}" if hier else ""))

    def _nachgerechnet(self, spec: StrategySpec, lage: str | None, a: dict) -> tuple[dict, werkstatt.Ergebnis | None]:
        """Der neue Eintrag im Versuchsbuch, falls sie noch nie gerechnet wurde, und das Ergebnis der Entwicklungsjahre. None ohne Kurse."""
        w, _ = self._werkstatt()
        try:
            e, row = (w.bewerten(spec, lage), {}) if self._gerechnet(spec, lage) else self._messen(w, {**a, "symbol": None}, [({}, spec)])[:2]
        except ValueError:
            return {}, None
        return row, e

    def _erwartet(self, w: werkstatt.Werkstatt, e: werkstatt.Ergebnis) -> float:
        """Trades, die der Testbetrieb auf seinen Aktien sähe, bevor er eine Strategie ohne Ergebnis aussortiert."""
        aktien = {*view.snapshot(self.home.state).watchlist, *testbetrieb.AKTIEN}
        return round(w.je_tag_und_aktie(e) * len(aktien) * testbetrieb.STALE_DAYS * 252 / 365, 1)

    def zurueckziehen(self, a: dict) -> object:
        idee = withdraw_idea(self.home.ideas, a["kennung"], a["grund"])
        return {"zurueckgezogen": idee.get("name") or StrategySpec.of(idee).title(), "bleibt": "Gerechnete Zahlen und Lehren stehen weiter im Versuchsbuch."}

    def _gerechnet(self, spec: StrategySpec, lage: str | None) -> bool:
        return self._schon(buch.kennung(buch.STRATEGIE, spec.label(), lage, None)) is not None

    def _schlusspruefung(self, spec: StrategySpec, lage: str | None, a: dict) -> dict:
        kennung = buch.kennung(buch.PRUEFUNG, spec.label(), lage)
        frueher = buch.pruefungen(self.home.versuche)
        schon = next((v for v in frueher if kennung in v["kennungen"]), None)
        if schon and not schon["zahlen"]["bestanden"]:
            return schon
        w, _ = self._werkstatt()
        if self._gerechnet(spec, lage):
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
        if schon:  # bestanden, vielleicht noch bevor es die Gegenprobe gab. Die Prüfjahre öffnet jede Strategie nur einmal
            return schon
        e = w.bewerten(spec, lage, pruefen=True)
        bestanden = len(e.trades) >= werkstatt.MIN_PRUEFTRADES and e.netto > 0 and e.vorsprung > 0
        urteil = werkstatt.urteil(e.netto, e.vorsprung, e.p, len(e.trades), len(frueher) + 1, werkstatt.MIN_PRUEFTRADES)
        return self._eintragen(buch.PRUEFUNG, a["warum"], _kaufregel(spec), [kennung], urteil,
                               {**e.zeile(), "bestanden": bestanden, "strategie": spec.label()}, lage)

    def wartende(self, suche: str = "", zurueckgezogene: bool = False) -> list[str]:
        """Was heute Abend beginnt (oder zurückgezogen wurde), neueste zuerst, je eine kurze Zeile: Nur was die KI hier sieht, kann sie
        zurückziehen. Wer sucht, bekommt auch die Kaufregel."""
        zeilen = []
        for i in reversed([i for i in chat_ideas(self.home.ideas, zurueckgezogene) if not i["result"] and ("zurueckgezogen" in i) == zurueckgezogene]):
            spec, neu = StrategySpec.of(i), i.get("gegenprobe") or {}
            if _trifft(suche, f"{i['id']} {i.get('name')} {spec.label()} {spec.title()} {i.get('marktlage') or ''} {i['why']}"):
                zeilen.append(f"{i['id']} {textwrap.shorten(i.get('name') or spec.title(), 80, placeholder=' …')}, "
                              f"{'Experiment' if i.get('experiment') else 'fürs Labor'}, {i.get('marktlage') or 'alle Lagen'}"
                              + (f": neue Aktien {settings.number(neu['vorsprung_je_trade_pct'], 2)} % Vorsprung aus {neu['trades']} Trades" if neu.get("trades") else "")
                              + (f". Kauf: {_kaufregel(spec)}" if suche else "") + (f". Zurückgezogen: {i['zurueckgezogen']}" if zurueckgezogene else ""))
        return zeilen

    def _namen(self) -> dict[str, str]:
        """Zu jeder gerechneten Strategie Kennung und Name der Idee, die aus ihr wurde, damit die Suche von der Idee zu ihren Zahlen führt."""
        namen: dict[str, str] = {}
        for i in chat_ideas(self.home.ideas, zurueckgezogene=True):
            k = buch.kennung(buch.STRATEGIE, StrategySpec.of(i).label(), i.get("marktlage"), None)
            namen[k] = f"{namen.get(k, '')} {i['id']} {i.get('name') or ''}"
        return namen

    def ideen(self) -> list[dict]:
        """Was aus den Ideen geworden ist, die das Labor schon hatte, bis hin zum Paper-Trading."""
        heute: dict[StrategySpec, list] = {}
        for symbol, lagen in view.load(self.home.state / "repertoire.json", {}).items():
            if not symbol.startswith("_"):
                for lage, e in lagen.items():
                    heute.setdefault(StrategySpec.of(e), []).append({"aktie": symbol, "marktlage": lage, "seit": e.get("since", "")[:10],
                                                                     **{k: e[k] for k in ("stand", "beobachtet") if e.get(k)}})
        return [{"strategie": i.get("name") or StrategySpec.of(i).title(), "warum": textwrap.shorten(i["why"], 160, placeholder=" …"),
                 **({"experiment": True, "marktlage": i.get("marktlage", "alle")} if i.get("experiment") else {}),
                 "ergebnis": "läuft im Testbetrieb, siehe experimente" if i.get("experiment")
                 else {"uebernommen_fuer": i["result"]["uebernommen_fuer"]},
                 "heute_im_einsatz": heute.get(StrategySpec.of(i), [])} for i in [i for i in chat_ideas(self.home.ideas) if i["result"]][:-11:-1]]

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
            return {"treffer": passend([z for z in zeilen if _trifft(suche, json.dumps(z, ensure_ascii=False))], PLATZ // 3)}
        laufend, weg = [z for z in zeilen if z["stand"] != "verworfen"], [z for z in zeilen if z["stand"] == "verworfen"]
        mit_trades = [z for z in laufend if z.get("trades")]
        teile = {"von_mir": [z for z in laufend if z["herkunft"] == "denker"], "liegen_vorn": mit_trades[:4],
                 "liegen_hinten": mit_trades[4:][-3:], "zuletzt_verworfen": weg}
        return {"laufen_je_marktlage": dict(Counter(z["marktlage"] for z in laufend)), "verworfen": len(weg),
                **{name: passend([_experiment(z) for z in zz], 500) for name, zz in teile.items() if zz},
                "lesehilfe": "Trades und Vorsprung zählen auf dem Papier über alle beobachteten Aktien, Käufe im Paper-Depot. Unter so vielen Versuchen "
                             "liegt immer einer durch Glück vorn. Unter 30 Trades sagt ein Vorsprung fast nichts. Die ganze Regel zeigt suche."}

    def versuchsbuch(self, a: dict) -> object:
        """Der Überblick nennt jeden Versuch in einer Zeile, damit möglichst viele hineinpassen. Alles zu einem Versuch zeigt suche."""
        from . import forscher  # erst hier: Die Anbieter brauchen ihrerseits diese Werkzeuge
        eintraege, n = buch.alle(self.home.versuche)[::-1], buch.anzahl(self.home.versuche)
        suche = str(a.get("suche") or "").strip()
        out: dict = {"versuche_bisher": n}
        if suche:
            namen = self._namen()
            treffer = [v for v in eintraege if _trifft(suche, " ".join([v["id"], v["vermutung"], v["was"], v.get("marktlage") or "", v["urteil"], v["lehre"],
                                                                        *(namen.get(k, "") for k in v["kennungen"])]))]
            out |= {"treffer": len(treffer), "warten_auf_den_start": passend(self.wartende(suche), 1500),
                    "zurueckgezogen": passend(self.wartende(suche, zurueckgezogene=True), 1000), "experimente": self.experimente(suche),
                    "aus_der_forschung": passend([s for s in buch.BEKANNT if _trifft(suche, s)], 1000)}
            gezeigt = passend([_ganz(v) for v in treffer], PLATZ - _laenge(out) - 150)
            return {**out, "eintraege": gezeigt, **({"nicht_gezeigt": f"{len(treffer) - len(gezeigt)} ältere Treffer, mit mehr Stichwörtern enger suchen"}
                                                    if len(gezeigt) < len(treffer) else {})}
        lehren = [v["lehre"] for v in eintraege if v["lehre"]][buch.LEHREN:]  # die neuesten stehen schon am Anfang jedes Gesprächs
        out |= {"wer_forscht": forscher.vergleich(self.home), "warten_auf_den_start": passend(self.wartende(), 2500), "vorgemerkte_strategien": passend(self.ideen(), 800),
                "experimente": self.experimente(), "aus_der_forschung": list(buch.BEKANNT)}
        out["aeltere_lehren"] = passend(lehren, 1000)
        zeilen = passend([zeile(v) for v in eintraege], PLATZ - _laenge(out) - 150)
        return {**out, "eintraege": zeilen, **({"nicht_gezeigt": f"{len(eintraege) - len(zeilen)} ältere Versuche, zu finden mit suche"}
                                               if len(zeilen) < len(eintraege) else {})}

    def lehre_festhalten(self, a: dict) -> object:
        """Was stimmt, wird festgehalten. Zu jedem anderen Eintrag sagt das Ergebnis, was fehlt."""
        fertig, fehler = 0, []
        for x in a["lehren"]:
            try:
                if not str(x.get("einfach") or "").strip():
                    raise ValueError(f"Zu {x.get('versuch')} fehlt der einfache Satz für den Anwender")
                buch.lehre(self.home.versuche, x.get("versuch", ""), x.get("lehre", ""), x["einfach"])
                fertig += 1
            except ValueError as exc:
                fehler.append(str(exc))
        if not fertig:
            raise ValueError(". ".join(fehler) or "Es fehlt mindestens eine Lehre")
        return {"festgehalten": fertig, **({"nicht_festgehalten": fehler} if fehler else {}),
                "lesehilfe": "Die letzten Lehren stehen am Anfang jedes Gesprächs und jedes Rundgangs, alle im Versuchsbuch. Den einfachen Satz liest der Anwender in der App."}


def _hinweis(schon: dict | None, strategie: str = "") -> dict:
    if not schon:
        return {}
    nebenbei = strategie and strategie != schon["zahlen"].get("strategie", strategie)  # dann gilt das alte Urteil einer anderen Variante
    return {"schon_gerechnet": f"am {schon['time'][:10]} als {schon['id']}" + (", dort nur als Variante neben einer besseren" if nebenbei else f": {schon['urteil']}")
                               + (f". Lehre damals: {schon['lehre']}" if schon["lehre"] else "")}


def _trifft(suche: str, text: str) -> bool:
    """Alle Wörter müssen vorkommen, die Reihenfolge ist egal. Wer sucht, kennt den genauen Wortlaut meist nicht."""
    text = _einfach(text)
    return all(re.search(rf"\b{wort}\b", text) if wort.isdigit() else wort in text for wort in _einfach(suche).split())  # 4 meint nicht 0f4e40


def _einfach(text: str) -> str:
    """Klein und ohne Umlaute: Die Marktlagen heißen im Code „aufwaerts“, in Sätzen „aufwärts“."""
    return text.casefold().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")


def _laenge(x: object) -> int:
    return len(json.dumps(x, ensure_ascii=False, default=str))


def passend(zeilen: list, platz: int) -> list:
    """So viele Zeilen von vorn, wie in den Platz passen."""
    out = []
    for z in zeilen:
        platz -= _laenge(z) + 2
        if platz < 0:
            break
        out.append(z)
    return out


def zeile(v: dict) -> str:
    """Ein Versuch als Satz: was gerechnet wurde, was herauskam, hier und auf den neuen Aktien."""
    z, neu = v["zahlen"], v["zahlen"].get("gegenprobe") or {}
    vorsprung = lambda e: e.get("vorsprung_je_trade_pct", e.get("vorsprung_pct"))
    messung = lambda wo, e: "" if vorsprung(e) is None else (f" {wo} {settings.number(vorsprung(e), 2)} % Vorsprung"
                                                             + (f" (p {settings.number(e['zufall_p'], 2)})" if e.get("zufall_p") is not None else ""))
    zahlen = " Alter Maßstab, Zahlen nicht vergleichbar." if buch.veraltet(v) else ",".join(filter(None, (messung("hier", z), messung("neue Aktien", neu))))
    lage = f", nur {v['marktlage']}" if v.get("marktlage") else ""
    nach = "" if not v["nachpruefung"] else f". Später nach festem Plan {'bestätigt' if v['nachpruefung']['bestanden'] else 'durchgefallen'}"
    return f"{v['id']} {textwrap.shorten(v['was'], 220, placeholder=' …')}{lage}:{zahlen or ' keine Zahlen'}. {v['urteil']}{nach}"


def _ganz(v: dict) -> dict:
    return {"versuch": v["id"], "tag": v["time"][:10], "art": v["art"], "vermutung": v["vermutung"], "was": v["was"],
            **({"marktlage": v["marktlage"]} if v.get("marktlage") else {}), "urteil": v["urteil"],
            **({"achtung": "nach dem alten, zu milden Maßstab gerechnet, Zahlen nicht vergleichbar"} if buch.veraltet(v) else {}),
            **({"nachpruefung": v["nachpruefung"]} if v["nachpruefung"] else {}), "zahlen": v["zahlen"], "lehre": v["lehre"] or "noch keine festgehalten"}


def _experiment(z: dict) -> str:
    zahl = f", {settings.number(z['vorsprung_pct'], 2)} % gegen den Markt" if z.get("vorsprung_pct") is not None else ""
    return (f"{textwrap.shorten(z['versuch'], 80, placeholder=' …')} ({z['marktlage']}): {z.get('trades', 0)} Trades{zahl}"
            + (f", {z['kaeufe']} Käufe" if z.get("kaeufe") else "") + (f". {z['grund']}" if z.get("grund") else ""))


def _kaufregel(spec: StrategySpec) -> str:
    return rules.conditions(rules.from_compact(spec.params[0]))[0] if spec.family == RULE else spec.title()


def _widerlegt(a: dict) -> dict:
    return {"verluste_in_folge": a.get("widerlegt_nach_verlusten", 3), "verlust_pct": a.get("widerlegt_ab_verlust_pct", -5)}


def _name(a: dict) -> str:
    regel = a.get("regel")
    return str(regel.get("name", "")) if isinstance(regel, dict) else ""


def _auffaelligste(ergebnis: dict) -> dict | None:
    """Die Haltedauer, bei der Zufall am unwahrscheinlichsten ist. None, wenn es für ein Urteil zu wenige Fälle gibt."""
    return min((z for z in ergebnis.get("danach", []) if z["zufall_p"] is not None and z["faelle"] >= werkstatt.MIN_TRADES), key=lambda z: z["zufall_p"], default=None)


def _bei(ergebnis: dict, teil: str, tage: int | None) -> dict:
    """Eine Kopie der Zeile zu dieser Haltedauer, leer, wenn es dort keine Fälle gab."""
    return dict(next((z for z in ergebnis.get(teil, []) if z["tage"] == tage), {}))


def _belegt(zeile: dict, was: str) -> bool:
    return bool(zeile) and zeile["zufall_p"] is not None and zeile[was] > 0 and zeile["zufall_p"] <= werkstatt.SIGNIFIKANT


def _kosten(w: werkstatt.Werkstatt) -> float:
    """Kauf und Verkauf zusammen, in Prozent eines Trades über 10.000 $."""
    return round(w.kosten(), 2)


def _zahlen(z: dict) -> str:
    if not z.get("trades"):
        return "kein einziger Trade"
    zahl = lambda x: settings.number(x, 2)
    return f"{z['trades']} Trades, netto {zahl(z['netto_je_trade_pct'])} % je Trade, Vorsprung {zahl(z['vorsprung_je_trade_pct'])} %"
