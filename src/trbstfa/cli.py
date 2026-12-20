"""Kommandozeile. Bisher: Konfiguration prüfen und Steuerbericht erzeugen."""

from __future__ import annotations

import argparse
import sys

from pathlib import Path

from .config import load_config
from .paper_runner import DEFAULT_WATCHLIST, run_lab, run_paper_step
from .journal import Journal
from .tax_at import build_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="trbstfa")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check-config", help="config.toml prüfen")
    check.add_argument("path", nargs="?", default="config.toml")

    tax = sub.add_parser("tax-report", help="Steuerbericht (Österreich, E1kv) als CSV erzeugen")
    tax.add_argument("year", type=int)
    tax.add_argument("--journal", default="data/journal.sqlite")
    tax.add_argument("--out", default=None)

    lab = sub.add_parser("lab", help="Strategie-Labor: Repertoire entwickeln, prüfen, verbessern")
    lab.add_argument("--state", default="state")
    lab.add_argument("--symbols", default=",".join(DEFAULT_WATCHLIST))

    paper = sub.add_parser("paper-step", help="Einen Paper-Trading-Tag verarbeiten")
    paper.add_argument("--state", default="state")
    paper.add_argument("--symbols", default=",".join(DEFAULT_WATCHLIST))
    paper.add_argument("--intraday", action="store_true", help="nur Kurse und offene Orders prüfen")

    study = sub.add_parser("study", help="Backtest-Studie über viele Aktien und alle Strategien")
    study.add_argument("--out", default="state/study_report.md")

    dash = sub.add_parser("dashboard", help="Dashboard als HTML-Datei erzeugen")
    dash.add_argument("--state", default="state")
    dash.add_argument("--symbols", default=",".join(DEFAULT_WATCHLIST))

    args = parser.parse_args(argv)
    if args.command == "dashboard":
        from .dashboard import build_dashboard
        from .data import fetch_bars
        print(build_dashboard(Path(args.state), args.symbols.split(","), fetch_bars))
        return 0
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
    if args.command == "lab":
        print(run_lab(Path(args.state), args.symbols.split(",")))
        return 0
    if args.command == "paper-step":
        print(run_paper_step(Path(args.state), args.symbols.split(","), intraday=args.intraday))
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
