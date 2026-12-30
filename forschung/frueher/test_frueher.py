"""Selbsttest: python test_frueher.py. Baut eine kleine Datei im Format von French und liest sie zurück."""

import json
import tempfile
from datetime import date, timedelta
from pathlib import Path

import bauen

from trbstfa import gegenprobe


def main() -> None:
    namen, tage, tag = [f"B{i:02}" for i in range(49)], [], date(1944, 1, 3)
    while tag < date(2004, 1, 1):
        if tag.weekday() < 5:
            tage.append(tag)
        tag += timedelta(days=1)
    wert = lambda t, nr: "-99.99" if nr == 0 and t.year < 1970 or nr == 1 else f"{(t.toordinal() * 7 + nr * 13) % 5 - 1.9:.2f}"
    block = lambda titel, f: [titel, "," + ",".join(f"{n} " for n in namen), *(f"{t:%Y%m%d}," + ",".join(f(t, nr) for nr in range(49)) for t in tage), ""]
    text = "\n".join(["Kopfzeile", "Missing data are indicated by -99.99 or -999.", "", *block("  Average Value Weighted Returns -- Daily", wert),
                      *block("  Average Equal Weighted Returns -- Daily", lambda t, nr: "9.99")])
    with tempfile.TemporaryDirectory() as ordner:
        quelle, ziel = Path(ordner) / "quelle", Path(ordner) / "ziel"
        quelle.mkdir()
        (quelle / "49_Industry_Portfolios_Daily.csv").write_text(text, encoding="latin-1")
        beginn = bauen.bauen(quelle, ziel)
        assert len(beginn) == 48 and "B01" not in beginn and beginn["B00"] == "1970-01-01"
        assert json.loads((ziel / "ab.json").read_text()) == dict.fromkeys(beginn, "1946-01-01")
        g = gegenprobe.laden(ziel, (), mindestens=gegenprobe.MIN_BRANCHEN)
    teile = {a.symbol: a for a in g.abschnitte()}
    erste = lambda name: teile[name].bars[teile[name].start].time.date()
    assert erste("B02") == date(1946, 1, 1) and teile["B02"].start == bauen.WARMUP and teile["B02"].bars[-1].time.date() == date(2002, 12, 31)
    assert teile["B00"].bars[0].time.date() == date(1970, 1, 1) and teile["B00"].start == bauen.WARMUP
    a, b = teile["B02"].bars[1000:1002]
    assert abs((b.close / a.close - 1) * 100 - float(wert(b.time.date(), 2))) < 1e-9 and b.volume == 0 and b.high == b.close
    print("in Ordnung")


if __name__ == "__main__":
    main()
