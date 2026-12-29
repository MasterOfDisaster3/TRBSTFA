"""Oberfläche: Seiten mit echten Funktionen gezeichnet und Bedienung über die Tastatur."""

import asyncio
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from importlib.util import find_spec

from test_assistant import Script, fake_bars, home_in

from trbstfa import notes, settings
from trbstfa.assistant import present
from trbstfa.assistant.session import Text, ToolCall
from trbstfa.models import Bar


@unittest.skipUnless(find_spec("rich"), "braucht textual")
class DrawTest(unittest.TestCase):
    def setUp(self):
        from trbstfa.tui.theme import NIGHT
        self.p = NIGHT

    def test_signs_do_not_depend_on_color(self):
        from trbstfa.tui.draw import change
        self.assertEqual([change(v, self.p).plain for v in (1.234, -1.234, 0.001)], ["▲ +1,23 %", "▼ −1,23 %", "±0,00 %"])

    def test_track_puts_price_between_stop_and_target(self):
        from trbstfa.tui.draw import track
        line = track(90, 100, 105, 130, 41, self.p).plain
        self.assertEqual((line[0], line[-1], line.index("┼"), line.index("●")), ("├", "┤", 10, 15))
        self.assertEqual(track(90, 100, 200, 130, 41, self.p).plain[-1], "●")  # über dem Ziel bleibt der Punkt am Rand

    def test_everything_fits_its_width(self):
        from trbstfa.tui import draw
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        bars = [Bar(start + timedelta(days=i), 100 + i % 9, 111, 95, 100 + i % 7, 10.0 * (i % 5)) for i in range(300)]
        for width in (24, 61, 140):
            for days in (5, 40, 300, 9999):
                rows = draw.candles(bars, width, 20, self.p, days, [(104, "Stop", self.p.loss), (900, "weit weg", self.p.rule)],
                                    [(bars[-3].time, 101, "Kauf")])
                self.assertEqual({r.cell_len for r in rows}, {width})
                self.assertIn("×", "".join(r.plain for r in rows))
            self.assertEqual({r.cell_len for r in draw.curve([1, 5, 2, 8], width, 5, self.p, base=3)}, {width})
        self.assertEqual(len(draw.candles(bars[:1], 60, 12, self.p, 20)), 12)

    def test_grouping_keeps_high_low_and_the_newest_edge(self):
        from trbstfa.tui.draw import grouped
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        bars = [Bar(start + timedelta(days=i), i, i + 10, i - 10, i + 1, 1) for i in range(7)]
        out = grouped(bars, 3)
        self.assertEqual([(b.open, b.high, b.low, b.close, b.volume) for b in out], [(0, 10, -10, 1, 1), (1, 13, -9, 4, 3), (4, 16, -6, 7, 3)])

    def test_numbers_in_foreign_texts(self):
        from trbstfa.tui.pages import german, strategy_name
        self.assertEqual(german("Verlust ab -39.1 % am 22.12.2026 bei 1.234,50"), "Verlust ab −39,1 % am 22.12.2026 bei 1.234,50")
        self.assertEqual(strategy_name("trend_rsi(5, 20, 50, 80)"), "Rücksetzer im Trend 5/20/50/80")


@unittest.skipUnless(find_spec("textual"), "braucht textual")
class AppTest(unittest.TestCase):
    def run_app(self, play, *turns, size=(130, 40), prepare=None):
        from trbstfa.tui.app import TrbStfa

        async def main(folder):
            home = home_in(folder)
            if prepare:
                prepare(home)
            app = TrbStfa(home, fake_bars(home), provider=Script(*turns) if turns else None)
            async with app.run_test(size=size) as pilot:
                await pilot.pause()
                await play(app, pilot)
        with tempfile.TemporaryDirectory() as folder:
            asyncio.run(main(folder))

    @staticmethod
    async def until(pilot, condition):
        for _ in range(100):
            if condition():
                return
            await pilot.pause(0.03)
        raise AssertionError("Zeit abgelaufen")

    async def ask(self, app, pilot, text):
        from trbstfa.tui.app import Composer
        app.query_one(Composer).load_text(text)
        await pilot.press("enter")
        await pilot.pause(0.05)
        await self.until(pilot, lambda: not app.busy)

    def test_risky_proposal_needs_two_clicks(self):
        from trbstfa.tui.app import Card
        call = ToolCall("1", "einstellungen_vorschlagen", {"risikostufe": 9, "kapital": 1000, "ziel": 2000, "horizont_tage": 90, "begruendung": "Wunsch"})

        async def play(app, pilot):
            await self.ask(app, pilot, "mehr Risiko")
            await self.until(pilot, lambda: app.query(Card))
            await pilot.click("Card #yes")
            await pilot.pause()
            self.assertEqual(settings.read(app.home.config).risk_level, 5)
            self.assertTrue(app.home.pending.exists())
            await pilot.click("Card #yes")
            await pilot.pause()
            self.assertEqual(settings.read(app.home.config).risk_level, 5)  # ein Doppelklick bestätigt nicht beides
            await pilot.pause(0.3)                  # die Klickanimation ist vorbei, die Lesezeit noch nicht
            card = app.query_one(Card)
            card.warned = time.monotonic()
            await pilot.click("Card #yes")
            await pilot.pause()
            self.assertEqual(settings.read(app.home.config).risk_level, 5)
            await pilot.pause(0.3)
            card.warned -= card.LESEZEIT
            await pilot.click("Card #yes")
            await pilot.pause()
            self.assertEqual(settings.read(app.home.config).risk_level, 9)
            self.assertFalse(app.home.pending.exists())
            await self.ask(app, pilot, "und?")
            self.assertIn("bestätigt", app.session.provider.history[-2][1])
        self.run_app(play, [call], [Text("Liegt vor dir.")], [Text("Gut.")])

    def test_proposal_can_be_answered_with_the_keyboard(self):
        from trbstfa.tui.app import Card, Composer
        call = ToolCall("1", "einstellungen_vorschlagen", {"risikostufe": 3, "begruendung": "ruhiger"})

        async def play(app, pilot):
            for keys, level in ((("down", "right", "enter"), 5), (("down", "enter"), 3)):
                await self.ask(app, pilot, "ruhiger")
                await self.until(pilot, lambda: app.query("Card #yes"))
                await pilot.press(*keys)
                await pilot.pause()
                self.assertEqual(settings.read(app.home.config).risk_level, level)
                self.assertIs(app.focused, app.query_one(Composer))
            self.assertEqual(len(app.query(Card)), 2)
        self.run_app(play, [call], [Text("a")], [call], [Text("b")])

    def test_question_carries_what_is_on_screen(self):
        async def play(app, pilot):
            await pilot.press("shift+tab")
            self.assertEqual(app.area, "market")
            app.symbol = "AAPL"
            await self.ask(app, pilot, "Was heißt das?")
            self.assertIn("Chart von AAPL", app.session.provider.history[0][1])
            self.assertEqual(app.area, "talk")
        self.run_app(play, [Text("Das.")])

    def test_note_from_the_chart_is_answered_without_leaving_the_page(self):
        async def play(app, pilot):
            await pilot.press("tab")
            notes.add(app.home.notes, "KO", "Warum hier?", source="chart")
            app._new_notes()
            await self.until(pilot, lambda: app.session and len(app.session.provider.history) >= 2)
            self.assertIn("notiz_beantworten", app.session.provider.history[0][1])
            self.assertEqual(app.area, "stand")
            app._new_notes()
            await pilot.pause(0.1)
            self.assertEqual(len(app.session.provider.history), 2)  # nur einmal
        self.run_app(play, [Text("Erledigt.")])

    def test_without_model_the_choice_opens_and_the_text_survives(self):
        from unittest import mock
        from trbstfa.tui import app as module

        async def play(app, pilot):
            app.query_one(module.Composer).load_text("Hallo")
            await pilot.press("enter")
            await self.until(pilot, lambda: isinstance(app.screen, module.Picker))
            await pilot.press("escape")
            await self.until(pilot, lambda: not isinstance(app.screen, module.Picker))
            await self.until(pilot, lambda: app.query_one(module.Composer).text == "Hallo")
        with mock.patch.object(present, "local_models", lambda: []):
            self.run_app(play)

    def test_choosing_a_local_model_is_saved_without_touching_the_rest(self):
        from unittest import mock
        from trbstfa.assistant.anbieter import Anbieter
        from trbstfa.tui import app as module

        async def play(app, pilot):
            app.submit("/modell")
            await self.until(pilot, lambda: isinstance(app.screen, module.Picker))
            await pilot.press("down", "down", "down", "enter")
            await self.until(pilot, lambda: app.session)
            order = Anbieter(app.home).lesen()["rollen"][0]["reihenfolge"]
            self.assertEqual((order[0], app.session.provider.label), ("lokal", "qwen (lokal)"))
            self.assertIn('[brain]\nprovider = "rule_based"', app.home.config.read_text())
        with mock.patch.object(present, "local_models", lambda: ["qwen"]):
            self.run_app(play)

    def test_all_areas_and_commands_work_in_a_small_terminal(self):
        async def play(app, pilot):
            for _ in range(6):
                await pilot.press("tab", "down", "up", "right", "left", "pagedown")
                await pilot.pause()
            for command in ("/hilfe", "/thema", "/plan", "/markt aapl", "/vorschlag", "/neu", "/gibtsnicht"):
                await self.ask(app, pilot, command)
            self.assertEqual((app.theme, app.symbol), ("papier", "AAPL"))
        self.run_app(play, [Text("x")], size=(60, 18))


if __name__ == "__main__":
    unittest.main()
