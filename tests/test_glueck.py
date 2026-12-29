"""Glücksgrenze: gemessen an den Jahren vor 2024, gemerkt, und ohne Kurse kein Urteil."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_lab import synthetic

from trbstfa import glueck, werkstatt
from trbstfa.paper_runner import run_lab
from trbstfa.paths import data_dir
from trbstfa.strategies import candidate_grid

NAMES = tuple("ABCDEFGH")


class LuckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = Path(self.tmp.name) / "state"
        self.data = {s: synthetic(1300, i) for i, s in enumerate(NAMES)}
        patch = mock.patch.object(glueck, "AKTIEN", NAMES)
        patch.start()
        self.addCleanup(patch.stop)

    def test_same_number_as_the_workshop_and_remembered(self):
        g = glueck.Glueck(self.state, self.data.__getitem__, 0.08)
        shop, seen = werkstatt.Werkstatt(self.data, 0.08), 0
        for spec in candidate_grid()[::9]:
            e, p = shop.bewerten(spec, "aufwaerts"), g.p(spec, "aufwaerts")
            if p is None:
                self.assertTrue(e.p is None or len(e.trades) < werkstatt.MIN_TRADES)
                continue
            seen += 1
            self.assertAlmostEqual(p, e.p, 2)
            self.assertEqual(g.grund(spec, "aufwaerts") is None, p <= 0.25)
        self.assertGreater(seen, 0)
        g.sichern()
        again = glueck.Glueck(self.state, mock.Mock(side_effect=OSError), 0.08)
        self.assertEqual(again.zahlen, g.zahlen)
        self.assertEqual(glueck.Glueck(self.state, None, 0.05).zahlen, {})  # andere Stops, andere Zahl

    def test_without_old_prices_no_verdict(self):
        g = glueck.Glueck(self.state, mock.Mock(side_effect=OSError), 0.08)
        spec = candidate_grid()[0]
        self.assertEqual((g.bereit(), g.p(spec, "volatil"), g.grund(spec, "volatil")), (False, None, None))
        g.sichern()
        self.assertFalse(g.datei.exists())

    def test_lab_takes_nothing_beyond_the_limit(self):
        data = {**self.data, "SPY": synthetic(1300, 9)}
        old = next(s for s in candidate_grid() if glueck.Glueck(self.state, self.data.__getitem__, 0.08).grund(s, "aufwaerts"))
        self.state.mkdir(exist_ok=True)
        (self.state / "repertoire.json").write_text(json.dumps({"FREMD": {"aufwaerts": {"family": old.family, "params": list(old.params)}}}))
        run_lab(self.state, list(data), fetch=data.__getitem__)
        zahlen = json.loads((data_dir(self.state) / "glueck.json").read_text())["zahlen"]
        self.assertTrue(zahlen)
        book = json.loads((self.state / "lernbuch.json").read_text())
        self.assertTrue(all(e["zufall_p"] <= 0.25 for e in book["versuche"].values()))
        rep = json.loads((self.state / "repertoire.json").read_text())
        self.assertEqual(rep["FREMD"], {})  # auch bei Aktien, die gerade nicht überwacht werden
        for symbol, entries in rep.items():
            for regime, e in entries.items() if symbol != "_history" else ():
                p = zahlen[f"{glueck.StrategySpec.of(e).label()}|{regime}"]
                self.assertLessEqual(p, 0.25)


if __name__ == "__main__":
    unittest.main()
