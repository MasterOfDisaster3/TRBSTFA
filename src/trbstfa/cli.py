"""Kommandozeile. Bisher: Konfiguration prüfen und Steuerbericht erzeugen."""

from __future__ import annotations

import argparse
import sys

from .config import load_config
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

    args = parser.parse_args(argv)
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
