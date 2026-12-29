"""Trendkanäle Kerze für Kerze, ohne Zusatzpakete. Chart und Strategietest verwenden dieselbe Rechnung.

Zu jedem Zeitpunkt zählen nur Kerzen, die schon abgeschlossen waren:
- Ein Wendepunkt gilt erst, wenn sich der Kurs um `groesse` x ATR von ihm entfernt hat.
- Ein Aufwärtskanal entsteht aus zwei steigenden Tiefs und dem Hoch dazwischen, ein Abwärtskanal gespiegelt. Die tragende Linie
  läuft durch die Tiefs (abwärts: durch die Hochs), die andere parallel durch den am weitesten entfernten Gegenpunkt.
- Mit jedem neuen Wendepunkt wird der Kanal nachgezogen, solange er hält.
- Schließt eine Kerze mehr als `bruch` x ATR außerhalb, ist der Kanal zu Ende. Der nächste darf erst an dem Wendepunkt beginnen,
  von dem die neue Bewegung ausging. Drei Wendepunkte genügen, die Zahl der Berührungen sagt, wie gut er bestätigt ist.
- Wird eine Linie lange nicht mehr berührt, ist der Kanal veraltet und beginnt an einem späteren Wendepunkt neu.
- Mehrere Größen laufen unabhängig nebeneinander, so entstehen kleine Kanäle innerhalb des großen.
"""

from __future__ import annotations

from dataclasses import dataclass, field

SIZES = {"klein": 2.5, "mittel": 6.0, "gross": 14.0}
BREAK = 0.5
STALE = 0.6  # wurde eine Linie so lange nicht berührt (Anteil am Alter des Kanals), gilt sie als veraltet
LOOKBACK = 12  # so viele Wendepunkte darf ein neuer Kanal höchstens erklären
UP, DOWN = 1, -1


@dataclass
class Channel:
    direction: int  # 1 aufwärts, -1 abwärts
    start: int  # Kerze des ersten Wendepunkts
    known: int  # Kerze, ab der der Kanal bekannt war
    low: float  # untere Linie an der Kerze `start`
    high: float  # obere Linie an der Kerze `start`
    slope: float  # Anstieg je Kerze
    end: int | None = None  # Kerze, mit deren Schluss er gebrochen ist
    why: str = ""  # "unten" oder "oben": auf welcher Seite er verlassen wurde, oder "veraltet"
    touch_low: tuple[int, ...] = ()  # Kerzen, an denen ein Wendepunkt die untere Linie berührt hat
    touch_high: tuple[int, ...] = ()
    history: list = field(default_factory=list)  # (ab Kerze, low, high, slope): so sah er damals aus

    def lower(self, i: float) -> float:
        return self.low + self.slope * (i - self.start)

    def upper(self, i: float) -> float:
        return self.high + self.slope * (i - self.start)

    def stale(self, i: int) -> bool:
        return i - min(self.touch_low[-1], self.touch_high[-1]) > STALE * (i - self.start)


def atr_series(high, low, close, n: int = 14) -> list[float]:
    """Mittlere wahre Spanne der letzten n Kerzen."""
    out, window, total = [], [], 0.0
    prev = close[0] if len(close) else 0.0
    for h, l, c in zip(high, low, close):
        r = max(h, prev) - min(l, prev)
        window.append(r)
        total += r
        if len(window) > n:
            total -= window[-n - 1]
        out.append(max(total, 0.0) / min(len(window), n))
        prev = c
    return out


class Tracker:
    """Verfolgt die Kanäle einer Größe. `step(i)` verarbeitet Kerze i, danach steht der gültige Kanal in `now`."""

    def __init__(self, high, low, close, atr, size: float, tolerance: float = BREAK):
        self.h, self.l, self.c, self.atr, self.size, self.tol = high, low, close, atr, size, tolerance
        self.direction = 0  # Richtung der laufenden Bewegung
        self.top = self.bottom = 0  # Kerze des bisherigen Hochs und Tiefs der laufenden Bewegung
        self.points: list[tuple[int, float, int]] = []  # bestätigte Wendepunkte: Kerze, Kurs, 1 Hoch / -1 Tief
        self.first = 0  # frühester Wendepunkt, der noch zählt
        self.now: Channel | None = None
        self.all: list[Channel] = []

    def _turn(self, i: int) -> bool:
        """Bestätigt höchstens einen Wendepunkt."""
        h, l, need = self.h, self.l, self.size * self.atr[i]
        if h[i] > h[self.top]:
            self.top = i
        if l[i] < l[self.bottom]:
            self.bottom = i
        if self.direction >= 0 and self.top < i and h[self.top] - l[i] >= need > 0:
            self.points.append((self.top, h[self.top], 1))
            self.direction, self.bottom = -1, i
            return True
        if self.direction <= 0 and self.bottom < i and h[i] - l[self.bottom] >= need > 0:
            self.points.append((self.bottom, l[self.bottom], -1))
            self.direction, self.top = 1, i
            return True
        return False

    def _fit(self, points, direction: int, i: int):
        """Kanal in eine Richtung. Rechnet für abwärts mit gespiegelten Kursen, damit es nur eine Regel gibt."""
        carry = [(k, p * direction) for k, p, kind in points if kind == -direction]
        far = [(k, p * direction) for k, p, kind in points if kind == direction]
        if len(carry) < 2:
            return None
        a, pa = min(carry, key=lambda q: (q[1], -q[0]))  # tiefster Punkt, bei Gleichstand der jüngste
        carry, far = [q for q in carry if q[0] > a], [q for q in far if q[0] > a]
        if not carry or not far:
            return None
        near, wide = (self.l, self.h) if direction == UP else (self.h, self.l)
        last = carry[-1][0]
        while True:
            slope = min((p - pa) / (k - a) for k, p in carry)
            if slope <= 0:
                return None
            # Ein Schlusskurs weit unter der Linie war ein Tief, das für einen eigenen Wendepunkt zu klein blieb
            gap, k = max((pa + slope * (k - a) - self.tol * self.atr[k] - self.c[k] * direction, k) for k in range(a + 1, last + 1))
            if gap <= 0:
                break
            carry.append((k, min(near[k] * direction, pa + slope * (k - a) - gap)))
        k = max(range(a + 1, far[-1][0] + 1), key=lambda k: wide[k] * direction - slope * (k - a))
        far.append((k, wide[k] * direction))
        width = far[-1][1] - pa - slope * (k - a)
        if width < self.size * self.atr[i] / 2:
            return None
        edge = 0.15 * width
        inner = (a, *sorted({k for k, p in carry if p - pa - slope * (k - a) <= edge}))
        outer = tuple(sorted({k for k, p in far if width - (p - pa - slope * (k - a)) <= edge}))
        if direction == UP:
            return Channel(UP, a, i, pa, pa + width, slope, touch_low=inner, touch_high=outer)
        return Channel(DOWN, a, i, -pa - width, -pa, -slope, touch_low=outer, touch_high=inner)

    def _outside(self, ch: Channel, i: int) -> str:
        room = self.tol * self.atr[i]
        return "unten" if self.c[i] < ch.lower(i) - room else "oben" if self.c[i] > ch.upper(i) + room else ""

    def step(self, i: int) -> None:
        ch = self.now
        if ch:
            side = self._outside(ch, i)
            if side:
                ch.end, ch.why, self.now = i, side, None
                self.first = self._restart(ch, i)
        if not self._turn(i):
            return
        points = [p for p in self.points if p[0] >= self.first]
        if self.now:
            fitted = self._fit([p for p in points if p[0] >= self.now.start], self.now.direction, i)
            n = self.now
            if fitted and fitted.start == n.start and not self._outside(fitted, i):
                n.low, n.high, n.slope = fitted.low, fitted.high, fitted.slope
                n.touch_low, n.touch_high = fitted.touch_low, fitted.touch_high
                n.history.append((i, n.low, n.high, n.slope))
            if not n.stale(i):
                return
            n.end, n.why, self.now = i, "veraltet", None
            points = [p for p in points if p[0] > n.start]
            self.first = points[0][0] if points else i
        # Möglichst viele Wendepunkte erklären. Geht das nicht eindeutig, zählen nur die jüngeren, mindestens drei.
        for k in range(min(len(points), LOOKBACK), 2, -1):
            both = (self._fit(points[-k:], d, i) for d in (UP, DOWN))
            found = [x for x in both if x and not x.stale(i) and not any(self._outside(x, j) for j in range(i, x.start, -1))]
            if len(found) == 1:
                self.now = found[0]
                self.now.history.append((i, self.now.low, self.now.high, self.now.slope))
                self.all.append(self.now)
                return

    def _restart(self, ch: Channel, i: int) -> int:
        """Kerze, an der der nächste Kanal frühestens beginnt."""
        side = 1 if ch.why == "unten" else -1  # 1: nach einem Hoch gesucht, -1: nach einem Tief
        if side == ch.direction:  # gegen den Trend gebrochen: Die neue Bewegung ging vom äußersten Punkt aus
            span = range(ch.start, i + 1)
            return max(span, key=lambda k: self.h[k]) if side == 1 else min(span, key=lambda k: self.l[k])
        return next((k for k, _, kind in reversed(self.points) if kind == side), ch.start)  # beschleunigt: letzter Wendepunkt


def channels(high, low, close, sizes: dict[str, float] = SIZES, tolerance: float = BREAK) -> dict[str, list[Channel]]:
    """Alle Kanäle je Größe, auch die gebrochenen. Der letzte ist aktuell, wenn sein `end` None ist."""
    atr = atr_series(high, low, close)
    out = {}
    for name, size in sizes.items():
        t = Tracker(high, low, close, atr, size, tolerance)
        for i in range(1, len(close)):
            t.step(i)
        out[name] = t.all
    return out


def contact(small: Channel, big: Channel, i: int, ahead: int = 200) -> dict | None:
    """Wo trifft der kleine Kanal auf den großen, wenn beide so weiterlaufen? Ein fallender trifft mit seiner unteren Linie
    auf die untere des großen, ein steigender mit seiner oberen auf die obere. None: kein Treffen in den nächsten `ahead` Kerzen."""
    line = "unten" if small.direction == DOWN else "oben"
    sign = small.direction
    a, b = (small.lower, big.lower) if line == "unten" else (small.upper, big.upper)
    gap, closing = sign * (b(i) - a(i)), sign * (small.slope - big.slope)
    if gap <= 0 or closing <= 0 or gap / closing > ahead:
        return None
    return {"kerze": i + gap / closing, "kurs": b(i + gap / closing), "linie": line}


def analyse(bars) -> dict:
    """Für den Chart. bars: Kerzen mit open, high, low, close. Alle Positionen sind Kerzennummern in dieser Liste.

    kanaele: alle Kanäle nach Größe, `ende` None heißt laufend. Beide Linien als (Kurs an `beginn`, Kurs an `bis`).
    kontakte: je Paar laufender Kanäle der Punkt, an dem der kleinere den größeren trifft."""
    high, low, close = ([getattr(b, k) for b in bars] for k in ("high", "low", "close"))
    last = len(bars) - 1
    found = channels(high, low, close)
    out = []
    for size, rows in found.items():
        for ch in rows:
            to = last if ch.end is None else ch.end
            out.append({"groesse": size, "richtung": "aufwaerts" if ch.direction == UP else "abwaerts", "beginn": ch.start,
                        "bekannt_ab": ch.known, "ende": ch.end, "grund": ch.why, "bis": to, "anstieg": ch.slope,
                        "unten": (ch.lower(ch.start), ch.lower(to)), "oben": (ch.upper(ch.start), ch.upper(to)),
                        "beruehrt_unten": list(ch.touch_low), "beruehrt_oben": list(ch.touch_high)})
    active = [(size, rows[-1]) for size, rows in found.items() if rows and rows[-1].end is None]
    meets = []
    for k, (small, a) in enumerate(active):
        for big, b in active[k + 1:]:
            hit = contact(a, b, last)
            if hit:
                meets.append({"klein": small, "gross": big, **hit})
    return {"kanaele": out, "kontakte": meets}
