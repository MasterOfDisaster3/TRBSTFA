"""Diktieren: vorhandenes mlx-whisper als Hilfsprogramm und faster-whisper, beide nachgebaut."""

import json
import os
import stat
import sys
import tempfile
import time
import types
import unittest
import wave
from array import array
from importlib.machinery import ModuleSpec
from pathlib import Path
from unittest import mock

from trbstfa.assistant import transcribe
from trbstfa.assistant.session import ProviderError

# Nachgebautes mlx_whisper: antwortet mit dem, was es bekommen hat. numpy gibt es im Test nicht, deshalb rechnet eine Attrappe.
MLX = """
import json, os
print("Ausgabe, die nicht stören darf")
def transcribe(audio, **options):
    if options["initial_prompt"] is None:
        return {"segments": []}
    if len(audio) == 32000:
        return {"segments": [{"text": " Rauschen", "avg_logprob": -1.4}, {"text": " la la la la", "compression_ratio": 3.0}]}
    if len(audio) == 48000:
        return {"segments": [{"text": " Untertitel der Amara.org-Community"}]}
    return {"segments": [{"text": " " + json.dumps({"laenge": len(audio), "modell": options["path_or_hf_repo"], "sprache": options["language"],
                                      "schluessel": os.environ.get("OPENAI_API_KEY"), "netz": os.environ.get("HF_HUB_OFFLINE"), "nummer": os.getpid()})}]}
"""
AUDIO = """
def load_audio(path):
    raise FileNotFoundError(2, "fehlt", "ffmpeg")
"""
NUMPY = """
import array, math
int16, float32 = "h", "f"
class A(list):
    def astype(self, kind): return A(self)
    def __truediv__(self, x): return A(v / x for v in self)
    def __getitem__(self, i):
        got = list.__getitem__(self, i); return A(got) if isinstance(i, slice) else got
    def reshape(self, _, n): return Blocks(self[i:i + n] for i in range(0, len(self), n))
class Blocks(list):
    def __pow__(self, x): return Blocks([v ** x for v in b] for b in self)
    def mean(self, axis): return A(sum(b) / len(b) for b in self)
class Row(list):
    def __gt__(self, x): return Row(v > x for v in self)
    def sum(self): return sum(self)
def frombuffer(data, kind): return A(array.array(kind, data))
def sqrt(row): return Row(math.sqrt(v) for v in row)
def zeros(n, kind): return A([0.0] * n)
"""


def recording(folder: str, level: int, seconds: float = 1.0) -> str:
    path = Path(folder) / f"ton{level}.wav"
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(16000)
        f.writeframes(array("h", [level, -level] * int(8000 * seconds)).tobytes())
    return str(path)


class ExistingWhisperTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        packages = self.root / "pakete"
        (packages / "mlx_whisper").mkdir(parents=True)
        (packages / "mlx_whisper" / "__init__.py").write_text(MLX)
        (packages / "mlx_whisper" / "audio.py").write_text(AUDIO)
        (packages / "numpy.py").write_text(NUMPY)
        self.python = self.root / "mit leerzeichen" / "python3"
        self.python.parent.mkdir()
        self.python.write_text(f"#!/bin/sh\nPYTHONPATH='{packages}' exec '{sys.executable}' \"$@\"\n")
        self.python.chmod(self.python.stat().st_mode | stat.S_IXUSR)
        env = {"HOME": str(self.root), "HF_HOME": str(self.root / "hf"), "OPENAI_API_KEY": "geheim", "PATH": "/usr/bin:/bin"}
        for patch in (mock.patch.dict(os.environ, env), mock.patch.object(transcribe, "_engine", None), mock.patch.object(transcribe, "find_spec", lambda name: None)):
            patch.start()
            self.addCleanup(patch.stop)
        for name in ("HF_HUB_CACHE", "TRBSTFA_WHISPER", "TRBSTFA_WHISPER_PYTHON"):
            os.environ.pop(name, None)

    def model(self, repo: str) -> Path:
        path = self.root / "hf/hub" / f"models--{repo.replace('/', '--')}" / "snapshots/abc"
        path.mkdir(parents=True)
        for name in ("config.json", "weights.npz"):
            (path / name).touch()
        return path

    def command(self):
        path = self.root / "Library/Python/3.9/bin/mlx_whisper"
        path.parent.mkdir(parents=True)
        path.write_text(f"#!/bin/sh\n'''exec' \"{self.python}\" \"$0\" \"$@\"\n' '''\nimport sys\n")

    def test_existing_whisper_is_found_without_settings(self):
        self.assertIsNone(transcribe.engine())
        self.assertFalse(transcribe.warm()["ok"])
        self.command()
        self.assertIsNone(transcribe.engine())  # ohne Modell lädt es keines aus dem Netz
        self.model("mlx-community/whisper-tiny.en-mlx")
        self.assertIsNone(transcribe.engine())
        self.model("mlx-community/whisper-small-mlx")
        best = self.model("mlx-community/whisper-large-v3-mlx")
        found = transcribe.engine()
        self.assertEqual((found.python, found.model, found.name), (str(self.python), str(best), "whisper-large-v3-mlx"))

    def test_helper_stays_loaded_and_silence_gives_nothing(self):
        self.command()
        model = self.model("mlx-community/whisper-large-v3-mlx")
        self.addCleanup(lambda: transcribe.engine().stop())
        self.assertTrue(transcribe.warm()["ok"])
        first, second = (json.loads(transcribe.transcribe(recording(folder, 3000))) for folder in (self.root, self.root))
        self.assertEqual({k: first[k] for k in ("laenge", "modell", "sprache", "schluessel", "netz")},
                         {"laenge": 16000, "modell": str(model), "sprache": "de", "schluessel": None, "netz": "1"})
        self.assertEqual(first["nummer"], second["nummer"])
        for level, seconds in ((20, 1), (3000, 2), (3000, 3)):  # still, unsicher, erfunden
            self.assertEqual(transcribe.transcribe(recording(str(self.root), level, seconds)), "", (level, seconds))
        other = self.root / "a.webm"
        other.write_bytes(b"kein wav")
        with self.assertRaises(ProviderError) as caught:
            transcribe.transcribe(str(other))
        self.assertIn("ffmpeg", caught.exception.hint)

    def test_helper_comes_back_after_a_crash_and_ends_when_idle(self):
        self.command()
        self.model("mlx-community/whisper-large-v3-mlx")
        path = recording(str(self.root), 3000)
        transcribe.transcribe(path)
        found = transcribe.engine()
        found._process.kill()
        found._process.wait()
        self.assertIn("laenge", transcribe.transcribe(path))
        with mock.patch.object(transcribe, "IDLE", 0.05):
            transcribe.transcribe(path)
        process = found._process
        for _ in range(100):
            if found._process is None:
                break
            time.sleep(0.05)
        self.assertIsNone(found._process)
        self.assertIsNotNone(process and process.wait(5))


class FasterWhisperTest(unittest.TestCase):
    def use(self, cached=True):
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
        module.WhisperModel, module.download_model = WhisperModel, download_model
        for patch in (mock.patch.dict(sys.modules, {"faster_whisper": module}), mock.patch.object(transcribe, "_engine", None),
                      mock.patch.object(transcribe, "_python", lambda: None)):
            patch.start()
            self.addCleanup(patch.stop)
        return calls

    def test_text_in_one_piece_and_model_loaded_once(self):
        calls = self.use()
        self.assertEqual(transcribe.transcribe("a.webm"), "Warum hat er hier gekauft?")
        transcribe.transcribe("b.mp4")
        self.assertEqual([c[0] for c in calls], ["modell", "text", "text"])
        self.assertEqual(calls[1][2]["language"], "de")

    def test_missing_model_is_not_downloaded_silently(self):
        self.use(cached=False)
        with self.assertRaises(ProviderError) as caught:
            transcribe.transcribe("a.webm")
        self.assertIn("Einmal laden", caught.exception.hint)
        transcribe.engine().warm(download=True)
        self.assertEqual(transcribe.transcribe("a.webm"), "Warum hat er hier gekauft?")


if __name__ == "__main__":
    unittest.main()
