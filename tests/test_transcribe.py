"""Diktieren mit einem nachgebauten faster-whisper."""

import importlib
import sys
import types
import unittest
from importlib.machinery import ModuleSpec
from unittest import mock

from trbstfa.assistant.session import ProviderError

NAME = "trbstfa.assistant.transcribe"


def fake(cached=True):
    calls = []

    class WhisperModel:
        def __init__(self, path, **options):
            calls.append(("modell", path, options))

        def transcribe(self, path, **options):
            calls.append(("text", path, options))
            return iter([types.SimpleNamespace(text=" Warum hat er "), types.SimpleNamespace(text=" hier gekauft? ")]), None

    def download_model(name, local_files_only=False):
        if local_files_only and not cached:
            raise OSError("nicht im Zwischenspeicher")
        return f"/modelle/{name}"
    module = types.ModuleType("faster_whisper")
    module.__spec__ = ModuleSpec("faster_whisper", None)
    module.WhisperModel, module.download_model, module.calls = WhisperModel, download_model, calls
    return module


class TranscribeTest(unittest.TestCase):
    def load(self, module):
        self.addCleanup(sys.modules.pop, NAME, None)
        sys.modules.pop(NAME, None)
        patcher = mock.patch.dict(sys.modules, {"faster_whisper": module})
        patcher.start()
        self.addCleanup(patcher.stop)
        return importlib.import_module(NAME)

    def test_text_in_one_piece_and_model_loaded_once(self):
        whisper = fake()
        module = self.load(whisper)
        self.assertEqual(module.transcribe("a.webm"), "Warum hat er hier gekauft?")
        module.transcribe("b.mp4")
        self.assertEqual([c[0] for c in whisper.calls], ["modell", "text", "text"])
        self.assertEqual(whisper.calls[1][2]["language"], "de")

    def test_missing_model_is_not_downloaded_silently(self):
        module = self.load(fake(cached=False))
        with self.assertRaises(ProviderError) as caught:
            module.transcribe("a.webm")
        self.assertIn("Einmal laden", caught.exception.hint)
        module.prepare(download=True)
        self.assertEqual(module.transcribe("a.webm"), "Warum hat er hier gekauft?")

    def test_without_the_package_the_module_is_absent(self):
        with self.assertRaises(ImportError):
            self.load(None)


if __name__ == "__main__":
    unittest.main()
