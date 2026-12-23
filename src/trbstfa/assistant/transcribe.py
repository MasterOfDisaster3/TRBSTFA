"""Gesprochenes in Text, auf diesem Rechner. Die Aufnahme verlässt ihn nicht.

Zuerst zählt, was schon da ist: ein installiertes mlx-whisper (Mac mit Apple-Chip) samt geladenem Modell, auch wenn es zu
einem anderen Python gehört. Sonst Whisper über faster-whisper (pip install -e ".[sprache]"), dessen Modell (rund 1,6 GB)
nur auf ausdrücklichen Befehl aus dem Netz kommt:

    python -m trbstfa.assistant.transcribe             # zeigt, was benutzt wird, und lädt das Modell, wenn es fehlt
    python -m trbstfa.assistant.transcribe datei.webm  # zum Ausprobieren

Liegt Whisper an einem ungewöhnlichen Ort: TRBSTFA_WHISPER_PYTHON (Python, das mlx-whisper kennt) und TRBSTFA_WHISPER
(Ordner des Modells, bei faster-whisper der Name).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
from importlib.util import find_spec
from pathlib import Path

from .. import vault
from .session import ProviderError

# Whisper schreibt Fachwörter eher richtig, wenn sie im Text davor vorkommen
WORDS = ("Ich spreche mit meinem Trading-Bot über Aktien: Stop-Loss, Take-Profit, RSI, Fibonacci, Retracement, Ichimoku, Elliott-Wellen, "
         "Widerstand, Unterstützung, Depot, Rendite.")
TURBO = "large-v3-turbo"
SIZES = ("turbo", "large-v3", "large", "medium", "small", "base", "tiny")  # so bevorzugt, wenn mehrere Modelle da sind
IDLE = 900      # Sekunden, nach denen das Modell den Speicher wieder freigibt (rund 3 GB)
PATIENCE = 180  # länger braucht auch eine lange Aufnahme nicht


def _python() -> str | None:
    """Das Python, das mlx-whisper kennt. Der Befehl mlx_whisper nennt es in seiner ersten Zeile."""
    if chosen := os.environ.get("TRBSTFA_WHISPER_PYTHON"):
        return chosen
    if find_spec("mlx_whisper"):
        return sys.executable
    home = Path.home()
    for script in (shutil.which("mlx_whisper"), *sorted(home.glob("Library/Python/*/bin/mlx_whisper"), reverse=True),
                   home / ".local/bin/mlx_whisper", "/opt/homebrew/bin/mlx_whisper"):
        try:
            head = Path(script).read_text(encoding="utf-8")[:1000] if script else ""
        except (OSError, UnicodeDecodeError):
            continue
        # Bei langen Pfaden steht das Python in der zweiten Zeile: '''exec' "/pfad/python" "$0" "$@"
        found = re.match(r"#!/bin/sh\s+'''exec' \"?([^\"\n]+?)\"? \"\$0\"", head) or re.match(r"#!\s*(/\S*python\S*)", head)
        if found and Path(found[1]).exists():
            return found[1]
    return None


def _model() -> str | None:
    """Ordner eines Whisper-Modells für MLX, das schon auf dem Rechner liegt."""
    chosen = os.environ.get("TRBSTFA_WHISPER", "")
    if chosen and Path(chosen).is_dir():
        return chosen
    hub = Path(os.environ.get("HF_HUB_CACHE") or Path(os.environ.get("HF_HOME") or Path.home() / ".cache/huggingface") / "hub")
    found = [p.parent for kind in ("safetensors", "npz") for p in hub.glob(f"models--*whisper*/snapshots/*/weights.{kind}")
             if p.exists() and (p.parent / "config.json").exists() and ".en" not in p.parts[-4]]
    size = lambda p: next((i for i, s in enumerate(SIZES) if s in p.parts[-3]), len(SIZES))
    return str(min(found, key=size)) if found else None


class Mlx:
    """Vorhandenes mlx-whisper als kleines Hilfsprogramm. Es hält das Modell geladen, sonst kostet jeder Satz Sekunden."""

    def __init__(self, python: str, model: str):
        self.python, self.model = python, model
        self._process: subprocess.Popen | None = None
        self._lock, self._timer = threading.Lock(), None
        name = next((p for p in reversed(Path(model).parts) if "whisper" in p.lower() or "large" in p.lower()), "Whisper")
        self.name = name.rpartition("--")[2] or name

    def _start(self) -> subprocess.Popen:
        if self._process is None or self._process.poll() is not None:
            drop = {"PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "__PYVENV_LAUNCHER__", *(a.env for a in vault.ACCESS.values())}
            env = {k: v for k, v in os.environ.items() if k not in drop}
            env |= {"HF_HUB_OFFLINE": "1", "PATH": f"{env.get('PATH', '')}:/opt/homebrew/bin:/usr/local/bin"}
            self._process = subprocess.Popen([self.python, str(Path(__file__).with_name("whisper_helper.py")), self.model], env=env, text=True,
                                             encoding="utf-8", stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        return self._process

    def _ask(self, row: dict) -> str:
        with self._lock:
            if self._timer:
                self._timer.cancel()
            try:
                process = self._start()
                watchdog = threading.Timer(PATIENCE, process.kill)
                watchdog.start()
                try:
                    process.stdin.write(json.dumps(row) + "\n")
                    process.stdin.flush()
                    reply = json.loads(process.stdout.readline() or "{}")
                finally:
                    watchdog.cancel()
            except (OSError, ValueError) as exc:
                raise ProviderError("Das Diktieren hat nicht geklappt", str(exc)[:200]) from exc
            self._timer = threading.Timer(IDLE, self.stop)
            self._timer.daemon = True
            self._timer.start()
        if reply.get("fehler") == "ffmpeg":
            raise ProviderError("Diese Aufnahme kann ich nicht lesen", "Dafür fehlt das Programm ffmpeg")
        if "text" not in reply:
            raise ProviderError("Das vorhandene Whisper hat nicht geantwortet", reply.get("fehler", "")[:200])
        return reply["text"]

    def warm(self) -> None:
        self._ask({})

    def transcribe(self, path: str) -> str:
        return self._ask({"datei": str(path), "woerter": WORDS})

    def stop(self) -> None:
        with self._lock:
            process, self._process = self._process, None
            if process is not None:
                process.stdin.close()  # damit endet es von selbst
                try:
                    process.wait(5)
                except subprocess.TimeoutExpired:
                    process.kill()
                process.stdout.close()


class Faster:
    """faster-whisper im eigenen Python, auf jedem Rechner."""

    def __init__(self) -> None:
        self.model, self._loaded, self._lock = os.environ.get("TRBSTFA_WHISPER") or TURBO, None, threading.Lock()
        self.name = f"whisper-{self.model}"

    def warm(self, download: bool = False) -> None:
        with self._lock:
            if self._loaded is not None:
                return
            from faster_whisper import WhisperModel, download_model
            try:
                path = download_model(self.model, local_files_only=not download)
            except Exception as exc:  # noqa: BLE001 (je nach Version verschiedene Fehlerklassen)
                if download:
                    raise ProviderError("Das Modell zum Diktieren ließ sich nicht laden", str(exc).splitlines()[0][:200]) from exc
                raise ProviderError("Das Modell zum Diktieren fehlt noch", "Einmal laden: python -m trbstfa.assistant.transcribe") from exc
            self._loaded = WhisperModel(path, device="cpu", compute_type="int8")

    def transcribe(self, path: str) -> str:
        self.warm()
        with self._lock:
            segments, _ = self._loaded.transcribe(str(path), language="de", vad_filter=True, initial_prompt=WORDS, condition_on_previous_text=False)
            return " ".join(s.text.strip() for s in segments).strip()


_engine: Mlx | Faster | None = None


def engine() -> Mlx | Faster | None:
    """Womit hier diktiert wird. None, wenn weder ein fertiges Whisper noch faster-whisper da ist."""
    global _engine
    if _engine is None:
        python, model = _python(), _model()
        if python and model:
            _engine = Mlx(python, model)
        elif find_spec("faster_whisper"):
            _engine = Faster()
    return _engine


def warm() -> dict:
    """Lädt das Modell im Hintergrund, etwa wenn der Anwender auf das Mikrofon drückt."""
    found = engine()
    if found is None:
        return {"ok": False, "text": "Zum Sprechen fehlt Whisper auf diesem Rechner.", "hinweis": 'pip install -e ".[sprache]"'}

    def load() -> None:
        try:
            found.warm()
        except ProviderError:
            pass  # beim Diktieren kommt derselbe Fehler wieder, dann sieht ihn der Anwender
    threading.Thread(target=load, daemon=True, name="trbstfa-whisper").start()
    return {"ok": True, "text": f"{found.name} auf diesem Rechner", "hinweis": ""}


def transcribe(path: str) -> str:
    """Text einer Aufnahme (wav, webm, mp4 …). Leer, wenn niemand spricht."""
    found = engine()
    if found is None:
        raise ProviderError("Zum Sprechen fehlt Whisper auf diesem Rechner", 'pip install -e ".[sprache]"')
    return found.transcribe(path)


def main(argv: list[str]) -> int:
    try:
        found = engine()
        if isinstance(found, Faster):
            found.warm(download=True)
        print(transcribe(argv[0]) if argv or found is None else f"Bereit zum Diktieren mit {found.name}.")
        return 0
    except ProviderError as exc:
        print(f"{exc}. {exc.hint}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
