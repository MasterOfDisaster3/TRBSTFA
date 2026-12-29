"""Selbsttest ohne echte Kurse: Schwankung allein ist keine Information, eine eingebaute späte Erholung wird gefunden, Käufe von Hand nachgerechnet."""

import math
import random
import sys
from datetime import datetime, timedelta, timezone

import haltedauer as h
from trbstfa import gegenprobe
from trbstfa.models import Bar

LAGE = {"fall": {"links": {"groesse": "veraenderung_pct", "n": 5}, "vergleich": "<", "rechts": -8}}


def markt(seed: int, erholung: float = 0.0, aktien: int = 60, tage: int = 2400) -> dict:
    """Aktien mit verschiedenem Marktrisiko in einem steigenden Markt: Wer viel fällt, schwankt viel und steigt danach auch ohne jeden Grund mehr.
    erholung: zusätzlicher Anstieg je Tag, 5 bis 45 Tage nach einem starken Fall."""
    r, start = random.Random(seed), datetime(2004, 1, 1, 21, tzinfo=timezone.utc)
    zeiten, m, out = [start + timedelta(days=i * 7 // 5) for i in range(tage)], [r.gauss(0.0008, 0.011) for _ in range(tage)], {}
    for i in range(aktien):
        beta, eigen, c, schluss, bars, bis, ab = r.uniform(0.4, 2.2), 0.0, 100.0, [], [], -1, 0
        eigen = 0.008 * beta
        for t in range(tage):
            if t > 6 and t > bis and schluss[-1] / schluss[-6] - 1 < -0.08:
                ab, bis = t + 5, t + 45
            o, c = c, c * math.exp(beta * m[t] + r.gauss(0, eigen) + (erholung if ab <= t <= bis else 0.0))
            bars.append(Bar(zeiten[t], o, max(o, c) * 1.004, min(o, c) * 0.996, c, 1e6))
            schluss.append(c)
        out[f"S{i}"] = bars
    return out


def teile(kurse):
    return gegenprobe.Gegenprobe(kurse, None, h.MAX_STOP).abschnitte()


def von_hand():
    a = teile(markt(1, aktien=2))[0]
    netto, tag = h.kauf(a, 500, (20, None, None))
    assert tag == 521 and abs(netto - ((a.closes[521] * (1 - a.reibung)) / (a.closes[501] * (1 + a.reibung)) - 1) * 100) < 1e-9
    for t in range(300, 900):
        netto, tag = h.kauf(a, t, (60, 8, 16))
        erste = next((d for d in range(t + 2, t + 62) if a.bars[d].low <= a.closes[t + 1] * 0.92 or a.bars[d].high >= a.closes[t + 1] * 1.16), t + 61)
        assert tag == erste
    s = h.schwankung(a.closes)
    r = [y / x - 1 for x, y in zip(a.closes[640:700], a.closes[641:701])]
    assert abs(s[700] - math.sqrt(sum((x - sum(r) / 60) ** 2 for x in r) / 60)) < 1e-9


if __name__ == "__main__":
    von_hand()
    schein, ps = [], []
    for seed in range(int(sys.argv[1]) if len(sys.argv) > 1 else 12):
        e = h.rechnen(teile(markt(seed)), LAGE, proben=1)["lagen"]["fall"]
        m = e["ausstiege"]["60 Tage"]
        ps += [e["ausstiege"][s]["aehnlich_p"] for s in h.OHNE_STOP]
        schein.append((m["markt_pct"], m["aehnlich_pct"]))
    n = len(schein)
    print("ohne Erholung, 60 Tage: gegen den Markt", round(sum(x for x, _ in schein) / n, 2), "gegen ähnliche", round(sum(x for _, x in schein) / n, 2),
          "p unter 0,05:", sum(p <= 0.05 for p in ps), "von", len(ps))
    assert abs(sum(x for _, x in schein) / n) < 0.6 and sum(p <= 0.05 for p in ps) <= max(3, 0.2 * len(ps))
    e = h.rechnen(teile(markt(99, erholung=0.002)), LAGE, proben=2)
    r = e["lagen"]["fall"]
    print("mit Erholung:", {s: (m["aehnlich_pct"], m["aehnlich_p"]) for s, m in r["ausstiege"].items()}, "Kontrolle", e["kontrolle_unter_5_pct"])
    assert r["information_belegt"] == list(h.OHNE_STOP)
