"""Strategien zum Anzeigen: Was ist im Einsatz, was wird geprüft, was ist verworfen, und jeweils warum.

Liest nur, was Labor und Bot ohnehin schreiben (repertoire.json, runner.json, ideas.json). App, Terminal und KI bekommen
von hier dieselben Sätze.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from . import learn, view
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
             "strategien": len(repertoire.get(symbol, {}))} for symbol, p in {**runner.get("relab_pending", {}), **urgent}.items()]
    rows += [{"was": "idee", "symbol": None, "titel": i.get("name") or kind(StrategySpec.of(i)), "grund": i.get("why", ""), "seit": _seconds(i["time"]),
              "strategien": 0} for i in ideas if i["result"] is None]
    return sorted(rows, key=lambda r: r["seit"] or 0, reverse=True)


def idea_score(state: Path, repertoire: dict) -> dict:
    """Wie viele verschiedene Ideen des Sprachmodells das Labor geprüft hat und wie viele es je übernommen hat."""
    tried = {i["strategy"] for r in view.load(state / "ideas.json", []) for i in r.get("ideas", [])}
    used = {h.get("strategy") for h in repertoire.get("_history", []) if h.get("action") in ("neu", "verbessert")}
    used |= {StrategySpec.of(e).label() for s, entries in repertoire.items() if not s.startswith("_") for e in entries.values()}
    return {"geprueft": len(tried), "uebernommen": len(tried & used)}


def overview(state: Path, ideas: Path | None = None) -> dict:
    """Alles für die Teile „Strategien“ und „Gelernt“. ideas: private Ideen aus Gesprächen, nur für die App am eigenen Rechner."""
    repertoire, runner = view.load(state / "repertoire.json", {}), view.load(state / "runner.json", {})
    rows, log = active(state, repertoire), repertoire.get("_history", [])
    own_rules = view.load(state / "ipo.json", {})  # Börsenneulinge handelt der Bot nach eigenen Regeln, nicht nach dem Repertoire
    return {
        "aktiv": rows, "verworfen": discarded(repertoire), "seit": _seconds(log[0]["time"]) if log else None,
        "pruefung": testing(runner, repertoire, chat_ideas(ideas) if ideas else []), "ideen": idea_score(state, repertoire),
        "ohne": {s: [r for r in REGIMES if r not in entries] for s, entries in repertoire.items() if not s.startswith("_") and s not in own_rules and len(entries) < len(REGIMES)},
        "zuletzt": _lab_time(state / "lab_report.md"), "gelernt": getattr(learn, "gelernt", lambda _: [])(state),
    }


def _lab_time(report: Path) -> int | None:
    """Zeit des letzten Laborlaufs aus der Überschrift des Berichts. Die Dateizeit stimmt nach einem git pull nicht."""
    if not report.exists():
        return None
    with open(report, encoding="utf-8") as fh:
        found = re.search(r"(\d{4}-\d\d-\d\d) (\d\d:\d\d) UTC", fh.readline())
    return _seconds(f"{found[1]}T{found[2]}:00+00:00") if found else None
