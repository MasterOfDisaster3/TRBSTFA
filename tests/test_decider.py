import unittest

from trbstfa.decider import ACTIONS, Situation, check, decide, independent_sources, questions


def answer(event=0.9, direction="negativ", severity=2.0, action="verkaufen", p=0.8):
    return {"ereignis": event, "richtung": {"wahl": direction, "p": {direction: 1.0}}, "tragweite": severity,
            "aktion": {"wahl": action, "p": {action: p}}}


class Fake:
    model = "test"

    def __init__(self, *answers):
        self.answers, self.states = list(answers), []

    def ask(self, state, asked):
        self.states.append(state)
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return a


HEAD = [{"title": "Nvidia credit rating cut by S&P over governance concerns"}]
TWO = [{"title": "S&P lowers Nvidia credit rating, cites governance", "source": "Reuters"},
       {"title": "Nvidia credit rating downgraded on governance worries", "source": "CNBC"}]


def situation(**kw):
    return Situation("NVDA", list(HEAD), **{"held": True, **kw})


class DeciderTests(unittest.TestCase):
    def test_no_event_means_no_action(self):
        r = decide(Fake(answer(event=0.1)), situation())
        self.assertEqual((r["aktion"], r["wunsch_modell"]), ("weiter", "verkaufen"))

    def test_sell_needs_two_sources(self):
        self.assertEqual(decide(Fake(answer(), answer()), situation(), lambda *a: TWO[:1])["aktion"], "kauf_pausieren")
        r = decide(Fake(answer(), answer()), situation(), lambda *a: list(TWO))
        self.assertEqual((r["aktion"], r["quellen"], len(r["schritte"])), ("verkaufen", 2, 2))

    def test_no_sell_without_research_or_position(self):
        self.assertEqual(decide(Fake(answer()), situation())["aktion"], "kauf_pausieren")
        self.assertEqual(decide(Fake(answer(), answer()), situation(held=False), lambda *a: list(TWO))["aktion"], "beobachten")
        self.assertNotIn("verkaufen", questions("NVDA", False)["aktion"]["criteria"])

    def test_unsure_sell_is_not_executed(self):
        r = decide(Fake(answer(p=0.3), answer(p=0.3)), situation(), lambda *a: list(TWO))
        self.assertEqual(r["aktion"], "kauf_pausieren")

    def test_researches_only_once(self):
        fake = Fake(answer(action="recherchieren"), answer(action="recherchieren"))
        r = decide(fake, situation(), lambda *a: list(TWO))
        self.assertEqual((r["aktion"], fake.answers), ("beobachten", []))
        self.assertIn("Reuters", fake.states[1])

    def test_no_dip_buy_before_earnings(self):
        dates = [{"date": "2026-12-24", "what": "Quartalszahlen", "days": 1}]
        a = answer(action="nachkaufen")
        self.assertEqual(decide(Fake(a, a), situation(dates=dates), lambda *x: list(TWO))["aktion"], "beobachten")
        self.assertEqual(decide(Fake(a, a), situation(), lambda *x: list(TWO))["aktion"], "nachkaufen")

    def test_failures_never_trade(self):
        for bad in (OSError("aus"), KeyError("aktion")):
            self.assertEqual(decide(Fake(bad), situation())["aktion"], "weiter")
        self.assertEqual(decide(Fake(answer(), OSError("aus")), situation(), lambda *a: list(TWO))["aktion"], "weiter")

    def test_only_known_answers_pass(self):
        asked = questions("NVDA", True)
        good = {"ereignis": {"noul": 0.5}, "richtung": {"choice": "negativ", "probabilities": {"negativ": 1}},
                "tragweite": {"score": 1.2}, "aktion": {"choice": "weiter", "probabilities": {k: 0.125 for k in ACTIONS}}}
        self.assertEqual(check(asked, good)["aktion"]["wahl"], "weiter")
        for key, value in (("aktion", {"choice": "alles_kaufen", "probabilities": {}}), ("ereignis", {"noul": float("nan")}),
                           ("tragweite", {"score": 9})):
            with self.assertRaises(ValueError):
                check(asked, {**good, key: value})

    def test_reprints_and_other_topics_do_not_count(self):
        copy = [{"title": TWO[0]["title"], "source": s} for s in ("A", "B", "C")]
        self.assertEqual(independent_sources("NVDA", HEAD, copy), 1)
        self.assertEqual(independent_sources("NVDA", HEAD, [{"title": "Nvidia opens office", "source": "A"}]), 0)


if __name__ == "__main__":
    unittest.main()
