"""Strategien zum Anzeigen: Was ist im Einsatz, was wird geprüft, was ist verworfen, und jeweils warum.

Liest nur, was Labor und Bot ohnehin schreiben (repertoire.json, runner.json, ideas.json). App, Terminal und KI bekommen
von hier dieselben Sätze.
"""

from __future__ import annotations

import math
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from . import klartext, learn, testbetrieb, view
from .assistant import versuchsbuch
from .assistant.present import strategy_name
from .explain import strategy_text
from .ideas import chat_ideas
from .regime import REGIMES
from .strategies import StrategySpec, readable
from .werkstatt import MAX_GLUECK, MIN_PRUEFTRADES, MIN_TRADES, SIGNIFIKANT

FEW_TRADES = 10  # darunter sagt ein Test wenig
STAND = {"erprobung": "In Erprobung", "bewaehrt": "Bewährt", "pausiert": "Pausiert"}
SOURCES = {"Labor": "Vom Labor gefunden", "Sprachmodell": "Idee der KI"}
GONE = {"besteht den Test nicht mehr": "Besteht den Test mit den neuesten Kursen nicht mehr"}


def _seconds(text: str | None) -> int | None:
    return int(datetime.fromisoformat(text).timestamp()) if text else None


def kind(spec: StrategySpec | None) -> str:
    """Kurzer Name der Methode, zum Beispiel „Trendfolge“."""
    if spec is None:
        return "Strategie"
    return spec.title() if spec.family == "regel" else strategy_text(spec.family, spec.params)[0].partition(":")[0]


def history(repertoire: dict) -> list[dict]:
    """Verlauf des Labors, älteste zuerst. Verwirft oder ersetzt das Labor eine Strategie, steht in „weg“, welche es war:
    Im Repertoire selbst fehlt dann ihr Name."""
    last, out = {}, []
    for row in repertoire.get("_history", []):
        key, action = (row.get("symbol"), row.get("regime")), row.get("action")
        before = last.get(key)
        if action in ("verworfen", "verbessert"):
            named = row.get("strategy") if action == "verworfen" else None
            row = {**row, "weg": named or (before or {}).get("strategy") or _replaced(row.get("note")), "lief_seit": (before or {}).get("time")}
        if action in ("verworfen", "keine"):
            last.pop(key, None)
        elif row.get("strategy") and (before or {}).get("strategy") != row["strategy"]:
            # „behalten“ als erste Zeile heißt: lief schon vorher, seit wann ist unbekannt
            last[key] = {"strategy": row["strategy"], "time": row.get("time") if action in ("neu", "verbessert") else None}
        out.append(row)
    return out


def _replaced(note: str | None) -> str | None:
    return note.removeprefix("Ersetzt ") if note and note.startswith("Ersetzt ") else None


def _reason(row: dict) -> str:
    if row["action"] == "verbessert":
        return "Eine andere Strategie war im Test besser"
    note = (row.get("note") or "").removeprefix("Verworfen: ")
    note = GONE.get(note, note)
    return _comma(note[:1].upper() + note[1:])


def _comma(text: str) -> str:
    """Dezimalkomma. Das Labor schreibt Zahlen in Sätzen mit Punkt. Ein Datum wie 18.12. bleibt."""
    return re.sub(r"(?<![\d.])(\d+)\.(\d+)(?![\d.])", r"\1,\2", text)


# Die KI braucht in ihren Notizen die genauen Fachwörter. Wer sie in der App liest, soll sie ohne Vorwissen verstehen.
PLAIN = ((r", Abstand zur Kontrolle größer als Zufall", ", und es liegt wohl wirklich am vermuteten Grund"),
         (r", nicht belegt besser als die Kontrolle", ", und ob es am vermuteten Grund liegt, ist nicht belegt"),
         (r", bei (\d+) Versuchen aber nicht belegt", r", kann bei \1 Versuchen aber ein Glückstreffer sein"),
         (r" \(Schnitt des Bausteins\)", " (Durchschnitt ähnlicher Strategien)"),
         (r"([+-]\d+,\d+) % je Trade gegen den Markt", lambda m: f"je Trade {versus(float(m[1].replace(',', '.')))} als der Markt"),
         (r"je Trade ([+-]\d+,\d+) % gegen den Markt", lambda m: f"je Trade {versus(float(m[1].replace(',', '.')))} als der Markt"))


def _plain(text: str) -> str:
    text = _comma(text)
    for pattern, clear in PLAIN:
        text = re.sub(pattern, clear, text)
    return text


def versus(points: float) -> str:
    """Abstand zum Vergleich in Worten: „0,31 % besser“."""
    return f"{abs(points):.2f} % {'schlechter' if points < 0 else 'besser'}".replace(".", ",")


def _often(p: float) -> str:
    return "weniger als 1" if p < 0.01 else str(min(99, math.ceil(round(p * 100, 1))))


def luck(p: float, confirmed: bool = False) -> tuple[str, str]:
    """Antwort auf „Könnte es bloß Glück sein?“ und wie die Zahl zu lesen ist. p: So oft schneidet eine Idee ohne echten Vorteil mindestens so gut
    ab. confirmed: Sie hielt auch auf neuen Aktien. Ohne das heißt es nie „Eher nicht“, denn unter vielen Ideen ist immer eine mit kleiner Zahl."""
    return ("Gut möglich" if p > MAX_GLUECK else "Eher nicht" if p <= SIGNIFIKANT and confirmed else "Möglich",
            f"Auch eine Idee ohne echten Vorteil hätte in {_often(p)} von 100 Fällen so gut abgeschnitten. Je weniger, desto besser: Bis {SIGNIFIKANT * 100:.0f} ist "
            f"ein gutes Zeichen, über {MAX_GLUECK * 100:.0f} ist die Idee durchgefallen.")


def _whole(text: str) -> str:
    """Begründungen des Sprachmodells sind auf 300 Zeichen gekürzt, oft mitten im Wort. Dann endet der Text mit dem letzten ganzen Satz."""
    if len(text) < 300 or text[-1] in ".!?":
        return text
    end = max(text.rfind(mark) for mark in (". ", "! ", "? "))
    return text[:end + 1] if end > 80 else text.rpartition(" ")[0].rstrip(",;:") + " …"


def discarded(repertoire: dict) -> list[dict]:
    """Verworfene und ersetzte Strategien, neueste zuerst."""
    out = []
    for row in reversed(history(repertoire)):
        if row.get("action") not in ("verworfen", "verbessert") or not row.get("weg"):
            continue
        spec, after = StrategySpec.parse(row["weg"]), StrategySpec.parse(row.get("strategy")) if row["action"] == "verbessert" else None
        t, since, (buy, exact) = _seconds(row["time"]), _seconds(row["lief_seit"]), klartext.condition(spec)
        out.append({"t": t, "symbol": row["symbol"], "marktlage": row["regime"], "art": kind(spec), "kennung": readable(row["weg"]),
                    "kaufen": buy, "genau": exact, "grund": _reason(row),
                    "ersetzt": {"art": kind(after), "kennung": after.title()} if after else None,
                    "tage": round((t - since) / 86400, 1) if since else None})
    return out


def _doubt(test: dict, windows: list) -> str:
    """Warum man dem Test nicht zu sehr trauen sollte. Leer, wenn nichts dagegen spricht."""
    traded, points = [w for w in windows if w is not None], []
    if test["trades"] < FEW_TRADES:
        points.append(f"nur {test['trades']} Trades im Test")
    if not traded:
        points.append("früher kein einziger Trade zum Vergleich")
    elif sum(w > 0 for w in traded) * 2 < len(traded):
        points.append("früher überwiegend Verlust")
    text = " und ".join(points)
    return f"{text[:1].upper()}{text[1:]}. Das kann Zufall sein." if text else ""


def active(state: Path, repertoire: dict) -> list[dict]:
    out = []
    for s in view.strategies(state):
        entry = repertoire[s.symbol][s.regime]
        windows = [w for w in entry.get("robust_windows") or [] if w is not None]
        stand = entry.get("stand") if entry.get("stand") in STAND else "erprobung"
        test, hold, (buy, exact) = s.test, s.test_buy_hold, klartext.condition(StrategySpec.of(entry))
        out.append({
            "symbol": s.symbol, "marktlage": s.regime, "art": kind(StrategySpec.of(entry)), "kennung": s.label,
            "kaufen": buy, "genau": exact, "verkaufen": s.sell_when, "seit": _seconds(entry.get("since")), "von": SOURCES.get(s.source, s.source),
            "stand": stand, "stand_text": STAND[stand], "widerlegt_wenn": _comma(s.refuted_when.partition(" (")[0]),
            "test": {"netto_pct": test["net_return_pct"], "halten_pct": hold["net_return_pct"], "durchgehend_pct": test["buy_hold_pct"],
                     "trades": test["trades"], "treffer_pct": test["win_rate_pct"], "rueckgang_pct": test["max_drawdown_pct"],
                     "gebuehren": test["fees_paid"]},
            "frueher": {"plus": sum(w > 0 for w in windows), "von": len(windows)}, "zweifel": _doubt(test, windows),
            "paper": {"trades": s.paper["trades"], "netto": s.paper["pnl"]} if s.paper else None, "beobachtet": entry.get("beobachtet"),
        })
    return out


def testing(runner: dict, repertoire: dict, ideas: list[dict]) -> list[dict]:
    """Was beim nächsten Laborlauf an der Reihe ist: Aktien nach einem Ereignis und Ideen aus dem Gespräch."""
    urgent = {s: {"since": None, "reason": "Strategie widerlegt, das Labor sucht sofort eine neue"} for s in runner.get("relab", [])}
    rows = [{"was": "aktie", "symbol": symbol, "titel": "", "grund": _whole(p.get("reason") or "Neue Meldungen zur Firma"), "seit": _seconds(p.get("since")),
             "strategien": sum(e.get("stand") != "pausiert" for e in repertoire.get(symbol, {}).values())} for symbol, p in {**runner.get("relab_pending", {}), **urgent}.items()]
    rows += [{"was": "idee", "symbol": None, "titel": i.get("name") or klartext.sentence(StrategySpec.of(i)) or kind(StrategySpec.of(i)), "grund": i.get("why", ""), "seit": _seconds(i["time"]),
              "strategien": 0, "versuche": i.get("versuche"), "glueck": luck(i["zufall_p"]) if i.get("zufall_p") is not None else None} for i in ideas if i["result"] is None and not i.get("experiment")]
    return sorted(rows, key=lambda r: r["seit"] or 0, reverse=True)


def idea_score(state: Path, repertoire: dict) -> dict:
    """Wie viele verschiedene Ideen des Sprachmodells das Labor geprüft hat und wie viele es je übernommen hat."""
    tried = {i["strategy"] for r in view.load(state / "ideas.json", []) for i in r.get("ideas", [])}
    used = {h.get("strategy") for h in repertoire.get("_history", []) if h.get("action") in ("neu", "verbessert")}
    used |= {StrategySpec.of(e).label() for s, entries in repertoire.items() if not s.startswith("_") for e in entries.values()}
    return {"geprueft": len(tried), "uebernommen": len(tried & used)}


ORIGIN = {"denker": "Idee der KI", "modell": "Idee des kleinen Modells", "geschaerft": "Abwandlung", "neu": "Neue Regel"}
MAX_GONE = 100  # verworfene Versuche, mehr liest niemand


def trials(state: Path, ideas: list[dict]) -> list[dict]:
    """Versuche aus dem Testbetrieb im Paper-Trading, dazu Ideen der KI, die auf ihren Start warten. Name und Begründung einer Idee
    sind privat und kommen nur aus ideas dazu, im öffentlichen Zustand steht allein die Regel."""
    own = {(spec.label(), i.get("marktlage")): i for i in ideas if i.get("experiment") and (spec := StrategySpec.of(i))}
    rows, gone = [], 0
    for t in testbetrieb.uebersicht(state):
        gone += t["stand"] == "verworfen"
        if gone > MAX_GONE:
            break
        idea = own.get((t["label"], t["marktlage"])) or own.get((t["label"], None)) or {}
        rows.append({**_trial(t["label"], t["marktlage"], t["titel"], idea), "seit": _seconds(t["seit"]), "stand": t["stand"], "grund": _plain(t["grund"] or ""),
                     "herkunft": ORIGIN.get(t["herkunft"], t["herkunft"]), "aus": strategy_name(t["aus"]) if t.get("aus") else "",
                     "ki": t["herkunft"] in testbetrieb.AI, **{k: t[k] for k in ("trades", "laufend", "netto_pct", "vorsprung_pct", "kaeufe")}})
    waiting = [_trial(label, regime, strategy_name(label), idea) | {"seit": _seconds(idea["time"]), "stand": "wartet", "grund": "", "herkunft": ORIGIN["denker"], "aus": "",
               "ki": True, "trades": 0, "laufend": 0, "netto_pct": None, "vorsprung_pct": None, "kaeufe": 0}
               for (label, regime), idea in own.items() if idea["result"] is None]
    return _numbered(rows + waiting)


def _numbered(rows: list[dict]) -> list[dict]:
    """Versuche mit demselben Satz unterscheiden sich nur in den genauen Werten. Dann sagt eine Nummer, dass es verschiedene sind."""
    same = defaultdict(list)
    for r in rows:
        same[r["titel"], r["marktlage"], r["stand"] == "verworfen"].append(r)
    for group in same.values():
        for n, r in enumerate(group, 1):
            r["variante"] = f"Variante {n} von {len(group)}" if len(group) > 1 else ""
    return rows


def _trial(label: str, regime: str | None, title: str, idea: dict) -> dict:
    spec = StrategySpec.parse(label)
    (buy, exact), said = klartext.condition(spec), klartext.sentence(spec)
    title = title.removeprefix("Eigene Regel (").removesuffix(")") if title.startswith("Eigene Regel (") else title
    return {"id": versuchsbuch.kennung(label, regime), "titel": idea.get("name") or said or title[:1].upper() + title[1:], "marktlage": regime,
            "warum": idea.get("why", ""), "kaufen": buy if idea.get("name") or not said else "", "genau": exact, "verkaufen": view.SELL_RULE,
            "wieder": strategy_text(spec.family, spec.params)[1] if spec else ""}


TRIED, OPEN, FAILED = "probiert", "offen", "durchgefallen"
GROUPS = ((TRIED, "Probiert der Bot aus", "Nur mit Spielgeld im Paper-Trading."), (OPEN, "Noch offen", "Damit kauft der Bot noch nicht."),
          (FAILED, "Funktioniert nicht", "Damit kauft der Bot nicht."))


def experiments(path: Path, used: dict | None = None) -> dict:
    """Versuchsbuch der KI, geordnet nach dem, was daraus wurde, je Gruppe der neueste Versuch zuerst. Zu jedem Versuch ein Titel (was
    die KI gelernt hat, in einfachen Worten, sonst ihre Vermutung), ein Fazit, was der Bot damit macht und die Zahlen als fertige Zeilen: Name,
    Wert und bei Bedarf eine Erklärung. used: siehe in_use."""
    rows = []
    for v in reversed(versuchsbuch.alle(path)):
        (group, result), now = _verdict(v), (used or {}).get((v["zahlen"].get("strategie"), v.get("marktlage")))
        if now:
            group, result = now[0], now[1] if now[0] == FAILED else result
        rows.append({"id": v["id"], "t": _seconds(v["time"]), "titel": v["einfach"] or v["vermutung"] or v["was"], "vermutung": v["vermutung"] if v["einfach"] else "", "was": v["was"], "marktlage": v.get("marktlage"),
                     "urteil": _plain(v["urteil"][:1].upper() + v["urteil"][1:]), "lehre": v["lehre"], "stand": group, "fazit": result,
                     "einsatz": now[1] if now and now[0] != FAILED else "", "zahlen": _figures(v["zahlen"])})
    groups = [{"stand": g, "name": name, "folge": text, "zeilen": [r for r in rows if r["stand"] == g]} for g, name, text in GROUPS]
    return {"anzahl": versuchsbuch.anzahl(path), "fazit": _summary(rows), "gruppen": [g for g in groups if g["zeilen"]]}


def _summary(rows: list[dict]) -> str:
    n = {g: sum(r["stand"] == g for r in rows) for g, *_ in GROUPS}
    parts = [f"{n[g]} {one if n[g] == 1 else many}" for g, one, many in ((FAILED, "funktioniert nicht", "funktionieren nicht"), (OPEN, "ist noch offen", "sind noch offen"))
             if n[g]] + ([f"{n[TRIED]} probiert der Bot aus"] if n[TRIED] else [])
    return f"{len(rows)} {'Idee' if len(rows) == 1 else 'Ideen'} geprüft: {', '.join(parts)}." if rows else ""


def in_use(state: Path, repertoire: dict, ideas: list[dict]) -> dict[tuple[str, str | None], tuple[str, str]]:
    """Was der Bot mit einer Strategie macht, je Regel und Marktlage: Gruppe und ein Satz dazu. Ohne Eintrag macht er nichts damit."""
    out: dict[tuple[str, str | None], tuple[str, str]] = {}

    def mark(label: str, regimes: list, group: str, text: str) -> None:
        out.update({(label, r): (group, text) for r in [*regimes, None]})  # None: über alle Marktlagen gerechnet

    trials = testbetrieb.uebersicht(state)
    for t in reversed([t for t in trials if t["stand"] == "verworfen"]):
        mark(t["label"], [t["marktlage"]], FAILED, f"Im Paper-Trading ausprobiert und aussortiert: {_plain(t['grund'] or '')}")
    for i in ideas:
        if i["result"] is None:
            mark(StrategySpec.of(i).label(), [i["marktlage"]] if i.get("marktlage") else list(REGIMES),
                 *((TRIED, "Startet nach dem nächsten Tagesabschluss.") if i.get("experiment") else (OPEN, "Noch nicht. Das Labor prüft sie nach dem nächsten Tagesabschluss.")))
    for t in trials:
        if t["stand"] != "verworfen":
            result = f"{t['trades']} {'Trade' if t['trades'] == 1 else 'Trades'} bisher, je Trade {versus(t['vorsprung_pct'])} als der Markt." \
                if t["trades"] and t["vorsprung_pct"] is not None else "Noch kein abgeschlossener Trade."
            mark(t["label"], [t["marktlage"]], TRIED, f"Läuft seit {t['seit'][8:10]}.{t['seit'][5:7]}. im Paper-Trading. {result}")
    held = defaultdict(set)
    for symbol, entries in repertoire.items():
        for regime, e in entries.items() if not symbol.startswith("_") else ():
            if e.get("stand") != "pausiert":
                held[StrategySpec.of(e).label(), regime].add(symbol)
    for (label, regime), symbols in held.items():
        mark(label, [regime], TRIED, f"Im Einsatz bei {', '.join(sorted(symbols))}.")
    return out


def _edge(z: dict) -> float | None:
    return next((z[k] for k in ("vorsprung_je_trade_pct", "vorsprung_pct") if z.get(k) is not None), None)


def _chance(z: dict) -> tuple[float | None, bool]:
    """Der schlechtere Zufallswert aus Entwicklung und neuen Aktien, gemessen wie beim Start eines Versuchs, und ob beide vorliegen. Wenige Fälle
    zählen nicht."""
    parts = [x["zufall_p"] for x in (z, z.get("gegenprobe") or {}) if x.get("zufall_p") is not None and (x.get("trades") or x.get("faelle") or 0) >= MIN_TRADES]
    return max(parts, default=None), len(parts) == 2


def _verdict(v: dict) -> tuple[str, str]:
    """Fazit in einem Satz und in welche Gruppe der Versuch damit gehört."""
    z, new, rule = v["zahlen"], v["zahlen"].get("gegenprobe") or {}, v["art"] != versuchsbuch.BEDINGUNG
    (p, both), exam, edge, later = _chance(z), z.get("bestanden"), _edge(z), v.get("nachpruefung") or {}  # später an anderen Aktien oder Jahren
    if later and not later["bestanden"]:
        return FAILED, later["text"]
    if versuchsbuch.veraltet(v):
        return OPEN, "Muss neu geprüft werden. Der alte Test rechnete zu gut und zählt nicht mehr."
    if exam is False and z.get("trades", 0) < MIN_PRUEFTRADES:
        return FAILED, "In der Schlussprüfung durchgefallen, weil es dort zu wenige Trades gab."
    if p is None and exam is None:
        return OPEN, "Kam zu selten vor, um etwas darüber zu sagen."
    if edge is not None and edge <= 0:
        return FAILED, "Bringt nach Kosten nicht mehr, als der Markt in denselben Tagen brachte." if rule else "Danach stiegen die Kurse nicht stärker als der Markt."
    if _edge(new) is not None and _edge(new) <= 0:
        return FAILED, f"Auf {new['aktien']} neuen Aktien war der Vorteil wieder weg."
    if z.get("netto_je_trade_pct", 1) <= 0:
        return FAILED, "Besser als der Markt, verliert nach Kosten aber trotzdem Geld."
    if "kleiner als die Kosten" in v["urteil"] and "deutlich besser" not in v["urteil"]:
        return FAILED, "Der Vorteil ist kleiner als die Kosten eines Trades."
    if p is not None and p > MAX_GLUECK:
        return FAILED, f"Wohl nur Glück. Durch reinen Zufall kommt man in {_often(p)} von 100 Fällen genauso weit."
    if later:
        return OPEN, later["text"]
    if p is None:
        return OPEN, "Schlussprüfung bestanden, aber mit zu wenigen Trades für einen Beweis."
    if exam:
        return OPEN, f"Schlussprüfung bestanden, aber nicht bewiesen. Durch reinen Zufall kommt man in {_often(p)} von 100 Fällen genauso weit."
    if both and p <= SIGNIFIKANT:
        return OPEN, f"Vielversprechend, aber nicht bewiesen. Auch auf {new['aktien']} neuen Aktien besser als der Markt."
    # Unter Hunderten Ideen liegen viele schon durch Glück unter der Grenze, mehr verspricht das Fazit deshalb nicht
    return OPEN, f"Nicht bewiesen. {'Solche Käufe waren etwas besser' if rule else 'Danach stiegen die Kurse etwas stärker'} als der Markt, das kann aber auch Glück sein."


def _figures(z: dict) -> list[list[str]]:
    count, percent = lambda n: f"{n:,}".replace(",", "."), lambda x: f"{x:+.2f} %".replace(".", ",")
    out = [["Geprüfte Käufe", count(z["trades"])]] if z.get("trades") is not None else []
    if z.get("faelle"):
        out.append(["Geprüfte Fälle", count(z["faelle"])])
    out += [[name, percent(z[key])] for key, name in (("netto_je_trade_pct", "Ergebnis je Kauf nach Kosten"), ("danach_pct", f"Kursänderung nach {z.get('tage')} Tagen"))
            if z.get(key) is not None]
    new, control, (p, both) = z.get("gegenprobe") or {}, z.get("kontrolle") or {}, _chance(z)
    out += [["Verglichen mit dem Markt", versus(_edge(z))]] if _edge(z) is not None else []
    out += [[f"Auf {new['aktien']} neuen Aktien", versus(_edge(new))]] if _edge(new) is not None else []
    out += [["Vor 2003, ganze Branchen", versus(z["frueher"]["vorsprung_pct"])]] if z.get("frueher") else []
    edges = [e for e in (_edge(z), _edge(new)) if e is not None]
    if p is not None and edges and min(edges) > 0:  # ohne Vorsprung gibt es nichts, was Glück sein könnte
        out.append(["Könnte es bloß Glück sein?", *luck(p, confirmed=both)])
    if (gap := control.get("abstand_je_jahr_pct")) is not None:
        sure = gap > 0 and control.get("zufall_p") is not None and control["zufall_p"] <= SIGNIFIKANT
        out.append(["Liegt es am vermuteten Grund?", "Wohl ja" if sure else "Nicht belegt",
                    f"Zum Vergleich hat die KI dieselbe Lage ohne diesen Grund gerechnet. Mit ihm lief es im Schnitt der Jahre {versus(gap)}."])
    return out


DROPPED = "Verwendet er nicht mehr"
USE = {learn.EFFECT["bewaehrt"]: "Verwendet er", learn.EFFECT["pausiert"]: DROPPED, learn.EFFECT["erprobung"]: "Muss sich neu beweisen"}


def _use(lesson: dict) -> str | None:
    """Ob der Bot die Strategie, von der eine Erkenntnis handelt, noch verwendet, auf einen Blick."""
    dropped = lesson["id"].startswith("versuche:") and lesson["id"] != "versuche:vorn"  # im Testbetrieb aussortiert
    return DROPPED if dropped else USE.get(lesson["folge"])


RESULT = {learn.EFFECT["bewaehrt"]: "hat sich bewährt", learn.EFFECT["pausiert"]: "lohnt sich nicht", learn.EFFECT["erprobung"]: "wird neu erprobt"}


def _lesson(lesson: dict) -> dict:
    """Eine Erkenntnis zum Lesen: Statt „Rücksetzer 2/10/50“ steht da, wann diese Strategie kauft."""
    out = {**lesson, "beleg": _plain(lesson["beleg"]), "einsatz": _use(lesson)}
    label, _, regime = (lesson["strategie"] or "").rpartition("|")
    if not (when := klartext.when(StrategySpec.parse(label))):
        return out
    if lesson["id"].startswith("stand:"):
        place = learn.REGIME_NAMES.get(regime, regime)
        return {**out, "text": f"{place[:1].upper()}{place[1:]} zu kaufen, wenn die Aktie {when}, {RESULT[lesson['folge']]}."}
    name, said = strategy_name(label), f"„{klartext.sentence(StrategySpec.parse(label))}“"
    return {**out, "text": lesson["text"].replace(name, said), "beleg": out["beleg"].replace(name, said)}


def _merged(lessons: list[dict]) -> list[dict]:
    """Strategien, die sich nur in genauen Werten unterscheiden, ergeben denselben Satz. Er steht einmal da."""
    out: dict[str, dict] = {}
    for g in lessons:
        if first := out.get(g["text"]) if g["strategie"] else None:
            first["symbole"] = list(dict.fromkeys([*first["symbole"], *g["symbole"]]))
            first["varianten"] += 1
        else:
            out[g["text"] if g["strategie"] else g["id"]] = {**g, "varianten": 1}
    return list(out.values())


def overview(state: Path, ideas: Path | None = None, versuche: Path | None = None) -> dict:
    """Alles für die Teile „Strategien“ und „Gelernt“. ideas und versuche sind privat und nur für die App am eigenen Rechner."""
    repertoire, runner = view.load(state / "repertoire.json", {}), view.load(state / "runner.json", {})
    private = chat_ideas(ideas) if ideas else []
    rows, log, lessons = active(state, repertoire), repertoire.get("_history", []), [_lesson(g) for g in learn.gelernt(state)]
    for row in rows:  # Warum der Bot mit einer pausierten Strategie nicht kauft, obwohl ihr Test an dieser Aktie gut aussieht
        row["pausiert_weil"] = _proof(lessons, row) if row["stand"] == "pausiert" else None
    own_rules = view.load(state / "ipo.json", {})  # Börsenneulinge handelt der Bot nach eigenen Regeln, nicht nach dem Repertoire
    return {
        "aktiv": rows, "verworfen": discarded(repertoire), "seit": _seconds(log[0]["time"]) if log else None,
        "pruefung": testing(runner, repertoire, private), "ideen": idea_score(state, repertoire),
        "ohne": {s: [r for r in REGIMES if r not in entries] for s, entries in repertoire.items() if not s.startswith("_") and s not in own_rules and len(entries) < len(REGIMES)},
        "zuletzt": _lab_time(state / "lab_report.md"), "gelernt": _merged(lessons),
        "eigene_regeln": [s for s in own_rules if s in repertoire], "versuche": experiments(versuche, in_use(state, repertoire, private)) if versuche else None,
        "testbetrieb": trials(state, private),
    }


def _proof(lessons: list[dict], row: dict) -> str:
    key = f"stand:{row['kennung']}|{row['marktlage']}:"
    return next((g["beleg"] for g in lessons if g["id"].startswith(key)), "")


def _lab_time(report: Path) -> int | None:
    """Zeit des letzten Laborlaufs aus der Überschrift des Berichts. Die Dateizeit stimmt nach einem git pull nicht."""
    if not report.exists():
        return None
    with open(report, encoding="utf-8") as fh:
        found = re.search(r"(\d{4}-\d\d-\d\d) (\d\d:\d\d) UTC", fh.readline())
    return _seconds(f"{found[1]}T{found[2]}:00+00:00") if found else None
