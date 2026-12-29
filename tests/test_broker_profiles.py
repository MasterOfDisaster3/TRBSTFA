import unittest

from trbstfa.broker import profiles
from trbstfa.broker.suggest import Need, suggest


def by_id(need=Need()):
    return {s.profile.id: s for s in suggest(need)}


class ProfileTests(unittest.TestCase):
    def test_unknown_broker(self):
        with self.assertRaisesRegex(ValueError, "Unbekannter Broker"):
            profiles.get("xy")

    def test_platforms(self):
        rows = profiles.platforms("ibkr")
        self.assertEqual([r["id"] for r in rows], ["paper", "ibkr", "scalable"])
        self.assertEqual([r["status"] for r in rows], ["bereit", "aktiv", "geplant"])
        self.assertEqual([r["papierkonto"] for r in rows], [True, True, False])

    def test_ibkr_costs_match_research(self):
        ibkr = profiles.get("ibkr")
        self.assertAlmostEqual(ibkr.order_cost(1000, True), 0.60, delta=0.01)
        self.assertAlmostEqual(ibkr.order_cost(5000, True), 1.80, delta=0.01)
        self.assertAlmostEqual(ibkr.order_cost(1000, False), 1.25)
        self.assertAlmostEqual(ibkr.order_cost(100_000, False), 29.0)

    def test_line_between_two_prices(self):
        saxo = profiles.get("saxo")
        self.assertAlmostEqual(saxo.order_cost(3000, False), 3.50)
        self.assertAlmostEqual(saxo.order_cost(9000, False), 5.00)
        self.assertAlmostEqual(saxo.order_cost(100, False), 3.00)
        self.assertIsNone(profiles.get("flatex").order_cost(1000, True))

    def test_refusal(self):
        for symbol in ("SH", "PSQ", "SPY"):
            self.assertIsNone(profiles.get("paper").refusal(symbol))
            self.assertIn("Informationsblatt", profiles.get("scalable").refusal(symbol))
        self.assertIsNotNone(profiles.get("ibkr").refusal("RHM.DE"))
        self.assertIsNone(profiles.get("ibkr").refusal("AAPL"))
        self.assertIsNone(profiles.get("scalable").refusal("RHM.DE"))


class SuggestTests(unittest.TestCase):
    def test_default(self):
        found = suggest(Need())
        self.assertEqual([s.profile.id for s in found[:2]], ["ibkr", "scalable"])
        self.assertEqual([s.passt for s in found], [True, True] + [False] * (len(found) - 2))
        self.assertNotIn("paper", by_id())
        self.assertAlmostEqual(found[0].kosten_jahr, 60.0, delta=1)
        self.assertAlmostEqual(found[1].kosten_jahr, 59.88)
        self.assertTrue(any("Steuererklärung" in g for g in found[0].gruende))
        self.assertTrue(any(g.startswith("Vorbehalt:") for g in found[1].gruende))

    def test_excluded_tell_why(self):
        found = by_id()
        self.assertIn("Keine Schnittstelle", found["flatex"].gruende[0])
        self.assertIn("nicht geklärt", found["saxo"].gruende[0])

    def test_reservation_ranks_behind_even_when_cheaper(self):
        found = suggest(Need(orders_per_year=1000, order_value_eur=5000))
        self.assertEqual(found[0].profile.id, "ibkr")
        self.assertLess(found[1].kosten_jahr, found[0].kosten_jahr)

    def test_scalable_takes_cheaper_tariff(self):
        self.assertAlmostEqual(by_id(Need(orders_per_year=10))["scalable"].kosten_jahr, 9.90)
        self.assertAlmostEqual(by_id(Need(order_value_eur=200))["scalable"].kosten_jahr, 99.0)

    def test_hedging_tax_hint(self):
        need = Need(absicherung=True)
        self.assertTrue(any("55 %" in g for g in by_id(need)["ibkr"].gruende))
        self.assertFalse(any("55 %" in g for g in by_id(need)["scalable"].gruende))
        self.assertIn("Absicherung", by_id(need)["trading212"].gruende[0])

    def test_outside_austria_no_tax_reasons(self):
        self.assertFalse(any("Steuer" in g for s in suggest(Need(land="DE")) for g in s.gruende))

    def test_no_dashes_in_texts(self):
        texts = [g for s in suggest(Need(absicherung=True)) for g in s.gruende] + [p.hinweis for p in profiles.PROFILES.values()]
        self.assertFalse([t for t in texts if "–" in t or "—" in t or " - " in t])


if __name__ == "__main__":
    unittest.main()
