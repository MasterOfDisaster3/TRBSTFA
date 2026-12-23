import io
import json
import os
import unittest
import urllib.error
from urllib.parse import parse_qs, urlparse
from datetime import datetime, timezone
from unittest import mock

from trbstfa import data, news

KEYS = {"APCA_API_KEY_ID": "id-123456789", "APCA_API_SECRET_KEY": "geheim-123456789"}


def bar(t, c=100.0):
    return {"t": t, "o": c, "h": c + 1, "l": c - 1, "c": c, "v": 10}


class AlpacaTests(unittest.TestCase):
    def setUp(self):
        self.asked, self.replies = [], []

        def urlopen(request, timeout=0):
            self.asked.append(request)
            reply = self.replies.pop(0)
            if isinstance(reply, int):
                raise urllib.error.HTTPError(request.full_url, reply, "x", {}, io.BytesIO())
            return io.BytesIO(json.dumps(reply).encode())
        for patch in (mock.patch("urllib.request.urlopen", urlopen), mock.patch.dict(os.environ, KEYS)):
            patch.start()
            self.addCleanup(patch.stop)

    def query(self, i=-1):
        return {k: v[0] for k, v in parse_qs(urlparse(self.asked[i].full_url).query).items()}

    def test_daily_bars_all_pages_and_no_key_in_address(self):
        self.replies = [{"bars": {"AAPL": [bar("2026-12-21T05:00:00Z")]}, "next_page_token": "n"}, {"bars": {"AAPL": [bar("2026-12-22T05:00:00Z", 101.0)]}, "next_page_token": None}]
        bars = data.fetch_bars("AAPL")
        self.assertEqual([(b.time.date().isoformat(), b.close, b.high) for b in bars], [("2026-12-21", 100.0, 101.0), ("2026-12-22", 101.0, 102.0)])
        self.assertEqual((self.query(0)["feed"], self.query(0)["adjustment"], self.query(1)["page_token"]), ("sip", "split", "n"))
        end = datetime.strptime(self.query(0)["end"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        self.assertGreater((datetime.now(timezone.utc) - end).total_seconds(), 900)
        self.assertNotIn("geheim", self.asked[0].full_url)
        self.assertEqual(self.asked[0].get_header("Apca-api-secret-key"), "geheim-123456789")

    def test_paper_account_without_all_exchanges_uses_iex(self):
        self.replies = [403, {"bars": {"AAPL": [bar("2026-12-22T05:00:00Z")]}}]
        self.assertEqual(len(data.fetch_bars("AAPL")), 1)
        self.assertEqual(self.query()["feed"], "iex")
        self.replies = [500]
        with self.assertRaises(urllib.error.HTTPError):
            data.fetch_bars("AAPL")

    def test_live_keeps_last_day_and_regular_hours(self):
        times = ["2026-12-21T15:00:00Z", "2026-12-22T14:29:00Z", "2026-12-22T14:30:00Z", "2026-12-22T20:59:00Z", "2026-12-22T21:00:00Z"]
        self.replies = [{"bars": {"BRK.B": [bar(t) for t in times]}}]
        self.assertEqual([b.time.strftime("%d %H:%M") for b in data.fetch_live("BRK-B")], ["22 14:30", "22 20:59"])
        self.replies = [{"bars": {}}]
        self.assertEqual(data.fetch_live("AAPL"), [])

    def test_only_us_stocks_with_both_keys(self):
        for symbol, env in (("RHM.DE", KEYS), ("^VIX", KEYS), ("EURUSD=X", KEYS), ("AAPL", {"APCA_API_SECRET_KEY": ""})):
            with mock.patch.dict(os.environ, env), mock.patch.object(data, "fetch_yahoo", return_value=["y"]):
                self.assertEqual((data.fetch_bars(symbol), data.fetch_live(symbol)), (["y"], ["y"]))

    def test_news(self):
        self.replies = [{"news": [{"id": 7, "headline": " Apple wins ", "created_at": "2026-12-23T10:00:00Z", "url": "http://x"}, {"id": 8, "headline": ""}]}]
        self.assertEqual(news.fetch_news("AAPL"), [{"id": "alpaca-7", "time": "2026-12-23T10:00:00+00:00", "title": "Apple wins", "link": ""}])


if __name__ == "__main__":
    unittest.main()
