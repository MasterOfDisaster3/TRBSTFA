"""Wie lange dauert es von der Veröffentlichung einer Meldung bis zur Entscheidung des Bots?

python latenz.py ORDNER    # Ordner mit news-JJJJ-MM.jsonl, liest nur und gibt nur Zahlen aus

Veröffentlicht: Zeitstempel im Nachrichten-Feed. Entschieden: Zeitstempel der Mitschrift, geschrieben direkt nach der Entscheidung.
Meldungen, die beim Eintreffen älter als ein Tag waren, zählen nicht: Der Feed liefert auch Altes nach.
"""

import json
import sys
from datetime import datetime
from pathlib import Path


def delays(folder: Path):
    out = {"firma genannt": [], "alle": []}
    for path in sorted(folder.glob("news-*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            decided = datetime.fromisoformat(row["time"])
            for item in row["items"]:
                if not item.get("time"):
                    continue
                s = (decided - datetime.fromisoformat(item["time"])).total_seconds()
                if 0 <= s <= 86_400:
                    out["alle"].append(s)
                    if item.get("relevant"):
                        out["firma genannt"].append(s)
    return out


def main(folder: Path) -> None:
    for name, values in delays(folder).items():
        v = sorted(values)
        if not v:
            print(f"{name}: keine Daten")
            continue
        at = lambda q: v[min(int(q * len(v)), len(v) - 1)] / 60
        share = lambda m: sum(x <= m * 60 for x in v) / len(v)
        print(f"{name}: n={len(v)}, schnellste 10 % {at(.1):.1f} min, Median {at(.5):.1f} min, langsamste 10 % ab {at(.9):.1f} min, "
              f"bis 5 min {share(5):.0%}, bis 15 min {share(15):.0%}, bis 60 min {share(60):.0%}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
