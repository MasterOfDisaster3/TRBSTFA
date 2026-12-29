"""Selbsttest: python test_pruefen.py [STARTWERT]. Zufall fällt durch, ein eingebauter Effekt besteht, kleine Firmen und der Tag selbst zählen nicht."""

import json
import random
import sys
from datetime import date, datetime, timedelta, timezone

import pruefen

from trbstfa.models import Bar

BEDINGUNGEN = json.loads("""{
 "Sturz ohne Meldung": [{"alle":[{"links":{"groesse":"gegen_markt_pct","n":1},"vergleich":"<=","rechts":-5},{"links":{"groesse":"tage_seit_meldung"},"vergleich":">","rechts":3},
   {"links":{"groesse":"tage_seit_bericht"},"vergleich":">","rechts":3}]},
  {"alle":[{"links":{"groesse":"gegen_markt_pct","n":1},"vergleich":"<=","rechts":-5},{"links":{"groesse":"tage_seit_meldung"},"vergleich":"<=","rechts":1}]}],
 "Rücksetzer nach guten Zahlen": [{"alle":[{"links":{"groesse":"tage_seit_bericht"},"vergleich":"=","rechts":10},{"links":{"groesse":"gegen_markt_pct","n":2,"vor":9},"vergleich":">=","rechts":4},
   {"links":{"groesse":"gegen_markt_pct","n":9},"vergleich":"<=","rechts":-3}]},
  {"alle":[{"links":{"groesse":"tage_seit_bericht"},"vergleich":"=","rechts":10},{"links":{"groesse":"gegen_markt_pct","n":2,"vor":9},"vergleich":"<=","rechts":0},
   {"links":{"groesse":"gegen_markt_pct","n":9},"vergleich":"<=","rechts":-3}]}],
 "Sturz ohne Meldung bei ruhigem Markt (Nebenrechnung)": [{"alle":[{"links":{"groesse":"gegen_markt_pct","n":1},"vergleich":"<=","rechts":-5},
   {"links":{"groesse":"tage_seit_meldung"},"vergleich":">","rechts":3},{"links":{"groesse":"tage_seit_bericht"},"vergleich":">","rechts":3},
   {"links":{"groesse":"markt_veraenderung_pct","n":1},"vergleich":">","rechts":-1.5},{"links":{"groesse":"markt_veraenderung_pct","n":20},"vergleich":">","rechts":-5}]},
  {"alle":[{"links":{"groesse":"gegen_markt_pct","n":1},"vergleich":"<=","rechts":-5},{"links":{"groesse":"tage_seit_meldung"},"vergleich":"<=","rechts":1},
   {"links":{"groesse":"markt_veraenderung_pct","n":1},"vergleich":">","rechts":-1.5},{"links":{"groesse":"markt_veraenderung_pct","n":20},"vergleich":">","rechts":-5}]}]}""")


def welt(seed: int, effekt: float, firmen: int = 70) -> pruefen.Neu:
    """Firmen mit Stürzen, die Hälfte davon am Tag einer Meldung. Ohne Meldung erholen sie sich in fünf Tagen um effekt. Drei Firmen sind zu klein."""
    r, tage, tag = random.Random(seed), [], date(2003, 1, 2)
    while tag < date(2024, 1, 1):
        if tag.weekday() < 5 and tag.day != 25:
            tage.append(tag)
        tag += timedelta(days=1)
    markt = [r.gauss(0.0003, 0.01) for _ in tage]
    kurse, offen, meldungen = {}, {}, {}
    for i in range(firmen):
        stuerze = {t: r.random() < 0.5 for t in range(300, len(tage) - 10) if r.random() < 1 / 97}  # unregelmäßig, sonst wäre jede Woche danach sturzfrei
        berichte = [d for t, d in enumerate(tage) if t % 63 == i % 63 and not any(t - 4 <= s <= t + 4 for s in stuerze)]
        schub, c, bars = {}, 50.0, []
        for t, d in enumerate(tage):
            if t in stuerze:
                schub[t] = -0.09
                if not stuerze[t]:
                    schub |= dict.fromkeys(range(t + 2, t + 7), effekt / 5)
            o, c = c, c * (1 + markt[t] + r.gauss(0, 0.012) + schub.get(t, 0))
            bars.append(Bar(datetime(d.year, d.month, d.day, 21, tzinfo=timezone.utc), o, max(o, c), min(o, c), c, 1e6))
        s, dollar = f"F{i:02}", 1e6 if i < 3 else 5e7
        kurse[s], offen[s] = bars, pruefen.genug_umsatz(tage, [dollar] * len(tage))
        meldungen[s] = {"bericht": berichte, "meldung": sorted({*berichte, *(tage[t] for t, neu in stuerze.items() if neu)}), "vorstand": []}
    return pruefen.Neu({s: k for s, k in kurse.items() if offen[s]}, offen, meldungen)


def main() -> None:
    assert {k: list(x[1:]) for k, x in pruefen.LAGEN.items()} == BEDINGUNGEN and [x[0] for x in pruefen.LAGEN.values()] == [5, 20, 5]
    tage = [date(2020, 1, 1) + timedelta(i) for i in range(130)]
    assert pruefen.genug_umsatz(tage, [2e7] * 130) == set(tage[60:])
    assert pruefen.genug_umsatz(tage, [1e6] * 60 + [1.5e7] * 70) == set(tage[91:])  # 31 von 60 Tagen, der Tag selbst zählt nicht mit
    seed, haupt = int(sys.argv[1]) if len(sys.argv) > 1 else 1, {k: pruefen.LAGEN[k] for k in list(pruefen.LAGEN)[:1]}
    for effekt, soll in ((0.02, True), (0.0, False)):
        g = welt(seed, effekt)
        e = pruefen.rechnen(g, haupt)
        sturz = e["Sturz ohne Meldung"]
        zeile = lambda teil: next(z for z in sturz[teil] if z["tage"] == 5)
        print(effekt, e["firmen"], zeile("danach"), zeile("gegen_kontrolle"), sturz["ab 2014"], pruefen.urteil(sturz))
        assert e["firmen"] == 67 and sturz["erstes_jahr"] >= 2004 and sturz["letztes_jahr"] <= 2023
        assert pruefen.urteil(sturz) == {"bestätigt": soll, "einen Handelstest wert": soll}
        assert abs(zeile("danach")["vorsprung_pct"] - effekt * 100) < 0.4
    print("in Ordnung")


if __name__ == "__main__":
    main()
