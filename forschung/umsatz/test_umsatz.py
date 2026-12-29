"""Selbsttest ohne echte Kurse: Zufall bleibt Zufall, eine eingebaute Erholung nach hohem Umsatz wird gefunden und ist dort am größten."""

import math
import random
import sys
from datetime import datetime, timedelta, timezone

import umsatz as u
from trbstfa import gegenprobe
from trbstfa.models import Bar


def markt(seed: int, erholung: float = 0.0, aktien: int = 60, tage: int = 2400) -> dict:
    """Aktien mit unruhigen Phasen. Große Bewegungen haben oft hohen Umsatz. erholung: zusätzlicher Anstieg je Tag, zwei bis zwölf Tage nach einem
    Kursverlust mit hohem Umsatz in einer unruhigen Phase."""
    r, start = random.Random(seed), datetime(2004, 1, 1, 21, tzinfo=timezone.utc)
    zeiten, m, out = [start + timedelta(days=i * 7 // 5) for i in range(tage)], [r.gauss(0.0004, 0.01) for _ in range(tage)], {}
    for i in range(aktien):
        beta, c, bars, bis, ab, unruhe = r.uniform(0.5, 1.8), 100.0, [], -1, 0, 0
        for t in range(tage):
            unruhe = r.randint(20, 40) if not unruhe and r.random() < 0.004 else max(unruhe - 1, 0)
            eigen = 0.011 * beta * (3 if unruhe else 1)
            schritt = beta * m[t] + r.gauss(0, eigen)
            viel = r.random() < (0.5 if abs(schritt) > 1.5 * eigen else 0.1)
            o, c = c, c * math.exp(schritt + (erholung if ab <= t <= bis else 0.0))
            bars.append(Bar(zeiten[t], o, max(o, c) * 1.004, min(o, c) * 0.996, c, 1e6 * r.uniform(0.8, 1.2) * (2.5 if viel else 1)))
            if unruhe and viel and schritt < -eigen and t > bis:
                ab, bis = t + 2, t + 12
        out[f"S{i}"] = bars
    return out


def teile(kurse):
    return gegenprobe.Gegenprobe(kurse, None, u.h.MAX_STOP).abschnitte()


if __name__ == "__main__":
    ps, mittel = [], []
    for seed in range(int(sys.argv[1]) if len(sys.argv) > 1 else 12):
        m = u.rechnen(teile(markt(seed)), "x", ">", proben=0)["lagen"]["x"]["ausstiege"]
        ps += [(m[s]["aehnlich_p"], m[s]["markt_p"]) for s in u.AUSSTIEGE["ohne_stop"]]
        mittel.append((m["10 Tage"]["aehnlich_pct"], m["10 Tage"]["markt_pct"]))
    unter = [sum(p[k] is not None and p[k] <= 0.05 for p in ps) for k in (0, 1)]
    print("Zufall, 10 Tage:", [round(sum(x[k] for x in mittel) / len(mittel), 2) for k in (0, 1)], "p unter 0,05 (ähnliche, Markt):", unter, "von", len(ps))
    assert max(unter) <= max(3, 0.2 * len(ps))
    kurse = teile(markt(99, erholung=0.01))
    hoch, sonst = (u.rechnen(kurse, "x", v, proben=2) for v in (">", "<="))
    for name, e in (("hoher Umsatz", hoch), ("ohne", sonst)):
        r = e["lagen"]["x"]
        print(name, r["signale"], {s: (m.get("aehnlich_pct"), m.get("aehnlich_p"), m.get("markt_pct"), m.get("markt_p")) for s, m in r["ausstiege"].items()},
              "Kontrolle", e["kontrolle_unter_5_pct"])
    assert {"5 Tage", "10 Tage"} <= set(hoch["lagen"]["x"]["information_belegt"]) and hoch["schwelle"] == u.h.w.SIGNIFIKANT / 3
    # Ganz ohne ist die andere Gruppe nie: Der Kurs ist oft noch tief, wenn der hohe Umsatz erst ein paar Tage her ist.
    assert hoch["lagen"]["x"]["ausstiege"]["10 Tage"]["aehnlich_pct"] > 1.3 * sonst["lagen"]["x"]["ausstiege"]["10 Tage"]["aehnlich_pct"]
