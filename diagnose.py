import random, time, json
from collections import Counter, defaultdict
from multiprocessing import Pool
from statistics import fmean
from trbstfa import data, testbetrieb as tb, paper_runner as pr, rules
from trbstfa.regime import REGIMES
from trbstfa.strategies import candidate_grid
from trbstfa.werkstatt import Werkstatt, beleg
SKIP = {"SPY", "SH", "PSQ", "SDS", "DOG", "RWM", "QQQ"}
names = [s for s in dict.fromkeys([*tb.AKTIEN, *pr.DEFAULT_WATCHLIST]) if s not in SKIP]
kurse = {}
for s in names:
    try: kurse[s] = data.fetch_long(s)
    except Exception as e: print(s, type(e).__name__)
print("Start", len(kurse), min(b[0].time for b in kurse.values()).date())
w = Werkstatt(kurse, None)
def job(a):
    spec, regime = a
    try: e, d = w.bewerten(spec, regime), w.bewerten(spec, regime, True)
    except Exception as x: return type(x).__name__
    return regime, len(e.trades), e.p, e.vorsprung, e.netto, len(d.trades), d.p, d.vorsprung, d.netto
if __name__ == "__main__":
    print(w.zeitraum(w.abschnitte())); w.abschnitte(True)
    rng, jobs = random.Random(1), []
    grid = candidate_grid()
    for r in REGIMES:
        for i in range(500):
            while True:
                try: spec = tb.fresh(rng) if i % 2 else tb.sharpen(rng.choice(grid), rng); break
                except rules.RuleError: pass
            jobs.append((spec, r))
    t = time.time()
    with Pool(4) as pool: rows = pool.map(job, jobs, 20)
    print("Sekunden je Regel und Kern", round((time.time() - t) * 4 / len(jobs), 2), Counter(x for x in rows if isinstance(x, str)))
    rows = [x for x in rows if not isinstance(x, str)]
    for r in [*REGIMES, None]:
        m = [x for x in rows if r in (None, x[0])]
        j = [x for x in m if x[1] >= 30 and x[2] is not None]
        g = [x for x in j if x[2] <= .25]
        n = [x for x in j if x[2] > .25]
        def later(xs):
            xs = [x for x in xs if x[5] >= 10]
            return (len(xs), round(fmean(x[7] for x in xs), 2), "p<=.25 danach", round(fmean(x[6] is not None and x[6] <= .25 for x in xs), 2)) if xs else None
        print(r, "Entwürfe", len(m), "beurteilbar", len(j), "bestehen", len(g), "auch netto>0", sum(x[4] > 0 for x in g), "p<=.05", sum(x[2] <= .05 for x in j),
              "| ab 2024 bestandene", later(g), "übrige", later(n))
