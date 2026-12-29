"""Befehle rund um das Gespräch: Oberfläche, Anmeldung, Denker und alles, womit ein anderes Programm TRB-STFA bedient.

Für eine KI, die TRB-STFA im Auftrag des Menschen steuert, gibt es drei Wege, alle ohne Oberfläche:
- `trbstfa mcp` stellt die Werkzeuge über MCP bereit,
- `trbstfa tool <name> '{…}'` ruft eines direkt auf,
- `trbstfa ask "…"` fragt den Denker.
"""

from __future__ import annotations

import argparse
import json
import sys

from .home import Home, find_home
from .session import Done, Failure, ProposalReady, ProviderError, Session, Text, ToolFinished, ToolStarted

NAMES = ("app", "einrichten", "stop", "chat", "ask", "think", "tool", "confirm", "agent", "mcp", "login", "logout")
AREAS = ("home", "portfolio", "chart", "history", "plan", "chat")
INSTALL = 'pip install -e ".[cli]"'


def add_parsers(sub) -> None:
    def add(name: str, text: str) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=text)
        p.add_argument("--config", help="Pfad zu config.toml (sonst wird der Bot automatisch gefunden)")
        p.add_argument("--state", help="Zustandsordner des Bots")
        return p

    app = add("app", "Die App öffnen: Übersicht, Portfolio, Chart, Verlauf, Plan und Gespräch (auch ohne Befehl)")
    app.add_argument("--area", choices=AREAS, help="Bereich, der zuerst gezeigt wird")
    app.add_argument("--symbol", type=str.upper, help="Aktie, die zuerst gezeigt wird")
    app.add_argument("--browser", action="store_true", help="im Standardbrowser statt im eigenen Fenster")
    app.add_argument("--serve", action="store_true", help=argparse.SUPPRESS)
    app.add_argument("--adresse", action="store_true", help=argparse.SUPPRESS)  # fragt das Fenster der Mac-App
    add("einrichten", "TRB-STFA als App in die Programme legen, mit eigenem Fenster und eigenen Mitteilungen (Mac)")
    add("stop", "Die App im Hintergrund beenden. Der Handel läuft weiter")
    add("chat", "Dieselben Bereiche direkt im Terminal")
    ask = add("ask", "Dem Denker eine Frage stellen und die Antwort ausgeben")
    ask.add_argument("text", nargs="?", help="Frage oder Auftrag. Fehlt er, wird von der Standardeingabe gelesen")
    ask.add_argument("--json", action="store_true", help="Antwort und benutzte Werkzeuge als JSON")
    think = add("think", "Den Denker jetzt auf einen Rundgang schicken: ansehen, testen, einstellen, berichten")
    think.add_argument("auftrag", nargs="?", default="rundgang", choices=["rundgang", "forschen", "lehren"],
                       help="forschen: eine Strategie entwickeln. lehren: zu älteren Versuchen nachtragen, was sie gelehrt haben")
    think.add_argument("--mit", default="", choices=["claude", "codex", "chatgpt", "lokal", "anthropic", "openai"],
                       help="welche KI. Ohne Angabe forscht die, deren Strategien bisher mehr taugten")
    think.add_argument("--json", action="store_true", help="Bericht als JSON")
    tool = add("tool", "Ein Werkzeug direkt aufrufen. Ohne Namen: alle Werkzeuge mit Schema als JSON")
    tool.add_argument("name", nargs="?")
    tool.add_argument("args", nargs="?", default="{}", help='Angaben als JSON, z. B. \'{"symbol": "AAPL"}\'')
    add("confirm", "Einen Vorschlag für neue Einstellungen ansehen und bestätigen (nur am Terminal)")
    agent = add("agent", "Claude Code oder Codex mit Beschreibung und Werkzeugen von TRB-STFA starten")
    agent.add_argument("program", choices=["claude", "codex"])
    agent.add_argument("extra", nargs=argparse.REMAINDER, help="weitere Angaben für das Programm")
    add("mcp", "Werkzeuge über MCP (stdio) bereitstellen, für Claude Code, Codex und andere")
    for name, text in (("login", "Mit einem Abo anmelden"), ("logout", "Abmelden und Zugang löschen")):
        sub.add_parser(name, help=text).add_argument("service", choices=["chatgpt"])


def run(args: argparse.Namespace) -> int:
    try:
        return globals()[f"_{args.command}"](args)
    except ProviderError as exc:
        print(f"{exc}.", *([f"{exc.hint}."] if exc.hint else []), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print(file=sys.stderr)
        return 130


def _home(args) -> Home:
    return find_home(args.config, args.state)


def _app(args) -> int:
    from .. import launcher
    home = _home(args)
    if args.adresse:
        print(launcher.ensure(home, patient=True))
        return 0
    return launcher.serve(home) if args.serve else launcher.run(home, args.area, args.symbol, args.browser)


def _einrichten(args) -> int:
    from .. import macapp
    print(f"Fertig: {macapp.einrichten(_home(args))}. Du findest TRB-STFA in den Programmen.")
    return 0


def _stop(args) -> int:
    from .. import launcher
    print("Beendet." if launcher.stop(_home(args)) else "Die App läuft nicht.")
    return 0


def _chat(args) -> int:
    try:
        from ..tui.app import run_app
    except ImportError as exc:
        if (exc.name or "").split(".")[0] not in ("textual", "rich"):
            raise
        raise ProviderError("Für die Oberfläche fehlen Pakete", f"Installieren: {INSTALL}") from exc
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise ProviderError("Die Oberfläche braucht ein Terminal", "Ohne Terminal: trbstfa ask, trbstfa tool oder trbstfa mcp")
    run_app(_home(args))
    return 0


def _progress(event) -> None:
    """Zwischenschritte auf der Fehlerausgabe, damit die Standardausgabe nur die Antwort enthält."""
    if isinstance(event, ToolStarted):
        print(f"· {event.label}", file=sys.stderr, flush=True)
    elif isinstance(event, ToolFinished) and not event.ok:
        print(f"  {event.result[:200]}", file=sys.stderr, flush=True)


def _ask(args) -> int:
    from .anbieter import Anbieter
    from .tools import Toolbox, save_pending
    text = args.text or sys.stdin.read().strip()
    if not text:
        raise ProviderError("Es fehlt die Frage", 'Beispiel: trbstfa ask "Wie steht das Depot?"')
    home, answer, used, failure, proposal, note = _home(args), "", [], None, None, ""
    for event in Session(Anbieter(home).verbinden(), Toolbox(home)).send(text):
        _progress(event)
        if isinstance(event, Text):
            answer += event.text
            if not args.json:
                print(event.text, end="", flush=True)
        elif isinstance(event, ToolStarted) and answer and not answer.endswith("\n"):
            answer += "\n\n"
            if not args.json:
                print("\n")
        elif isinstance(event, ToolFinished):
            used.append({"werkzeug": event.call.name, "angaben": event.call.args, "ok": event.ok})
        elif isinstance(event, ProposalReady):
            proposal = event.proposal
            save_pending(home, proposal)
        elif isinstance(event, Failure):
            failure = event
        elif isinstance(event, Done):
            note = event.note
    if args.json:
        print(json.dumps({"antwort": answer.strip(), "werkzeuge": used, "wartet_auf_bestaetigung": proposal is not None,
                          **({"hinweis": note} if note else {}),
                          **({"fehler": failure.message, "hinweis": failure.hint} if failure else {})}, ensure_ascii=False, indent=2))
        return 1 if failure else 0
    print()
    if note:
        print(note, file=sys.stderr)
    if proposal:
        print("Vorschlag gespeichert. Bestätigen mit: trbstfa confirm", file=sys.stderr)
    if failure:
        raise ProviderError(failure.message, failure.hint)
    return 0


def _think(args) -> int:
    from ..settings import number
    from . import forscher, thinker
    home = _home(args)
    report = thinker.lehren(home, show=_progress, mit=args.mit) if args.auftrag == "lehren" else thinker.run(home, show=_progress, auftrag=args.auftrag, mit=args.mit)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1 if "fehler" in report else 0
    if report["bericht"]:
        print(report["bericht"])
    for step in report["getan"]:
        print(f"→ {step['was']}: {json.dumps(step['angaben'], ensure_ascii=False)}")
    if args.auftrag == "forschen":
        for z in forscher.vergleich(home):
            wert = "noch nichts gemessen" if z["vorsprung_je_trade_pct"] is None else f"{number(z['vorsprung_je_trade_pct'], 2)} % je Trade auf neuen Aktien"
            print(f"{z['ki']}: {z['runden']} Runden, {z['strategien']} Strategien, {wert}")
    if home.pending.exists():
        print("Ein Vorschlag wartet auf dich: trbstfa confirm")
    if "fehler" in report:
        print(report["fehler"], file=sys.stderr)
        return 1
    return 0


def _tool(args) -> int:
    from .mcp_server import call
    from .tools import Toolbox
    box = Toolbox(_home(args))
    if not args.name:
        print(json.dumps([{"name": t.name, "beschreibung": t.description, "angaben": t.parameters} for t in box.tools.values()],
                         ensure_ascii=False, indent=2))
        return 0
    try:
        values = json.loads(args.args)
    except ValueError as exc:
        raise ProviderError(f"Die Angaben sind kein gültiges JSON: {exc}", 'Beispiel: trbstfa tool kurse \'{"symbol": "AAPL"}\'') from exc
    text, ok = call(box, args.name, values)
    print(text, file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 1


def _confirm(args) -> int:
    from .present import risk_warning
    from .tools import confirm, load_pending
    home = _home(args)
    proposal = load_pending(home)
    if proposal is None:
        print("Es wartet kein Vorschlag.")
        return 0
    if proposal.reason:
        print(proposal.reason, end="\n\n")
    for name, before, after in proposal.changes():
        print(f"  {name:<16} {before}" + (f"  →  {after}" if before != after else ""))
    if not sys.stdin.isatty():  # eine KI, die das Terminal bedient, soll nicht für den Menschen bestätigen
        raise ProviderError("\nBestätigen kann nur ein Mensch am Terminal", "Dort eingeben: trbstfa confirm")
    if input("\nÜbernehmen? [j/N] ").strip().lower() not in ("j", "ja"):
        if input("Vorschlag verwerfen? [j/N] ").strip().lower() in ("j", "ja"):
            home.pending.unlink(missing_ok=True)
        return 0
    risk_ack = False
    if proposal.needs_risk_ack:
        print(risk_warning(proposal.new.risk_level))
        risk_ack = input('Zum Bestätigen "verstanden" eingeben: ').strip().lower() == "verstanden"
        if not risk_ack:
            print("Nichts geändert.")
            return 0
    confirm(home, proposal, risk_ack)
    home.pending.unlink(missing_ok=True)
    print("Übernommen. Gilt ab dem nächsten Durchlauf des Bots.")
    return 0


def _agent(args) -> int:
    from .launch import launch
    launch(args.program, _home(args), args.extra)
    return 0


def _mcp(args) -> int:
    from .mcp_server import serve
    try:
        serve(_home(args))
    except ImportError as exc:
        raise ProviderError("Für MCP fehlt das Paket mcp", f"Installieren: {INSTALL}") from exc
    return 0


def _login(_args) -> int:
    from .chatgpt_login import Login
    print("Der Browser öffnet sich. Melde dich dort mit deinem ChatGPT-Konto an.")
    account = Login().sign_in(show=lambda url: print(f"Falls nicht, öffne diese Adresse:\n{url}\n"))
    print(f"Angemeldet{f' als {account}' if account else ''}. Gespräche zählen auf dein ChatGPT-Abo. "
          "Den Verbrauch zeigt ChatGPT unter Einstellungen, Nutzung.")
    return 0


def _logout(_args) -> int:
    from .chatgpt_login import Login
    Login().sign_out()
    print("Abgemeldet. Der Zugang auf diesem Rechner ist gelöscht.")
    return 0
