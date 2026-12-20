"""Einrichtungsassistent: fragt Startkapital, Risikostufe und Anlagehorizont ab und schreibt config.toml."""

from __future__ import annotations

from pathlib import Path

from .risk_profile import DISCLAIMER, HORIZONS, profile

TEMPLATE = """# Erzeugt von `trbstfa setup`. API-Schlüssel gehören nicht hierher, sondern in Umgebungsvariablen.
risk_level = {level}
horizon_days = {horizon}
mode = "portfolio"
trading_stage = "paper"
base_currency = "EUR"

[broker]
name = "paper"
starting_cash = {capital}

[brain]
{brain}
"""


def _ask(prompt: str, default: str, ask=input) -> str:
    answer = ask(f"{prompt} [{default}]: ").strip()
    return answer or default


def run_setup(path: str | Path = "config.toml", ask=input, say=print) -> Path:
    say("TRBSTFA einrichten (Paper-Trading mit Spielgeld).")
    capital = float(_ask("Startkapital", "10000", ask).replace(".", "").replace(",", "."))
    if capital < 2500:
        say("Hinweis: Laut Depotgrößen-Studie lohnt sich der Bot erst ab etwa 1.000 bis 2.000 je Aktie; "
            "im Portfolio-Modus (max. 10 % je Aktie) also eher ab 10.000. Darunter fressen Mindestgebühren den Ertrag.")
    say("Risikostufe: 1 = sehr defensiv (Sparbuch) ... 5 = Standard ... 10 = sehr spekulativ.")
    level = int(_ask("Risikostufe 1-10", "5", ask))
    prof = profile(level)
    say(f"Stufe {level}: bis {prof.max_position_pct:.0f} % je Aktie, Stop {prof.stop_pct * 100:.0f} %, "
        f"Cash-Reserve {prof.cash_reserve_pct:.0f} %, Nachkauf bei Panik {'ja' if prof.dip_buy else 'nein'}.")
    say(DISCLAIMER)
    if level >= 7 and _ask("Risikohinweis verstanden? (ja/nein)", "nein", ask).lower() != "ja":
        say("Abgebrochen: Für Stufe 7 bis 10 muss der Risikohinweis bestätigt werden.")
        raise SystemExit(1)
    choice = _ask("Anlagehorizont: tage, wochen, monate, jahr oder unbefristet", "unbefristet", ask).lower()
    horizon = HORIZONS.get(choice, int(choice) if choice.isdigit() else 0)
    use_model = _ask("Lokales Sprachmodell über Ollama verwenden? (ja/nein)", "nein", ask).lower() == "ja"
    brain = ('provider = "openai_compatible"\nmodel = "qwen2.5:7b"\napi_key_env = "OLLAMA_API_KEY"\n'
             'base_url = "http://localhost:11434/v1"') if use_model else 'provider = "rule_based"'
    path = Path(path)
    path.write_text(TEMPLATE.format(level=level, horizon=horizon, capital=capital, brain=brain))
    say(f"Gespeichert: {path}")
    return path
