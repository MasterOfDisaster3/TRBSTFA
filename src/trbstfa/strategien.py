"""Strategien zum Anzeigen: Was ist im Einsatz, was wird geprüft, was ist verworfen, und jeweils warum.

Liest nur, was Labor und Bot ohnehin schreiben (repertoire.json, runner.json, ideas.json). App, Terminal und KI bekommen
von hier dieselben Sätze.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from . import learn, testbetrieb, view
from .assistant import versuchsbuch
from .assistant.present import strategy_name
from .explain import strategy_text
from .ideas import chat_ideas
from .regime import REGIMES
from .strategies import StrategySpec, readable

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
    """Dezimalkomma. Das Labor schreibt Zahlen in Sätzen mit Punkt."""
    return re.sub(r"(\d)\.(\d)", r"\1,\2", text)


def discarded(repertoire: dict) -> list[dict]:
    """Verworfene und ersetzte Strategien, neueste zuerst."""
    out = []
    for row in reversed(history(repertoire)):
        if row.get("action") not in ("verworfen", "verbessert") or not row.get("weg"):
            continue
        spec, after = StrategySpec.parse(row["weg"]), StrategySpec.parse(row.get("strategy")) if row["action"] == "verbessert" else None
        t, since = _seconds(row["time"]), _seconds(row["lief_seit"])
        out.append({"t": t, "symbol": row["symbol"], "marktlage": row["regime"], "art": kind(spec), "kennung": readable(row["weg"]),
                    "kaufen": strategy_text(spec.family, spec.params)[0] if spec else "", "grund": _reason(row),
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
        test, hold = s.test, s.test_buy_hold
        out.append({
            "symbol": s.symbol, "marktlage": s.regime, "art": kind(StrategySpec.of(entry)), "kennung": s.label,
            "kaufen": s.buy_when, "verkaufen": s.sell_when, "seit": _seconds(entry.get("since")), "von": SOURCES.get(s.source, s.source),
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
    rows = [{"was": "aktie", "symbol": symbol, "titel": "", "grund": p.get("reason") or "Neue Meldungen zur Firma", "seit": _seconds(p.get("since")),
             "strategien": sum(e.get("stand") != "pausiert" for e in repertoire.get(symbol, {}).values())} for symbol, p in {**runner.get("relab_pending", {}), **urgent}.items()]
    rows += [{"was": "idee", "symbol": None, "titel": i.get("name") or kind(StrategySpec.of(i)), "grund": i.get("why", ""), "seit": _seconds(i["time"]),
              "strategien": 0, "versuche": i.get("versuche"), "zufall": chance(i["zufall_p"]) if i.get("zufall_p") is not None else None} for i in ideas if i["result"] is None and not i.get("experiment")]
    return sorted(rows, key=lambda r: r["seit"] or 0, reverse=True)


def idea_score(state: Path, repertoire: dict) -> dict:
    """Wie viele verschiedene Ideen des Sprachmodells das Labor geprüft hat und wie viele es je übernommen hat."""
    tried = {i["strategy"] for r in view.load(state / "ideas.json", []) for i in r.get("ideas", [])}
    used = {h.get("strategy") for h in repertoire.get("_history", []) if h.get("action") in ("neu", "verbessert")}
    used |= {StrategySpec.of(e).label() for s, entries in repertoire.items() if not s.startswith("_") for e in entries.values()}
    return {"geprueft": len(tried), "uebernommen": len(tried & used)}


ORIGIN = {"denker": "Idee der KI", "modell": "Idee des kleinen Modells", "geschaerft": "Geschärft", "neu": "Neue Regel"}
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
        parent = StrategySpec.parse(t["aus"]) if t.get("aus") else None
        rows.append({**_trial(t["label"], t["marktlage"], t["titel"], idea), "seit": _seconds(t["seit"]), "stand": t["stand"], "grund": _comma(t["grund"] or ""),
                     "herkunft": ORIGIN.get(t["herkunft"], t["herkunft"]) + (f" aus {strategy_name(parent.label())}" if parent else ""),
                     "ki": t["herkunft"] in testbetrieb.AI, **{k: t[k] for k in ("trades", "laufend", "netto_pct", "vorsprung_pct", "kaeufe")}})
    waiting = [_trial(label, regime, strategy_name(label), idea) | {"seit": _seconds(idea["time"]), "stand": "wartet", "grund": "", "herkunft": ORIGIN["denker"],
               "ki": True, "trades": 0, "laufend": 0, "netto_pct": None, "vorsprung_pct": None, "kaeufe": 0}
               for (label, regime), idea in own.items() if idea["result"] is None]
    return rows + waiting


def _trial(label: str, regime: str | None, title: str, idea: dict) -> dict:
    spec = StrategySpec.parse(label)
    buy = strategy_text(spec.family, spec.params)[0] if spec else label
    title = title.removeprefix("Eigene Regel (").removesuffix(")") if title.startswith("Eigene Regel (") else title
    return {"id": versuchsbuch.kennung(label, regime), "titel": idea.get("name") or title[:1].upper() + title[1:], "marktlage": regime, "warum": idea.get("why", ""),
            "kaufen": buy.partition(": ")[2] or buy, "verkaufen": view.SELL_RULE}


def experiments(path: Path) -> dict:
    """Versuchsbuch der KI, neuester Versuch zuerst. Je Versuch Vermutung, Urteil und Lehre, die Zahlen als fertige Zeilen."""
    old = ". Gerechnet nach dem alten Maßstab, der zu gut aussah"
    rows = [{"id": v["id"], "t": _seconds(v["time"]), "art": v["art"], "vermutung": v["vermutung"], "was": v["was"], "marktlage": v.get("marktlage"),
             "urteil": v["urteil"][:1].upper() + v["urteil"][1:] + (old if versuchsbuch.veraltet(v) else ""), "lehre": v["lehre"], "bestanden": v["zahlen"].get("bestanden"),
             "zahlen": _figures(v["zahlen"])} for v in reversed(versuchsbuch.alle(path))]
    return {"anzahl": versuchsbuch.anzahl(path), "bestanden": sum(r["bestanden"] is True for r in rows), "zeilen": rows}


def _figures(z: dict) -> list[list[str]]:
    percent = lambda x: f"{x:+.2f} %".replace(".", ",")
    out = [["Geprüfte Käufe", str(z["trades"])]] if z.get("trades") is not None else []
    if z.get("faelle"):
        out.append(["Geprüfte Fälle", str(z["faelle"])])
    out += [[name, percent(z[key])] for key, name in (("netto_je_trade_pct", "Nach Kosten je Kauf"), ("danach_pct", f"Kurs nach {z.get('tage')} Tagen"),
                                                      ("vorsprung_je_trade_pct", "Vorsprung je Kauf"), ("vorsprung_pct", "Vorsprung je Fall"))
            if z.get(key) is not None]
    new = z.get("gegenprobe") or {}
    edge = next((new[k] for k in ("vorsprung_je_trade_pct", "vorsprung_pct") if new.get(k) is not None), None)
    out += [[f"Auf {new['aktien']} neuen Aktien", percent(edge)]] if edge is not None else []
    out += [["Abstand zur Kontrolle", percent(z["kontrolle"]["abstand_je_jahr_pct"])]] if "abstand_je_jahr_pct" in z.get("kontrolle", {}) else []
    out += [["In Branchen vor 2003", percent(z["frueher"]["vorsprung_pct"])]] if z.get("frueher") else []
    return out + ([["So gut auch per Zufall", chance(z["zufall_p"])]] if z.get("zufall_p") is not None else [])


def chance(p: float) -> str:
    return "in unter 1 % der Fälle" if p < 0.01 else f"in {p * 100:.0f} % der Fälle"


def overview(state: Path, ideas: Path | None = None, versuche: Path | None = None) -> dict:
    """Alles für die Teile „Strategien“ und „Gelernt“. ideas und versuche sind privat und nur für die App am eigenen Rechner."""
    repertoire, runner = view.load(state / "repertoire.json", {}), view.load(state / "runner.json", {})
    private = chat_ideas(ideas) if ideas else []
    rows, log, lessons = active(state, repertoire), repertoire.get("_history", []), learn.gelernt(state)
    for row in rows:  # Warum der Bot mit einer pausierten Strategie nicht kauft, obwohl ihr Test an dieser Aktie gut aussieht
        row["pausiert_weil"] = _proof(lessons, row) if row["stand"] == "pausiert" else None
    own_rules = view.load(state / "ipo.json", {})  # Börsenneulinge handelt der Bot nach eigenen Regeln, nicht nach dem Repertoire
    return {
        "aktiv": rows, "verworfen": discarded(repertoire), "seit": _seconds(log[0]["time"]) if log else None,
        "pruefung": testing(runner, repertoire, private), "ideen": idea_score(state, repertoire),
        "ohne": {s: [r for r in REGIMES if r not in entries] for s, entries in repertoire.items() if not s.startswith("_") and s not in own_rules and len(entries) < len(REGIMES)},
        "zuletzt": _lab_time(state / "lab_report.md"), "gelernt": lessons,
        "eigene_regeln": [s for s in own_rules if s in repertoire], "versuche": experiments(versuche) if versuche else None,
        "testbetrieb": trials(state, private),
    }


def _proof(lessons: list[dict], row: dict) -> str:
    key = f"stand:{row['kennung']}|{row['marktlage']}:"
    return next((_comma(g["beleg"]) for g in lessons if g["id"].startswith(key)), "")


def _lab_time(report: Path) -> int | None:
    """Zeit des letzten Laborlaufs aus der Überschrift des Berichts. Die Dateizeit stimmt nach einem git pull nicht."""
    if not report.exists():
        return None
    with open(report, encoding="utf-8") as fh:
        found = re.search(r"(\d{4}-\d\d-\d\d) (\d\d:\d\d) UTC", fh.readline())
    return _seconds(f"{found[1]}T{found[2]}:00+00:00") if found else None
