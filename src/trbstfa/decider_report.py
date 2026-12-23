"""Zwischenstand des Schattenbetriebs: Liegt der Entscheider besser als die heutige Nachrichtenprüfung?

Gezählt wird je Aktie, Tag und Einschätzung nur einmal, sonst zählt ein Ereignis mit zehn Schlagzeilen zehnfach.
Maßstab ist die Kursentwicklung nach der Meldung abzüglich S&P 500: Nach einer negativen Einschätzung sollte sie negativ sein.
Unter MIN_CASES Fällen ist jede Quote Zufall, das steht dann dabei.
"""

from __future__ import annotations

from statistics import mean, median

MIN_CASES = 30
NEGATIVE = ("kauf_pausieren", "verkaufen", "stop_enger")


def _rows(recorder, name: str) -> list[dict]:
    return [r for p in sorted(recorder.dir.glob(f"{name}-*.jsonl")) for r in recorder.read(p)]


def _hits(calls: list[tuple[str, str, int]], outcomes: dict, days: int) -> tuple[int, int, float | None]:
    """calls: (id, Aktie und Tag, erwartete Richtung +1 oder -1). Gibt Fälle, Treffer und mittleren Vorsprung in Prozent zurück."""
    seen, moves = set(), []
    for id_, key, sign in calls:
        excess = outcomes.get((id_, days))
        if excess is None or (key, sign) in seen:
            continue
        seen.add((key, sign))
        moves.append(sign * excess)
    return len(moves), sum(m > 0 for m in moves), mean(moves) if moves else None


def _line(name: str, calls, outcomes) -> str:
    cells = []
    for days in (1, 5):
        n, right, edge = _hits(calls, outcomes, days)
        cells.append(f"{right} von {n} richtig ({edge:+.2f} %)" + ("" if n >= MIN_CASES else ", noch zu wenig") if n else "noch keine Fälle")
    return f"| {name} | {cells[0]} | {cells[1]} |"


def _pace(label: str, rows: list[dict]) -> str | None:
    seen = [r["gesehen_nach_s"] for r in rows if r.get("gesehen_nach_s") is not None]
    done = [r["entschieden_nach_s"] for r in rows if r.get("entschieden_nach_s") is not None]
    if not seen or not done:
        return None
    return f"- {label}: Meldung nach {median(seen) / 60:.1f} Minuten gesehen, nach {median(done) / 60:.1f} Minuten entschieden (Median, {len(done)} Fälle)"


def report(recorder) -> str:
    outcomes = {(o["id"], o["days"]): o["return_pct"] - o["spy_return_pct"] for o in _rows(recorder, "outcomes") if o.get("spy_return_pct") is not None}
    rows, world, effects = _rows(recorder, "entscheider"), _rows(recorder, "welt"), _rows(recorder, "weltwirkung")
    if not rows and not world:
        return "Der Entscheider hat noch nichts mitgeschrieben."
    key = lambda r: f"{r['symbol']} {r['price_time'][:10]}"
    now_neg = [(r["id"], key(r), -1) for r in rows if (r.get("heute") or {}).get("decision") in NEGATIVE]
    new_neg = [(r["id"], key(r), -1) for r in rows if r["aktion"] in NEGATIVE]
    direction = [(r["id"], key(r), 1 if r["schritte"][-1]["richtung"]["wahl"] == "positiv" else -1) for r in rows
                 if r.get("schritte") and r["schritte"][-1]["richtung"]["wahl"] in ("positiv", "negativ") and r["aktion"] != "weiter"]
    impact = [(r["id"], key(r), 1 if r["wirkung"] == "profitiert" else -1) for r in effects]
    failed = sum("ohne brauchbare Antwort" in r.get("grund", "") for r in rows)
    lines = ["# Entscheider im Schatten", "",
             f"{len(rows)} Nachrichtenlagen zu Firmen, {len(world)} Weltnachrichten, davon {sum(bool(r['wichtig']) for r in world)} wichtig. "
             f"{failed} Ausfälle des Modells.", "",
             "| Einschätzung | nach 1 Handelstag | nach 5 Handelstagen |", "| --- | --- | --- |",
             _line("Heutige Prüfung: negativ", now_neg, outcomes), _line("Entscheider: negativ", new_neg, outcomes),
             _line("Entscheider: Richtung bei Ereignissen", direction, outcomes), _line("Weltnachrichten: Wirkung je Aktie", impact, outcomes), "",
             "In Klammern: mittlerer Vorsprung gegenüber dem S&P 500 in die erwartete Richtung, ohne Gebühren."]
    pace = [p for p in (_pace("Firmen", rows), _pace("Welt", world)) if p]
    return "\n".join(lines + (["", "Tempo:", *pace] if pace else []))
