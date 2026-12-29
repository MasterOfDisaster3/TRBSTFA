"""Werkstatt: Hier misst die KI ihre Vermutungen nach und entwickelt Strategien, ohne sich selbst zu täuschen.

- Entwickelt wird nur auf Tagen vor GRENZE. Die Jahre danach sieht eine Strategie genau einmal, in der Schlussprüfung.
- Maßstab ist der Zufallskauf: dieselbe Aktie, derselbe Stop, dasselbe Ziel, dieselben Kosten, aber an irgendeinem Tag. Nur was darüber
  liegt, kommt von der Idee. Der Rest ist Markt.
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
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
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
SIGNIFIKANT = 0.05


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


# Statistik

def beleg(punkte: list[tuple[object, float]]) -> tuple[float, float | None]:
    """(Mittel, Wahrscheinlichkeit, dass so ein Vorsprung nur Zufall ist). punkte: (Quartal, Vorsprung).
    None, wenn die Fälle in weniger als fünf Quartalen liegen."""
    mittel, gruppen = fmean(x for _, x in punkte), defaultdict(float)
    for quartal, x in punkte:
        gruppen[quartal] += x - mittel
    g = len(gruppen)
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
        return "kein Vorsprung gegenüber Zufallskäufen derselben Aktien"
    if netto <= 0:
        return "besser als Zufallskäufe, verliert aber nach Kosten Geld"
    if p > SIGNIFIKANT:
        return "leichter Vorsprung, der gut Zufall sein kann"
    if p > SIGNIFIKANT / max(versuche, 1):
        return f"auffälliger Vorsprung, bei {versuche} Versuchen aber nicht belegt"
    return "deutlicher Vorsprung, auch gemessen an der Zahl der Versuche"


def _r(x: float | None, stellen: int = 2) -> float | None:
    return None if x is None else round(x, stellen)


def _quartal(tag: datetime) -> tuple[int, int]:
    return tag.year, (tag.month - 1) // 3


# Eine Aktie in einem Zeitabschnitt

@dataclass(frozen=True)
class Trade:
    symbol: str
    tag: datetime
    lage: str | None
    netto: float      # % nach Kosten
    zufall: float     # % nach Kosten, Mittel aller erlaubten Käufe dieser Aktie im selben Abschnitt
    ausgang: str
    dauer: int        # Handelstage

    @property
    def vorsprung(self) -> float:
        return self.netto - self.zufall


class Abschnitt:
    """Kerzen einer Aktie. Gehandelt wird ab start, alles davor ist Vorlauf für Durchschnitte."""

    def __init__(self, symbol: str, bars: list[Bar], start: int, max_stop: float | None, fees: FeeModel):
        self.symbol, self.bars, self.start, self.fees = symbol, bars, start, fees
        self.closes = [b.close for b in bars]
        self.lagen = classify(self.closes)
        self.planer, self.reihen = Planner.of(bars, max_stop), rules.Reihen(bars)
        self._zufall: dict[str | None, float] = {}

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
        stueck, reibung = 10_000 / einstand, (self.fees.spread_bps + self.fees.slippage_bps) / 10_000
        bezahlt = einstand * (1 + reibung) + self.fees.commission(stueck, einstand) / stueck
        erhalten = kurs * (1 - reibung) - self.fees.commission(stueck, kurs) / stueck
        return (erhalten / bezahlt - 1) * 100, tag, ausgang

    def zufall(self, lage: str | None = None) -> float:
        if lage not in self._zufall:
            alle = [k[0] for t in range(self.start, len(self.closes) - 1) if lage in (None, self.lagen[t]) and (k := self.kauf(t))]
            self._zufall[lage] = fmean(alle) if alle else 0.0
        return self._zufall[lage]

    def trades(self, spec: StrategySpec, lage: str | None = None) -> list[Trade]:
        """Dieselbe Abfolge wie Planner.positions: nur neue Signale, immer nur eine Position."""
        signal, out, t = self.signal(spec, lage), [], max(self.start, 1)
        while t < len(signal) - 1:
            k = self.kauf(t) if signal[t] == 1 and signal[t - 1] != 1 else None
            if k is None:
                t += 1
                continue
            netto, verkauft, ausgang = k
            out.append(Trade(self.symbol, self.bars[t].time, self.lagen[t], netto, self.zufall(lage), ausgang, verkauft - t - 1))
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

    def __post_init__(self):
        self.netto = fmean(t.netto for t in self.trades) if self.trades else 0.0
        self.vorsprung, self.p = beleg([(_quartal(t.tag), t.vorsprung) for t in self.trades]) if self.trades else (0.0, None)

    def zeile(self) -> dict:
        if not self.trades:
            return {"trades": 0}
        return {"trades": len(self.trades), "treffer_pct": round(100 * fmean(t.netto > 0 for t in self.trades)),
                "netto_je_trade_pct": _r(self.netto), "vorsprung_je_trade_pct": _r(self.vorsprung), "zufall_p": _r(self.p, 3)}


class Werkstatt:
    def __init__(self, kurse: dict[str, list[Bar]], max_stop: float | None = None, fees: FeeModel | None = None):
        self.kurse, self.max_stop, self.fees = kurse, max_stop, fees or FeeModel()
        self._abschnitte: dict[tuple[str, bool], Abschnitt | None] = {}

    def _abschnitt(self, symbol: str, pruefen: bool) -> Abschnitt | None:
        key = (symbol, pruefen)
        if key not in self._abschnitte:
            bars = self.kurse[symbol]
            davor = sum(b.time < GRENZE for b in bars)
            if pruefen:
                teil = Abschnitt(symbol, bars, davor, self.max_stop, self.fees) if davor >= WARMUP and len(bars) - davor > 60 else None
            else:  # abgeschnitten, damit auch offene Trades nichts aus den Prüfjahren erfahren
                teil = Abschnitt(symbol, bars[:davor], WARMUP, self.max_stop, self.fees) if davor >= WARMUP + MIN_TAGE else None
            self._abschnitte[key] = teil
        return self._abschnitte[key]

    def abschnitte(self, nur: str | None = None, pruefen: bool = False) -> list[Abschnitt]:
        out = [a for s in ([nur] if nur else self.kurse) if s in self.kurse and (a := self._abschnitt(s, pruefen))]
        if not out:
            raise ValueError(f"Für {nur or 'die Aktien'} gibt es {'nach' if pruefen else 'vor'} {GRENZE.year} zu wenige Kurse. "
                             "Ohne Netz hilft ein zweiter Versuch, junge Aktien lassen sich hier nicht prüfen")
        return out

    @staticmethod
    def zeitraum(teile: list[Abschnitt]) -> str:
        return (f"{min(a.bars[a.start].time for a in teile):%m/%Y} bis {max(a.bars[-1].time for a in teile):%m/%Y}, "
                f"{len(teile)} Aktie{'n' if len(teile) > 1 else ''}")

    def vermutung(self, bedingung: dict, lage: str | None = None, nur: str | None = None) -> dict:
        """Was der Kurs in den Tagen nach einer neu eingetretenen Bedingung tat, gegen den üblichen Verlauf derselben Aktie."""
        node, teile = rules.bedingung(bedingung), self.abschnitte(nur)
        punkte: dict[int, list[tuple[datetime, float, float]]] = {h: [] for h in HORIZONTE}
        for a in teile:
            wahr, c = rules.trifft_zu(node, a.reihen), a.closes
            tage = [t for t in range(a.start, len(c)) if lage in (None, a.lagen[t])]
            for h in HORIZONTE:
                danach = {t: (c[t + 1 + h] / c[t + 1] - 1) * 100 for t in tage if t + 1 + h < len(c)}
                if danach:
                    normal = fmean(danach.values())
                    punkte[h] += [(a.bars[t].time, x, normal) for t, x in danach.items() if wahr[t] is True and wahr[t - 1] is not True]
        zeilen = []
        for h, faelle in punkte.items():
            if faelle:
                vorsprung, p = beleg([(_quartal(tag), x - normal) for tag, x, normal in faelle])
                zeilen.append({"tage": h, "faelle": len(faelle), "danach_pct": _r(fmean(x for _, x, _ in faelle)),
                               "sonst_pct": _r(fmean(n for _, _, n in faelle)), "vorsprung_pct": _r(vorsprung), "zufall_p": _r(p, 3)})
        return {"bedingung": rules.bedingung_text(node), "zeitraum": self.zeitraum(teile), "danach": zeilen}

    def bewerten(self, spec: StrategySpec, lage: str | None = None, nur: str | None = None, pruefen: bool = False) -> Ergebnis:
        return Ergebnis(spec, [t for a in self.abschnitte(nur, pruefen) for t in a.trades(spec, lage)])

    def genauer(self, e: Ergebnis, lage: str | None = None, nur: str | None = None, pruefen: bool = False) -> dict:
        """Woran es liegt: nach Marktlage, Jahr, Zeitfenster und Ausgang, dazu der Vergleich mit Kaufen und Halten."""
        teile = self.abschnitte(nur, pruefen)
        if not e.trades:
            return {}
        gruppe = lambda key: {k: [t for t in e.trades if key(t) == k] for k in sorted({key(t) for t in e.trades}, key=str)}
        anfang, ende = min(a.bars[a.start].time for a in teile), max(a.bars[-1].time for a in teile)
        fenster = lambda t: min(int((t.tag - anfang) / (ende - anfang) * FENSTER), FENSTER - 1)
        jahre = [a.pro_jahr(e.spec, lage) for a in teile]
        je_aktie = [fmean(t.vorsprung for t in ts) for ts in gruppe(lambda t: t.symbol).values()]
        return {
            "zufallskauf_je_trade_pct": _r(fmean(t.zufall for t in e.trades)),
            "ausgang": {k: len(v) for k, v in gruppe(lambda t: t.ausgang).items()},
            "haltedauer_tage": round(median(t.dauer for t in e.trades)),
            "vorsprung_je_zeitfenster_pct": [_r(fmean(t.vorsprung for t in v)) for v in gruppe(fenster).values()],
            "aktien_mit_vorsprung": f"{sum(x > 0 for x in je_aktie)} von {len(je_aktie)}",
            "nach_marktlage": {k: {"trades": len(v), "vorsprung_pct": _r(fmean(t.vorsprung for t in v))}
                               for k, v in gruppe(lambda t: t.lage).items() if k in REGIMES},
            "netto_je_trade_nach_jahr_pct": {k: _r(fmean(t.netto for t in v)) for k, v in gruppe(lambda t: t.tag.year).items()},
            "mittlere_aktie_pro_jahr": {"strategie_pct": _r(median(j[0] for j in jahre), 1), "kaufen_und_halten_pct": _r(median(j[1] for j in jahre), 1),
                                        "tage_im_markt_pct": round(median(j[2] for j in jahre))}}
