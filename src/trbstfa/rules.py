"""Offene Regelsprache: Strategien als JSON, frei aus Größen zusammengesetzt, ohne dass Code der KI läuft.

    {"name": "...", "einstieg": BEDINGUNG, "ausstieg": BEDINGUNG}
    BEDINGUNG: {"alle": [..]} | {"eine": [..]} | {"nicht": ..} | {"links": WERT, "vergleich": ">", "rechts": WERT}
    WERT: Zahl | {"groesse": NAME, ...Parameter, "vor": 0, "mal": 1}

validate() prüft streng, signal() liefert je Kerze 0 oder 1. Jede Größe nutzt nur Kerzen bis zur aktuellen.
Was sich noch nicht berechnen lässt, ist „unbekannt“ (None): Das bleibt auch hinter „nicht“ unbekannt und löst
weder Einstieg noch Ausstieg aus.
"""

from __future__ import annotations

import hashlib
import json
import math
from bisect import bisect_left, insort
from collections import deque
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Callable

from .models import Bar
from .strategies import _rsi

MAX_VERGLEICHE = 12
MAX_TIEFE = 4
MAX_VOR = 260  # ein Börsenjahr und etwas Luft
MAX_KERZEN = 500
VERGLEICHE = (">", "<", ">=", "<=", "=", "kreuzt_ueber", "kreuzt_unter")
FELDER = ("open", "high", "low", "close", "volume")
# Kleinere Unterschiede sind Rechenreste: Sonst „kreuzen“ sich bei stehendem Kurs zwei gleiche Linien.
TOLERANZ = 1e-12

Reihe = list  # list[float | None], eine Zahl je Kerze


class RuleError(ValueError):
    """Ungültige Regel. Die Meldung beginnt mit der Stelle, z. B. „einstieg.alle[1].links: …“."""


@dataclass(frozen=True)
class Param:
    name: str
    standard: object
    minimum: float | None = None
    maximum: float | None = None
    auswahl: tuple[str, ...] = ()  # gesetzt: Text aus dieser Liste, sonst eine Zahl

    @property
    def ganz(self) -> bool:
        return isinstance(self.standard, int)

    def as_dict(self) -> dict:
        if self.auswahl:
            return {"name": self.name, "standard": self.standard, "auswahl": list(self.auswahl)}
        return {"name": self.name, "standard": self.standard, "min": self.minimum, "max": self.maximum,
                "ganzzahl": self.ganz}


@dataclass(frozen=True)
class Groesse:
    """rechnen(reihen, **parameter) liefert je Kerze eine Zahl oder None und darf nie spätere Kerzen verwenden."""

    name: str
    beschreibung: str
    parameter: tuple[Param, ...]
    rechnen: Callable[..., Reihe]
    vorlauf: Callable[[dict], int]  # Kerzen bis zum ersten Wert
    text: Callable[[dict], str] | None = None
    pruefen: Callable[[dict], str | None] | None = None  # Bedingung zwischen Parametern, Meldung oder None
    markt: bool = False  # braucht mehr als die Kerzen der Aktie, den Gesamtmarkt oder Meldungen. Das sieht der Bot beim Handeln noch nicht


REGISTRY: dict[str, Groesse] = {}


def register(groesse: Groesse) -> Groesse:
    if groesse.name in REGISTRY:
        raise ValueError(f"Größe „{groesse.name}“ gibt es schon")
    if {p.name for p in groesse.parameter} & {"groesse", "vor", "mal"}:
        raise ValueError("Die Parameternamen groesse, vor und mal sind vergeben")
    REGISTRY[groesse.name] = groesse
    return groesse


def catalog() -> list[dict]:
    return [{"groesse": g.name, "beschreibung": g.beschreibung, "parameter": [p.as_dict() for p in g.parameter]}
            for g in REGISTRY.values()]


class Reihen:
    """Kerzen eines Aufrufs mit Zwischenspeicher für alles, was schon berechnet ist.
    markt: Stand des Gesamtmarkts je Kerze, None vor seinem ersten Tag. breite(n): je Tag der Anteil der Aktien über ihrem Durchschnitt n.
    meldungen: je Art die Tage, an denen etwas öffentlich wurde, aufsteigend: „bericht“, „meldung“ und „vorstand“ (dort mit einer Nummer je Käufer).
    branche: liefert erst bei Bedarf „stand“ (die Wettbewerber je Kerze) und „berichte“ (wie der Markt auf deren Quartalszahlen reagierte).
    Ohne sie bleiben die Größen unbekannt, die sie brauchen."""

    def __init__(self, bars: list[Bar], markt: Reihe | None = None, breite: Callable[[int], dict[date, float]] | None = None,
                 meldungen: dict[str, list] | None = None, branche: Callable[[], dict | None] | None = None):
        self.bars, self.markt, self.breite, self.meldungen, self.branche = bars, markt, breite, meldungen, branche
        self._cache: dict[tuple, Reihe] = {}

    def __len__(self) -> int:
        return len(self.bars)

    def merken(self, key: tuple, rechnen: Callable[[], Reihe]) -> Reihe:
        if key not in self._cache:
            self._cache[key] = rechnen()
        return self._cache[key]

    def feld(self, name: str) -> Reihe:
        return self.merken(("feld", name), lambda: [float(getattr(b, name)) for b in self.bars])

    def gemeldet(self, art: str) -> list | None:
        """Vermerkt wie feld(), dass eine Bedingung Meldungen braucht."""
        return self.merken(("feld", "meldungen"), lambda: self.meldungen or {}).get(art)

    def aus_branche(self, art: str) -> list | None:
        return self.merken(("feld", "branche"), lambda: (self.branche() if self.branche else None) or {}).get(art)

    def wert(self, groesse: str, **params) -> Reihe:
        g = REGISTRY[groesse]
        full = {p.name: params.get(p.name, p.standard) for p in g.parameter}
        out = self.merken((groesse, *full.items()), lambda: g.rechnen(self, **full))
        if len(out) != len(self):
            raise ValueError(f"Größe „{groesse}“ liefert {len(out)} statt {len(self)} Werte")
        return out


# Rechenbausteine

def _ganzzahlen(values: Reihe) -> tuple[list[int | None], int]:
    """Fließkommazahlen als exakte Brüche mit gemeinsamem Nenner. Gleitende Summen sind damit ohne Rundungsrest."""
    pairs = [None if v is None else v.as_integer_ratio() for v in values]
    scale = max((d for _, d in filter(None, pairs)), default=1)
    return [None if p is None else p[0] * (scale // p[1]) for p in pairs], scale


def _fenster(values: Reihe, n: int):
    """Je volles Fenster ohne Lücke: (Index, Summe, Quadratsumme, Nenner)."""
    ints, scale = _ganzzahlen(values)
    total = squares = count = 0
    for i, v in enumerate(ints):
        if v is not None:
            total, squares, count = total + v, squares + v * v, count + 1
        old = ints[i - n] if i >= n else None
        if old is not None:
            total, squares, count = total - old, squares - old * old, count - 1
        if count == n:
            yield i, total, squares, scale


def _mittel(values: Reihe, n: int) -> Reihe:
    out = [None] * len(values)
    for i, total, _, scale in _fenster(values, n):
        out[i] = total / (scale * n)
    return out


def _streuung(values: Reihe, n: int) -> Reihe:
    out = [None] * len(values)
    for i, total, squares, scale in _fenster(values, n):
        out[i] = math.sqrt((n * squares - total * total) / (scale * scale * n * n))
    return out


def _glatt(values: Reihe, n: int) -> Reihe:
    """Exponentieller Durchschnitt. Start ist der Mittelwert der ersten n bekannten Werte."""
    out, seed, ema, a = [None] * len(values), [], None, 2 / (n + 1)
    for i, v in enumerate(values):
        if v is None:
            continue
        if ema is None:
            seed.append(v)
            if len(seed) == n:
                ema = math.fsum(seed) / n
        else:
            ema += a * (v - ema)
            if abs(v - ema) <= TOLERANZ * abs(v):
                ema = v
        out[i] = ema
    return out


def _extrem(values: Reihe, n: int, hoch: bool) -> tuple[Reihe, list]:
    """Höchster oder tiefster Wert der letzten n Kerzen samt aktueller, in linearer Laufzeit."""
    out, at, queue = [None] * len(values), [None] * len(values), deque()
    for i, v in enumerate(values):
        while queue and (values[queue[-1]] <= v if hoch else values[queue[-1]] >= v):
            queue.pop()
        queue.append(i)
        if queue[0] <= i - n:
            queue.popleft()
        if i >= n - 1:
            out[i], at[i] = values[queue[0]], queue[0]
    return out, at


def _versetzt(values: Reihe, k: int) -> Reihe:
    """Wert von k Kerzen früher."""
    return ([None] * min(k, len(values)) + values[:max(len(values) - k, 0)]) if k else values


def _je_kerze(rechnung: Callable, *reihen: Reihe) -> Reihe:
    return [None if None in werte else rechnung(*werte) for werte in zip(*reihen)]


def _zuvor(r: Reihen, feld: str, n: int, hoch: bool) -> Reihe:
    """Hoch oder Tief der n Kerzen vor der aktuellen."""
    return r.merken(("zuvor", feld, n, hoch), lambda: _versetzt(_extrem(r.feld(feld), n, hoch)[0], 1))


def _mitte(r: Reihen, n: int) -> Reihe:
    """Mitte zwischen Hoch und Tief der letzten n Kerzen samt aktueller (Ichimoku)."""
    return r.merken(("mitte", n), lambda: _je_kerze(
        lambda h, l: (h + l) / 2, _extrem(r.feld("high"), n, True)[0], _extrem(r.feld("low"), n, False)[0]))


# Die eingebauten Größen

def _kurs(r, feld):
    return r.feld(feld)


def _sma(r, n, feld):
    return _mittel(r.feld(feld), n)


def _ema(r, n, feld):
    return _glatt(r.feld(feld), n)


def _rsi_reihe(r, n):
    # Dieselbe Rechnung wie in den festen Strategien, damit beide dieselben Signale geben.
    return r.merken(("rsi_roh", n), lambda: _rsi(r.feld("close"), n))


def _rsi_kerzen_seit(r, n, schwelle, richtung):
    out, last = [], None
    for i, v in enumerate(_rsi_reihe(r, n)):
        if v is not None and (v < schwelle if richtung == "unter" else v > schwelle):
            last = i
        # Noch nie: größer als jeder echte Abstand, damit „zuletzt unten oder oben?“ beantwortbar bleibt.
        out.append(None if v is None else float(i + 1 if last is None else i - last))
    return out


def _atr(r, n):
    high, low, close = r.feld("high"), r.feld("low"), r.feld("close")
    spannen = [high[i] - low[i] if i == 0 else
               max(high[i] - low[i], abs(high[i] - close[i - 1]), abs(low[i] - close[i - 1])) for i in range(len(r))]
    return _mittel(spannen, n)


def _macd(r, schnell, langsam, signal, linie):
    line = r.merken(("macd", schnell, langsam), lambda: _je_kerze(
        lambda a, b: a - b, r.wert("ema", n=schnell), r.wert("ema", n=langsam)))
    if linie == "linie":
        return line
    smooth = r.merken(("macd_signal", schnell, langsam, signal), lambda: _glatt(line, signal))
    return smooth if linie == "signal" else _je_kerze(lambda a, b: a - b, line, smooth)


def _bollinger(r, n, k, linie):
    mid = r.wert("sma", n=n)
    if linie == "mitte":
        return mid
    factor = k if linie == "oben" else -k
    spread = r.merken(("streuung", n), lambda: _streuung(r.feld("close"), n))
    return _je_kerze(lambda m, s: m + factor * s, mid, spread)


def _hoch(r, n, feld):
    return _zuvor(r, feld, n, True)


def _tief(r, n, feld):
    return _zuvor(r, feld, n, False)


def _veraenderung(r, n):
    close = r.feld("close")
    return [None if i < n or close[i - n] == 0 else (close[i] / close[i - n] - 1) * 100 for i in range(len(r))]


def _volumen_verhaeltnis(r, n):
    mean = _versetzt(_mittel(r.feld("volume"), n), 1)
    return [None if m is None or m == 0 else v / m for v, m in zip(r.feld("volume"), mean)]


def _stochastik(r, n, glaettung, d, linie):
    top, bottom = _extrem(r.feld("high"), n, True)[0], _extrem(r.feld("low"), n, False)[0]
    raw = [None if h is None or h == l else (c - l) / (h - l) * 100
           for c, h, l in zip(r.feld("close"), top, bottom)]
    k = _mittel(raw, glaettung)
    return k if linie == "k" else _mittel(k, d)


def _ichimoku(r, tenkan, kijun, senkou, versatz, linie):
    if linie == "tenkan":
        return _mitte(r, tenkan)
    if linie == "kijun":
        return _mitte(r, kijun)
    if linie == "senkou_a":
        return _versetzt(_je_kerze(lambda a, b: (a + b) / 2, _mitte(r, tenkan), _mitte(r, kijun)), versatz)
    return _versetzt(_mitte(r, senkou), versatz)


def _fibonacci(r, n, x, richtung):
    top, bottom = _zuvor(r, "high", n, True), _zuvor(r, "low", n, False)
    if richtung == "vom_hoch":
        return _je_kerze(lambda h, l: h - x * (h - l), top, bottom)
    return _je_kerze(lambda h, l: l + x * (h - l), top, bottom)


def _abstand_hoch(r, n, feld):
    return [None if h is None or h == 0 else (c / h - 1) * 100
            for c, h in zip(r.feld("close"), _zuvor(r, feld, n, True))]


def _tagesrenditen(r) -> Reihe:
    close = r.feld("close")
    return r.merken(("tagesrenditen",), lambda: [None][:len(r)] + [(b / a - 1) * 100 if a else None for a, b in zip(close, close[1:])])


def _nacht_und_tag(r, n, teil):
    auf, zu = r.feld("open"), r.feld("close")
    if teil == "nacht":
        return _summe([None][:len(r)] + [(b / a - 1) * 100 if a else None for a, b in zip(zu, auf[1:])], n)
    return _summe([(b / a - 1) * 100 if a else None for a, b in zip(auf, zu)], n)


def _summe(values: Reihe, n: int) -> Reihe:
    return [None if v is None else v * n for v in _mittel(values, n)]


def _sprung(r, n, richtung):
    return [None][:len(r)] + _extrem([x or 0.0 for x in _tagesrenditen(r)[1:]], n, richtung == "gewinn")[0]


def _gewinntage(r, n):
    return _mittel([None if x is None else 100.0 * (x > 0) for x in _tagesrenditen(r)], n)


def _handelstag(r):
    out, zahl = [], None  # der erste Monat ist angeschnitten, dort ist die Zählung unbekannt
    for i, b in enumerate(r.bars):
        if i and (b.time.year, b.time.month) != (r.bars[i - 1].time.year, r.bars[i - 1].time.month):
            zahl = 0
        zahl = None if zahl is None else zahl + 1
        out.append(None if zahl is None else float(zahl))
    return out


def _bis_monatsende(r):
    """Aus dem Kalender statt aus den Kerzen, denn der Bot kennt die nächsten noch nicht. Ein Feiertag kann einen Tag ausmachen."""
    out = []
    for b in r.bars:
        tag, zahl = b.time.date() + timedelta(days=1), 0
        while tag.month == b.time.month:
            zahl += tag.weekday() < 5
            tag += timedelta(days=1)
        out.append(float(zahl))
    return out


def _markt_veraenderung(r, n):
    m = r.markt or [None] * len(r)
    return [None if i < n or m[i - n] is None else (m[i] / m[i - n] - 1) * 100 for i in range(len(r))]


def _gegen_markt(r, n):
    return _je_kerze(lambda a, m: a - m, _veraenderung(r, n), _markt_veraenderung(r, n))


def _marktbreite(r, n):
    je_tag = r.breite(n) if r.breite else {}
    return [je_tag.get(b.time.date()) for b in r.bars]


def _tage_seit(r, art):
    """0 am Tag der Veröffentlichung, am Wochenende Gemeldetes zählt ab dem nächsten Handelstag. Vor der ersten bekannten Meldung unbekannt,
    ebenso nach langer Stille: Dann hat die Firma meist eine neue Nummer bei der Börsenaufsicht, und ihre Meldungen fehlen hier."""
    tage, out, k, letzte = r.gemeldet(art) or [], [], 0, None
    for i, b in enumerate(r.bars):
        heute = b.time.date()
        while k < len(tage) and tage[k] <= heute:
            letzte = i if i or tage[k] == heute else None  # was vor der ersten Kerze lag, ist unbekannt lange her
            k += 1
        out.append(None if letzte is None or i - letzte > STILLE else float(i - letzte))
    return out


def _tage_seit_inhalt(r, inhalt):
    """Wie oben, nur für Meldungen eines Inhalts. Manche Firma meldet jahrelang keinen, das ist nicht unbekannt, sondern lange her."""
    alle = _tage_seit(r, "meldung")
    if inhalt == "alle":
        return alle
    tage, out, k, letzte = (r.gemeldet("inhalt") or {}).get(inhalt), [], 0, None
    if tage is None:
        return [None] * len(r)
    for i, b in enumerate(r.bars):
        while k < len(tage) and tage[k] <= b.time.date():
            letzte = i if i or tage[k] == b.time.date() else None
            k += 1
        out.append(None if alle[i] is None else float(NIE if letzte is None else i - letzte))
    return out


def _berichtsandrang(r):
    zahl = r.gemeldet("andrang")
    if not zahl:
        return [None] * len(r)
    ab, je_tag, fenster, out = min(zahl), [zahl.get(b.time.date(), 0) for b in r.bars], [], []
    for i, b in enumerate(r.bars):
        voll = len(fenster) == JAHR
        out.append(100 * bisect_left(fenster, je_tag[i]) / JAHR if voll and r.bars[i - JAHR].time.date() >= ab else None)
        if voll:
            del fenster[bisect_left(fenster, je_tag[i - JAHR])]
        insort(fenster, je_tag[i])
    return out


def _vorstand_kaeufe(r, n):
    kaeufe, meldungen = r.gemeldet("vorstand") or [], r.gemeldet("meldung")
    if not meldungen:  # ohne Zuordnung bei der Börsenaufsicht fehlen auch die Käufe
        return [None] * len(r)
    ab = max(VORSTAND_AB, meldungen[0])
    tage, out, k, fenster = [b.time.date() for b in r.bars], [], 0, deque()
    for i, heute in enumerate(tage):
        while k < len(kaeufe) and kaeufe[k][0] <= heute:
            fenster.append((i, kaeufe[k][1]))
            k += 1
        while fenster and fenster[0][0] <= i - n:
            fenster.popleft()
        out.append(float(len({wer for _, wer in fenster})) if i >= n and tage[i - n] >= ab else None)
    return out


def _branche(r, n):
    m = r.aus_branche("stand") or [None] * len(r)
    return [None if i < n or None in (m[i], m[i - n]) else (m[i] / m[i - n] - 1) * 100 for i in range(len(r))]


def _gegen_branche(r, n):
    return _je_kerze(lambda a, b: a - b, _veraenderung(r, n), _branche(r, n))


def _branchenberichte(r, n):
    berichte, stand = r.aus_branche("berichte"), r.aus_branche("stand")
    if berichte is None or not stand:
        return [None] * len(r)
    out, k, fenster = [], 0, deque()
    for i, b in enumerate(r.bars):
        while k < len(berichte) and berichte[k][0] <= b.time.date():
            fenster.append((i, berichte[k][1]))
            k += 1
        while fenster and fenster[0][0] <= i - n:
            fenster.popleft()
        out.append(sum(x for _, x in fenster) / len(fenster) if fenster and i >= n and stand[i] is not None else None)
    return out


# Namen und Texte

VORSTAND_AB = date(2006, 1, 1)  # so weit reichen die Meldungen über Käufe zurück
STILLE = 130  # Handelstage. Quartalszahlen kommen alle 60 bis 65
NIE, JAHR = 9999, 250
INHALTE = {  # Punkte der 8-K
    "vertrag": ("wichtiger Vertrag geschlossen oder beendet", ("1.01", "1.02")),
    "uebernahme": ("Firma oder Firmenteil gekauft oder verkauft, neuer Eigentümer", ("2.01", "5.01")),
    "schulden": ("neue Schulden oder Schulden vorzeitig fällig", ("2.03", "2.04")),
    "umbau": ("Stellenabbau, Umbau oder Abschreibung", ("2.05", "2.06")),
    "spitze": ("Wechsel im Vorstand oder Aufsichtsrat", ("5.02",)),
    "zweifel": ("Insolvenz, Börsenregeln verletzt, Prüfer gewechselt oder alte Zahlen falsch", ("1.03", "3.01", "4.01", "4.02")),
    "mitteilung": ("freiwillige Mitteilung oder sonstiges Ereignis", ("7.01", "8.01")),
}


def _de(value: float) -> str:
    return (str(int(value)) if value == int(value) and abs(value) < 1e15 else repr(float(value))).replace(".", ",")


FELD_TEXT = {"open": "Eröffnung", "high": "Tageshoch", "low": "Tagestief", "close": "Schlusskurs", "volume": "Volumen"}


def _von(p: dict, standard: str = "close") -> str:
    return "" if p["feld"] == standard else f" ({FELD_TEXT[p['feld']]})"


def _macd_text(p):
    name = {"linie": "MACD-Linie", "signal": "MACD-Signallinie", "histogramm": "MACD-Histogramm"}[p["linie"]]
    return f"{name} ({p['schnell']}/{p['langsam']}/{p['signal']})"


def _stochastik_text(p):
    return f"Stochastik %{p['linie'].upper()} ({p['n']}/{p['glaettung']}/{p['d']})"


def _ichimoku_text(p):
    linie = {"tenkan": "Tenkan", "kijun": "Kijun", "senkou_a": "Senkou A", "senkou_b": "Senkou B"}[p["linie"]]
    return f"Ichimoku {linie} ({p['tenkan']}/{p['kijun']}/{p['senkou']}, Versatz {p['versatz']})"


def _ichimoku_vorlauf(p):
    return {"tenkan": p["tenkan"], "kijun": p["kijun"], "senkou_a": max(p["tenkan"], p["kijun"]) + p["versatz"],
            "senkou_b": p["senkou"] + p["versatz"]}[p["linie"]]


def _macd_pruefen(p):
    return None if p["schnell"] < p["langsam"] else "schnell muss kleiner als langsam sein"


def _n(standard: int, minimum: int = 1, name: str = "n") -> Param:
    return Param(name, standard, minimum, MAX_KERZEN)


def _wahl(name: str, *auswahl: str) -> Param:
    return Param(name, auswahl[0], auswahl=auswahl)


def _feld(standard: str = "close") -> Param:
    return _wahl("feld", standard, *(f for f in FELDER if f != standard))


KALENDER = ". Trifft alle Aktien zugleich und hilft deshalb nur zusammen mit etwas, das diese Aktie von anderen unterscheidet"
MELDUNGEN = (". Zum Messen und Testen, der Bot bekommt Meldungen beim Handeln noch nicht. Oft wird nach Börsenschluss gemeldet, dann wirkt es erst am nächsten Tag. "
             "Allein bringen Meldungen nichts, offen ist das Zusammenspiel mit dem Kurs")
BRANCHE = ". Zum Messen und Testen, der Bot sieht die Wettbewerber beim Handeln noch nicht"
NUR_MESSEN = ". Zum Messen und Testen, der Bot sieht den Gesamtmarkt beim Handeln noch nicht"

for _g in (
    Groesse("kurs", "Wert der Kerze selbst", (_feld(),), _kurs, lambda p: 1, lambda p: FELD_TEXT[p["feld"]]),
    Groesse("sma", "Gleitender Durchschnitt über n Kerzen", (_n(20), _feld()), _sma, lambda p: p["n"],
            lambda p: f"Durchschnitt {p['n']}{_von(p)}"),
    Groesse("ema", "Exponentieller Durchschnitt über n Kerzen", (_n(20), _feld()), _ema, lambda p: p["n"],
            lambda p: f"exponentieller Durchschnitt {p['n']}{_von(p)}"),
    Groesse("rsi", "Relative-Stärke-Index nach Wilder, 0 bis 100", (_n(14, 2),), _rsi_reihe,
            lambda p: p["n"] + 1, lambda p: f"RSI {p['n']}"),
    Groesse("rsi_kerzen_seit", "Kerzen, seit der RSI zuletzt unter bzw. über der Schwelle lag (noch nie: sehr groß). "
            "Damit merkt sich eine Regel einen früheren Rücksetzer",
            (_n(14, 2), Param("schwelle", 30.0, 0, 100), _wahl("richtung", "unter", "ueber")), _rsi_kerzen_seit,
            lambda p: p["n"] + 1,
            lambda p: f"Kerzen seit RSI {p['n']} {'unter' if p['richtung'] == 'unter' else 'über'} {_de(p['schwelle'])}"),
    Groesse("atr", "Mittlere wahre Spanne der letzten n Kerzen", (_n(14),), _atr, lambda p: p["n"],
            lambda p: f"ATR {p['n']}"),
    Groesse("macd", "MACD: Abstand zweier exponentieller Durchschnitte, seine Signallinie oder das Histogramm",
            (_n(12, name="schnell"), _n(26, 2, "langsam"), _n(9, name="signal"),
             _wahl("linie", "linie", "signal", "histogramm")), _macd,
            lambda p: p["langsam"] + (0 if p["linie"] == "linie" else p["signal"] - 1), _macd_text, _macd_pruefen),
    Groesse("bollinger", "Bollinger-Band: Durchschnitt plus/minus k Standardabweichungen",
            (_n(20, 2), Param("k", 2.0, 0.1, 5), _wahl("linie", "mitte", "oben", "unten")), _bollinger,
            lambda p: p["n"],
            lambda p: f"Bollinger {p['linie']} ({p['n']}, {_de(p['k'])})"),
    Groesse("hoch", "Höchster Wert der n Kerzen VOR der aktuellen", (_n(20), _feld("high")), _hoch,
            lambda p: p["n"] + 1, lambda p: f"Hoch der {p['n']} Kerzen davor{_von(p, 'high')}"),
    Groesse("tief", "Tiefster Wert der n Kerzen VOR der aktuellen", (_n(20), _feld("low")), _tief,
            lambda p: p["n"] + 1, lambda p: f"Tief der {p['n']} Kerzen davor{_von(p, 'low')}"),
    Groesse("veraenderung_pct", "Kursveränderung des Schlusskurses über n Kerzen in Prozent", (_n(20),),
            _veraenderung, lambda p: p["n"] + 1, lambda p: f"Veränderung über {p['n']} Kerzen in %"),
    Groesse("volumen_verhaeltnis", "Volumen geteilt durch den Schnitt der n vorherigen Kerzen", (_n(20),),
            _volumen_verhaeltnis, lambda p: p["n"] + 1, lambda p: f"Volumenverhältnis {p['n']}"),
    Groesse("stochastik", "Lage des Schlusskurses in der Spanne der letzten n Kerzen, 0 bis 100 (%K geglättet, %D)",
            (_n(14), _n(3, name="glaettung"), _n(3, name="d"), _wahl("linie", "k", "d")), _stochastik,
            lambda p: p["n"] + p["glaettung"] - 1 + (p["d"] - 1 if p["linie"] == "d" else 0), _stochastik_text),
    Groesse("ichimoku", "Ichimoku-Linien, wie sie an dieser Kerze gezeichnet sind (Senkou aus älteren Kerzen)",
            (_n(9, name="tenkan"), _n(26, name="kijun"), _n(52, name="senkou"), Param("versatz", 26, 0, MAX_VOR),
             _wahl("linie", "tenkan", "kijun", "senkou_a", "senkou_b")), _ichimoku, _ichimoku_vorlauf, _ichimoku_text),
    Groesse("fibonacci", "Retracement-Kurs beim Anteil x der Spanne der n Kerzen vor der aktuellen, gemessen "
            "vom Hoch nach unten oder vom Tief nach oben",
            (_n(60, 2), Param("x", 0.618, 0.0, 1.0), _wahl("richtung", "vom_hoch", "vom_tief")), _fibonacci,
            lambda p: p["n"] + 1,
            lambda p: f"Fibonacci {_de(p['x'])} {'vom Hoch' if p['richtung'] == 'vom_hoch' else 'vom Tief'} "
                      f"({p['n']} Kerzen)"),
    Groesse("abstand_hoch_pct", "Abstand des Schlusskurses zum Hoch der n Kerzen davor in Prozent (unter dem Hoch: negativ)",
            (_n(250), _feld("high")), _abstand_hoch, lambda p: p["n"] + 1,
            lambda p: f"Abstand zum Hoch der {p['n']} Kerzen davor{_von(p, 'high')} in %"),
    Groesse("nacht_tag_pct", "Summe der Bewegungen über n Kerzen in Prozent, nur über Nacht (Schluss bis Eröffnung) oder nur während der Sitzung "
            "(Eröffnung bis Schluss)", (_n(20), _wahl("teil", "nacht", "tag")), _nacht_und_tag, lambda p: p["n"] + (p["teil"] == "nacht"),
            lambda p: f"{'Bewegung über Nacht' if p['teil'] == 'nacht' else 'Bewegung während der Sitzung'} in {p['n']} Kerzen in %"),
    Groesse("schwankung_pct", "Streuung der Tagesveränderungen der letzten n Kerzen in Prozent", (_n(20, 2),),
            lambda r, n: _streuung(_tagesrenditen(r), n), lambda p: p["n"] + 1, lambda p: f"Tagesschwankung {p['n']} in %"),
    Groesse("sprungtag_pct", "Größter Tagesgewinn oder größter Tagesverlust (negativ) unter den letzten n Kerzen in Prozent",
            (_n(20), _wahl("richtung", "gewinn", "verlust")), _sprung, lambda p: p["n"] + 1,
            lambda p: f"größter Tages{p['richtung']} in {p['n']} Kerzen in %"),
    Groesse("gewinntage_pct", "Anteil der Tage mit Kursgewinn unter den letzten n Kerzen, 0 bis 100. Unterscheidet einen stetigen Weg von wenigen Sprüngen",
            (_n(60),), _gewinntage, lambda p: p["n"] + 1, lambda p: f"Anteil der Gewinntage in {p['n']} Kerzen in %"),
    Groesse("monat", f"Monat der Kerze, 1 bis 12{KALENDER}", (), lambda r: [float(b.time.month) for b in r.bars], lambda p: 1, lambda p: "Monat"),
    Groesse("wochentag", f"Wochentag der Kerze, 1 Montag bis 5 Freitag{KALENDER}", (), lambda r: [float(b.time.isoweekday()) for b in r.bars],
            lambda p: 1, lambda p: "Wochentag"),
    Groesse("handelstag_im_monat", f"Der wievielte Handelstag des Monats, ab 1{KALENDER}", (), _handelstag, lambda p: 24, lambda p: "Handelstag im Monat"),
    Groesse("tage_bis_monatsende", f"Werktage, die im Monat noch kommen, 0 am letzten{KALENDER}", (), _bis_monatsende, lambda p: 1,
            lambda p: "Werktage bis Monatsende"),
    Groesse("markt_veraenderung_pct", f"Veränderung des Gesamtmarkts über n Kerzen in Prozent{KALENDER}{NUR_MESSEN}", (_n(20),), _markt_veraenderung,
            lambda p: p["n"] + 1, lambda p: f"Veränderung des Markts über {p['n']} Kerzen in %", markt=True),
    Groesse("gegen_markt_pct", f"Veränderung der Aktie minus Veränderung des Gesamtmarkts über n Kerzen, in Prozentpunkten{NUR_MESSEN}", (_n(20),),
            _gegen_markt, lambda p: p["n"] + 1, lambda p: f"Vorsprung vor dem Markt über {p['n']} Kerzen in %", markt=True),
    Groesse("marktbreite_pct", f"Anteil aller Aktien über ihrem Durchschnitt n, 0 bis 100{KALENDER}{NUR_MESSEN}", (_n(50),), _marktbreite,
            lambda p: p["n"], lambda p: f"Anteil der Aktien über ihrem Durchschnitt {p['n']} in %", markt=True),
    Groesse("branche_veraenderung_pct", f"Veränderung der Wettbewerber (andere Firmen derselben Branche, im Mittel) über n Kerzen in Prozent{BRANCHE}", (_n(20),),
            _branche, lambda p: p["n"] + 1, lambda p: f"Veränderung der Wettbewerber über {p['n']} Kerzen in %", markt=True),
    Groesse("gegen_branche_pct", "Veränderung der Aktie minus Veränderung ihrer Wettbewerber über n Kerzen, in Prozentpunkten. Trennt, ob nur sie fiel oder die "
            f"ganze Branche{BRANCHE}", (_n(20),), _gegen_branche, lambda p: p["n"] + 1, lambda p: f"Vorsprung vor den Wettbewerbern über {p['n']} Kerzen in %",
            markt=True),
    Groesse("branchenberichte_pct", "Wie die Kurse der Wettbewerber auf ihre Quartalszahlen reagierten (gegen den Markt, vom Tag davor bis zum Tag danach), im "
            f"Mittel aller, deren Reaktion in den letzten n Kerzen feststand. Unbekannt, wenn keiner berichtet hat{BRANCHE}", (_n(5),), _branchenberichte,
            lambda p: p["n"] + 1, lambda p: f"Reaktion auf die Quartalszahlen der Wettbewerber in {p['n']} Kerzen in %", markt=True),
    Groesse("tage_seit_bericht", f"Handelstage, seit die Firma zuletzt Quartalszahlen gemeldet hat, 0 am Tag selbst{MELDUNGEN}", (),
            lambda r: _tage_seit(r, "bericht"), lambda p: 1, lambda p: "Handelstage seit den letzten Quartalszahlen", markt=True),
    Groesse("tage_seit_meldung", "Handelstage seit der letzten Pflichtmeldung der Firma an die Börsenaufsicht (8-K), 0 am Tag selbst. inhalt: alle, auch "
            f"Quartalszahlen, oder nur {', '.join(f'{k} ({text})' for k, (text, _) in INHALTE.items())}. {NIE}, wenn von diesem Inhalt noch keine bekannt ist{MELDUNGEN}",
            (_wahl("inhalt", "alle", *INHALTE),), _tage_seit_inhalt, lambda p: 1,
            lambda p: "Handelstage seit der letzten Pflichtmeldung" + ("" if p["inhalt"] == "alle" else f" ({INHALTE[p['inhalt']][0]})"), markt=True),
    Groesse("berichtsandrang_pct", "Wie viele Firmen an diesem Tag Quartalszahlen melden, als Rang: Anteil der letzten 250 Handelstage mit weniger Berichten, 0 bis 100. "
            f"Bei hohem Rang geht ein einzelner Bericht leichter unter{MELDUNGEN}", (), _berichtsandrang, lambda p: JAHR + 1,
            lambda p: "Andrang an Quartalszahlen (Rang im Jahr, 0 bis 100)", markt=True),
    Groesse("vorstand_kaeufe", "Wie viele verschiedene Vorstände und Aufsichtsräte in den letzten n Kerzen gemeldet haben, dass sie an der Börse eigene Aktien für "
            f"mindestens 10.000 $ gekauft haben{MELDUNGEN}", (_n(20),), _vorstand_kaeufe, lambda p: p["n"] + 1,
            lambda p: f"Vorstände mit gemeldeten Käufen in {p['n']} Kerzen", markt=True),
):
    register(_g)


# Aufbau einer geprüften Regel

@dataclass(frozen=True)
class Wert:
    groesse: str
    params: tuple[tuple[str, object], ...]
    vor: int = 0
    mal: float = 1.0


@dataclass(frozen=True)
class Vergleich:
    links: Wert | float
    op: str
    rechts: Wert | float


@dataclass(frozen=True)
class Gruppe:
    art: str  # "alle", "eine" oder "nicht"
    teile: tuple


@dataclass(frozen=True)
class Rule:
    name: str
    einstieg: Vergleich | Gruppe
    ausstieg: Vergleich | Gruppe

    def as_dict(self) -> dict:
        """Vollständige JSON-Fassung mit allen Standardwerten."""
        return {"name": self.name, "einstieg": _json(self.einstieg), "ausstieg": _json(self.ausstieg)}


def compact(rule: Rule) -> str:
    """Kürzeste JSON-Fassung ohne Namen und ohne Standardwerte. So steht eine Regel im Repertoire und im Handelstagebuch,
    das beides öffentlich ist: Der Name könnte etwas über den Anwender verraten."""
    def short(node):
        if isinstance(node, list):
            return [short(n) for n in node]
        if not isinstance(node, dict):
            return node
        usual = {"vor": 0, "mal": 1, **({p.name: p.standard for p in REGISTRY[node["groesse"]].parameter} if "groesse" in node else {})}
        return {k: short(v) for k, v in node.items() if "groesse" not in node or k == "groesse" or v != usual[k]}
    return json.dumps(short({k: v for k, v in rule.as_dict().items() if k != "name"}), ensure_ascii=False, separators=(", ", ": "))


def from_compact(data: str | dict) -> Rule:
    return validate({"name": "Eigene Regel", **(json.loads(data) if isinstance(data, str) else data)})


def _zahl(value: float):
    return int(value) if value == int(value) else value


def _json(node) -> object:
    if isinstance(node, Gruppe):
        parts = [_json(t) for t in node.teile]
        return {node.art: parts[0] if node.art == "nicht" else parts}
    if isinstance(node, Vergleich):
        return {"links": _json(node.links), "vergleich": node.op, "rechts": _json(node.rechts)}
    if isinstance(node, Wert):
        params = {k: v if isinstance(v, str) else _zahl(v) for k, v in node.params}
        return {"groesse": node.groesse, **params, "vor": node.vor, "mal": _zahl(node.mal)}
    return _zahl(node)


# Prüfung

def _fehler(wo: str, was: str):
    raise RuleError(f"{wo}: {was}")


def _nur(data: dict, erlaubt: tuple, wo: str) -> None:
    unknown = [k for k in data if k not in erlaubt]
    if unknown:
        _fehler(wo, f"unbekannter Schlüssel „{unknown[0]}“. Erlaubt: {', '.join(erlaubt)}")


def _pruefe_zahl(value, wo: str, ganz: bool = False, minimum=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _fehler(wo, f"Zahl erwartet, nicht {json.dumps(value, ensure_ascii=False, default=str)[:40]}")
    try:
        number = float(value)
    except OverflowError:
        _fehler(wo, "Zahl ist zu groß")
    if not math.isfinite(number):
        _fehler(wo, "Zahl muss endlich sein")
    if ganz and number != int(number):
        _fehler(wo, f"ganze Zahl erwartet, nicht {value}")
    if (minimum is not None and number < minimum) or (maximum is not None and number > maximum):
        _fehler(wo, f"{value} liegt außerhalb von {minimum} bis {maximum}")
    return int(number) if ganz else number


def _pruefe_param(p: Param, value, wo: str):
    if not p.auswahl:
        return _pruefe_zahl(value, wo, p.ganz, p.minimum, p.maximum)
    if value not in p.auswahl:
        _fehler(wo, f"erlaubt sind {', '.join(p.auswahl)}")
    return value


def _pruefe_wert(data, wo: str) -> Wert | float:
    if not isinstance(data, dict):
        return _pruefe_zahl(data, wo)
    name = data.get("groesse")
    if not isinstance(name, str) or name not in REGISTRY:
        _fehler(f"{wo}.groesse", f"unbekannte Größe {name!r}. Es gibt: {', '.join(REGISTRY)}")
    g = REGISTRY[name]
    _nur(data, ("groesse", *(p.name for p in g.parameter), "vor", "mal"), wo)
    params = {p.name: _pruefe_param(p, data.get(p.name, p.standard), f"{wo}.{p.name}") for p in g.parameter}
    problem = g.pruefen(params) if g.pruefen else None
    if problem:
        _fehler(wo, problem)
    return Wert(name, tuple(params.items()), _pruefe_zahl(data.get("vor", 0), f"{wo}.vor", True, 0, MAX_VOR),
                _pruefe_zahl(data.get("mal", 1), f"{wo}.mal"))


def _pruefe_vergleich(data: dict, wo: str, zaehler: list[int]) -> Vergleich:
    _nur(data, ("links", "vergleich", "rechts"), wo)
    for key in ("links", "vergleich", "rechts"):
        if key not in data:
            _fehler(wo, f"„{key}“ fehlt")
    if data["vergleich"] not in VERGLEICHE:
        _fehler(f"{wo}.vergleich", f"erlaubt sind {' '.join(VERGLEICHE)}")
    zaehler[0] += 1
    if zaehler[0] > MAX_VERGLEICHE:
        _fehler(wo, f"höchstens {MAX_VERGLEICHE} Vergleiche je Regel")
    links, rechts = _pruefe_wert(data["links"], f"{wo}.links"), _pruefe_wert(data["rechts"], f"{wo}.rechts")
    if not isinstance(links, Wert) and not isinstance(rechts, Wert):
        _fehler(wo, "mindestens eine Seite braucht eine Größe")
    return Vergleich(links, data["vergleich"], rechts)


def _pruefe_bedingung(data, wo: str, tiefe: int, zaehler: list[int]) -> Vergleich | Gruppe:
    if not isinstance(data, dict):
        _fehler(wo, "Bedingung erwartet (alle, eine, nicht oder links/vergleich/rechts)")
    if tiefe > MAX_TIEFE:
        _fehler(wo, f"zu tief verschachtelt, höchstens {MAX_TIEFE} Ebenen")
    art = next((a for a in ("alle", "eine", "nicht") if a in data), None)
    if art is None:
        return _pruefe_vergleich(data, wo, zaehler)
    _nur(data, (art,), wo)
    if art == "nicht":
        return Gruppe(art, (_pruefe_bedingung(data[art], f"{wo}.nicht", tiefe + 1, zaehler),))
    if not isinstance(data[art], list) or not data[art]:
        _fehler(f"{wo}.{art}", "Liste mit mindestens einer Bedingung erwartet")
    return Gruppe(art, tuple(_pruefe_bedingung(d, f"{wo}.{art}[{i}]", tiefe + 1, zaehler)
                             for i, d in enumerate(data[art])))


def validate(regel: dict) -> Rule:
    if not isinstance(regel, dict):
        _fehler("regel", "JSON-Objekt mit name, einstieg und ausstieg erwartet")
    _nur(regel, ("name", "einstieg", "ausstieg"), "regel")
    for key in ("name", "einstieg", "ausstieg"):
        if key not in regel:
            _fehler("regel", f"„{key}“ fehlt")
    name = regel["name"]
    if not isinstance(name, str) or not name.strip() or len(name) > 80 or not name.isprintable():
        _fehler("name", "Text mit 1 bis 80 Zeichen ohne Zeilenumbruch erwartet")
    zaehler = [0]
    return Rule(name.strip(), _pruefe_bedingung(regel["einstieg"], "einstieg", 1, zaehler),
                _pruefe_bedingung(regel["ausstieg"], "ausstieg", 1, zaehler))


# Auswertung

def _gleich(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=TOLERANZ, abs_tol=TOLERANZ)


def _groesser(a: float, b: float) -> bool:
    return a > b and not _gleich(a, b)


OPERATOR = {
    ">": _groesser,
    "<": lambda a, b: _groesser(b, a),
    ">=": lambda a, b: not _groesser(b, a),
    "<=": lambda a, b: not _groesser(a, b),
    "=": _gleich,
}


def _reihe(wert: Wert | float, r: Reihen) -> Reihe:
    if not isinstance(wert, Wert):
        return [wert] * len(r)

    def rechnen():
        base = _versetzt(r.wert(wert.groesse, **dict(wert.params)), wert.vor)
        return [None if v is None else v * wert.mal for v in base]
    return r.merken(("wert", wert), rechnen)


def _kreuzt(a: Reihe, b: Reihe) -> list[bool | None]:
    """a liegt jetzt über b und lag eine Kerze vorher nicht darüber."""
    out: list[bool | None] = [None] * len(a)
    for i in range(1, len(a)):
        if None not in (a[i - 1], b[i - 1], a[i], b[i]):
            out[i] = _groesser(a[i], b[i]) and not _groesser(a[i - 1], b[i - 1])
    return out


def _vergleiche(v: Vergleich, r: Reihen) -> list[bool | None]:
    a, b = _reihe(v.links, r), _reihe(v.rechts, r)
    if v.op == "kreuzt_ueber":
        return _kreuzt(a, b)
    if v.op == "kreuzt_unter":
        return _kreuzt(b, a)
    return _je_kerze(OPERATOR[v.op], a, b)


def _auswerten(node: Vergleich | Gruppe, r: Reihen) -> list[bool | None]:
    """Dreiwertige Logik: True, False oder None für unbekannt."""
    if isinstance(node, Vergleich):
        return _vergleiche(node, r)
    parts = [_auswerten(t, r) for t in node.teile]
    if node.art == "nicht":
        return [None if v is None else not v for v in parts[0]]
    entscheidet = node.art == "eine"  # ein True genügt bei „eine“, ein False bei „alle“
    return [entscheidet if entscheidet in row else None if None in row else not entscheidet for row in zip(*parts)]


def bedingung(data: dict) -> Vergleich | Gruppe:
    """Prüft eine einzelne Bedingung, etwa um eine Vermutung ohne ganze Regel nachzumessen."""
    return _pruefe_bedingung(data, "bedingung", 1, [0])


def trifft_zu(node: Vergleich | Gruppe, r: Reihen) -> list[bool | None]:
    return _auswerten(node, r)


def felder(node: Vergleich | Gruppe) -> set[str]:
    """Welche Kursfelder eine Bedingung liest, damit sie nicht dort gemessen wird, wo es nur Schlusskurse gibt."""
    r = Reihen([Bar(datetime(2020, 1, tag, tzinfo=timezone.utc), 1.0, 1.0, 1.0, 1.0, 1.0) for tag in (1, 2, 3)])
    _auswerten(node, r)
    return {key[1] for key in r._cache if key[0] == "feld"}


def bedingung_text(node: Vergleich | Gruppe) -> str:
    return _bedingung_text(node)


def bedingung_json(node: Vergleich | Gruppe) -> str:
    """Eindeutige Fassung zum Vergleichen, unabhängig von Reihenfolge und weggelassenen Standardwerten."""
    return _kanonisch(_sortiert(_json(node)))


def signal(rule: Rule, bars: list[Bar], reihen: Reihen | None = None) -> list[int]:
    """reihen: Zwischenspeicher, wenn viele Regeln dieselben Kerzen auswerten."""
    r = reihen or Reihen(bars)
    pos, out = 0, []
    for rein, raus in zip(_auswerten(rule.einstieg, r), _auswerten(rule.ausstieg, r)):
        if pos == 0 and rein is True:
            pos = 1
        elif pos == 1 and raus is True:
            pos = 0
        out.append(pos)
    return out


# Kennung, Text, Vorlauf

def _sortiert(node: object) -> object:
    """Reihenfolge innerhalb von „alle“ und „eine“ ändert nichts an der Regel."""
    if isinstance(node, dict):
        return {k: sorted((_sortiert(t) for t in v), key=_kanonisch) if k in ("alle", "eine") else _sortiert(v)
                for k, v in node.items()}
    return node


def _kanonisch(data: object) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def rule_id(rule: Rule) -> str:
    content = {k: v for k, v in rule.as_dict().items() if k != "name"}
    return "r" + hashlib.sha256(_kanonisch(_sortiert(content)).encode()).hexdigest()[:12]


def _wert_text(wert: Wert | float) -> str:
    if not isinstance(wert, Wert):
        return _de(wert)
    g, params = REGISTRY[wert.groesse], dict(wert.params)
    out = g.text(params) if g.text else f"{g.name}({', '.join(f'{k}={v}' for k, v in params.items())})"
    if wert.vor:
        out += f" vor {wert.vor} Kerze{'n' if wert.vor > 1 else ''}"
    return out if wert.mal == 1 else f"{_de(wert.mal)} × {out}"


VERGLEICH_TEXT = {">": "über", "<": "unter", ">=": "mindestens bei", "<=": "höchstens bei", "=": "genau bei",
                  "kreuzt_ueber": "nach oben durch", "kreuzt_unter": "nach unten durch"}


def _bedingung_text(node: Vergleich | Gruppe, innen: bool = False) -> str:
    if isinstance(node, Vergleich):
        verb = "kreuzt" if node.op.startswith("kreuzt") else "liegt"
        return f"{_wert_text(node.links)} {verb} {VERGLEICH_TEXT[node.op]} {_wert_text(node.rechts)}"
    if node.art == "nicht":
        return f"nicht ({_bedingung_text(node.teile[0])})"
    out = (" und " if node.art == "alle" else " oder ").join(_bedingung_text(t, True) for t in node.teile)
    return f"({out})" if innen and len(node.teile) > 1 else out


def text(rule: Rule) -> str:
    return (f"{rule.name}: Kaufen, wenn {_bedingung_text(rule.einstieg)}; "
            f"verkaufen, wenn {_bedingung_text(rule.ausstieg)}.")


def conditions(rule: Rule) -> tuple[str, str]:
    return _bedingung_text(rule.einstieg), _bedingung_text(rule.ausstieg)


def title(rule: Rule) -> str:
    """Kurzer Name aus dem, was die Kaufbedingung benutzt: „Eigene Regel (RSI 2, Durchschnitt 200)“"""
    def used(node):
        if isinstance(node, Gruppe):
            return [w for t in node.teile for w in used(t)]
        if isinstance(node, Vergleich):
            return used(node.links) + used(node.rechts)
        return [_wert_text(Wert(node.groesse, node.params))] if isinstance(node, Wert) and node.groesse != "kurs" else []
    parts = list(dict.fromkeys(used(rule.einstieg))) or ["Kurs"]
    return f"Eigene Regel ({', '.join(parts[:3])}{' …' if len(parts) > 3 else ''})"


def _vorlauf(node) -> int:
    if isinstance(node, Gruppe):
        return max(_vorlauf(t) for t in node.teile)
    if isinstance(node, Vergleich):
        davor = 1 if node.op.startswith("kreuzt") else 0
        return max(_vorlauf(node.links), _vorlauf(node.rechts)) + davor
    if isinstance(node, Wert):
        return REGISTRY[node.groesse].vorlauf(dict(node.params)) + node.vor
    return 1


def braucht_markt(node) -> bool:
    if isinstance(node, Rule):
        return braucht_markt(node.einstieg) or braucht_markt(node.ausstieg)
    if isinstance(node, Gruppe):
        return any(braucht_markt(t) for t in node.teile)
    if isinstance(node, Vergleich):
        return braucht_markt(node.links) or braucht_markt(node.rechts)
    return isinstance(node, Wert) and REGISTRY[node.groesse].markt


def warmup(rule: Rule) -> int:
    """So viele Kerzen braucht es, bis jeder Vergleich der Regel berechenbar ist."""
    return max(_vorlauf(rule.einstieg), _vorlauf(rule.ausstieg))
