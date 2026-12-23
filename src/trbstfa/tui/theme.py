"""Farben. Vorbild ist der Kurszettel, die eng gesetzte Kursseite der Wirtschaftszeitung auf lachsfarbenem Papier.

Gewinn und Verlust tragen immer auch ein Zeichen (▲ ▼ + −), damit niemand auf die Farbe angewiesen ist.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Palette:
    name: str
    dark: bool
    ground: str    # Hintergrund
    raised: str    # abgesetzte Fläche
    rule: str      # Linien
    text: str
    dim: str       # Nebensächliches, noch gut lesbar
    accent: str    # eine Akzentfarbe: Auswahl, Eingabe, Hinweise
    gain: str
    loss: str


NIGHT = Palette("nacht", True, "#14181f", "#1d232d", "#3d4553", "#e4dccd", "#9a9486", "#f2b98f", "#6cc3a0", "#ef7f66")
PAPER = Palette("papier", False, "#f8dfc8", "#f1cfb2", "#c79f80", "#261b13", "#6d5545", "#1f3f73", "#0b634a", "#a32a14")
PALETTES = {p.name: p for p in (NIGHT, PAPER)}


def textual_theme(p: Palette):
    from textual.theme import Theme
    return Theme(name=p.name, dark=p.dark, primary=p.accent, secondary=p.accent, accent=p.accent, warning=p.accent, error=p.loss,
                 success=p.gain, foreground=p.text, background=p.ground, surface=p.ground, panel=p.raised, boost=p.raised,
                 variables={"rule": p.rule, "dim": p.dim, "raised": p.raised, "block-cursor-background": p.accent,
                            "block-cursor-foreground": p.ground, "input-cursor-background": p.accent, "input-cursor-foreground": p.ground,
                            "input-selection-background": p.accent + " 35%", "scrollbar": p.rule, "scrollbar-hover": p.dim,
                            "scrollbar-active": p.accent, "scrollbar-background": p.ground, "scrollbar-background-hover": p.ground,
                            "scrollbar-background-active": p.ground, "scrollbar-corner-color": p.ground, "link-color": p.accent,
                            "markdown-h1-color": p.accent, "markdown-h2-color": p.accent, "markdown-h3-color": p.text})
