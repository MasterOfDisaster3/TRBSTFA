"""Strategie-Ideen vom Sprachmodell.

Das Modell sieht das aktuelle Repertoire mit Test- und Paper-Ergebnissen und schlägt neue Varianten
aus dem Strategie-Baukasten vor. Jede Idee wird streng geprüft (bekannte Familie, gültige Parameter)
und landet nur als Kandidat im Labor: ins Repertoire kommt sie erst, wenn sie wie jede andere
Strategie im Backtest auf unbekannten Daten und in der Gegenprobe besteht.
"""

from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import rules
from .strategies import RULE, StrategySpec

IDEAS_PROMPT = """Du bist Strategie-Berater eines regelbasierten Aktien-Bots. Du siehst sein Repertoire
(Strategie je Aktie und Marktlage) mit Ergebnissen im Test und im Paper-Trading.
Verfügbare Bausteine (nur diese!):
- rsi_reversion [periode 2-30, kaufen_unter 5-45, verkaufen_ueber 40-90]
- trend_rsi [periode 2-30, kaufen_unter 5-45, verkaufen_ueber 40-90, trend_tage 20-250]
- sma_cross [schnell 2-100, langsam 10-300, schnell < langsam]
- breakout [einstieg_tage 5-200, ausstieg_tage 3-100, ausstieg < einstieg]
Berücksichtige die Lehren aus den letzten Nachbetrachtungen. Bewerte kritisch, was schwach ist, und schlage
bis zu 8 neue Parametervarianten vor. Lege für jede Idee ihre Nullhypothese fest: ab wann gilt sie als widerlegt?
Antworte ausschließlich mit JSON:
{"comment": "2-3 Sätze auf Deutsch", "ideas": [{"family": "...", "params": [..], "why": "ein Satz",
 "widerlegt_wenn": {"verluste_in_folge": 2-10, "verlust_pct": -1 bis -30}}]}"""

LIMITS = {
    "rsi_reversion": [(2, 30), (5, 45), (40, 90)],
    "trend_rsi": [(2, 30), (5, 45), (40, 90), (20, 250)],
    "sma_cross": [(2, 100), (10, 300)],
    "breakout": [(5, 200), (3, 100)],
}


def validate(idea: dict) -> StrategySpec | None:
    family = idea.get("family")
    params = idea.get("params")
    if family not in LIMITS or not isinstance(params, list) or len(params) != len(LIMITS[family]):
        return None
    try:
        vals = [int(round(float(p))) for p in params]
    except (TypeError, ValueError):
        return None
    if any(not lo <= v <= hi for v, (lo, hi) in zip(vals, LIMITS[family])):
        return None
    if family == "sma_cross" and vals[0] >= vals[1]:
        return None
    if family == "breakout" and vals[1] >= vals[0]:
        return None
    if family in ("rsi_reversion", "trend_rsi") and vals[1] >= vals[2]:
        return None
    return StrategySpec(family, tuple(vals))


def summarize(repertoire: dict, regime_stats: dict) -> str:
    rows = []
    for sym, entries in repertoire.items():
        if sym.startswith("_"):
            continue
        for regime, e in entries.items():
            paper = regime_stats.get(sym, {}).get(regime, {})
            rows.append(f"{sym} {regime}: {StrategySpec.of(e).title()} Test netto {e['test']['net_return_pct']:+.1f} %, "
                        f"Sharpe {e['test']['sharpe']:.2f} vs Kaufen-und-Halten {e['test_buy_hold']['sharpe']:.2f}, "
                        f"früher {e.get('robust_windows')}, Paper {paper.get('return_pct', 0):+.1f} % in {paper.get('trades', 0)} Trades")
    return "\n".join(rows) or "Repertoire leer"


def validate_falsification(rule) -> dict | None:
    try:
        n, pct = int(rule["verluste_in_folge"]), float(rule["verlust_pct"])
    except (TypeError, KeyError, ValueError):
        return None
    return {"verluste_in_folge": n, "verlust_pct": round(pct, 1)} if 2 <= n <= 10 and -30 <= pct <= -1 else None


def ask_ideas(brain, repertoire: dict, regime_stats: dict, lessons: list[str] | None = None
              ) -> tuple[str, list[tuple[StrategySpec, str]], dict[str, dict]]:
    context = summarize(repertoire, regime_stats)
    if lessons:
        context += "\nLehren aus den Nachbetrachtungen:\n" + "\n".join(f"- {l}" for l in lessons[-15:])
    raw = brain._complete(IDEAS_PROMPT, context)
    data = json.loads(re.search(r"\{.*\}", raw, re.DOTALL).group(0))
    ideas, rules = [], {}
    for idea in data.get("ideas", [])[:8]:
        spec = validate(idea) if isinstance(idea, dict) else None
        if spec:
            ideas.append((spec, str(idea.get("why", ""))[:200]))
            rule = validate_falsification(idea.get("widerlegt_wenn"))
            if rule:
                rules[spec.label()] = rule
    return str(data.get("comment", ""))[:600], ideas, rules


# Ideen aus dem Gespräch mit dem Agenten. Liegen privat neben dem state-Ordner und werden nur angehängt:
# eine Zeile "idee" beim Vormerken, eine Zeile "geprueft" nach dem Laborlauf.

def _append(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, (json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
    finally:
        os.close(fd)


def choose(family: str | None = None, params: list | None = None, rule: dict | None = None) -> StrategySpec:
    """Strategie aus einem Baustein samt Parametern oder aus einer frei zusammengesetzten Regel (siehe rules.py)."""
    if rule is not None:
        if family or params:
            raise ValueError("Entweder ein Baustein mit Parametern oder eine eigene Regel, nicht beides")
        from . import rules
        return StrategySpec(RULE, (rules.compact(rules.validate(json.loads(rule) if isinstance(rule, str) else rule)),))
    spec = validate({"family": family, "params": params})
    if spec is None:
        raise ValueError(f"Kein gültiger Baustein: {family} {params}. Erlaubt sind {LIMITS}, oder eine eigene Regel")
    return spec


def queue_idea(path: Path, spec: StrategySpec, why: str, rule: dict | None = None, name: str = "", versuche: int = 1,
               zufall_p: float | None = None, experiment: bool = False, marktlage: str | None = None, mehr: dict | None = None) -> dict:
    """Merkt eine Strategie für den nächsten vollen Laborlauf vor. Ins Repertoire kommt sie nur, wenn sie dort besteht.
    versuche: wie viel vorher ausprobiert wurde. zufall_p: wie leicht das Ergebnis der Schlussprüfung auch Zufall sein kann.
    experiment: Sie soll ohne Beweis im Paper-Trading laufen, auf Wunsch nur in einer Marktlage.
    mehr: weitere Angaben für die Auswertung, etwa welche KI die Idee hatte."""
    if waiting(path, spec, marktlage, experiment):
        raise ValueError("Genau diese Idee ist schon vorgemerkt")
    if spec.family == RULE and rules.braucht_markt(rules.from_compact(spec.params[0])):
        raise ValueError("Diese Regel braucht den Gesamtmarkt, die Branche oder Meldungen, und das sieht der Bot beim Handeln noch nicht. Halte das Ergebnis mit lehre_festhalten "
                         "fest. Trägt sie auf den neuen Aktien, schreib das in den Bericht, dann lässt es sich einbauen")
    row = {"type": "idee", "id": uuid.uuid4().hex[:12], "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "family": spec.family, "params": list(spec.params), "name": name[:80], "why": str(why)[:500],
           "widerlegt_wenn": validate_falsification(rule), "versuche": versuche, "zufall_p": zufall_p,
           **({"experiment": True} if experiment else {}), **({"marktlage": marktlage} if marktlage else {}), **(mehr or {})}
    _append(Path(path), row)
    return row


def waiting(path: Path, spec: StrategySpec, marktlage: str | None = None, experiment: bool = False) -> bool:
    return any(StrategySpec.of(i) == spec and i.get("marktlage") == marktlage and bool(i.get("experiment")) == experiment
               for i in chat_ideas(path) if i["result"] is None)


def _rows(path: Path) -> list[dict]:
    rows = []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def chat_ideas(path: Path, zurueckgezogene: bool = False) -> list[dict]:
    """Alle Ideen aus Gesprächen. result ist None, solange das Labor sie noch nicht geprüft hat. Bei zurückgezogenen steht der Grund dabei."""
    ideas, results, weg = {}, {}, {}
    if Path(path).exists():
        for row in _rows(path):
            if row.get("type") == "idee":
                ideas[row["id"]] = row
            elif row.get("type") == "geprueft":
                results[row["id"]] = row
            elif row.get("type") == "zurueckgezogen" and row["id"] not in results:
                weg[row["id"]] = row.get("grund", "")
    return [{**row, "result": results.get(i), **({"zurueckgezogen": weg[i]} if i in weg else {})} for i, row in ideas.items()
            if zurueckgezogene or i not in weg]


def withdraw_idea(path: Path, idea_id: str, grund: str) -> dict:
    """Nimmt eine Idee zurück, solange das Labor sie noch nicht hat. Danach entscheidet nur noch ihr Ergebnis."""
    idea = next((i for i in chat_ideas(path) if i["id"] == idea_id), None)
    if idea is None:
        raise ValueError(f"Die Idee {idea_id} gibt es nicht. Die Kennungen stehen im Versuchsbuch unter warten_auf_den_start")
    if idea["result"]:
        raise ValueError("Sie läuft schon. Jetzt entscheidet, was sie im Paper-Trading zeigt")
    _append(Path(path), {"type": "zurueckgezogen", "id": idea_id, "time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "grund": str(grund)[:500]})
    return idea


def finish_idea(path: Path, idea_id: str, adopted: list[str], tested: int) -> None:
    _append(Path(path), {"type": "geprueft", "id": idea_id, "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                         "uebernommen_fuer": adopted, "getestete_aktien": tested})
