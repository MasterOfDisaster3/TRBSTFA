"""Werkstatt: Hier misst die KI ihre Vermutungen nach und entwickelt Strategien, ohne sich selbst zu täuschen.

- Entwickelt wird nur auf Tagen vor GRENZE. Die Jahre danach sieht eine Strategie genau einmal, in der Schlussprüfung.
- Maßstab ist der Markt in denselben Tagen (alle anderen Aktien im Mittel), dazu der übliche Abstand dieser Aktie zum Markt. Nur was ein
  Trade nach Kosten darüber hinaus bringt, kommt von der Idee. Nach einem Einbruch erholen sich oft alle, das ist kein Fund. Ohne Idee ist
  der Vorsprung im Mittel genau minus die Kosten, egal wie weit Stop und Ziel weg sind. Mit reinen Zufallskursen nachgeprüft:
  tests/test_werkstatt.py.
- Trades aus demselben Quartal gelten zusammen als ein Fall, denn Aktien fallen und steigen gemeinsam. Sonst sähe ein einziger Einbruch,
  der 30 Aktien trifft, wie 30 Belege aus.
- Gerechnet wird mit denselben Bausteinen wie im Labor und beim Bot (levels.py, fees.py, regime.py).
"""

from __future__ import annotations

import json
import math
import os
import re
import time
from bisect import bisect_left
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, datetime, timezone
from itertools import product
from pathlib import Path
from statistics import NormalDist, fmean, median

from . import rules
from .backtest import run
from .data import load_csv, save_csv
from .fees import FeeModel
from .lab import WARMUP, _gated
from .levels import Planner
from .models import Bar
from .regime import REGIMES, classify
from .strategies import RULE, StrategySpec

# Fest und nicht „die letzten 30 %“: Eine Grenze, die täglich mitwandert, macht aus Prüftagen langsam Entwicklungstage.
GRENZE = datetime(2024, 1, 1, tzinfo=timezone.utc)
MIN_TAGE = 250       # so viele Handelstage braucht eine Aktie in den Entwicklungsjahren
MIN_TRADES = 30      # darunter kein Urteil
MIN_PRUEFTRADES = 10
MAX_VARIANTEN = 30
HORIZONTE = (5, 10, 20, 60)
FENSTER = 4
MIN_WETTBEWERBER = 3
MIN_BREITE = 20      # so viele Aktien braucht ein Tag, damit ihr Anteil etwas über den Markt sagt
ABSTAND = 120        # Tage vor einem Signal, die nicht in seinen Vergleich eingehen, siehe _Schnitt
SIGNIFIKANT = 0.05
MAX_GLUECK = 0.25    # Vorgabe des Anwenders: so hoch darf zufall_p bei einem Experiment höchstens sein, hier und auf den neuen Aktien


# Kurse

def laden(ordner: Path, symbole: Iterable[str], holen: Callable[[str], list[Bar]], sekunden: float = 240, tage: float = 7
          ) -> tuple[dict[str, list[Bar]], list[str]]:
    """(Kerzen je Aktie, fehlende Aktien). Die lange Geschichte liegt privat im Ordner und wird einmal in der Woche geholt.
    Reicht die Zeit nicht für alle, macht der nächste Aufruf weiter."""
    ende, kurse, fehlt = time.monotonic() + sekunden, {}, []
    for symbol in dict.fromkeys(symbole):
        datei = ordner / f"{re.sub(r'[^A-Za-z0-9-]', '_', symbol)}.csv"
        alt = time.time() - datei.stat().st_mtime if datei.exists() else math.inf
        if alt > tage * 86_400 and time.monotonic() < ende:
            try:
                neu = datei.with_suffix(f".{os.getpid()}.tmp")
                save_csv(holen(symbol), neu)
                neu.replace(datei)
            except Exception:  # noqa: BLE001  ohne Netz genügt der alte Stand
                pass
        bars = load_csv(datei) if datei.exists() else []
        if bars:
            kurse[symbol] = bars
        else:
            fehlt.append(symbol)
    return kurse, fehlt


def meldungen(datei: Path) -> dict[str, dict[str, list]]:
    """Je Aktie, wann Quartalszahlen, Pflichtmeldungen und Käufe von Vorständen öffentlich wurden. Leer, wenn auf diesem Rechner keine liegen.
    Anlegen: forschung/meldungen/bauen.py."""
    if not datei.exists():
        return {}
    roh, tage = json.loads(datei.read_text(encoding="utf-8")), lambda liste: [date.fromisoformat(t) for t in liste]
    andrang = Counter(tag for m in roh.values() for tag in tage(m["bericht"]))
    return {s: {"bericht": tage(m["bericht"]), "meldung": tage(m["meldung"]), "inhalt": {k: tage(x) for k, x in m.get("inhalt", {}).items()},
                "vorstand": [(date.fromisoformat(t), wer) for t, wer in m["vorstand"]], "andrang": andrang} for s, m in roh.items()}


class Markt:
    """Mittlere Tagesrendite aller Aktien. Je Aktie ohne sie selbst, sonst steckte ihr eigener Ausschlag im Maßstab."""

    def __init__(self, kurse: dict[str, list[Bar]]):
        self.summe, self.zahl = defaultdict(float), defaultdict(int)
        for bars in kurse.values():
            for tag, x in _renditen(bars):
                self.summe[tag] += x
                self.zahl[tag] += 1
        self.tage = sorted(self.zahl)
        self.kurse, self._breite = kurse, {}
        self.meldungen: dict[str, dict[str, list]] = {}  # je Aktie, siehe meldungen()
        self.branchen: Branchen | None = None

    def breite(self, n: int) -> dict[date, float]:
        """Je Tag der Anteil der Aktien über ihrem Durchschnitt der letzten n Tage, in Prozent. Tage mit wenigen Aktien fehlen."""
        if n not in self._breite:
            zahl, drueber = defaultdict(int), defaultdict(int)
            for bars in self.kurse.values():
                summe = 0.0
                for i, b in enumerate(bars):
                    summe += b.close - (bars[i - n].close if i >= n else 0.0)
                    if i >= n - 1:
                        zahl[b.time.date()] += 1
                        drueber[b.time.date()] += b.close > summe / n
            self._breite[n] = {tag: 100 * drueber[tag] / z for tag, z in zahl.items() if z >= MIN_BREITE}
        return self._breite[n]

    def seit_beginn(self, bars: list[Bar], verlauf: list[float]) -> list[float | None]:
        """Der Verlauf ohne die Kerzen vor dem ersten Markttag. Dort steht er still, das ist kein ruhiger Markt, sondern unbekannt."""
        return [x if self.tage and b.time.date() >= self.tage[0] else None for b, x in zip(bars, verlauf)]

    def verlauf(self, bars: list[Bar], eigene: list[Bar]) -> list[float]:
        """Marktstand je Kerze. eigene: die Kerzen, mit denen die Aktie selbst im Mittel steckt. Steht sie allein, bleibt der Markt bei 1."""
        eigen = dict(_renditen(eigene))
        stand, out, i = 1.0, [], 0
        for b in bars:
            tag = b.time.date()
            while i < len(self.tage) and self.tage[i] <= tag:
                d = self.tage[i]
                zahl, summe = self.zahl[d] - (d in eigen), self.summe[d] - eigen.get(d, 0.0)
                stand *= 1 + (summe / zahl if zahl else 0.0)
                i += 1
            out.append(stand)
        return out


class Branchen:
    """Die Wettbewerber einer Aktie: andere Firmen derselben Gruppe, soweit Kurse da sind.
    gruppen: Aktie zu Branche, Stand von heute. kurse: alle Aktien, die als Wettbewerber zählen, geholt beim ersten Bedarf."""

    def __init__(self, gruppen: dict[str, str], kurse: Callable[[], dict[str, list[Bar]]], meldungen: dict[str, dict[str, list]]):
        self.gruppen, self._holen, self.meldungen, self._pool = gruppen, kurse, meldungen, None
        self._berichte: dict[str, list[tuple[date, float]]] = {}

    def fuer(self, symbol: str, bars: list[Bar]) -> dict | None:
        """Stand der Wettbewerber je Kerze (None an Tagen mit zu wenigen) und deren Berichte: (Tag, an dem die Reaktion feststand, Reaktion in %)."""
        if self._pool is None:
            self._pool = {s: bars for s, bars in self._holen().items() if s in self.gruppen}  # ohne Fonds
            self._markt = Markt(self._pool)
        gruppe = self.gruppen.get(symbol)
        andere = {s: k for s, k in self._pool.items() if s != symbol and gruppe and self.gruppen.get(s) == gruppe}
        if len(andere) < MIN_WETTBEWERBER:
            return None
        m = Markt(andere)
        stand = [x if m.zahl.get(b.time.date(), 0) >= MIN_WETTBEWERBER else None for b, x in zip(bars, m.verlauf(bars, []))]
        return {"stand": stand, "berichte": sorted(x for s in andere for x in self._reaktionen(s))}

    def _reaktionen(self, symbol: str) -> list[tuple[date, float]]:
        if symbol not in self._berichte:
            bars, out = self._pool[symbol], []
            tage, markt = [b.time.date() for b in bars], self._markt.verlauf(bars, bars)
            for tag in self.meldungen.get(symbol, {}).get("bericht", []):
                i = bisect_left(tage, tag)
                if 1 <= i < len(bars) - 1:
                    out.append((tage[i + 1], (bars[i + 1].close / bars[i - 1].close - markt[i + 1] / markt[i - 1]) * 100))
            self._berichte[symbol] = out
        return self._berichte[symbol]


def _renditen(bars: list[Bar]) -> list[tuple[date, float]]:
    return [(b.time.date(), b.close / a.close - 1) for a, b in zip(bars, bars[1:])]


# Statistik

def beleg(punkte: list[tuple[object, float]], vergleich: dict[object, float] | None = None) -> tuple[float, float | None]:
    """(Mittel, Wahrscheinlichkeit, dass so ein Vorsprung nur Zufall ist). punkte: (Quartal, Vorsprung).
    vergleich: Abweichung des Maßstabs je Quartal. War ein Quartal für alle gut, zählt es nicht als Verdienst der Idee.
    None, wenn die Fälle in weniger als fünf Quartalen liegen."""
    mittel, gruppen = fmean(x for _, x in punkte), defaultdict(float)
    for quartal, x in (vergleich or {}).items():
        gruppen[quartal] -= x
    for quartal, x in punkte:
        gruppen[quartal] += x - mittel
    g = len({q for q, _ in punkte})
    streuung = math.sqrt(sum(u * u for u in gruppen.values()) * g / (g - 1)) / len(punkte) if g > 1 else 0.0
    if g < 5 or streuung == 0:
        return mittel, None
    t, frei = mittel / streuung, g - 1
    z = t * (1 - 1 / (4 * frei)) / math.sqrt(1 + t * t / (2 * frei))  # t-Verteilung, auf die Normalverteilung umgerechnet
    return mittel, 1 - NormalDist().cdf(z)


def urteil(netto: float, vorsprung: float, p: float | None, trades: int, versuche: int, mindestens: int = MIN_TRADES) -> str:
    """Ein Satz, der nicht mehr verspricht als die Zahlen. Je mehr Versuche, desto mehr verlangt er."""
    if trades < mindestens or p is None:
        return "zu wenige Trades für ein Urteil"
    if vorsprung <= 0:
        return "nach Kosten nicht besser als der Markt in denselben Tagen"
    if netto <= 0:
        return "besser als der Markt in denselben Tagen, verliert aber Geld"
    if p > SIGNIFIKANT:
        return "leichter Vorsprung, der gut Zufall sein kann"
    if p > SIGNIFIKANT / max(versuche, 1):
        return f"auffälliger Vorsprung, bei {versuche} Versuchen aber nicht belegt"
    return "deutlicher Vorsprung, auch gemessen an der Zahl der Versuche"


def _abstaende(faelle: dict, kontrolle: dict) -> list[dict]:
    """Je Horizont der Abstand zur Kontrolle. Jedes Jahr zählt einmal: Fälle eines Jahres hängen zusammen, und nicht jede Lage kommt in jedem Quartal vor."""
    out = []
    for h in HORIZONTE:
        lage, ohne = defaultdict(list), defaultdict(list)
        for ziel, quelle in ((lage, faelle), (ohne, kontrolle)):
            for (jahr, _), _, vorsprung in quelle[h]:
                ziel[jahr].append(vorsprung)
        jahre = [(j, fmean(lage[j]) - fmean(ohne[j])) for j in sorted(lage.keys() & ohne.keys())]
        if jahre:
            abstand, p = beleg(jahre)
            out.append({"tage": h, "jahre": len(jahre), "faelle_kontrolle": len(kontrolle[h]), "vorsprung_kontrolle_pct": _r(fmean(v for *_, v in kontrolle[h])),
                        "abstand_je_jahr_pct": _r(abstand), "jahre_im_plus": sum(x > 0 for _, x in jahre), "zufall_p": _r(p, 3)})
    return out


class _Schnitt:
    """Mittel einer Reihe ohne die Umgebung eines Tages. Nach einem Einbruch läge der Schnitt sonst zu tief, weil er den Einbruch
    enthält, und jeder Kauf danach sähe klug aus."""

    def __init__(self, werte: list[float | None]):
        self.summe, self.zahl = [0.0], [0]
        for x in werte:
            self.summe.append(self.summe[-1] + (x or 0.0))
            self.zahl.append(self.zahl[-1] + (x is not None))

    def ohne(self, von: int, bis: int) -> float:
        a, b = max(von, 0), min(max(bis, 0), len(self.summe) - 1)
        zahl = self.zahl[-1] - (self.zahl[b] - self.zahl[a])
        return (self.summe[-1] - (self.summe[b] - self.summe[a])) / zahl if zahl else 0.0


def _r(x: float | None, stellen: int = 2) -> float | None:
    return None if x is None else round(x, stellen)


def kosten(fees: FeeModel) -> float:
    """Kauf und Verkauf zusammen, in % eines Trades über 10.000 $ zu 100 $ je Aktie. Mit dem Kurs von damals ginge es schief: Er ist um spätere
    Splits bereinigt, und die Gebühr je Stück fräße einen Kauf von 2005 auf, der in Wahrheit fast nichts kostete."""
    return fees.round_trip_cost(100, 100) / 100


def _quartal(tag: datetime) -> tuple[int, int]:
    return tag.year, (tag.month - 1) // 3


# Eine Aktie in einem Zeitabschnitt

@dataclass(frozen=True)
class Trade:
    symbol: str
    tag: datetime
    lage: str | None
    netto: float      # % nach Kosten
    vorsprung: float  # % nach Kosten über dem, was die Aktie im Schnitt in gleich vielen Tagen brachte
    ausgang: str
    dauer: int        # Handelstage


class Abschnitt:
    """Kerzen einer Aktie. Gehandelt wird ab start, alles davor ist Vorlauf für Durchschnitte."""

    def __init__(self, symbol: str, bars: list[Bar], start: int, max_stop: float | None, fees: FeeModel, markt: list[float],
                 umfeld: Markt | None = None):
        self.symbol, self.bars, self.start, self.fees, self.markt = symbol, bars, start, fees, markt
        self.reibung = kosten(fees) / 200  # je Kauf und je Verkauf
        self.closes = [b.close for b in bars]
        self.lagen = classify(self.closes)
        self.planer = Planner.of(bars, max_stop)
        self.reihen = rules.Reihen(bars)
        if umfeld:
            branche = (lambda: umfeld.branchen.fuer(symbol, bars)) if umfeld.branchen else None
            self.reihen = rules.Reihen(bars, umfeld.seit_beginn(bars, markt), umfeld.breite, umfeld.meldungen.get(symbol), branche)
        tage = range(start, len(bars))
        taeglich = [self.gegen_markt(t - 1, t) if t >= start else None for t in range(len(bars))]
        self.schnitt = _Schnitt(taeglich)
        je_tag = self.schnitt.ohne(0, 0)
        self.quartale: dict[tuple[int, int], float] = defaultdict(float)  # wie viel ein Quartal zu diesem Schnitt beitrug, in %
        for t in tage:
            self.quartale[_quartal(bars[t].time)] += (taeglich[t] - je_tag) * 100 / len(tage)

    def gegen_markt(self, von: int, bis: int) -> float:
        """Kursänderung zwischen zwei Tagen, geteilt durch die des Markts."""
        return self.closes[bis] / self.closes[von] / (self.markt[bis] / self.markt[von]) - 1

    def vorsprung(self, t: int, netto: float, verkauft: int) -> float:
        """Was ein Trade (Signal am Tag t, Ergebnis in %) mehr brachte als der Markt samt üblichem Abstand der Aktie zu ihm, in %."""
        ueblich = (1 + self.schnitt.ohne(t - ABSTAND, verkauft + 1)) ** (verkauft - t - 1)
        return ((1 + netto / 100) / (self.markt[verkauft] / self.markt[t + 1] * ueblich) - 1) * 100

    def signal(self, spec: StrategySpec, lage: str | None = None) -> list[int]:
        roh = rules.signal(spec._rule(), self.bars, self.reihen) if spec.family == RULE else spec.on(self.bars)
        return _gated(roh, self.lagen, lage) if lage else roh

    def kauf(self, t: int) -> tuple[float, int, str] | None:
        """Kaufsignal am Tag t: (Ergebnis in % nach Kosten, Verkaufstag, Ausgang). None, wenn die 2:1-Regel den Kauf verbietet."""
        trade = self.planer._trade(t)
        if trade is None:
            return None
        tag, kurs = trade
        einstand, ausgang = self.closes[t + 1], "Ziel"
        if tag >= len(self.closes):
            tag, kurs, ausgang = len(self.closes) - 1, self.closes[-1], "läuft noch"
        elif kurs <= einstand:
            ausgang = "Stop"
        return (kurs * (1 - self.reibung) / (einstand * (1 + self.reibung)) - 1) * 100, tag, ausgang

    def trades(self, spec: StrategySpec, lage: str | None = None) -> list[Trade]:
        """Dieselbe Abfolge wie Planner.positions: nur neue Signale, immer nur eine Position."""
        signal, out, t = self.signal(spec, lage), [], max(self.start, 1)
        self.abgelehnt = 0  # Signale, aus denen wegen Stop oder Ziel kein Kauf wurde
        while t < len(signal) - 1:
            neu = signal[t] == 1 and signal[t - 1] != 1
            k = self.kauf(t) if neu else None
            self.abgelehnt += neu and k is None
            if k is None:
                t += 1
                continue
            netto, verkauft, ausgang = k
            out.append(Trade(self.symbol, self.bars[t].time, self.lagen[t], netto, self.vorsprung(t, netto, verkauft), ausgang, verkauft - t - 1))
            t = max(verkauft, t + 1)
        return out

    def pro_jahr(self, spec: StrategySpec, lage: str | None = None) -> tuple[float, float, float]:
        """(Strategie, Kaufen und Halten, Anteil der Tage im Markt), Renditen in % pro Jahr."""
        positionen, fills = self.planer.positions(self.signal(spec, lage))
        ende = len(self.closes)
        r = run(self.closes, positionen, self.start, ende, self.fees, fills=fills)
        jahre = (ende - self.start) / 252
        je_jahr = lambda pct: (max(1 + pct / 100, 0.0) ** (1 / jahre) - 1) * 100
        return je_jahr(r.net_return_pct), je_jahr(r.buy_hold_pct), r.exposure_pct


# Varianten

def varianten(vorlage: object, werte: dict[str, list] | None) -> list[tuple[dict, object]]:
    """Setzt für jeden Platzhalter („$n“) jeden Wert ein: [(Belegung, fertige Fassung)]."""
    werte = {str(k).lstrip("$"): v for k, v in (werte or {}).items()}
    gesucht = set(re.findall(r'"\$(\w+)"', json.dumps(vorlage)))
    if fehlt := gesucht - set(werte):
        raise ValueError(f"Für ${', $'.join(sorted(fehlt))} fehlen die Werte in varianten")
    if zuviel := set(werte) - gesucht:
        raise ValueError(f"{', '.join(sorted(zuviel))} steht in varianten, kommt in der Strategie aber nicht als ${sorted(zuviel)[0]} vor")
    if any(not isinstance(v, list) or not v for v in werte.values()):
        raise ValueError('varianten braucht je Platzhalter eine Liste, z. B. {"n": [2, 3, 5]}')
    if math.prod(len(v) for v in werte.values()) > MAX_VARIANTEN:
        raise ValueError(f"Höchstens {MAX_VARIANTEN} Varianten auf einmal")

    def fuellen(node, belegung):
        if isinstance(node, dict):
            return {k: fuellen(v, belegung) for k, v in node.items()}
        if isinstance(node, list):
            return [fuellen(v, belegung) for v in node]
        return belegung[node[1:]] if isinstance(node, str) and node.startswith("$") and node[1:] in belegung else node
    return [(b, fuellen(vorlage, b)) for b in (dict(zip(werte, kombi)) for kombi in product(*werte.values()))]


def ohne_teile(spec: StrategySpec) -> list[tuple[str, StrategySpec]]:
    """Dieselbe Regel, je einmal ohne eine ihrer Kaufbedingungen. Zeigt, welche davon überhaupt etwas beiträgt."""
    if spec.family != RULE:
        return []
    regel = json.loads(spec.params[0])
    teile = regel["einstieg"].get("alle") or []
    if len(teile) < 2:
        return []
    out = []
    for i, teil in enumerate(teile):
        rest = {**regel, "einstieg": {"alle": teile[:i] + teile[i + 1:]}}
        out.append((rules.bedingung_text(rules.bedingung(teil)), StrategySpec(RULE, (rules.compact(rules.from_compact(rest)),))))
    return out


# Die Werkstatt

@dataclass
class Ergebnis:
    spec: StrategySpec
    trades: list[Trade]
    vergleich: dict[object, float]
    abgelehnt: int = 0

    def __post_init__(self):
        self.netto = fmean(t.netto for t in self.trades) if self.trades else 0.0
        self.vorsprung, self.p = beleg([(_quartal(t.tag), t.vorsprung) for t in self.trades], self.vergleich) if self.trades else (0.0, None)

    def zeile(self) -> dict:
        if not self.trades:
            return {"trades": 0}
        return {"trades": len(self.trades), "treffer_pct": round(100 * fmean(t.netto > 0 for t in self.trades)),
                "netto_je_trade_pct": _r(self.netto), "vorsprung_je_trade_pct": _r(self.vorsprung), "zufall_p": _r(self.p, 3)}


class Werkstatt:
    def __init__(self, kurse: dict[str, list[Bar]], max_stop: float | None = None, fees: FeeModel | None = None,
                 umfeld: dict[str, list[Bar]] | None = None):
        """umfeld: Aktien, die den Markt ausmachen, wenn nur einzelne geprüft werden."""
        self.kurse, self.max_stop, self.fees = kurse, max_stop, fees or FeeModel()
        self.umfeld = umfeld or kurse
        self.markt = Markt(self.umfeld)
        self._abschnitte: dict[tuple[str, bool], Abschnitt | None] = {}

    def kosten(self) -> float:
        return kosten(self.fees)

    def _abschnitt(self, symbol: str, pruefen: bool) -> Abschnitt | None:
        key = (symbol, pruefen)
        if key not in self._abschnitte:
            bars = self.kurse[symbol]
            davor = sum(b.time < GRENZE for b in bars)
            start, reicht = (davor, davor >= WARMUP and len(bars) - davor > 60) if pruefen else (WARMUP, davor >= WARMUP + MIN_TAGE)
            bars = bars if pruefen else bars[:davor]  # abgeschnitten, damit auch offene Trades nichts aus den Prüfjahren erfahren
            self._abschnitte[key] = Abschnitt(symbol, bars, start, self.max_stop, self.fees,
                                              self.markt.verlauf(bars, self.umfeld.get(symbol, [])), self.markt) if reicht else None
        return self._abschnitte[key]

    def abschnitte(self, pruefen: bool = False) -> list[Abschnitt]:
        out = [a for s in self.kurse if (a := self._abschnitt(s, pruefen))]
        if not out:
            raise ValueError(f"{'Ab' if pruefen else 'Vor'} {GRENZE.year} gibt es dafür zu wenige Kurse. Ohne Netz hilft ein zweiter Versuch, "
                             "junge Aktien lassen sich hier nicht prüfen")
        return out

    def je_tag_und_aktie(self, e: Ergebnis) -> float:
        """Wie oft die Strategie kauft: Trades je Aktie und Handelstag der Entwicklungsjahre."""
        return len(e.trades) / sum(len(a.bars) - a.start for a in self.abschnitte())

    @staticmethod
    def zeitraum(teile: list[Abschnitt]) -> str:
        return (f"{min(a.bars[a.start].time for a in teile):%m/%Y} bis {max(a.bars[-1].time for a in teile):%m/%Y}, "
                f"{len(teile)} Aktie{'n' if len(teile) > 1 else ''}")

    def _faelle(self, node: rules.Vergleich | rules.Gruppe, lage: str | None) -> tuple[dict, dict]:
        """Je Horizont alle Fälle (Quartal, Kursänderung, Vorsprung) und die Abweichung des Maßstabs je Quartal."""
        faelle = {h: [] for h in HORIZONTE}
        vergleich = {h: defaultdict(float) for h in HORIZONTE}
        for a in self.abschnitte():
            wahr, c = rules.trifft_zu(node, a.reihen), a.closes
            tage = [t for t in range(a.start, len(c)) if lage in (None, a.lagen[t])]
            neu = {t for t in tage if wahr[t] is True and wahr[t - 1] is not True}
            for h in HORIZONTE:
                danach = {t: a.gegen_markt(t + 1, t + 1 + h) * 100 for t in tage if t + 1 + h < len(c)}
                treffer = [t for t in danach if t in neu]
                if not treffer:
                    continue
                schnitt, sonst = _Schnitt([danach.get(t) for t in range(len(c))]), fmean(danach.values())
                faelle[h] += [(_quartal(a.bars[t].time), (c[t + 1 + h] / c[t + 1] - 1) * 100, danach[t] - schnitt.ohne(t - ABSTAND - h, t + h + 2))
                              for t in treffer]
                for t, x in danach.items():
                    vergleich[h][_quartal(a.bars[t].time)] += (x - sonst) * len(treffer) / len(danach)
        return faelle, vergleich

    def vermutung(self, node: rules.Vergleich | rules.Gruppe, lage: str | None = None, kontrolle: rules.Vergleich | rules.Gruppe | None = None) -> dict:
        """Was der Kurs in den Tagen nach einer neu eingetretenen Bedingung tat, gegen den Markt in denselben Tagen.
        kontrolle: dieselbe Lage ohne den vermuteten Grund. Dann zählt auch, ob der Abstand zwischen beiden mehr als Zufall ist."""
        (faelle, vergleich), zeilen = self._faelle(node, lage), []
        for h in HORIZONTE:
            if faelle[h]:
                vorsprung, p = beleg([(q, v) for q, _, v in faelle[h]], vergleich[h])
                kurs = fmean(x for _, x, _ in faelle[h])
                zeilen.append({"tage": h, "faelle": len(faelle[h]), "danach_pct": _r(kurs), "sonst_pct": _r(kurs - vorsprung),
                               "vorsprung_pct": _r(vorsprung), "zufall_p": _r(p, 3)})
        return {"zeitraum": self.zeitraum(self.abschnitte()), "danach": zeilen,
                **({"gegen_kontrolle": _abstaende(faelle, self._faelle(kontrolle, lage)[0])} if kontrolle else {})}

    def bewerten(self, spec: StrategySpec, lage: str | None = None, pruefen: bool = False) -> Ergebnis:
        alle, vergleich, abgelehnt = [], defaultdict(float), 0
        for a in self.abschnitte(pruefen):
            trades = a.trades(spec, lage)
            alle, abgelehnt = alle + trades, abgelehnt + a.abgelehnt
            for quartal, x in a.quartale.items():
                vergleich[quartal] += x * sum(t.dauer for t in trades)
        return Ergebnis(spec, alle, vergleich, abgelehnt)

    @staticmethod
    def je_zeitfenster(e: Ergebnis, teile: list[Abschnitt]) -> list[float | None]:
        """Vorsprung in vier gleich langen Abschnitten der Zeit, damit ein einzelnes gutes Jahr nicht für alle spricht."""
        anfang, ende = min(a.bars[a.start].time for a in teile), max(a.bars[-1].time for a in teile)
        fenster = [[] for _ in range(FENSTER)]
        for t in e.trades:
            fenster[min(int((t.tag - anfang) / (ende - anfang) * FENSTER), FENSTER - 1)].append(t.vorsprung)
        return [_r(fmean(f)) if f else None for f in fenster]

    def genauer(self, e: Ergebnis, lage: str | None = None, pruefen: bool = False) -> dict:
        """Woran es liegt: nach Marktlage, Jahr, Zeitfenster und Ausgang, dazu der Vergleich mit Kaufen und Halten."""
        teile = self.abschnitte(pruefen)
        if not e.trades:
            return {}
        gruppe = lambda key: {k: [t for t in e.trades if key(t) == k] for k in sorted({key(t) for t in e.trades}, key=str)}
        jahre = [a.pro_jahr(e.spec, lage) for a in teile]
        je_aktie = [fmean(t.vorsprung for t in ts) for ts in gruppe(lambda t: t.symbol).values()]
        return {
            "signale_ohne_kauf": e.abgelehnt,
            "ausgang": {k: len(v) for k, v in gruppe(lambda t: t.ausgang).items()},
            "haltedauer_tage": round(median(t.dauer for t in e.trades)),
            "vorsprung_je_zeitfenster_pct": self.je_zeitfenster(e, teile),
            "aktien_mit_vorsprung": f"{sum(x > 0 for x in je_aktie)} von {len(je_aktie)}",
            "nach_marktlage": {k: {"trades": len(v), "vorsprung_pct": _r(fmean(t.vorsprung for t in v))}
                               for k, v in gruppe(lambda t: t.lage).items() if k in REGIMES},
            "netto_je_trade_nach_jahr_pct": {k: _r(fmean(t.netto for t in v)) for k, v in gruppe(lambda t: t.tag.year).items()},
            "mittlere_aktie_pro_jahr": {"strategie_pct": _r(median(j[0] for j in jahre), 1), "kaufen_und_halten_pct": _r(median(j[1] for j in jahre), 1),
                                        "tage_im_markt_pct": round(median(j[2] for j in jahre))}}
