"""Selbsttest: python test_pruefen.py. Zufall fällt durch, ein eingebauter Effekt besteht, die Regel trägt den Wortlaut der KI."""

import random
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

import pruefen


def datei(seed: int, effekt: float) -> str:
    """Branchen, die im einen Halbjahr stark laufen, dann ein ganzes pausieren und dabei ab dem fünften Monat, mit effekt, noch einmal etwas vorn liegen."""
    r, tage, tag = random.Random(seed), [], date(2001, 1, 2)
    while tag < date(2024, 7, 1):
        if tag.weekday() < 5 and tag.day != 25:  # rund 252 Börsentage im Jahr
            tage.append(tag)
        tag += timedelta(days=1)
    phase, spalten = 126, []
    for _ in range(49):
        versatz, reihe = r.randrange(phase * 4), []
        for t in range(len(tage)):
            stelle = (t + versatz) % (phase * 4)
            reihe.append((0.17 if stelle < phase else -0.17 if stelle >= phase * 3 else effekt if phase + 90 <= stelle < phase * 2 + 20 else 0) + r.gauss(0, 0.25))
        spalten.append(reihe)
    markt = [r.gauss(0.03, 0.9) for _ in tage]
    kopf = ["", "  Average Value Weighted Returns -- Daily", "," + ",".join(f"B{i:02}" for i in range(49))]
    return "\n".join([*kopf, *(f"{d:%Y%m%d}," + ",".join(f"{markt[t] + s[t]:.4f}" for s in spalten) for t, d in enumerate(tage)), ""])


def main() -> None:
    kreuz = lambda vor, von, bis: {"links": {"groesse": "gegen_markt_pct", "n": 126, "vor": vor}, "vergleich": von, "rechts": bis}
    assert pruefen.REGEL == {"alle": [kreuz(126, ">", 15), kreuz(0, ">=", -5), kreuz(0, "<=", 5)]}
    assert pruefen.KONTROLLEN["Pause ohne starken Lauf"] == {"alle": [kreuz(126, ">=", -5), kreuz(126, "<=", 5), kreuz(0, ">=", -5), kreuz(0, "<=", 5)]}
    assert pruefen.KONTROLLEN["starker Lauf erst jetzt"] == {"alle": [kreuz(0, ">", 15), kreuz(126, ">=", -5), kreuz(126, "<=", 5)]}
    for effekt, soll in ((0.05, True), (0.0, False)):
        with tempfile.TemporaryDirectory() as ordner:
            quelle = Path(ordner) / "49_Industry_test.csv"
            quelle.write_text(datei(int(sys.argv[1]) if len(sys.argv) > 1 else 1, effekt), encoding="latin-1")
            e = pruefen.rechnen(quelle, *pruefen.ZEITEN["2003 bis 2023"])
        haupt = next(z for z in e["danach"] if z["tage"] == pruefen.TAGE)
        print(effekt, e["zeitraum"], e["erstes_quartal"], e["letztes_quartal"], haupt, pruefen.urteil(e))
        assert (2003, 0) <= e["erstes_quartal"] and e["letztes_quartal"] <= (2023, 3)
        assert pruefen.urteil(e)["bestätigt"] == soll
    print("in Ordnung")


if __name__ == "__main__":
    main()
