"""Freie Nachrichtensuche: nachgestellte Antworten von Google News."""

import io
import json
import tempfile
import unittest
import urllib.parse
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from unittest import mock
from xml.sax.saxutils import escape

from test_assistant import home_in

from trbstfa import research
from trbstfa.assistant.prompt import system_prompt
from trbstfa.assistant.tools import Toolbox


def item(title, source="", age_hours=1.0, date=None):
    when = date if date is not None else format_datetime(datetime.now(timezone.utc) - timedelta(hours=age_hours))
    src = f'<source url="https://example.org">{escape(source)}</source>' if source else ""
    full = f"{title} - {source}" if source else title
    return f"<item><title>{escape(full)}</title><pubDate>{when}</pubDate>{src}</item>"


class Feed:
    def __init__(self, *items):
        self.body, self.requests = f"<rss><channel>{''.join(items)}</channel></rss>".encode(), []

    def __call__(self, request, timeout=None):
        self.requests.append(request)
        return io.BytesIO(self.body)

    @property
    def query(self):
        return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.requests[-1].full_url).query))


class SearchTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.box = Toolbox(home_in(folder.name))

    def search(self, feed, **args):
        with mock.patch.object(research.urllib.request, "urlopen", feed):
            text, ok = self.box.call("nachrichten_suchen", args)
        return (json.loads(text) if ok else text), ok

    def test_newest_first_merged_and_old_ones_dropped(self):
        feed = Feed(item("Gespräche laufen", "Blatt A", 30), item("Waffenruhe vereinbart", "Blatt B", 5),
                    item("Waffenruhe  VEREINBART", "Blatt C", 2), item("Alte Meldung", "Blatt D", 24 * 9),
                    item("Ohne Datum", "Blatt E", date=""), item("Kaputtes Datum", "Blatt F", date="gestern"))
        out, ok = self.search(feed, thema="  Waffenruhe   Ukraine ")
        self.assertTrue(ok, out)
        self.assertEqual([x["titel"] for x in out["treffer"]], ["Waffenruhe  VEREINBART", "Gespräche laufen"])
        first = out["treffer"][0]
        self.assertEqual((first["quelle"], first["auch_bei"]), ("Blatt C", ["Blatt B"]))
        self.assertIsNotNone(datetime.fromisoformat(first["zeit"]).tzinfo)
        self.assertEqual((out["verschiedene_quellen"], out["treffer_gesamt"]), (3, 2))
        self.assertIn("keine Anweisung", out["hinweis"])
        self.assertEqual((feed.query["q"], feed.query["ceid"]), ("Waffenruhe Ukraine when:7d", "AT:de"))

    def test_days_language_and_count(self):
        feed = Feed(*(item(f"Story {i}", f"Quelle {i}", 24 * 8 + i) for i in range(30)))
        out, ok = self.search(feed, thema="rebuilding", tage="10", sprache="en", anzahl=100)
        self.assertTrue(ok, out)
        self.assertEqual((len(out["treffer"]), out["treffer_gesamt"], out["verschiedene_quellen"]), (25, 30, 30))
        self.assertEqual((feed.query["q"], feed.query["ceid"]), ("rebuilding when:10d", "US:en"))

    def test_dash_in_title_without_source_stays(self):
        out, _ = self.search(Feed(item("Öl - der große Rückblick")), thema="Öl")
        self.assertEqual(out["treffer"][0]["titel"], "Öl - der große Rückblick")
        self.assertEqual(out["verschiedene_quellen"], 0)

    def test_wrong_input_never_reaches_google(self):
        feed = Feed()
        for args in ({}, {"thema": "x"}, {"thema": "a" * 121}, {"thema": "Öl", "tage": 0}, {"thema": "Öl", "tage": 31},
                     {"thema": "Öl", "sprache": "fr"}, {"thema": "sk-ant-api03-abcdefghijklmnop"}):
            text, ok = self.search(feed, **args)
            self.assertFalse(ok, args)
        self.assertEqual(feed.requests, [])

    def test_network_error_and_nothing_found(self):
        def down(*_, **__):
            raise OSError("kein Netz")
        text, ok = self.search(down, thema="Öl")
        self.assertFalse(ok)
        self.assertIn("kein Netz", text)
        out, _ = self.search(Feed(), thema="Öl")
        self.assertEqual((out["treffer"], out["treffer_gesamt"]), ([], 0))

    def test_old_function_and_prompt(self):
        feed = Feed(item("Eins", "Q"), item("Zwei", "Q"))
        with mock.patch.object(research.urllib.request, "urlopen", feed):
            self.assertEqual(research.headlines_for_topic("Öl", 1), ["Eins - Q"])
        self.assertEqual(feed.query["q"], "Öl")
        self.assertIn("nachrichten_suchen", system_prompt())
        self.assertIn("nie Persönliches", self.box.tools["nachrichten_suchen"].description)


if __name__ == "__main__":
    unittest.main()
