"""Vergleicht lokale Modelle für den Entscheider an gespeicherten Schlagzeilen.

    PYTHONPATH=src python3 forschung/entscheider/vergleich.py ORDNER systemone:tev1:4b chat:qwen2.5:7b bisher:qwen2.5:7b regel

Die Schlagzeilen selbst liegen nicht im Repo (fremde Texte). testfaelle.json enthält nur Prüfsummen und die richtige
Antwort; die Texte holt das Skript aus dem Verlauf des Zweigs origin/paper-state. Ergebnisse landen in ORDNER.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

from trbstfa.decider import ChatModel, Situation, SystemOne, questions
from trbstfa.news import NEWS_PROMPT, rule_review

HERE = Path(__file__).resolve().parent


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=HERE, capture_output=True, check=True).stdout


def cases() -> list[dict]:
    wanted = {c["id"]: c for c in json.loads((HERE / "testfaelle.json").read_text(encoding="utf-8"))}
    found: dict[str, dict] = {}
    commits = git("log", "--format=%H", "origin/paper-state", "--", ":/runner.json").decode().split()
    # Jeder Stand enthält die letzten 200 Prüfungen, deshalb reicht zuerst jeder zehnte
    for commit in dict.fromkeys(commits[::10] + commits):
        for entry in json.loads(git("show", f"{commit}:runner.json")).get("news_log", []):
            for h in entry.get("headlines", []):
                key = hashlib.sha256(f"{entry['symbol']}|{h['title']}".encode()).hexdigest()[:16]
                if key in wanted and key not in found:
                    found[key] = {**wanted[key], "title": h["title"]}
        if len(found) == len(wanted):
            break
    print(f"{len(found)} von {len(wanted)} Testfällen gefunden", flush=True)
    return [found[k] for k in sorted(found)]


def old_prompt(model: ChatModel, case: dict) -> dict:
    """Die heutige Nachrichtenprüfung, unverändert gefragt."""
    reply = model._post("/api/chat", {"model": model.model, "stream": False, "think": False, "format": "json", "options": {"temperature": 0},
                                      "messages": [{"role": "system", "content": NEWS_PROMPT},
                                                   {"role": "user", "content": f"Aktie: {case['symbol']}\nStrategie und Bestand: keine aktive Strategie; "
                                                    f"Aktie nicht im Portfolio\n\nNeue Schlagzeilen:\n- {case['title']}"}]})
    choice = json.loads(reply["message"]["content"])["decision"]
    return {"ereignis": float(choice != "unveraendert"), "richtung": {"wahl": "?"}, "aktion": {"wahl": choice}}


def scores(rows: list[dict], cut: float) -> dict:
    ok = [r for r in rows if "fehler" not in r]
    hit = sum(r["p"] >= cut and r["ereignis"] for r in ok)
    alarm = sum(r["p"] >= cut and not r["ereignis"] for r in ok)
    miss = sum(r["p"] < cut and r["ereignis"] for r in ok)
    quiet = len(ok) - hit - alarm - miss
    known = [r for r in ok if r["ereignis"] and r["richtung"] != "unklar"]
    return {"n": len(ok), "fehler": len(rows) - len(ok), "erkannt": hit, "verpasst": miss, "fehlalarm": alarm, "ruhig": quiet,
            "ausgewogen": round((hit / max(hit + miss, 1) + quiet / max(quiet + alarm, 1)) / 2, 3),
            "richtung_ok": sum(r["r"] == r["richtung"] for r in known), "richtung_n": len(known),
            "richtung_verkehrt": sum({r["r"], r["richtung"]} == {"negativ", "positiv"} for r in known)}


def main() -> None:
    out, specs = Path(sys.argv[1]), sys.argv[2:]
    out.mkdir(parents=True, exist_ok=True)
    data = cases()
    summary = []
    for spec in specs:
        kind, _, name = spec.partition(":")
        model = {"systemone": SystemOne, "chat": ChatModel, "bisher": ChatModel}.get(kind, lambda *a, **k: None)(name, timeout=300)
        rows, seconds = [], []
        for i, c in enumerate(data):
            started = time.time()
            try:
                if kind == "regel":
                    choice = rule_review([{"title": c["title"]}])["decision"]
                    a = {"ereignis": float(choice != "unveraendert"), "richtung": {"wahl": "?"}, "aktion": {"wahl": choice}}
                elif kind == "bisher":
                    a = old_prompt(model, c)
                else:
                    a = model.ask(Situation(c["symbol"], [{"title": c["title"]}]).text(), questions(c["symbol"], False))
                rows.append({**c, "p": a["ereignis"], "r": a["richtung"]["wahl"], "aktion": a["aktion"]["wahl"], "voll": a})
            except Exception as exc:
                rows.append({**c, "fehler": f"{type(exc).__name__}: {exc} {getattr(exc, 'read', lambda: b'')()[:200]}"})
                if i >= 4 and all("fehler" in r for r in rows):
                    break
            if i:  # der erste Aufruf enthält das Laden des Modells
                seconds.append(time.time() - started)
        # Schwelle auf der einen Hälfte wählen, auf der anderen messen
        fit, test = [r for r in rows if int(r["id"], 16) % 2 == 0], [r for r in rows if int(r["id"], 16) % 2]
        cut = max((x / 20 for x in range(1, 20)), key=lambda c: (scores(fit, c)["ausgewogen"], -abs(c - 0.5)))
        seconds.sort()
        res = {"modell": spec, "fest_0.5_alle": scores(rows, 0.5), "schwelle": cut, "testhaelfte": scores(test, cut),
               "sek_median": round(seconds[len(seconds) // 2], 3) if seconds else None,
               "sek_p95": round(seconds[int(len(seconds) * 0.95)], 3) if seconds else None,
               "erster_fehler": next((r["fehler"] for r in rows if "fehler" in r), None)}
        summary.append(res)
        (out / f"{spec.replace(':', '_').replace('/', '_')}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")
        (out / "zusammenfassung.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
