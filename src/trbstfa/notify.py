"""Meldungen an den Anwender: Meilensteine und Verlustschwellen, ehrlich in beide Richtungen.

Kanäle (alles optional):
- macOS-Mitteilung (läuft der Bot auf einem Mac, automatisch), am besten über die eigene App (macapp.py): Ein Klick öffnet sie dort
- ntfy (kostenlose Push-App fürs Handy, ohne Konto): unter Einstellungen (oder als Umgebungsvariable TRBSTFA_NTFY_TOPIC)
  einen langen, zufälligen Themennamen eintragen und in der ntfy-App abonnieren. Der Text geht über ntfy.sh.
"""

from __future__ import annotations

import platform
import subprocess
import urllib.request
from pathlib import Path

from . import vault
from .paths import data_dir
from .settings import number

GAIN_STEPS = [5, 10, 15, 20, 25, 30, 40, 50, 75, 100]
LOSS_STEPS = [-3, -5, -10, -15, -20, -30]


def milestones(ret_pct: float, reached: list[int]) -> list[int]:
    hits = [g for g in GAIN_STEPS if ret_pct >= g and g not in reached]
    hits += [l for l in LOSS_STEPS if ret_pct <= l and l not in reached]
    return hits


def message(step: int, ret_pct: float, total: float, start: float, paper: bool = True) -> tuple[str, str]:
    depot = "Paper Trading mit Spielgeld" if paper else "Dein Depot"
    stand = f"{depot}: {number(total, 2)} statt {number(start, 2)} zum Start, das sind {'+' if ret_pct >= 0 else '−'}{number(abs(ret_pct))} %."
    if step > 0:
        return f"Glückwunsch, {step} % im Plus", stand
    return f"Depot {-step} % im Minus", f"{stand} Die Stops laufen weiter."


def fuer(state: Path):
    """Der Versand für das Depot in diesem Ordner. Nur der Dauerbetrieb gibt ihn weiter: Ein Test oder Probelauf, der ein erfundenes Depot
    rechnet, darf den Anwender nicht erschrecken."""
    return lambda title, body, t: send(title, body, data_dir(state), t)


def send(title: str, body: str, daten: Path, t: int) -> list[str]:
    """Gibt die Kanäle zurück, die es angenommen haben."""
    sent = []
    if platform.system() == "Darwin" and _mac(title, body, daten, t):
        sent.append("Mac")
    if push(title, body):
        sent.append("ntfy")
    return sent


def _mac(title: str, body: str, daten: Path, t: int) -> bool:
    from . import macapp
    try:
        if macapp.installiert():  # gehört sie zu einem anderen Ordner, ist das hier eine Kopie und schweigt
            return (app := macapp.zustaendig(daten)) is not None and macapp.melden(app, daten, title, body, t)
        script = ("on run a", "display notification (item 2 of a) with title (item 1 of a)", "end run")
        return subprocess.run(["osascript", *(x for line in script for x in ("-e", line)), title, body], timeout=10, capture_output=True).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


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
