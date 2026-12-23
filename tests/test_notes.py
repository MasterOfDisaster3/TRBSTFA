import multiprocessing
import tempfile
import unittest
from pathlib import Path

from trbstfa import notes


def _write_many(path, tag):
    for i in range(100):
        notes.add(path, "AAPL", f"{tag}-{i} " + "x" * 500)


class NotesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "data" / "notizen.jsonl"

    def test_note_and_answer(self):
        note = notes.add(self.path, "AAPL", " Warum hier verkauft? ", {"time": "2026-12-22T15:30:00+00:00", "price": 270.5,
                         "timeframe": "1d", "kind": "trade"}, {"rsi": 71.2})
        notes.add(self.path, "NVDA", "Widerstand?")
        self.assertEqual([n["text"] for n in notes.open_notes(self.path)], ["Warum hier verkauft?", "Widerstand?"])
        done = notes.answer(self.path, note["id"], "Der Take-Profit wurde erreicht.")
        self.assertEqual(done["status"], "beantwortet")
        self.assertEqual(done["answers"][0]["text"], "Der Take-Profit wurde erreicht.")
        self.assertEqual(done["context"], {"rsi": 71.2})
        self.assertEqual([n["symbol"] for n in notes.open_notes(self.path)], ["NVDA"])
        self.assertEqual(len(notes.all_notes(self.path, "AAPL")), 1)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            notes.add(self.path, "AAPL", "  ")
        with self.assertRaises(ValueError):
            notes.answer(self.path, "gibtsnicht", "Hallo")

    def test_never_in_state_folder(self):
        state = Path(self.tmp.name) / "state"
        state.mkdir()
        (state / "runner.json").write_text("{}")
        with self.assertRaises(ValueError):
            notes.add(state / "notizen.jsonl", "AAPL", "privat")
        self.assertEqual(notes.default_path(state), Path(self.tmp.name).resolve() / "data" / "notizen.jsonl")

    def test_broken_line_is_skipped(self):
        notes.add(self.path, "AAPL", "eins")
        with open(self.path, "a") as fh:
            fh.write('{"type": "note", "id"\n')
        notes.add(self.path, "AAPL", "zwei")
        self.assertEqual(len(notes.all_notes(self.path)), 2)

    def test_two_processes(self):
        ctx = multiprocessing.get_context("spawn")
        jobs = [ctx.Process(target=_write_many, args=(self.path, tag)) for tag in ("chart", "agent")]
        for j in jobs:
            j.start()
        for j in jobs:
            j.join()
        self.assertEqual(len(notes.all_notes(self.path)), 200)


if __name__ == "__main__":
    unittest.main()
