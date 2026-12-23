"""Twelve Data: Zwischenspeicher, Kontingent und Vorrang für gehaltene Aktien."""

import json
import os
import tempfile
import unittest
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from trbstfa import data, monitor, twelve

SECRET = "geheim-4711"


def utc(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)


class Clock(datetime):
    current = utc(23, 15)  # Mittwoch, 10 Uhr in New York

    @classmethod
    def now(cls, tz=None):
        return cls.current.astimezone(tz)


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.requests = []
        Clock.current = utc(23, 15)
        for patch in (mock.patch.dict(os.environ, {"TRBSTFA_CACHE_DIR": tmp.name, "TRBSTFA_TWELVEDATA_KEY": SECRET}),
                      mock.patch.object(twelve, "datetime", Clock), mock.patch.object(data, "_get_json", self.answer)):
            patch.start()
            self.addCleanup(patch.stop)

    def answer(self, url, timeout=30.0, headers=None):
        self.requests.append((url, headers))
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        if query["interval"] == "1day":
            stamps = ["2026-12-21", "2026-12-22"]
        else:
            stamps = ["2026-12-22 20:59:00", "2026-12-23 14:58:00", "2026-12-23 14:59:00"]
        return {"status": "ok", "values": [{"datetime": s, "open": "1", "high": "3", "low": "0.5", "close": "2", "volume": "10"} for s in stamps]}

    def later(self, **delta):
        Clock.current += timedelta(**delta)

    def book(self, count):
        start = utc(23, 1).timestamp()
        (self.folder / "twelvedata-abrufe.json").write_text(json.dumps([start] * count))


class CacheTests(Base):
    def test_daily_bars_only_after_the_close(self):
        bars = data.fetch_bars("BRK-B")
        self.assertEqual([b.time for b in bars], [utc(21, 14, 30), utc(22, 14, 30)])
        self.assertEqual((bars[0].open, bars[0].high, bars[0].low, bars[0].close, bars[0].volume), (1, 3, 0.5, 2, 10))
        self.later(hours=6)  # 16 Uhr in New York, Nachlauf noch nicht vorbei
        self.assertEqual(data.fetch_bars("BRK-B"), bars)
        self.assertEqual(len(self.requests), 1)
        self.later(minutes=11)
        data.fetch_bars("BRK-B")
        self.assertEqual(len(self.requests), 2)

    def test_key_stays_out_of_the_address(self):
        data.fetch_bars("BRK-B")
        url, headers = self.requests[0]
        self.assertNotIn(SECRET, url)
        self.assertIn(SECRET, headers["authorization"])
        self.assertIn("BRK.B", url)
        for path in self.folder.iterdir():
            self.assertNotIn(SECRET, path.read_text())

    def test_key_stays_out_of_messages(self):
        with mock.patch.object(data, "_get_json", return_value={"status": "error", "message": f"key {SECRET} invalid"}):
            with self.assertRaises(RuntimeError) as caught:
                data.fetch_bars("KO")
        self.assertNotIn(SECRET, str(caught.exception))

    def test_live_gives_last_day_and_refreshes_only_in_session(self):
        self.assertEqual([b.time.day for b in data.fetch_live("KO")], [23, 23])
        self.later(seconds=200)
        data.fetch_live("KO")
        self.assertEqual(len(self.requests), 1)
        self.later(seconds=60)
        data.fetch_live("KO")
        self.assertEqual(len(self.requests), 2)
        Clock.current = utc(23, 22)
        data.fetch_live("KO")
        Clock.current = utc(24, 9)
        data.fetch_live("KO")
        self.assertEqual(len(self.requests), 3)

    def test_weekend_needs_nothing(self):
        Clock.current = utc(26, 9)  # Samstag
        data.fetch_live("KO")
        Clock.current = utc(28, 14)  # Montag vor Börsenbeginn
        data.fetch_live("KO")
        self.assertEqual(len(self.requests), 1)

    def test_broken_cache_is_replaced(self):
        (self.folder / "KO-1d.json").write_text("{kaputt")
        self.assertEqual(len(data.fetch_bars("KO")), 2)

    def test_no_yahoo_for_what_is_missing(self):
        for symbol in ("RHM.DE", "^VIX", "CL=F"):
            with self.assertRaises(ValueError):
                data.fetch_bars(symbol)
        self.assertEqual(self.requests, [])


class BudgetTests(Base):
    def test_rest_of_the_day_belongs_to_held_stocks(self):
        self.book(twelve.SPARE)
        with self.assertRaisesRegex(RuntimeError, "gehaltene"):
            data.fetch_live("KO")
        data.fetch_live("KO", urgent=True)
        Clock.current = utc(23, 21, 15)  # nach Börsenschluss braucht der Rest niemand mehr für Stops
        data.fetch_bars("KO")
        self.book(twelve.PER_DAY)
        with self.assertRaisesRegex(RuntimeError, "aufgebraucht"):
            data.fetch_live("JPM", urgent=True)

    def test_new_day_new_budget(self):
        self.book(twelve.PER_DAY)
        Clock.current = utc(24, 0, 1)
        data.fetch_live("KO")

    def test_waits_when_the_minute_is_full(self):
        waits = []

        def sleep(seconds):
            waits.append(seconds)
            self.later(seconds=seconds)
        for _ in range(twelve.PER_MINUTE + 1):
            twelve._spend(False, sleep)
        self.assertEqual(waits, [61])

    def test_a_full_day_fits(self):
        """13 Aktien, 10 davon im Portfolio, ein ganzer Börsentag im Takt des Bots."""
        symbols = [f"A{chr(65 + i)}" for i in range(13)]
        held = {s: 1 for s in symbols[:10]}
        Clock.current = utc(23, 7)
        with mock.patch.object(monitor, "_load", return_value={"positions": held}), \
                mock.patch.object(twelve.time, "sleep", lambda s: None), mock.patch.object(twelve, "PER_MINUTE", 99):
            for step in range(170):
                price = monitor._live(Path("x"), decide=step % 12 == 0)
                for symbol in symbols:
                    data.fetch_bars(symbol)
                    price(symbol)
                self.later(minutes=5)
            for symbol in symbols:
                data.fetch_bars(symbol)
                data.fetch_intraday(symbol, "1m")
        self.assertLess(len(self.requests), twelve.SPARE)


class MetaTests(Base):
    def test_picks_the_us_listing(self):
        hits = [{"symbol": "KO", "country": "Mexico", "instrument_type": "Common Stock", "currency": "MXN", "instrument_name": "x"},
                {"symbol": "KO", "country": "United States", "instrument_type": "Common Stock", "currency": "USD", "instrument_name": "Coca-Cola"}]
        with mock.patch.object(data, "_get_json", return_value={"status": "ok", "data": hits}):
            self.assertEqual(data.fetch_meta("KO"), {"currency": "USD", "type": "EQUITY", "name": "Coca-Cola"})
            with self.assertRaises(ValueError):
                data.fetch_meta("NIX")


if __name__ == "__main__":
    unittest.main()
