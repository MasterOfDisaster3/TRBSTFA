"""Strategie-Labor: baut je Aktie ein Repertoire von Strategien für verschiedene Marktlagen.

Ablauf je Aktie und Marktlage (aufwaerts, abwaerts, seitwaerts, volatil):
1. Entwickeln: alle Kandidaten aus dem Baukasten werden auf dem Trainingszeitraum getestet,
   aktiv nur an Tagen mit dieser Marktlage.
2. Prüfen: die besten Kandidaten müssen auf einem späteren Testzeitraum bestehen, den die
   Optimierung nie gesehen hat (gegen Overfitting): netto im Plus und ein spürbar besseres
   Rendite-Risiko-Verhältnis (Sharpe) als Kaufen-und-Halten in derselben Marktlage.
3. Verbessern: vom Gewinner werden Varianten erzeugt (Parameter verschoben). Eine Variante
   ersetzt ihn nur, wenn sie im Training besser ist UND im Test besteht und mehr verdient.
4. Behalten oder verwerfen: bestehende Repertoire-Strategien werden bei jedem Lauf neu geprüft.
   Wer nicht mehr besteht oder im Paper-Trading zu viel verliert, fliegt raus.
5. Aussortieren: Was über viele Aktien nachweislich schlechter war als der Markt (lernen.py), kommt nicht ins Repertoire,
   auch wenn es auf einer einzelnen Aktie glänzt.

Ergebnisse sind Forschungsbefunde, kein Gewinnversprechen.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from .backtest import Result, run
from .fees import FeeModel
from .levels import Planner
from .regime import REGIMES, classify
from .strategies import FAMILIES, RULE, StrategySpec, candidate_grid

WARMUP = 220
MIN_TRAIN_TRADES = 6   # Kauf und Verkauf zählen einzeln: drei abgeschlossene Trades
MIN_TEST_TRADES = 6    # ein einziger Treffer sagt nichts
TOP_K = 5
MIN_SHARPE_EDGE = 0.05  # muss Kaufen-und-Halten echt schlagen, Gleichstand reicht nicht
MAX_PAPER_LOSS_PCT = -5.0  # verwirft eine Strategie, wenn sie im Paper-Trading so viel verliert


@dataclass
class Evaluation:
    spec: StrategySpec
    train: Result
    test: Result
    test_bh: Result

    @property
    def passes(self) -> bool:
        return (
            self.test.trades >= MIN_TEST_TRADES
            and self.train.sharpe > 0
            and self.test.net_return_pct > 0
            and self.test.sharpe >= self.test_bh.sharpe + MIN_SHARPE_EDGE
        )


@dataclass
class RegimeOutcome:
    regime: str
    evaluation: Evaluation | None
    action: str  # "neu", "verbessert", "behalten", "verworfen", "keine"
    note: str
    candidates_tested: int = 0
    variants_tested: int = 0
    robust: list | None = None


@dataclass
class SymbolReport:
    symbol: str
    outcomes: list[RegimeOutcome] = field(default_factory=list)


def score(r: Result) -> float:
    """Leitziel: möglichst wenig Verlust bei möglichst hoher Rendite -> Rendite je Prozent größtem Rückgang."""
    return r.net_return_pct / max(r.max_drawdown_pct, 1.0)


def _gated(signal: list[int], regimes: list[str | None], regime: str) -> list[int]:
    return [s if r == regime else 0 for s, r in zip(signal, regimes)]


def _evaluate(spec: StrategySpec, closes, regimes, regime, split, fees, planner: Planner | None = None) -> Evaluation | None:
    planner = planner or Planner(closes)
    try:
        raw = planner.signal(spec)
    except (ValueError, ZeroDivisionError):
        return None
    pos, fills = planner.positions(_gated(raw, regimes, regime))
    bh = _gated([1] * len(closes), regimes, regime)
    return Evaluation(
        spec,
        run(closes, pos, WARMUP, split, fees, fills=fills),
        run(closes, pos, split, len(closes), fees, fills=fills),
        run(closes, bh, split, len(closes), fees),
    )


def robustness(spec: StrategySpec, closes, regimes, regime, split, fees, windows: int = 4,
               planner: Planner | None = None) -> list[float | None]:
    """Gegenprobe in der Vergangenheit: Netto-Ergebnis in mehreren früheren Zeitfenstern.

    "Hätte die Strategie auch früher funktioniert?" None = in diesem Fenster kein Trade."""
    planner = planner or Planner(closes)
    raw, fills = planner.positions(_gated(planner.signal(spec), regimes, regime))
    size = (split - WARMUP) // windows
    out: list[float | None] = []
    for w in range(windows):
        a, b = WARMUP + w * size, WARMUP + (w + 1) * size
        r = run(closes, raw, a, b, fees, fills=fills)
        out.append(None if r.trades == 0 else round(r.net_return_pct, 2))
    return out


def robust_ok(windows: list[float | None]) -> bool:
    traded = [w for w in windows if w is not None]
    return not traded or sum(w > 0 for w in traded) * 2 >= len(traded)


def falsification(ev: Evaluation) -> dict:
    """Nullhypothese: ab wann gilt die Strategie im Paper-Trading als widerlegt?

    Abgeleitet aus Training und Test: mehr Verlusttrades in Folge als je im Backtest (mindestens 3)
    oder ein Gesamtverlust deutlich über dem größten Rückgang im Backtest (mindestens 5 %)."""
    worst = max(ev.train.max_losses_in_row, ev.test.max_losses_in_row)
    dd = max(ev.train.max_drawdown_pct, ev.test.max_drawdown_pct)
    return {"verluste_in_folge": max(3, worst + 1), "verlust_pct": round(-max(5.0, 1.5 * dd), 1)}


def mutate(spec: StrategySpec) -> list[StrategySpec]:
    """Varianten: jeder Parameter einzeln etwas kleiner und etwas größer."""
    if spec.family == RULE:
        return []  # eine eigene Regel gilt so, wie sie gedacht war
    variants = []
    for i, p in enumerate(spec.params):
        for factor in (0.8, 1.25):
            new = round(p * factor) if isinstance(p, int) else round(p * factor, 1)
            if new == p or new <= 0:
                continue
            params = spec.params[:i] + (new,) + spec.params[i + 1:]
            if spec.family == "sma_cross" and params[0] >= params[1]:
                continue
            if spec.family == "breakout" and params[1] >= params[0]:
                continue
            variants.append(StrategySpec(spec.family, params))
    return variants


# Erkenntnisse der Backtest-Studie vom 2026-12-20 (33 Werte): Ausbruchsstrategien waren in allen
# Marktlagen am schwächsten, Trendfolge per SMA war seitwärts klar negativ.
EXCLUDED = {
    "aufwaerts": {"breakout"},
    "abwaerts": {"breakout"},
    "seitwaerts": {"breakout", "sma_cross"},
    "volatil": {"breakout"},
}


def pooled_ranking(series: dict[str, list[float]], fees: FeeModel, train_share: float = 0.7,
                   planners: dict[str, Planner] | None = None) -> dict[str, list[StrategySpec]]:
    """Ordnet Kandidaten je Marktlage nach ihrem Median-Sharpe im Training über ALLE Aktien.

    Die Studie zeigte: Der beste Kandidat einer einzelnen Aktie ist im Test kaum besser als Zufall
    (Rangkorrelation Training->Test um 0). Was über viele Aktien funktioniert, ist robuster.
    """
    from statistics import median

    scores: dict[tuple[str, StrategySpec], list[float]] = {}
    for symbol, closes in series.items():
        if len(closes) < WARMUP + 300:
            continue
        regimes = classify(closes)
        split = WARMUP + int((len(closes) - WARMUP) * train_share)
        planner = (planners or {}).get(symbol) or Planner(closes)
        for spec in candidate_grid():
            raw = planner.signal(spec)
            for regime in REGIMES:
                if spec.family in EXCLUDED.get(regime, set()):
                    continue
                pos, fills = planner.positions(_gated(raw, regimes, regime))
                train = run(closes, pos, WARMUP, split, fees, fills=fills)
                if train.trades >= MIN_TRAIN_TRADES:
                    scores.setdefault((regime, spec), []).append(train.sharpe)
    ranking: dict[str, list[StrategySpec]] = {}
    for regime in REGIMES:
        items = [(median(v), spec) for (r, spec), v in scores.items() if r == regime and len(v) >= 3]
        ranking[regime] = [spec for _, spec in sorted(items, key=lambda x: x[0], reverse=True)]
    return ranking


def research_symbol(symbol: str, closes: list[float], fees: FeeModel, existing: dict | None = None,
                    paper_stats: dict | None = None, train_share: float = 0.7,
                    ranking: dict[str, list[StrategySpec]] | None = None,
                    extra: list[StrategySpec] | None = None, trials: list[dict] | None = None,
                    planner: Planner | None = None, reject=None) -> SymbolReport:
    """reject(Strategie, Marktlage): Grund, warum sie nachweislich nichts taugt, sonst None (lernen.rejects).
    trials: Falls übergeben, kommt jede getestete Strategie hinein, auch die verworfenen. Ohne die Zahl
    der Versuche lässt sich später nicht beurteilen, ob ein gutes Ergebnis nur ein Glückstreffer war."""
    planner = planner or Planner(closes)  # ein Planer für alle Strategien: jeder Trade wird nur einmal gerechnet
    existing, reject = existing or {}, reject or (lambda spec, regime: None)
    paper_stats = paper_stats or {}
    report = SymbolReport(symbol)
    if len(closes) < WARMUP + 300:
        report.outcomes.append(RegimeOutcome("alle", None, "keine", "Zu wenig Kursdaten"))
        return report

    regimes = classify(closes)
    split = WARMUP + int((len(closes) - WARMUP) * train_share)
    extra = [e for e in (extra or []) if e.known()]
    grid = candidate_grid() + [e for e in extra if e not in candidate_grid()]

    def note_trial(regime, spec, origin, ev):
        if trials is not None:
            trials.append({"symbol": symbol, "regime": regime, "family": spec.family, "params": list(spec.params),
                           "origin": origin, "passes": bool(ev and ev.passes),
                           "train": ev.train.as_dict() if ev else None, "test": ev.test.as_dict() if ev else None,
                           "test_buy_hold": ev.test_bh.as_dict() if ev else None,
                           "range": [WARMUP, split, len(closes)]})

    for regime in REGIMES:
        first_trial = len(trials) if trials is not None else 0
        # 1. Entwickeln
        scored = []
        for spec in grid:
            if spec.family in EXCLUDED.get(regime, set()):
                continue
            ev = _evaluate(spec, closes, regimes, regime, split, fees, planner=planner)
            note_trial(regime, spec, "sprachmodell" if spec in extra else "raster", ev)
            if ev and ev.train.trades >= MIN_TRAIN_TRADES and not reject(spec, regime):
                scored.append(ev)
        if ranking and ranking.get(regime):
            order = {spec: i for i, spec in enumerate(ranking[regime])}
            scored.sort(key=lambda e: order.get(e.spec, len(order)))  # robust über viele Aktien zuerst
        else:
            scored.sort(key=lambda e: e.train.sharpe, reverse=True)

        # 2. Prüfen
        # Die besten Kandidaten plus alle Ideen des Sprachmodells müssen den Test bestehen
        shortlist = scored[:TOP_K] + [e for e in scored[TOP_K:] if e.spec in extra]
        passing = [e for e in shortlist if e.passes]
        best = next((e for e in passing
                     if robust_ok(robustness(e.spec, closes, regimes, regime, split, fees, planner=planner))), None)

        # 3. Verbessern
        variants_tested = 0
        if best:
            improved = True
            while improved:
                improved = False
                for v in mutate(best.spec):
                    ev = _evaluate(v, closes, regimes, regime, split, fees, planner=planner)
                    variants_tested += 1
                    note_trial(regime, v, "variante", ev)
                    if (ev and ev.passes and not reject(v, regime) and ev.train.trades >= MIN_TRAIN_TRADES
                            and ev.train.sharpe > best.train.sharpe
                            and score(ev.test) > score(best.test)):
                        best, improved = ev, True
                        break

        # 4. Bestehende Strategie neu prüfen
        old = existing.get(regime)
        old_ev = None
        if old:
            old_ev = _evaluate(StrategySpec.of(old), closes, regimes, regime, split, fees, planner=planner)
            note_trial(regime, StrategySpec.of(old), "bestand", old_ev)
            paper, weak = paper_stats.get(regime, {}), reject(StrategySpec.of(old), regime)
            if weak:
                old_ev, note_old = None, f"schlechter als der Markt, {weak}"
            elif paper.get("return_pct", 0.0) <= MAX_PAPER_LOSS_PCT:
                old_ev = None
                note_old = f"Paper-Verlust {paper['return_pct']:.1f} %"
            elif old_ev and not old_ev.passes:
                old_ev = None
                note_old = "besteht den Test nicht mehr"
            else:
                note_old = ""

        if best and old_ev and old_ev.spec == best.spec:
            outcome = RegimeOutcome(regime, best, "behalten", "Weiterhin bester Kandidat")
        elif best and old_ev and score(old_ev.test) >= score(best.test):
            outcome = RegimeOutcome(regime, old_ev, "behalten", "Bestehende Strategie bleibt besser")
        elif best and old:
            outcome = RegimeOutcome(regime, best, "verbessert", f"Ersetzt {StrategySpec.of(old).title()}" + (f": {note_old}" if note_old else ""))
        elif best:
            outcome = RegimeOutcome(regime, best, "neu", "Neu ins Repertoire aufgenommen")
        elif old_ev:
            outcome = RegimeOutcome(regime, old_ev, "behalten", "Kein besserer Kandidat gefunden")
        elif old:
            outcome = RegimeOutcome(regime, None, "verworfen", f"Verworfen: {note_old}")
        else:
            outcome = RegimeOutcome(regime, None, "keine", "Kein Kandidat besteht den Test, Bot bleibt in Cash")
        outcome.candidates_tested, outcome.variants_tested = len(grid), variants_tested
        if outcome.evaluation:
            outcome.robust = robustness(outcome.evaluation.spec, closes, regimes, regime, split, fees, planner=planner)
        report.outcomes.append(outcome)
        if trials is not None:
            chosen = outcome.evaluation.spec if outcome.evaluation else None
            for t in trials[first_trial:]:
                t["chosen"] = chosen is not None and (t["family"], tuple(t["params"])) == (chosen.family, chosen.params)
                t["outcome"] = outcome.action
    return report


def update_repertoire(repertoire: dict, report: SymbolReport) -> dict:
    """Schreibt das Laborergebnis ins Repertoire (JSON-fähiges dict) und führt eine Historie."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    entry = repertoire.setdefault(report.symbol, {})
    history = repertoire.setdefault("_history", [])
    for o in report.outcomes:
        if o.regime not in REGIMES:
            continue
        if o.evaluation is None:
            entry.pop(o.regime, None)
        else:
            prev = entry.get(o.regime, {})
            same = prev.get("family") == o.evaluation.spec.family and tuple(prev.get("params", ())) == o.evaluation.spec.params
            entry[o.regime] = {
                "family": o.evaluation.spec.family,
                "params": list(o.evaluation.spec.params),
                "since": prev.get("since", now) if same else now,
                "generation": prev.get("generation", 0) + (0 if same else 1),
                "train": o.evaluation.train.as_dict(),
                "test": o.evaluation.test.as_dict(),
                "test_buy_hold": o.evaluation.test_bh.as_dict(),
                "robust_windows": o.robust,
                "widerlegt_wenn": falsification(o.evaluation),
            }
        if o.action == "keine":
            continue
        history.append({"time": now, "symbol": report.symbol, "regime": o.regime, "action": o.action, "note": o.note,
                         "strategy": None if o.evaluation is None else o.evaluation.spec.label()})
    del history[:-500]
    return repertoire


__all__ = ["FAMILIES", "research_symbol", "update_repertoire", "mutate"]
