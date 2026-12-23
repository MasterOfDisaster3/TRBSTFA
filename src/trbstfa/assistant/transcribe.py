"""Gesprochenes in Text, auf diesem Rechner. Die Aufnahme verlässt ihn nicht.

Nutzt Whisper über faster-whisper (pip install -e ".[sprache]"). Fehlt das Paket, lässt sich dieses Modul nicht
importieren, und die App zeigt keinen Knopf zum Sprechen. Das Sprachmodell (rund 1,6 GB) wird einmal geladen:

    python -m trbstfa.assistant.transcribe             # Modell laden
    python -m trbstfa.assistant.transcribe datei.webm  # zum Ausprobieren
"""

from __future__ import annotations

import os
import sys
import threading
from importlib.util import find_spec

from .session import ProviderError

if find_spec("faster_whisper") is None:
    raise ImportError('Zum Sprechen fehlt das Paket faster-whisper: pip install -e ".[sprache]"')

MODEL = os.environ.get("TRBSTFA_WHISPER", "large-v3-turbo")
# Whisper schreibt Fachwörter eher richtig, wenn sie im Text davor vorkommen
WORDS = "Es geht um Aktien: Stop-Loss, Take-Profit, RSI, Fibonacci, Retracement, Ichimoku, Elliott-Wellen, Widerstand, Unterstützung, Depot, Rendite."

_model = None
_lock = threading.Lock()


def prepare(download: bool = False) -> None:
    """Lädt das Modell in den Speicher. Nur mit `download` wird es aus dem Netz geholt."""
    global _model
    with _lock:
        if _model is not None:
            return
        from faster_whisper import WhisperModel, download_model
        try:
            path = download_model(MODEL, local_files_only=not download)
        except Exception as exc:  # noqa: BLE001 (je nach Version verschiedene Fehlerklassen)
            if download:
                raise ProviderError("Das Modell zum Diktieren ließ sich nicht laden", str(exc).splitlines()[0][:200]) from exc
            raise ProviderError("Das Modell zum Diktieren fehlt noch", "Einmal laden: python -m trbstfa.assistant.transcribe") from exc
        _model = WhisperModel(path, device="cpu", compute_type="int8")


def transcribe(path: str) -> str:
    """Text einer Aufnahme (webm, mp4, wav …). Leer, wenn niemand spricht."""
    prepare()
    with _lock:
        segments, _ = _model.transcribe(str(path), language="de", vad_filter=True, initial_prompt=WORDS, condition_on_previous_text=False)
        return " ".join(s.text.strip() for s in segments).strip()


def main(argv: list[str]) -> int:
    try:
        prepare(download=True)
        print(transcribe(argv[0]) if argv else "Bereit zum Diktieren.")
        return 0
    except ProviderError as exc:
        print(f"{exc}. {exc.hint}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
