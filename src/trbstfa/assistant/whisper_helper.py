"""Läuft als eigenes Programm im Python eines vorhandenen mlx-whisper und behält dessen Modell im Speicher.

transcribe.py startet es und schickt je Aufnahme eine Zeile JSON, zurück kommt eine Zeile mit dem Text. Hier steht deshalb
nichts aus TRB-STFA, und es muss auch mit dem alten Python von macOS (3.9) gehen.
"""

import json
import os
import sys
import wave

RATE = 16000
BLOCK = RATE * 30 // 1000  # 30 Millisekunden
LOUD = 0.005               # leiser spricht niemand ins Mikrofon
PHANTOMS = ("Untertitel der Amara", "Untertitelung des ZDF", "Untertitel im Auftrag", "fürs Zuschauen")  # aus Fernsehen und Videos gelernt
SPOKEN = 5                 # so viele Blöcke müssen lauter sein, sonst war es nur ein Knacken


def sound(path):
    """Aufnahme als Zahlenreihe. WAV aus der App liest Python selbst, alles andere braucht ffmpeg."""
    import numpy as np
    try:
        with wave.open(path, "rb") as f:
            if (f.getframerate(), f.getnchannels(), f.getsampwidth()) == (RATE, 1, 2):
                return np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768.0
    except (wave.Error, EOFError):
        pass
    from mlx_whisper.audio import load_audio
    return np.array(load_audio(path))


def silent(audio):
    """In der Stille erfindet Whisper Sätze wie „Vielen Dank.“, deshalb hört es nur zu, wenn jemand spricht."""
    import numpy as np
    blocks = audio[:len(audio) // BLOCK * BLOCK].reshape(-1, BLOCK)
    return int((np.sqrt((blocks ** 2).mean(axis=1)) > LOUD).sum()) < SPOKEN


def sure(part):
    """Was Whisper selbst für unsicher hält oder immer nur wiederholt, hat niemand gesagt."""
    return part.get("avg_logprob", 0) > -1 and part.get("compression_ratio", 0) < 2.4


def text(audio, model, words):
    import mlx_whisper
    found = mlx_whisper.transcribe(audio, path_or_hf_repo=model, language="de", initial_prompt=words, condition_on_previous_text=False)
    said = "".join(p["text"] for p in found["segments"] if sure(p)).strip()
    return "" if any(p in said for p in PHANTOMS) else said


def answer(row, model):
    if row.get("datei"):
        audio = sound(row["datei"])
        return "" if silent(audio) else text(audio, model, row["woerter"])
    import numpy as np
    text(np.zeros(RATE, np.float32), model, None)  # lädt das Modell, bevor der Anwender fertig gesprochen hat
    return ""


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != here]  # sonst verdecken Nachbardateien fremde Pakete
    out = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)  # was die Pakete ausgeben, darf nicht zwischen die Antworten geraten
    for line in sys.stdin:
        try:
            reply = {"text": answer(json.loads(line), sys.argv[1])}
        except FileNotFoundError as exc:
            reply = {"fehler": "ffmpeg" if exc.filename == "ffmpeg" else str(exc)}
        except Exception as exc:
            reply = {"fehler": "%s: %s" % (type(exc).__name__, exc)}
        out.write(json.dumps(reply) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
