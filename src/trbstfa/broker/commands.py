"""`trbstfa broker`: Broker ansehen, vorschlagen lassen, Verbindung prüfen, wechseln."""

from __future__ import annotations

import sys
from pathlib import Path

from . import BrokerError, accounts, profiles
from .suggest import Need, suggest


def add_parser(sub) -> None:
    p = sub.add_parser("broker", help="Broker ansehen, vorschlagen lassen, Verbindung prüfen oder wechseln")
    p.add_argument("--config", help="config.toml des Bots")
    p.add_argument("--state", help="Zustandsordner des Bots")
    todo = p.add_subparsers(dest="aktion")
    find = todo.add_parser("vorschlag", help="Welcher Broker passt?")
    find.add_argument("--orders", type=int, default=100, help="Orders im Jahr")
    find.add_argument("--betrag", type=float, default=1000.0, help="Euro je Order")
    find.add_argument("--us-anteil", type=float, default=100.0, help="Anteil US-Aktien in Prozent")
    find.add_argument("--land", default="AT", help="Wohnsitz als Länderkürzel")
    find.add_argument("--absicherung", action="store_true", help="Puts zur Absicherung gewünscht")
    todo.add_parser("pruefen", help="Verbindung zu Interactive Brokers prüfen, ohne eine Order")
    change = todo.add_parser("wechseln", help="Broker wechseln")
    change.add_argument("broker", choices=profiles.ready())
    change.add_argument("--verkaufen", action="store_true", help="Portfolio beim bisherigen Broker verkaufen statt auslaufen lassen")


def run(args) -> int:
    from ..assistant.home import find_home
    home = find_home(args.config, args.state)
    try:
        cfg = accounts.config(home.config)
        if args.aktion == "vorschlag":
            return _suggest(args)
        if args.aktion == "pruefen":
            return _check(cfg)
        if args.aktion == "wechseln":
            return _switch(home, cfg.broker, args.broker, args.verkaufen)
        return _show(cfg.broker)
    except ValueError as exc:  # auch BrokerError
        print(exc, file=sys.stderr)
        return 1


def _show(active: str) -> int:
    for p in profiles.platforms(active):
        print(f"{'●' if p['status'] == 'aktiv' else '○'} {p['name']:<20} {p['status']:<8} {p['hinweis']}")
    return 0


def _suggest(args) -> int:
    need = Need(orders_per_year=args.orders, order_value_eur=args.betrag, us_share=min(100.0, max(0.0, args.us_anteil)) / 100,
                land=args.land.upper(), absicherung=args.absicherung)
    found = suggest(need)
    for s in found:
        print(f"\n{'✓' if s.passt else '✗'} {s.profile.name}")
        for reason in s.gruende:
            print(f"   {reason}")
    print("\nPreise und Bedingungen sind recherchiert am " + profiles.STAND + ". Vor einer Kontoeröffnung bitte selbst prüfen.")
    return 0


def _check(cfg) -> int:
    from .ibkr import IBKRBroker
    # leeres Buch und eigene Nummer: stört den laufenden Bot nicht und fasst keine Order an
    broker = IBKRBroker({}, accounts.fees_for("ibkr", cfg), 0.0, port=cfg.broker_port, client_id=18)
    try:
        print(f"Verbunden mit dem Papierkonto. Guthaben: {broker.dollars():,.2f} USD. Euro werden nicht automatisch getauscht.")
    finally:
        broker.close()
    return 0


def _switch(home, now: str, to: str, sell: bool) -> int:
    old, new = profiles.get(now), profiles.get(to)
    if to == now:
        raise BrokerError(f"{new.name} ist schon ausgewählt.")
    print(f"Wechsel von {old.name} zu {new.name}\n\n  {new.hinweis}\n"
          f"  Bei {old.name} kauft der Bot nichts mehr. "
          + ("Das Portfolio dort verkauft er, sobald die Börse offen ist.\n" if sell else "Was dort liegt, läuft bis zum Stop oder Ziel weiter.\n")
          + "  Beim neuen Broker kauft er erst, wenn alle Strategien mit den neuen Gebühren neu berechnet sind.")
    if not sys.stdin.isatty():  # eine KI, die das Terminal bedient, soll nicht für den Menschen bestätigen
        raise BrokerError("\nBestätigen kann nur ein Mensch am Terminal.")
    if input("\nWechseln? [j/N] ").strip().lower() not in ("j", "ja"):
        print("Nichts geändert.")
        return 0
    accounts.switch(Path(home.config), Path(home.state), to, sell)
    print("Gewechselt. Gilt ab dem nächsten Durchlauf des Bots. Eine offene App bitte neu starten.")
    return 0
