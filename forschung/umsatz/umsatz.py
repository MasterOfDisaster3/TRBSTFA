"""Erholen sich Aktien nach einem Ausverkauf mit hohem Umsatz? Eine Lage, einmal gerechnet auf Aktien, an denen sie noch niemand gemessen hat.

    python umsatz.py QUELLE GEGENPROBE [ERGEBNIS.json]

Der Prüfplan steht in README.md und gilt vor dem ersten Lauf. Gerechnet wird mit ../haltedauer.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "haltedauer"))
import haltedauer as h  # noqa: E402

MARKTLAGE = "volatil"
AUSSTIEGE = {"ohne_stop": ("5 Tage", "10 Tage", "20 Tage"), "mit_stop": ("wie der Bot", "10 Tage mit Stop", "20 Tage mit Stop")}


def lage(vergleich: str) -> dict:
    return {"alle": [{"links": {"groesse": "rsi", "n": 2}, "vergleich": "<", "rechts": 10},
                     {"links": {"groesse": "volumen_verhaeltnis", "n": 20}, "vergleich": vergleich, "rechts": 1.5}]}


def rechnen(teile, name: str, vergleich: str, proben: int = 5) -> dict:
    return h.rechnen(teile, {name: lage(vergleich)}, proben, MARKTLAGE, **AUSSTIEGE)


def main() -> None:
    neu, alt = h.aktien(*(Path(x).expanduser() for x in sys.argv[1:3]))
    h.zeigen({"entscheidend": rechnen(neu.abschnitte(), "hoher Umsatz", ">"), "zur Ansicht": rechnen(neu.abschnitte(), "ohne hohen Umsatz", "<="),
              "zum Vergleich, die 200": rechnen(alt.abschnitte(), "hoher Umsatz", ">")}, sys.argv[3:])


if __name__ == "__main__":
    main()
