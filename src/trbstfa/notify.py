"""Meldungen an den Anwender: Meilensteine und Verlustschwellen, ehrlich in beide Richtungen.

Kanäle (alles optional):
- macOS-Mitteilung (läuft der Bot auf einem Mac, automatisch)
- ntfy (kostenlose Push-App fürs Handy, ohne Konto): unter Einstellungen (oder als Umgebungsvariable TRBSTFA_NTFY_TOPIC)
  einen langen, zufälligen Themennamen eintragen und in der ntfy-App abonnieren. Der Text geht über ntfy.sh.
"""

from __future__ import annotations

import platform
import subprocess
import urllib.request

from . import vault

GAIN_STEPS = [5, 10, 15, 20, 25, 30, 40, 50, 75, 100]
LOSS_STEPS = [-3, -5, -10, -15, -20, -30]


def milestones(ret_pct: float, reached: list[int]) -> list[int]:
    hits = [g for g in GAIN_STEPS if ret_pct >= g and g not in reached]
    hits += [l for l in LOSS_STEPS if ret_pct <= l and l not in reached]
    return hits


def message(step: int, ret_pct: float, total: float, start: float) -> tuple[str, str]:
    if step > 0:
        return (f"TRBSTFA: +{step} % erreicht",
                f"Glückwunsch! Dein Depot steht bei {ret_pct:+.1f} %: {total:,.2f} statt {start:,.2f} Startkapital. "
                "Dein Geld hat etwas Cooles gemacht.")
    return (f"TRBSTFA: {step} % Verlust",
            f"Achtung: Dein Depot steht bei {ret_pct:+.1f} %: {total:,.2f} statt {start:,.2f} Startkapital. "
            "Der Bot begrenzt Verluste mit Stops und prüft seine Strategien; ein Blick ins Dashboard lohnt sich.")


def send(title: str, body: str) -> list[str]:
    sent = []
    if platform.system() == "Darwin":
        script = f'display notification {body!r} with title {title!r}'.replace("'", '"')
        try:
            subprocess.run(["osascript", "-e", script], timeout=10, capture_output=True)
            sent.append("Mac")
        except Exception:
            pass
    if push(title, body):
        sent.append("ntfy")
    return sent


def push(title: str, body: str) -> bool:
    """Aufs Handy über ntfy, wenn ein Thema eingetragen ist."""
    topic = vault.lookup("TRBSTFA_NTFY_TOPIC")
    if not topic:
        return False
    try:
        req = urllib.request.Request(f"https://ntfy.sh/{topic}", data=body.encode(), headers={"Title": title.encode("utf-8").decode("latin-1", "ignore")})
        urllib.request.urlopen(req, timeout=10).close()
    except Exception:
        return False
    return True
