from datetime import datetime, timezone
from trbstfa import data, testbetrieb as tb, paper_runner as pr
from trbstfa.spruenge import _smooth, check, too_early
from trbstfa.strategies import *
from trbstfa.werkstatt import *
names = list(dict.fromkeys([*tb.AKTIEN, *pr.DEFAULT_WATCHLIST, "SMCI","AMD","COIN","MSTR","PLTR","INTC","MMM","SNDK","WDC","HON","CMCSA","DD","NOW","ORLY","IBKR","LRCX"]))
print("Start", len(names))
smooth = days = hits = 0; waits = []
for s in names:
    try: bars = data.fetch_bars(s)
    except Exception as e: print(s, type(e).__name__); continue
    recent = [b for b in bars if b.time.year >= 2024]
    good = [sum(map(_smooth, (b.open, b.high, b.low, b.close))) >= 3 for b in recent]
    smooth += sum(good); days += len(good)
    if sum(good) / len(good) < .99:
        k = max(i for i, g in enumerate(good) if not g); print(s, "krumm", len(good) - sum(good), "von", len(good), "zuletzt", recent[k].time.date())
    off = len(bars) - len(recent)
    for i in range(max(off, 30), len(bars)):
        cut = bars[i - 25:i + 1]
        today = cut[-1].time.date().isoformat()
        if too_early(cut): hits += 1; print(s, today, "zu früh erkannt", round(cut[-1].close / cut[-2].close - 1, 3))
        v, f = check(cut, cut[-1].close, cut[-2].close, cut[-2].time.date().isoformat(), None, today)
        if v != "echt": waits.append((s, today, v, f, round(cut[-1].close / cut[-2].close - 1, 3)))
print("glatt", smooth, "von", days, "zu früh", hits); print("angehalten", waits)
