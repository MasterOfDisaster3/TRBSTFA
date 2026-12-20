"""Backtest-Studie: testet alle Strategie-Kandidaten über viele Aktien und Marktlagen und
wertet aus, was sich verallgemeinern lässt. Ziel ist Lernen, nicht ein einzelner Gewinner.

Fragen, die der Bericht beantwortet:
1. Welche Strategiefamilien funktionieren in welcher Marktlage über viele Aktien hinweg?
2. Wie oft hält ein Trainingssieger im ungesehenen Testzeitraum (Overfitting-Quote)?
3. Sagt gutes Abschneiden im Training gutes Abschneiden im Test voraus (Rangkorrelation)?
4. Wie viel kosten Gebühren und Slippage die Strategien?
5. Welche einzelnen Parameter-Sätze sind über viele Aktien robust?
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from statistics import mean, median

from .backtest import run
from .fees import FeeModel
from .regime import REGIMES, classify
from .strategies import candidate_grid

WARMUP = 220

STUDY_UNIVERSE = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AVGO", "ORCL", "ADBE",
    "JPM", "BAC", "GS", "V", "XOM", "CVX", "KO", "PEP", "PG", "WMT",
    "JNJ", "UNH", "PFE", "HD", "MCD", "CAT", "BA", "DIS",
    "SPY", "QQQ", "IWM", "GLD", "TLT",
]


def _rank(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    for r, i in enumerate(order):
        ranks[i] = float(r)
    return ranks


def _spearman(a: list[float], b: list[float]) -> float:
    if len(a) < 3:
        return 0.0
    ra, rb = _rank(a), _rank(b)
    ma, mb = mean(ra), mean(rb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = sum((x - ma) ** 2 for x in ra) ** 0.5
    vb = sum((y - mb) ** 2 for y in rb) ** 0.5
    return 0.0 if va == 0 or vb == 0 else cov / (va * vb)


def run_study(data: dict[str, list[float]], fees: FeeModel | None = None, train_share: float = 0.7) -> str:
    fees = fees or FeeModel()
    free = FeeModel(spread_bps=0, slippage_bps=0, tiered_per_share=0, tiered_min=0)
    grid = candidate_grid()

    fam_reg = defaultdict(list)       # (Familie, Lage) -> [(test_net, test_sharpe - bh_sharpe, trades)]
    spec_wins = defaultdict(list)     # Strategie -> [True/False schlägt K&H im Test] über (Aktie, Lage)
    overfit = defaultdict(lambda: [0, 0])  # Lage -> [Trainingssieger bestehen, gesamt]
    correl = defaultdict(list)        # Lage -> Rangkorrelationen
    fee_drag = []                     # Rendite ohne Kosten - mit Kosten bei Trainingssiegern
    ungated = defaultdict(list)       # Familie -> Testrendite minus K&H ohne Marktlagen-Filter
    skipped = []

    for symbol, closes in data.items():
        if len(closes) < WARMUP + 300:
            skipped.append(symbol)
            continue
        regimes = classify(closes)
        split = WARMUP + int((len(closes) - WARMUP) * train_share)
        signals = {spec: spec.build()(closes) for spec in grid}
        bh_full = run(closes, [1] * len(closes), split, len(closes), fees)
        for spec, sig in signals.items():
            res = run(closes, sig, split, len(closes), fees)
            ungated[spec.family].append(res.net_return_pct - bh_full.net_return_pct)

        for regime in REGIMES:
            bh_pos = [1 if r == regime else 0 for r in regimes]
            bh_test = run(closes, bh_pos, split, len(closes), fees)
            rows = []
            for spec, sig in signals.items():
                pos = [s if r == regime else 0 for s, r in zip(sig, regimes)]
                train = run(closes, pos, WARMUP, split, fees)
                if train.trades < 3:
                    continue
                test = run(closes, pos, split, len(closes), fees)
                beats = test.net_return_pct > 0 and test.sharpe >= bh_test.sharpe + 0.05 and test.trades > 0
                fam_reg[(spec.family, regime)].append((test.net_return_pct, test.sharpe - bh_test.sharpe, test.trades))
                spec_wins[spec.label()].append(beats)
                rows.append((spec, pos, train, test, beats))
            if len(rows) >= 3:
                correl[regime].append(_spearman([r[2].sharpe for r in rows], [r[3].sharpe for r in rows]))
                best = max(rows, key=lambda r: r[2].sharpe)
                overfit[regime][1] += 1
                overfit[regime][0] += best[4]
                gross = run(closes, best[1], split, len(closes), free)
                fee_drag.append(gross.net_return_pct - best[3].net_return_pct)

    out = [f"# Backtest-Studie {datetime.now(timezone.utc):%Y-%m-%d}", "",
           f"{len(data) - len(skipped)} Werte, {len(grid)} Strategie-Kandidaten, 4 Marktlagen, "
           f"Training 70 % / Test 30 % der Historie, netto nach Gebühren, Spread und Slippage.", ""]
    if skipped:
        out.append(f"Übersprungen (zu wenig Daten): {', '.join(skipped)}\n")

    out += ["## 1. Strategiefamilien je Marktlage (Testzeitraum)", "",
            "Anteil = wie oft die Familie netto im Plus war; Vorsprung = Sharpe der Strategie minus Kaufen-und-Halten.", "",
            "| Familie | Marktlage | Fälle | Anteil im Plus | Median Testrendite % | Median Sharpe-Vorsprung | Ø Trades |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    for (fam, reg), rows in sorted(fam_reg.items(), key=lambda kv: (kv[0][1], -median(r[1] for r in kv[1]))):
        out.append(f"| {fam} | {reg} | {len(rows)} | {sum(r[0] > 0 for r in rows) / len(rows) * 100:.0f} % | "
                   f"{median(r[0] for r in rows):+.2f} | {median(r[1] for r in rows):+.2f} | {mean(r[2] for r in rows):.1f} |")

    out += ["", "## 2. Overfitting: Hält der Trainingssieger im Test?", "",
            "| Marktlage | Trainingssieger bestehen Test | Rangkorrelation Training→Test (Median) |", "| --- | --- | --- |"]
    for reg in REGIMES:
        ok, total = overfit[reg]
        corr = median(correl[reg]) if correl[reg] else 0.0
        out.append(f"| {reg} | {ok} von {total} ({ok / total * 100 if total else 0:.0f} %) | {corr:+.2f} |")
    out += ["", "Rangkorrelation nahe 0 heißt: Training sagt wenig über den Test aus. Dann ist die Auswahl eher Zufall.", ""]

    out += ["## 3. Kosten", ""]
    if fee_drag:
        out.append(f"Gebühren, Spread und Slippage kosten die Trainingssieger im Testzeitraum im Median "
                   f"{median(fee_drag):.2f} Prozentpunkte Rendite (Durchschnitt {mean(fee_drag):.2f}).")
    out += ["", "## 4. Ohne Marktlagen-Filter: Familie gegen Kaufen-und-Halten (Testzeitraum)", "",
            "| Familie | Fälle | Anteil besser als K&H | Median Differenz %-Punkte |", "| --- | --- | --- | --- |"]
    for fam, diffs in sorted(ungated.items(), key=lambda kv: -median(kv[1])):
        out.append(f"| {fam} | {len(diffs)} | {sum(d > 0 for d in diffs) / len(diffs) * 100:.0f} % | {median(diffs):+.2f} |")

    robust = sorted(((sum(v) / len(v), len(v), k) for k, v in spec_wins.items() if len(v) >= 10), reverse=True)[:15]
    out += ["", "## 5. Robusteste Parameter-Sätze (über alle Aktien und Marktlagen)", "",
            "| Strategie | Fälle | schlägt K&H im Test |", "| --- | --- | --- |"]
    for share, n, label in robust:
        out.append(f"| {label} | {n} | {share * 100:.0f} % |")
    out.append("")
    return "\n".join(out)
