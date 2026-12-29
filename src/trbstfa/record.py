"""Trainingsdaten: hält fest, was der Bot bei jeder Entscheidung wusste und was danach geschah.

Zweck: Später lässt sich damit ein eigenes Modell trainieren oder ein Sprachmodell gegen echte Fälle testen.
Alles liegt nur lokal (Standard: data/training neben dem state-Ordner) und wird nie nach GitHub geschoben:
Schlagzeilen und Kursdaten gehören Dritten, und das Repo ist öffentlich.

Dateien (JSON Lines, eine Zeile je Ereignis, nur anhängen):
  decisions-JJJJ-MM  Wissensstand je Strategieentscheidung, auch wenn nicht gehandelt wurde
  entscheider-JJJJ-MM  Antworten des Entscheidungsmodells je Nachricht, neben der heutigen Nachrichtenprüfung (Schattenbetrieb)
  welt-JJJJ-MM       Weltnachrichten mit Tragweite und betroffenen Aktien (Schattenbetrieb)
  weltwirkung-JJJJ-MM  je wichtiger Weltnachricht und betroffener Aktie eine Zeile, damit das Ergebnis nachgetragen wird
  news-JJJJ-MM       alle neuen Schlagzeilen samt Vorfilter und Bewertung
  llm-JJJJ-MM        jede Anfrage an das Sprachmodell mit Rohantwort und Dauer
  prompts            Systemtexte zu den Anfragen (über prompt_id verknüpft)
  outcomes-JJJJ-MM   Kursentwicklung 1, 5 und 20 Handelstage nach jeder Entscheidung (über id verknüpft)
  trials-JJJJ-MM     jede im Labor getestete Strategie, auch die verworfenen, mit Trainings- und Testergebnis
  bars-1d, bars-1m   Kerzen, wie der Bot sie gesehen hat (Minutenkerzen gibt es sonst nur wenige Tage);
                     seen = Tag der Speicherung. Kurse sind nur um Splits bis zu diesem Tag bereinigt
  events             Splits und Dividenden, um ältere Kerzen umzurechnen
  code               Git-Commit des laufenden Programms: Ändert sich eine Formel, bleibt das erkennbar

Wichtig fürs Training: decisions enthält nur, was zu diesem Zeitpunkt bekannt war. Das Ergebnis steht
absichtlich getrennt in outcomes, damit kein Wissen aus der Zukunft in die Eingaben gerät.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .models import Bar
from .paths import data_dir
from .strategies import _rsi

SCHEMA = 1
HORIZONS = (1, 5, 20)


def default_dir(state: Path) -> Path:
    env = os.environ.get("TRBSTFA_DATA_DIR")
    return Path(env).expanduser() if env else data_dir(state) / "training"


def code_version() -> str | None:
    """Git-Commit des geladenen Programmcodes, "+" am Ende bei nicht eingecheckten Änderungen."""
    try:
        git = lambda *a: subprocess.run(["git", "-C", str(Path(__file__).parent), *a], capture_output=True, text=True,
                                        timeout=10, check=True).stdout.strip()
        return git("rev-parse", "--short=12", "HEAD") + ("+" if git("status", "--porcelain", "-uno") else "")
    except (OSError, subprocess.SubprocessError):
        return None


def _round(value, digits: int = 4):
    return None if value is None or not math.isfinite(value) else round(value, digits)


def _mid(bars: list[Bar], n: int) -> float | None:
    return (max(b.high for b in bars[-n:]) + min(b.low for b in bars[-n:])) / 2 if len(bars) >= n else None


def indicators(bars: list[Bar], provisional: bool = False) -> dict:
    """Kennzahlen aus Tageskerzen. provisional: Die letzte Kerze ist nur der aktuelle Kurs; Tagesspanne und
    Volumen kommen dann aus den fertigen Kerzen davor. Abstände in Prozent vom Kurs."""
    closes = [b.close for b in bars]
    done = bars[:-1] if provisional else bars
    n, price = len(closes), closes[-1]
    out: dict = {}
    for k in (1, 5, 20, 60):
        out[f"ret_{k}d_pct"] = _round((price / closes[-1 - k] - 1) * 100) if n > k else None
    for k in (5, 10, 20, 50, 100, 200):
        out[f"dist_sma{k}_pct"] = _round((price / (sum(closes[-k:]) / k) - 1) * 100) if n >= k else None
    for k in (2, 5, 14):
        out[f"rsi{k}"] = _round(_rsi(closes, k)[-1], 2) if n > k else None
    if n > 20:
        rets = [math.log(closes[i] / closes[i - 1]) for i in range(n - 20, n)]
        m = sum(rets) / 20
        out["vol20_ann_pct"] = _round(math.sqrt(sum((r - m) ** 2 for r in rets) / 19 * 252) * 100, 2)
        mean = sum(closes[-20:]) / 20
        sd = math.sqrt(sum((c - mean) ** 2 for c in closes[-20:]) / 20)
        out["bollinger_z"] = _round((price - mean) / sd) if sd else None
    if len(done) > 14:
        tr = [max(b.high - b.low, abs(b.high - a.close), abs(b.low - a.close)) for a, b in zip(done[-15:-1], done[-14:])]
        out["atr14_pct"] = _round(sum(tr) / 14 / price * 100)
    if len(done) > 20:
        avg = sum(b.volume for b in done[-21:-1]) / 20
        out["volume_ratio20"] = _round(done[-1].volume / avg) if avg else None
    if n > 26:
        def ema(k):
            e = closes[0]
            for c in closes[1:]:
                e += (c - e) * 2 / (k + 1)
            return e
        out["macd_pct"] = _round((ema(12) - ema(26)) / price * 100)
    window = bars[-252:]
    out["dist_high252_pct"] = _round((price / max(b.high for b in window) - 1) * 100)
    out["dist_low252_pct"] = _round((price / min(b.low for b in window) - 1) * 100)
    # Fibonacci: Rücksetzer im Bereich der letzten 60 Kerzen (0 = Hoch, 1 = Tief; Marken 0,236/0,382/0,5/0,618/0,786)
    if n >= 60:
        last = bars[-60:]
        hi, lo = max(range(60), key=lambda i: last[i].high), min(range(60), key=lambda i: last[i].low)
        span = last[hi].high - last[lo].low
        out["fib_retracement60"] = _round((last[hi].high - price) / span) if span else None
        out["fib_swing60"] = "auf" if lo < hi else "ab"
    # Ichimoku: Wandlungs- und Basislinie sowie die heute gültige Wolke (vor 26 Kerzen berechnet)
    tenkan, kijun = _mid(bars, 9), _mid(bars, 26)
    past = bars[:-26]
    pt, pk, span_b = _mid(past, 9), _mid(past, 26), _mid(past, 52)
    if tenkan and kijun:
        out["ichimoku_tenkan_pct"], out["ichimoku_kijun_pct"] = (_round((price / v - 1) * 100) for v in (tenkan, kijun))
    if pt and pk and span_b:
        span_a = (pt + pk) / 2
        out["ichimoku_cloud"] = "ueber" if price > max(span_a, span_b) else "unter" if price < min(span_a, span_b) else "in"
    return out


class Recorder:
    """Schreibt die Dateien. Ein Fehler beim Schreiben darf den Handel nie stören."""

    def __init__(self, directory: Path, state: Path | None = None):
        self.dir = Path(directory).resolve()
        if state is not None and self.dir.is_relative_to(Path(state).resolve()):
            raise ValueError("Trainingsdaten dürfen nicht im state-Ordner liegen, der wird öffentlich hochgeladen")
        self.dir.mkdir(parents=True, exist_ok=True)
        self._last: dict[str, tuple] = {}
        self._prompts: set[str] | None = None
        self.code = code_version()  # beim Start gelesen: der Stand, der wirklich läuft

    def _file(self, name: str, monthly: bool = True, when: datetime | None = None) -> Path:
        when = when or datetime.now(timezone.utc)
        return self.dir / (f"{name}-{when:%Y-%m}.jsonl" if monthly else f"{name}.jsonl")

    def _append(self, path: Path, rows: list[dict]) -> None:
        if rows:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write("".join(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in rows))

    @staticmethod
    def read(path: Path) -> list[dict]:
        rows = []
        if path.exists():
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        continue  # abgebrochene Zeile, z. B. nach Stromausfall
        return rows

    def write(self, name: str, row: dict) -> None:
        try:
            now = datetime.now(timezone.utc)
            self._append(self._file(name, when=now), [{"v": SCHEMA, "time": now.isoformat(), "code": self.code, **row}])
        except Exception as exc:
            print(f"Trainingsdaten ({name}) nicht gespeichert: {exc}", file=sys.stderr, flush=True)

    def decision(self, row: dict) -> None:
        """Unveränderte Wiederholungen (z. B. vor Börsenöffnung, gleicher Kursstand) werden nicht doppelt gespeichert."""
        key = (row["price_time"], row["strategy"], row["signal"], row["why"], row["position"].get("qty"))
        if not row["fills"] and self._last.get(row["symbol"]) == key:
            return
        self._last[row["symbol"]] = key
        self.write("decisions", {"id": f"{row['symbol']}-{time.time_ns()}", **row})

    def llm(self, model: str, system: str, user: str, answer: str | None, error: str | None, seconds: float) -> None:
        prompt_id = hashlib.sha256(system.encode()).hexdigest()[:12]
        try:
            path = self._file("prompts", monthly=False)
            if self._prompts is None:
                self._prompts = {r["prompt_id"] for r in self.read(path)}
            if prompt_id not in self._prompts:
                self._append(path, [{"prompt_id": prompt_id, "system": system}])
                self._prompts.add(prompt_id)
        except Exception as exc:
            print(f"Trainingsdaten (prompts) nicht gespeichert: {exc}", file=sys.stderr, flush=True)
        self.write("llm", {"model": model, "prompt_id": prompt_id, "user": user, "answer": answer, "error": error,
                           "seconds": round(seconds, 2)})

    def trials(self, rows: list[dict], days: dict[str, list[str]], trigger: str, fees) -> None:
        """Versuchsprotokoll eines Laborlaufs. range: erster Trainingstag, erster Testtag, letzter Tag."""
        try:
            now = datetime.now(timezone.utc)
            head = {"v": SCHEMA, "time": now.isoformat(), "code": self.code, "run": f"lab-{time.time_ns()}",
                    "trigger": trigger, "fees": repr(fees)}
            out = []
            for r in rows:
                d, (start, split, end) = days[r["symbol"]], r["range"]
                out.append({**head, **r, "range": [d[start], d[split], d[end - 1]],
                            "train_days": split - start, "test_days": end - split})
            self._append(self._file("trials", when=now), out)
        except Exception as exc:
            print(f"Trainingsdaten (trials) nicht gespeichert: {exc}", file=sys.stderr, flush=True)

    def events(self, symbol: str, events: list[dict]) -> int:
        path = self._file("events", monthly=False)
        key = lambda e: tuple(e.get(k) for k in ("s", "type", "day", "amount", "numerator", "denominator"))
        known = {key(e) for e in self.read(path)}
        seen = datetime.now(timezone.utc).date().isoformat()
        new = [e for e in ({"s": symbol, **e, "seen": seen} for e in events) if key(e) not in known]
        self._append(path, new)
        return len(new)

    def bars(self, timeframe: str, symbol: str, bars: list[Bar]) -> int:
        """Nur Kerzen anhängen, die neuer sind als die zuletzt gespeicherte."""
        index_path = self.dir / "bars-index.json"
        index = json.loads(index_path.read_text()) if index_path.exists() else {}
        key = f"{timeframe}:{symbol}"
        new = [b for b in bars if b.time.isoformat() > index.get(key, "")]
        if new:
            seen = datetime.now(timezone.utc).date().isoformat()
            self._append(self._file(f"bars-{timeframe}", monthly=False), [
                {"s": symbol, "t": b.time.isoformat(), "o": _round(b.open), "h": _round(b.high), "l": _round(b.low),
                 "c": _round(b.close), "v": b.volume, "seen": seen} for b in new])
            index[key] = new[-1].time.isoformat()
            tmp = index_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(index))
            tmp.replace(index_path)
        return len(new)

    def label_outcomes(self, fetch, now: datetime | None = None) -> int:
        """Trägt nach, was 1, 5 und 20 Handelstage nach jeder Entscheidung geschah."""
        now = now or datetime.now(timezone.utc)
        months = sorted({(now - timedelta(days=d)).strftime("%Y-%m") for d in range(0, 63)})
        decisions = [r for name in ("decisions", "entscheider", "weltwirkung") for m in months
                     for r in self.read(self.dir / f"{name}-{m}.jsonl") if r.get("price")]
        done = {(r["id"], r["days"]) for m in months for r in self.read(self.dir / f"outcomes-{m}.jsonl")}
        cache: dict[str, dict] = {}

        def daily(symbol):
            if symbol not in cache:
                try:
                    bars = fetch(symbol)
                    cache[symbol] = {"bars": bars, "pos": {b.time.date().isoformat(): i for i, b in enumerate(bars)}}
                except Exception:
                    cache[symbol] = {"bars": [], "pos": {}}
            return cache[symbol]

        rows = []
        for d in decisions:
            if all((d["id"], h) in done for h in HORIZONS):
                continue
            data, day = daily(d["symbol"]), d["price_time"][:10]
            at, prev = data["pos"].get(day), data["pos"].get(d.get("prev_day"))
            if at is None and "news_time" in d:  # Nachricht am Wochenende oder Feiertag: letzter Handelstag davor
                at = max((i for t, i in data["pos"].items() if t < day), default=None)
            if at is None:
                continue
            # Aktiensplits: gespeicherten Kurs auf die heutige Kursreihe umrechnen
            scale = data["bars"][prev].close / d["prev_close"] if prev is not None and d.get("prev_close") else 1.0
            price = d["price"] * scale
            for h in HORIZONS:
                if (d["id"], h) in done or at + h >= len(data["bars"]):
                    continue
                path = data["bars"][at + 1:at + h + 1]
                spy = daily("SPY")
                s0, s1 = spy["pos"].get(day), spy["pos"].get(path[-1].time.date().isoformat())
                rows.append({"v": SCHEMA, "id": d["id"], "symbol": d["symbol"], "days": h,
                             "until": path[-1].time.date().isoformat(),
                             "return_pct": _round((path[-1].close / price - 1) * 100),
                             "max_up_pct": _round((max(b.high for b in path) / price - 1) * 100),
                             "max_down_pct": _round((min(b.low for b in path) / price - 1) * 100),
                             "spy_return_pct": _round((spy["bars"][s1].close / spy["bars"][s0].close - 1) * 100)
                             if s0 is not None and s1 is not None else None})
        self._append(self._file("outcomes", when=now), rows)
        return len(rows)

    def end_of_day(self, watchlist: list[str], fetch, fetch_minutes, fetch_events=None) -> None:
        """Nach Börsenschluss: Kerzen sichern und Ergebnisse nachtragen."""
        from .research import MACRO
        for symbol in dict.fromkeys([*watchlist, *MACRO]):
            jobs = [("1d", fetch)] + ([("1m", fetch_minutes)] if symbol in watchlist else [])
            for timeframe, source in jobs:
                try:
                    self.bars(timeframe, symbol, source(symbol))
                except Exception as exc:
                    print(f"Kerzen {timeframe} {symbol} nicht gespeichert: {exc}", file=sys.stderr, flush=True)
            if fetch_events is not None and symbol in watchlist:
                try:
                    self.events(symbol, fetch_events(symbol))
                except Exception as exc:
                    print(f"Splits/Dividenden {symbol} nicht gespeichert: {exc}", file=sys.stderr, flush=True)
        try:
            self.label_outcomes(fetch)
        except Exception as exc:
            print(f"Ergebnisse nicht nachgetragen: {exc}", file=sys.stderr, flush=True)

    def status(self) -> str:
        lines = [f"Trainingsdaten in {self.dir}"]
        for path in sorted(self.dir.glob("*.jsonl")):
            with open(path, "rb") as fh:
                count = sum(1 for _ in fh)
            lines.append(f"  {path.name}: {count} Zeilen, {path.stat().st_size / 1e6:.2f} MB")
        return "\n".join(lines)


class RecordingBrain:
    """Reicht Anfragen an das Sprachmodell durch und schreibt Frage, Rohantwort und Dauer mit."""

    def __init__(self, inner, recorder: Recorder):
        self._inner, self._recorder = inner, recorder

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def _complete(self, system: str, user: str) -> str:
        started = time.monotonic()
        model = getattr(self._inner, "model", type(self._inner).__name__)
        try:
            answer = self._inner._complete(system, user)
        except Exception as exc:
            self._recorder.llm(model, system, user, None, str(exc)[:300], time.monotonic() - started)
            raise
        self._recorder.llm(model, system, user, answer, None, time.monotonic() - started)
        return answer
