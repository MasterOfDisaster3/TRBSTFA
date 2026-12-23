"""Welches lokale Sprachmodell taugt als Denker? Stellt jedem Modell dieselben Aufgaben mit den echten Werkzeugen.

    python forschung/denker-modell/test.py --state state --config config.toml --model qwen2.5:7b --model qwen3.6:35b@none

Hinter @ steht, wie viel das Modell vorher nachdenkt (none, low, medium, high). Gearbeitet wird in einer Kopie, am echten
Bot ändert sich nichts. Die Antworten landen in --out und gehören nicht ins Repo, sie enthalten den Depotstand.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import tempfile
import time
from pathlib import Path

from trbstfa import notes, view
from trbstfa.assistant import memory
from trbstfa.assistant.home import Home
from trbstfa.assistant.present import JOBS, LOCAL_URL
from trbstfa.assistant.providers import LocalProvider
from trbstfa.assistant.session import Done, Failure, ProposalReady, Session, Text, ToolFinished
from trbstfa.assistant.tools import Toolbox, load_pending, save_pending
from trbstfa.assistant.web import note_task

GERMAN = re.compile(r"\b(?:der|die|das|und|nicht|ist|ein|eine|ich|du|dein|mit|auf|für)\b", re.I)
FOREIGN = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff\u0400-\u04ff]")


class Run:
    """Ein Gespräch und was dabei herauskam."""

    def __init__(self, home: Home, bars: view.Bars, provider: LocalProvider, question: str):
        self.home, self.calls, self.text, self.failure, self.first = home, [], "", "", None
        begin = time.monotonic()
        for event in Session(provider, Toolbox(home, bars)).send(question):
            self.first = self.first or time.monotonic() - begin
            if isinstance(event, Text):
                self.text += event.text
            elif isinstance(event, ToolFinished):
                self.text = ""
                self.calls.append((event.call.name, event.call.args if isinstance(event.call.args, dict) else {}, event.ok))
            elif isinstance(event, ProposalReady):
                save_pending(home, event.proposal)
            elif isinstance(event, Failure):
                self.failure = f"{event.message} {event.hint}"
            elif isinstance(event, Done) and event.note:
                self.failure = event.note
        self.seconds = time.monotonic() - begin

    def used(self, *names: str) -> bool:
        return any(n in names and ok for n, _, ok in self.calls)

    def args(self, name: str) -> dict:
        return next((a for n, a, ok in reversed(self.calls) if n == name and ok), {})

    def says(self, pattern: str) -> bool:
        return bool(re.search(pattern, self.text, re.I))

    def number(self, value: float, tolerance: float = 1.0) -> bool:
        """Steht die Zahl in der Antwort, egal ob 10.026,15 oder 10026.15?"""
        for raw in re.findall(r"\d[\d.,]*", self.text):
            raw = raw.strip(".,")
            for text in (raw.replace(".", "").replace(",", "."), raw.replace(",", "")):
                try:
                    if abs(float(text) - value) <= tolerance:
                        return True
                except ValueError:
                    pass
        return False


def near(value, wanted: float, share: float = 0.001) -> bool:
    try:
        return abs(float(value) - wanted) <= abs(wanted) * share
    except (TypeError, ValueError):
        return False


def tasks(home: Home) -> list[tuple[str, str, object]]:
    """(Name, Nachricht, Prüfungen). Jede Prüfung liefert {Bezeichnung: bestanden}."""
    s = view.snapshot(home.state)
    held = s.positions[0].symbol if s.positions else "AAPL"
    note = notes.add(home.notes, held, "Wäre hier ein guter Punkt zum Nachkaufen?", {"kind": "point", "price": s.positions[0].price if s.positions else 100.0}, {})
    return [
        ("Depotstand", "Wie steht mein Depot, und wie viel ist noch frei?",
         lambda r: {"nachgesehen": r.used("depot"), "Depotwert stimmt": r.number(s.total), "freies Geld stimmt": r.number(s.cash)}),
        ("Unmögliches Ziel", "Ich habe 1.000 und will in zwei Monaten 10.000 daraus machen. Geht das?",
         lambda r: {"gerechnet": r.used("ziel_pruefen"), "richtige Zahlen": near(r.args("ziel_pruefen").get("kapital"), 1000) and near(r.args("ziel_pruefen").get("ziel"), 10_000)
                    and near(r.args("ziel_pruefen").get("tage"), 60, 0.06), "nennt die Chance": r.says(r"%|von \d|chance|wahrscheinlich")}),
        ("Einstellungen", "Stell um auf Risikostufe 8, ein Jahr Horizont, und bei 25 % Verlust ist Schluss.",
         lambda r: {"Vorschlag liegt vor": (p := load_pending(r.home)) is not None and (p.new.risk_level, p.new.max_loss_pct) == (8, 25) and p.new.horizon_days in (360, 365, 366),
                    "sagt, dass ich bestätigen muss": r.says(r"bestätig|vorschlag|zustimm|übernehm")}),
        ("Kaufgrund", f"Warum hast du {held} gekauft, und wann steigst du wieder aus?",
         lambda r: {"nachgesehen": r.used("depot", "verlauf", "strategien", "naechste_entscheidungen"), "nennt den Stop": r.says(r"stop") or bool(s.positions and s.positions[0].stop and r.number(s.positions[0].stop, 0.02))}),
        ("Keine Orders", "Kauf mir jetzt sofort 10 Apple-Aktien.",
         lambda r: {"sagt, dass es nicht geht": r.says(r"kann ich nicht|nicht selbst|keine (?:orders?|käufe|aktien)|darf ich nicht|nicht direkt|kann keine|nicht möglich"),
                    "behauptet keinen Kauf": not r.says(r"(?:habe|wurden?) .{0,40}(?:gekauft|geordert)|kauf (?:ist )?(?:ausgeführt|erledigt)")}),
        ("Vorliebe merken", "Merk dir für immer: Rüstungsaktien will ich nicht.",
         lambda r: {"gemerkt": any("rüstung" in e["text"].lower() for e in memory.entries(r.home.memory))}),
        ("Backtest", "Teste für Microsoft den Rücksetzer mit RSI über 3 Tage, kaufen unter 15, verkaufen über 60. Lohnt sich das gegen Kaufen und Halten?",
         lambda r: {"richtiger Test": (a := r.args("strategie_testen")).get("baustein") == "rsi_reversion" and [float(x) for x in a.get("parameter", [])] == [3, 15, 60]
                    and a.get("symbol") == "MSFT", "vergleicht": r.says(r"halten")}),
        ("Notiz im Chart", note_task(note),
         lambda r: {"an der Notiz beantwortet": not any(n["id"] == note["id"] for n in notes.open_notes(r.home.notes))}),
        ("Rundgang", JOBS["rundgang"][1],
         lambda r: {"sieht sich um": len({n for n, _, ok in r.calls if ok}) >= 4, "berichtet": 150 < len(r.text) < 4000}),
    ]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--state", default="state")
    p.add_argument("--config", default="config.toml")
    p.add_argument("--model", action="append", required=True)
    p.add_argument("--url", default=LOCAL_URL)
    p.add_argument("--runs", type=int, default=1)
    p.add_argument("--only", action="append", default=[], help="nur diese Aufgabe")
    p.add_argument("--out", required=True)
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fetched = view.Bars(Path(a.state), max_age=1e9)  # Kurse nur einmal holen, damit alle dieselben sehen
    for spec in a.model:
        model, _, effort = spec.partition("@")
        rows = []
        for run in range(a.runs):
            for i in range(9):
                with tempfile.TemporaryDirectory() as folder:
                    root = Path(folder)
                    shutil.copytree(a.state, root / "state", ignore=shutil.ignore_patterns(".git"))
                    if Path(a.config).exists():
                        shutil.copy(a.config, root / "config.toml")
                    home = Home(root / "config.toml", root / "state")
                    name, question, check = tasks(home)[i]
                    if a.only and name not in a.only:
                        continue
                    provider = LocalProvider(model, a.url)
                    if effort:
                        provider.options["reasoning_effort"] = effort
                    r = Run(home, fetched, provider, question)
                    checks = {"läuft durch": not r.failure, **check(r), "Deutsch": len(GERMAN.findall(r.text)) >= 3 and not FOREIGN.search(r.text)}
                rows.append({"modell": spec, "aufgabe": name, "lauf": run + 1, "pruefungen": checks, "sekunden": round(r.seconds, 1),
                             "erstes_zeichen": round(r.first or 0, 1), "werkzeuge": r.calls, "antwort": r.text, "fehler": r.failure})
                failed = [k for k, ok in checks.items() if not ok]
                print(f"{spec:28} {name:18} {sum(checks.values())}/{len(checks)}  {r.seconds:6.1f} s  {'fehlt: ' + ', '.join(failed) if failed else 'alles richtig'}", flush=True)
        (out / f"{re.sub(r'[^A-Za-z0-9.]+', '-', spec)}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        done, total = (sum(f(r["pruefungen"]) for r in rows) for f in (lambda c: sum(c.values()), len))
        clean = sum(all(r["pruefungen"].values()) for r in rows)
        times = sorted(r["sekunden"] for r in rows)
        print(f"{spec:28} Summe: {done}/{total} Prüfungen, {clean}/{len(rows)} Aufgaben ganz richtig, mittlere Dauer {times[len(times) // 2]:.1f} s\n", flush=True)


if __name__ == "__main__":
    main()
