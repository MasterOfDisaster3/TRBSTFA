"""Kommandozeile, aufrufbar als `trading-bot` oder `trbstfa`. Ohne Befehl öffnet sich die App."""

from __future__ import annotations

import argparse
import sys

from pathlib import Path

from . import betrieb, universe
from .config import load_config
from .paper_runner import DEFAULT_WATCHLIST, run_lab, run_paper_step
from .journal import Journal
from .paths import data_dir
from .tax_at import build_report


def _symbols(args) -> list[str]:
    """Ausdrücklich genannte Aktien, sonst die gespeicherte Auswahl des Dauerbetriebs, sonst die Grundliste."""
    if args.symbols:
        return args.symbols.split(",")
    from .monitor import with_holdings
    saved = universe.stored(args.state)["aktien"]
    return with_holdings(Path(args.state), saved) if saved else list(DEFAULT_WATCHLIST)


def _excluded(state: str) -> set[str]:
    local = universe.current(universe.default_path(state))["ausgeschlossen"]
    return set(universe.stored(state)["gesperrt"]) | set(local)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ohne Befehl öffnet sich die App.")
    sub = parser.add_subparsers(dest="command")
    from .assistant import commands as talk
    talk.add_parsers(sub)
    from .broker import commands as broker_commands
    broker_commands.add_parser(sub)

    setup = sub.add_parser("setup", help="Einrichtungsassistent: Kapital, Risikostufe, Anlagehorizont")
    setup.add_argument("--out", default="config.toml")

    check = sub.add_parser("check-config", help="config.toml prüfen")
    check.add_argument("path", nargs="?", default="config.toml")

    tax = sub.add_parser("tax-report", help="Steuerbericht (Österreich, E1kv) als CSV erzeugen")
    tax.add_argument("year", type=int)
    tax.add_argument("--journal", default="data/journal.sqlite")
    tax.add_argument("--out", default=None)

    lab = sub.add_parser("lab", help="Strategie-Labor: Repertoire entwickeln, prüfen, verbessern")
    lab.add_argument("--state", default="state")
    lab.add_argument("--symbols", default=None, help="Standard: die Auswahl aus state, sonst die Grundliste")
    lab.add_argument("--config", default="config.toml", help="Sprachmodell für Strategie-Ideen (optional)")

    paper = sub.add_parser("paper-step", help="Einen Paper-Trading-Tag verarbeiten")
    paper.add_argument("--state", default="state")
    paper.add_argument("--symbols", default=None, help="Standard: die Auswahl aus state, sonst die Grundliste")
    paper.add_argument("--intraday", action="store_true", help="nur Kurse und offene Orders prüfen")
    paper.add_argument("--live", action="store_true", help="aktueller Kurs, Nachrichten und Strategie-Entscheidung")

    study = sub.add_parser("study", help="Backtest-Studie über viele Aktien und alle Strategien")
    study.add_argument("--out", default="state/study_report.md")

    watch = sub.add_parser("watch", help="Dauerbetrieb: Kurse, Orders, Nachrichten und Strategie laufend prüfen")
    watch.add_argument("--state", default="state")
    watch.add_argument("--symbols", default=",".join(DEFAULT_WATCHLIST))
    watch.add_argument("--interval", type=int, default=300, help="Sekunden zwischen zwei Kursabrufen")
    watch.add_argument("--decide-minutes", type=int, default=60, help="Minuten zwischen zwei Strategie-Entscheidungen")
    watch.add_argument("--config", default="config.toml", help="für das Sprachmodell (optional)")
    watch.add_argument("--once", action="store_true", help="nur einen Durchlauf")

    vt = sub.add_parser("vertretung", help="Auf GitHub: weiterhandeln, solange der Rechner schweigt")
    vt.add_argument("--state", default="state")
    vt.add_argument("--minutes", type=int, default=320)

    tfs = sub.add_parser("tf-study", help="Timeframe-Studie: bestes Zeitraster und Prüfintervall")
    tfs.add_argument("--state", default="state")
    tfs.add_argument("--symbols", default=",".join(DEFAULT_WATCHLIST))
    tfs.add_argument("--out", default="state/tf_study_report.md")

    cap = sub.add_parser("cap-study", help="Depotgrößen-Studie: ab welchem Kapital lohnt sich welche Strategie")
    cap.add_argument("--symbols", default=",".join(DEFAULT_WATCHLIST + ["F", "NOK", "SOFI", "PLUG", "RHM.DE", "SAP.DE"]))
    cap.add_argument("--out", default="state/cap_study_report.md")

    ds = sub.add_parser("data-status", help="Umfang der lokal gespeicherten Trainingsdaten zeigen")
    ds.add_argument("--state", default="state")

    dr = sub.add_parser("decider-report", help="Wie gut liegt der Entscheider im Schattenbetrieb?")
    dr.add_argument("--state", default="state")

    dash = sub.add_parser("dashboard", help="Dashboard als HTML-Datei erzeugen")
    dash.add_argument("--state", default="state")
    dash.add_argument("--symbols", default=None, help="Standard: die Auswahl aus state, sonst die Grundliste")

    chart = sub.add_parser("chart", help="Chart mit Trades, Zonen und KI-Modus im Browser öffnen")
    chart.add_argument("--state", default="state")
    chart.add_argument("--symbol", default=None, help="Aktie, die zuerst gezeigt wird")
    chart.add_argument("--symbols", default=",".join(DEFAULT_WATCHLIST))
    chart.add_argument("--export", default=None, metavar="DATEI", help="statt des Fensters eine HTML-Datei schreiben")

    args = parser.parse_args(argv)
    if args.command is None:
        args = parser.parse_args(["app"])
    if args.command in talk.NAMES:
        return talk.run(args)
    if args.command == "broker":
        return broker_commands.run(args)
    if args.command == "data-status":
        from .record import Recorder, default_dir
        print(Recorder(default_dir(Path(args.state)), Path(args.state)).status())
        return 0
    if args.command == "decider-report":
        from .decider_report import report
        from .record import Recorder, default_dir
        print(report(Recorder(default_dir(Path(args.state)), Path(args.state))))
        return 0
    if args.command == "dashboard":
        from .dashboard import build_dashboard
        from .data import fetch_bars
        print(build_dashboard(Path(args.state), _symbols(args), fetch_bars))
        return 0
    if args.command == "chart":
        from .chart import run_chart
        return run_chart(Path(args.state), args.symbols.split(","), args.symbol, args.export)
    if args.command == "study":
        from .data import fetch_bars
        from .study import STUDY_UNIVERSE, run_study
        data = {}
        for sym in STUDY_UNIVERSE:
            try:
                data[sym] = [b.close for b in fetch_bars(sym)]
            except Exception as exc:
                print(f"{sym}: keine Daten ({exc})")
        text = run_study(data)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text)
        print(text)
        return 0
    if args.command == "setup":
        from .setup_wizard import run_setup
        run_setup(args.out)
        return 0
    if args.command == "watch":
        from .monitor import watch as run_watch
        run_watch(Path(args.state), args.symbols.split(","), args.interval, args.decide_minutes, args.config, args.once)
        return 0
    if args.command == "cap-study":
        from .capstudy import run_cap_study
        from .data import fetch_bars
        series = {}
        for sym in args.symbols.split(","):
            try:
                series[sym] = [b.close for b in fetch_bars(sym)]
            except Exception as exc:
                print(f"{sym}: keine Daten ({exc})")
        text = run_cap_study(series)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text)
        print(text)
        return 0
    if args.command == "tf-study":
        import json
        from .data import fetch_bars, fetch_intraday
        from .tfstudy import run_tf_study
        data = {}
        for sym in args.symbols.split(","):
            by_tf = {}
            try:
                by_tf["1d"] = fetch_bars(sym)
                for tf in ("60m", "15m", "5m"):
                    by_tf[tf] = fetch_intraday(sym, tf)
            except Exception as exc:
                print(f"{sym}: keine Daten ({exc})")
            data[sym] = by_tf
        rep_path = Path(args.state) / "repertoire.json"
        repertoire = json.loads(rep_path.read_text()) if rep_path.exists() else {}
        text = run_tf_study(data, {k: v for k, v in repertoire.items() if not k.startswith("_")})
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text)
        print(text)
        return 0
    if args.command == "lab":
        from .broker import accounts
        from .monitor import brain_from_config, broker_options
        fees = broker_options(Path(args.state), accounts.config(args.config))["fees"]
        print(run_lab(Path(args.state), _symbols(args), fees=fees, brain=brain_from_config(args.config)))
        return 0
    if args.command == "vertretung":
        from .monitor import stand_in
        print("weiter" if stand_in(Path(args.state), DEFAULT_WATCHLIST, args.minutes) else "fertig")
        return 0
    if args.command == "paper-step":
        from .broker import accounts
        from .monitor import broker_options, settings_from_config, step_options
        options = step_options(settings_from_config("config.toml")) | {"no_buy": _excluded(args.state)}
        options |= broker_options(Path(args.state), accounts.config("config.toml"))
        with betrieb.passing(data_dir(args.state)):  # nicht während der Einspieldienst sichert
            if args.live:
                from .data import fetch_live
                from .monitor import brain_from_config
                from .news import fetch_news
                print(run_paper_step(Path(args.state), _symbols(args), live_price=fetch_live,
                                     news_fetch=fetch_news, news_brain=brain_from_config("config.toml"),
                                     **options))
            else:
                print(run_paper_step(Path(args.state), _symbols(args), intraday=args.intraday,
                                     **options))
        return 0
    if args.command == "check-config":
        cfg = load_config(args.path)
        print(f"OK: Modus {cfg.mode.value}, Stufe {cfg.stage.value}, KI {cfg.brain.provider} {cfg.brain.model}")
        return 0
    if args.command == "tax-report":
        report = build_report(Journal(args.journal), args.year)
        for key, value in report.summary().items():
            print(f"{key}: {value:.2f}")
        out = args.out or f"steuerbericht_{args.year}.csv"
        report.write_csv(out)
        print(f"Einzelaufstellung: {out}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
