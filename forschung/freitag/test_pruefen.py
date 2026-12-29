"""Selbsttest: python test_pruefen.py [STARTWERT]. Zufall fällt durch, eine Erholung nach jedem Verlust auch, eine nur nach dem Freitag besteht."""

import json
import random
import sys
from datetime import date, datetime, timedelta, timezone

import pruefen

from trbstfa.models import Bar

REGEL = json.loads("""{"einstieg":{"alle":[{"links":{"groesse":"wochentag"},"vergleich":">=","rechts":5},{"links":{"groesse":"veraenderung_pct","n":1},"vergleich":"<","rechts":-3}]},
 "ausstieg":{"links":{"groesse":"wochentag"},"vergleich":"<","rechts":5}}""")  # Wortlaut der KI


def welt(seed: int, effekt: float, tage_mit_effekt: tuple[int, ...], firmen: int = 60) -> pruefen.basis.Neu:
    """Nach einem Tagesverlust über 3 % an einem der Wochentage steigt die Aktie ab dem übernächsten Tag in fünf Tagen zusätzlich um effekt."""
    r, tage, tag = random.Random(seed), [], date(2003, 1, 2)
    while tag < date(2024, 1, 1):
        if tag.weekday() < 5 and (tag.month, tag.day) not in ((12, 25), (1, 1)):
            tage.append(tag)
        tag += timedelta(days=1)
    markt, kurse, offen = [r.gauss(0.0003, 0.008) for _ in tage], {}, {}
    for i in range(firmen):
        schub, c, bars = [0.0] * (len(tage) + 10), 50.0, []
        for t, d in enumerate(tage):
            o, c = c, c * (1 + markt[t] + r.gauss(0, 0.014) + schub[t])
            if c / o - 1 < -0.03 and d.isoweekday() in tage_mit_effekt:
                for k in range(t + 2, t + 7):
                    schub[k] += effekt / 5
            bars.append(Bar(datetime(d.year, d.month, d.day, 21, tzinfo=timezone.utc), o, max(o, c) * 1.004, min(o, c) * 0.996, c, 1e6))
        kurse[f"F{i:02}"], offen[f"F{i:02}"] = bars, set(tage[60:])
    return pruefen.basis.Neu(kurse, offen, {})


def main() -> None:
    assert pruefen.REGEL == {"name": pruefen.NAME, **REGEL}
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    for name, effekt, wann, soll in (("nur Freitag", 0.02, (5,), True), ("jeder Tag", 0.02, (1, 2, 3, 4, 5), False), ("Zufall", 0.0, (), False)):
        e = pruefen.rechnen(welt(seed, effekt, wann))
        zeile = {teil: next(z for z in e[pruefen.NAME][teil] if z["tage"] == pruefen.HALTEDAUER) for teil in ("danach", "gegen_kontrolle")}
        print(name, zeile, e["Handelsregel"], pruefen.urteil(e))
        assert pruefen.urteil(e)["bestätigt"] == soll
        assert e[pruefen.NAME]["erstes_jahr"] >= 2003 and e[pruefen.NAME]["letztes_jahr"] <= 2023
    print("in Ordnung")


if __name__ == "__main__":
    main()
