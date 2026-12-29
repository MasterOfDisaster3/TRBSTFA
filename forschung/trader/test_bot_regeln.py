"""python -m pytest forschung/trader"""
import json
import random
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
from trbstfa import rules  # noqa: E402
from trbstfa.models import Bar  # noqa: E402

REGELN = json.loads((HERE / "bot_regeln.json").read_text(encoding="utf-8"))


def kerzen(seed: int, n: int = 2500) -> list[Bar]:
    rng, kurs, drift, out = random.Random(seed), 50.0, 0.0, []
    for i in range(n):
        if rng.random() < 1 / 150:
            drift = rng.choice((-0.001, 0.0, 0.002))
        auf, kurs = kurs, kurs * (1 + drift + rng.gauss(0, 0.015))
        out.append(Bar(datetime(2015, 1, 1, tzinfo=timezone.utc) + timedelta(days=i), auf, max(auf, kurs) * 1.004, min(auf, kurs) * 0.996, kurs, 1e6 * rng.lognormvariate(0, 0.5)))
    return out


class BotRegeln(unittest.TestCase):
    def test_gueltig_und_handeln(self):
        aktien = [kerzen(s) for s in range(8)]
        for r in REGELN:
            regel = rules.validate({"name": r["name"][:60], **r["regel"]})
            kaeufe = 0
            for bars in aktien:
                s = rules.signal(regel, bars)
                kaeufe += sum(b and not a for a, b in zip(s, s[1:]))
            self.assertFalse(rules.braucht_markt(regel), r["name"])  # den Gesamtmarkt sieht der Bot beim Handeln nicht
            self.assertGreater(kaeufe, 5, r["name"])


if __name__ == "__main__":
    unittest.main()
