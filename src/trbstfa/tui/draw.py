"""Zeichnen mit Schriftzeichen: Kurve, Kerzen, Spur von Stop bis Ziel, Kurszettel-Zeilen.

Reine Funktionen ohne Oberfläche. Jede bekommt ihre Breite und liefert einen rich-Text.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from datetime import datetime

from rich.text import Text

from ..models import Bar
from ..settings import number
from .theme import Palette

WEEKDAYS = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
MONTHS = ("Jänner", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")


def day_name(d) -> str:
    return f"{WEEKDAYS[d.weekday()]}, {d.day}. {MONTHS[d.month - 1]}"


def signed(value: float, digits: int = 2, unit: str = "") -> str:
    """+1,02 % mit echtem Minuszeichen."""
    if round(value, digits) == 0:
        return f"±{number(0, digits)}{unit}"
    return f"{'+' if value > 0 else '−'}{number(abs(value), digits)}{unit}"


def tone(value: float, p: Palette, digits: int = 2) -> str:
    return p.dim if round(value, digits) == 0 else p.gain if value > 0 else p.loss


def change(value: float, p: Palette, digits: int = 2, unit: str = " %") -> Text:
    mark = "" if round(value, digits) == 0 else "▲ " if value > 0 else "▼ "
    return Text(mark + signed(value, digits, unit), tone(value, p, digits))


def leader(left: Text, right: Text, width: int, p: Palette) -> Text:
    """Zeile wie im Kurszettel: links der Name, rechts der Wert, dazwischen Punkte."""
    room = width - left.cell_len - right.cell_len - 2
    if room < 1:
        left = left.copy()
        left.truncate(max(1, width - right.cell_len - 1), overflow="ellipsis")
        return Text.assemble(left, " " * max(1, width - left.cell_len - right.cell_len), right)
    return Text.assemble(left, " ", ("." * room, p.rule), " ", right)


def level_bar(level: int, p: Palette) -> Text:
    return Text.assemble(("▰" * level, p.accent), ("▱" * (10 - level), p.rule))


def share_bar(pct: float, width: int, p: Palette, color: str | None = None) -> Text:
    """Balken für einen Anteil von 0 bis 100 %, auf ein Achtel Zeichen genau."""
    eighths = round(max(0.0, min(100.0, pct)) / 100 * width * 8)
    full, rest = divmod(eighths, 8)
    bar = "█" * full + (" ▏▎▍▌▋▊▉"[rest] if rest else "")
    return Text.assemble((bar, color or p.accent), (" " * (width - len(bar)), p.rule))


def track(stop: float | None, entry: float, price: float, target: float | None, width: int, p: Palette) -> Text:
    """Wo steht der Kurs zwischen Stop-Loss und Kursziel? Der Strich markiert den Kaufkurs."""
    low, high = stop if stop else min(entry, price) * 0.98, target if target else max(entry, price) * 1.02
    span, last = (high - low) or 1.0, width - 1
    at = lambda v: max(0, min(last, round((v - low) / span * last)))
    cells = [("─", p.rule)] * width
    color = p.gain if price >= entry else p.loss
    a, b = sorted((at(entry), at(price)))
    for i in range(a, b + 1):
        cells[i] = ("━", color)
    cells[0], cells[last] = ("├", p.loss if stop else p.rule), ("┤", p.gain if target else p.rule)
    cells[at(entry)] = ("┼", p.text)
    cells[at(price)] = ("●", color)
    return Text.assemble(*cells)


_DOTS = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))


def _resample(values: Sequence[float], n: int) -> list[float]:
    if len(values) == 1:
        return [values[0]] * n
    out = []
    for i in range(n):
        pos = i * (len(values) - 1) / (n - 1)
        a = int(pos)
        b = min(a + 1, len(values) - 1)
        out.append(values[a] + (values[b] - values[a]) * (pos - a))
    return out


def curve(values: Sequence[float], width: int, height: int, p: Palette, base: float | None = None, color: str | None = None,
          low: float | None = None, high: float | None = None, marks: Sequence[float] = ()) -> list[Text]:
    """Linie aus Braille-Punkten (2 × 4 Punkte je Zeichen). `base` und `marks` sind waagrechte Hilfslinien."""
    if not values or width < 2 or height < 1:
        return [Text() for _ in range(height)]
    guides = [g for g in ([base] if base is not None else []) + list(marks)]
    lo = low if low is not None else min([*values, *([base] if base is not None else [])])
    hi = high if high is not None else max([*values, *([base] if base is not None else [])])
    if hi - lo < 1e-9:
        lo, hi = lo - 1, hi + 1
    rows, cols = height * 4, width * 2
    y = lambda v: max(0, min(rows - 1, round((hi - v) / (hi - lo) * (rows - 1))))
    points = [y(v) for v in _resample(values, cols)]
    grid = [[0] * width for _ in range(height)]
    for x, row in enumerate(points):
        previous = points[x - 1] if x else row
        for r in range(min(previous, row) + (1 if previous < row else 0), max(previous, row) + (0 if previous > row else 1)) if previous != row else (row,):
            grid[r // 4][x // 2] |= _DOTS[r % 4][x % 2]
    lines, guide_rows = [], {y(g) // 4 for g in guides}
    split = y(base) if base is not None else None
    for r, cells in enumerate(grid):
        line = Text()
        for bits in cells:
            if bits:
                c = color or (p.accent if split is None else p.gain if r * 4 + 1.5 <= split else p.loss)
                line.append(chr(0x2800 + bits), c)
            else:
                line.append("┈" if r in guide_rows else " ", p.rule)
        lines.append(line)
    return lines


class Canvas:
    """Raster aus Zeichen mit Farbe. Späteres überdeckt Früheres."""

    def __init__(self, width: int, height: int):
        self.width, self.height = width, height
        self.cells: list[list[tuple[str, str]]] = [[(" ", "")] * width for _ in range(height)]

    def put(self, x: int, y: int, char: str, style: str) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.cells[y][x] = (char, style)

    def write(self, x: int, y: int, text: str, style: str) -> None:
        for i, char in enumerate(text):
            self.put(x + i, y, char, style)

    def free(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height and self.cells[y][x][0] == " "

    def lines(self) -> list[Text]:
        return [Text.assemble(*row) for row in self.cells]


def grouped(bars: list[Bar], size: int) -> list[Bar]:
    """Mehrere Kerzen zu einer zusammenfassen, vom neuesten Rand aus gezählt."""
    if size <= 1:
        return bars
    out, first = [], len(bars) % size
    for i in range(0 if not first else first - size, len(bars), size):
        part = bars[max(0, i):i + size]
        out.append(Bar(part[-1].time, part[0].open, max(b.high for b in part), min(b.low for b in part), part[-1].close,
                       sum(b.volume for b in part)))
    return out


def nice_step(span: float, count: int) -> float:
    raw = span / max(1, count)
    power = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    return next(m * power for m in (1, 2, 2.5, 5, 10) if m * power >= raw)


_WICK = {(1, 1): "│", (2, 2): "┃", (1, 2): "╽", (2, 1): "╿", (0, 1): "╷", (1, 0): "╵", (0, 2): "╻", (2, 0): "╹"}
_BODY = {(2, 2): "█", (2, 0): "▀", (0, 2): "▄"}
AXIS = 10  # Platz für die Preise rechts


def layout(total: int, width: int, days: int) -> tuple[int, int, int]:
    """(Tage je Kerze, Zeichen je Kerze, sichtbare Tage). Die Breite wird ganz ausgenutzt, deshalb sind es eher mehr Tage als verlangt."""
    plot = max(1, width - AXIS)
    days = max(1, min(max(5, days), total))
    group = max(1, math.ceil(days / plot))
    pitch = max(1, min(7, plot // math.ceil(days / group)))
    return group, pitch, min(total, group * (plot // pitch))


def candles(bars: list[Bar], width: int, height: int, p: Palette, days: int, lines: Sequence[tuple[float, str, str]] = (),
            trades: Sequence[tuple[datetime, float, str]] = (), volume: int = 2) -> list[Text]:
    """Kerzenchart. `days`: wie viele Tage zu sehen sind. `lines`: (Preis, Beschriftung, Farbe). `trades`: (Zeit, Preis, Kauf/Verkauf).

    Senkrecht wird auf eine halbe Zeile genau gezeichnet. Preise außerhalb des Ausschnitts bleiben weg, statt ihn zu stauchen."""
    plot = width - AXIS
    if plot < 10 or height < 6 or not bars:
        return [Text() for _ in range(height)]
    group, pitch, days = layout(len(bars), width, days)
    shown = grouped(bars[-days:], group)
    body = max(1, min(5, pitch - 1 if pitch > 1 else 1))
    body -= 1 - body % 2
    left = plot - pitch * len(shown)
    rows = height - 1 - volume
    lo, hi = min(b.low for b in shown), max(b.high for b in shown)
    near = [v for v, _, _ in lines if lo - (hi - lo) * 0.25 <= v <= hi + (hi - lo) * 0.25]  # Stop und Ziel mitnehmen, wenn sie nah sind
    lo, hi = min([lo, *near]), max([hi, *near])
    pad = (hi - lo) * 0.04 or 1.0
    lo, hi = lo - pad, hi + pad
    half = lambda v: round((hi - v) / (hi - lo) * (rows * 2 - 1))
    canvas = Canvas(width, height)
    step = nice_step(hi - lo, max(2, rows // 4))
    digits = 0 if step == int(step) else 1 if round(step * 10) == step * 10 else 2
    tick = math.ceil(lo / step) * step
    while tick < hi:
        canvas.write(plot + 1, half(tick) // 2, number(tick, digits).rjust(AXIS - 1), p.dim)
        tick += step
    center = lambda i: left + i * pitch + pitch // 2
    starts = [i for i in range(1, len(shown)) if shown[i].time.month != shown[i - 1].time.month and center(i) + 3 < plot]
    for i in starts:
        for y in range(rows if len(starts) <= 4 else 0):
            canvas.put(center(i), y, "┊", p.rule)
        canvas.write(center(i), height - 1, MONTHS[shown[i].time.month - 1][:3], p.dim)
    for price, label, color in lines:
        y = half(price) // 2
        if not 0 <= y < rows:
            continue
        for x in range(plot):
            canvas.put(x, y, "╌", color)
    peak = max(b.volume for b in shown) or 1
    for i, b in enumerate(shown):
        color = p.gain if b.close >= b.open else p.loss
        top, bottom = half(b.high), half(b.low)
        o, c = sorted((half(b.open), half(b.close)))
        kind = lambda h: 2 if o <= h <= c else 1 if top <= h <= bottom else 0
        for y in range(max(0, top // 2), min(rows, bottom // 2 + 1)):
            pair = (kind(y * 2), kind(y * 2 + 1))
            for dx in range(-(body // 2), body // 2 + 1):
                if body > 1 and 2 in pair:
                    canvas.put(center(i) + dx, y, _BODY[tuple(2 if k == 2 else 0 for k in pair)], color)
                elif dx == 0 and pair != (0, 0):
                    canvas.put(center(i), y, _WICK[pair], color)
        if volume and b.volume:
            eighths = max(1, round(b.volume / peak * volume * 8))
            for v in range(volume):
                part_of = max(0, min(8, eighths - v * 8))
                if part_of:
                    for dx in range(-(body // 2), body // 2 + 1):
                        canvas.put(center(i) + dx, height - 2 - v, "▁▂▃▄▅▆▇█"[part_of - 1], p.rule)
    for when, price, side in trades:
        i = next((i for i, b in enumerate(shown) if b.time.date() >= when.date()), None)
        if i is None and shown and when.date() > shown[-1].time.date():
            i = len(shown) - 1
        if i is not None and (i or shown[0].time.date() <= when.date()):
            canvas.put(center(i), half(price) // 2, "×", f"bold {p.text} on {p.gain if side == 'Kauf' else p.loss}" if p.dark
                       else f"bold {p.ground} on {p.gain if side == 'Kauf' else p.loss}")
    for price, label, color in lines:  # Beschriftung zuletzt, an der ersten Stelle, an der sie keine Kerze verdeckt
        y, text = half(price) // 2, f" {label} "
        if 0 <= y < rows:
            clear = [canvas.cells[y][x][0] in "╌┊ " for x in range(plot)]
            at = next((x for x in range(1, plot - len(text)) if all(clear[x:x + len(text)])), None)
            if at is not None:
                canvas.write(at, y, text, p.dim if color == p.rule else color)
    last = bars[-1].close
    y = half(last) // 2
    canvas.write(plot, y, f"◂ {number(last, 2)}".ljust(AXIS), f"bold {p.ground} on {p.accent}")
    span = f"{group} Tage je Kerze" if group > 1 else ""
    canvas.write(0, height - 1, span, p.dim) if span and center(0) > 0 else None
    return canvas.lines()
