"""Kurse von Twelve Data, sparsam genug für den kostenlosen Zugang: 800 Abrufe am Tag, 8 je Minute, einer je Aktie.

- Jeder Abruf landet in einem Zwischenspeicher, den Bot und App gemeinsam nutzen. Außerhalb der Börsenzeit kommt nichts Neues dazu,
  also fragt dort auch niemand.
- Zur Börsenzeit bekommen gehaltene Aktien alle fünf Minuten neue Kurse, denn daran hängen Stop und Ziel. Bei mehr als vier
  gehaltenen Aktien wird der Abstand größer. Alle anderen Aktien sind nur dran, wenn der Bot über Käufe entscheidet.
- Ab SPARE Abrufen am Tag sind bis Börsenschluss nur noch die gehaltenen Aktien erlaubt. Danach reicht der Rest für die Tageskerzen.
Zeigt ein Abruf später mehrere Minutenkerzen auf einmal, prüft der Bot die Orders gegen alle seit der letzten Prüfung.
"""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
import urllib.parse
from contextlib import contextmanager
from dataclasses import astuple
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import vault
from .models import Bar

URL = "https://api.twelvedata.com"
PER_DAY, PER_MINUTE, SPARE = 790, 7, 550
RECENT, IDLE = 240, 65 * 60  # Sekunden; der Takt des Bots ist 300 s, entschieden wird alle 60 Min.
NEW_YORK = ZoneInfo("America/New_York")
FRAMES = {"1d": ("1day", 1250), "60m": ("1h", 3500), "15m": ("15min", 1600), "5m": ("5min", 4700), "1m": ("1min", 1950)}
_US = re.compile(r"[A-Z]{1,5}(-[A-Z])?")
_OTHER = {"EURUSD=X": "EUR/USD"}


def key() -> str:
    return vault.lookup("TRBSTFA_TWELVEDATA_KEY")


def folder() -> Path:
    if path := os.environ.get("TRBSTFA_CACHE_DIR"):
        return Path(path)
    return Path.home() / ("Library/Caches" if sys.platform == "darwin" else ".cache") / "trbstfa"


def held_every(count: int) -> int:
    """Abstand in Sekunden für gehaltene Aktien: höchstens 400 Abrufe an einem Börsentag mit 6,5 Stunden."""
    return max(RECENT, round(6.5 * 3600 * count / 400))


def last_close(now: datetime) -> datetime:
    """Letzter Börsenschluss in New York, zehn Minuten Nachlauf. Feiertage kosten höchstens einen überflüssigen Abruf."""
    t = now.astimezone(NEW_YORK)
    close = t.replace(hour=16, minute=10, second=0, microsecond=0)
    if t < close:
        close -= timedelta(days=1)
    while close.weekday() > 4:
        close -= timedelta(days=1)
    return close


def session_open(now: datetime) -> bool:
    t = now.astimezone(NEW_YORK)
    return t.weekday() < 5 and (9, 30) <= (t.hour, t.minute) < (16, 10)


def fresh(saved: datetime, now: datetime, max_age: int | None) -> bool:
    """max_age None: Tageskerzen, sie ändern sich erst mit dem Börsenschluss."""
    if saved < last_close(now):
        return False
    return max_age is None or not session_open(now) or (now - saved).total_seconds() < max_age


@contextmanager
def _locked(path: Path):
    """Bot und App laufen gleichzeitig und teilen sich das Kontingent."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+", encoding="utf-8") as fh:
        try:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX)
        except ImportError:  # Windows: ohne Sperre, dort zählt notfalls der Anbieter
            pass
        yield fh


def _spend(urgent: bool, sleep=time.sleep) -> None:
    """Bucht einen Abruf. Wartet, wenn die letzte Minute voll ist, und lehnt ab, wenn der Tag voll ist."""
    while True:
        with _locked(folder() / "twelvedata-abrufe.json") as fh:
            fh.seek(0)
            try:
                calls = json.loads(fh.read() or "[]")
            except ValueError:
                calls = []
            now = datetime.now(timezone.utc).timestamp()
            calls = [c for c in calls if c >= now - now % 86400]  # der Anbieter zählt ab Mitternacht UTC
            if len(calls) >= PER_DAY:
                raise RuntimeError("Tageskontingent von Twelve Data aufgebraucht")
            if len(calls) >= SPARE and not urgent and session_open(datetime.fromtimestamp(now, timezone.utc)):
                raise RuntimeError("Rest des Tageskontingents von Twelve Data ist für gehaltene Aktien reserviert")
            recent = [c for c in calls if c > now - 61]
            if len(recent) < PER_MINUTE:
                calls.append(now)
                fh.seek(0)
                fh.truncate()
                fh.write(json.dumps(calls))
                return
        sleep(max(0.5, recent[0] + 61 - now))


def _ask(path: str, **params) -> dict:
    from .data import _get_json
    data = _get_json(f"{URL}/{path}?{urllib.parse.urlencode(params)}", headers={"authorization": f"apikey {key()}"})
    if data.get("status") != "ok":
        raise RuntimeError(f"Twelve Data: {data.get('message', 'keine Antwort')}".replace(key(), "…")[:200])
    return data


def _download(symbol: str, interval: str) -> list[Bar]:
    # Mit Land, weil es dasselbe Kürzel an mehreren Börsen gibt
    where = {"symbol": _OTHER[symbol]} if symbol in _OTHER else {"symbol": symbol.replace("-", "."), "country": "United States"}
    frame, size = FRAMES[interval]
    data = _ask("time_series", interval=frame, outputsize=size, order="ASC", timezone="UTC", **where)
    bars = []
    for v in data["values"]:
        when = datetime.fromisoformat(v["datetime"]).replace(tzinfo=timezone.utc)
        if interval == "1d":
            when = when.replace(hour=14, minute=30)  # wie bei Yahoo: mitten am Tag, damit das Datum in jeder Zeitzone stimmt
        bars.append(Bar(when, *(float(v[k]) for k in ("open", "high", "low", "close")), float(v.get("volume") or 0)))
    return bars


def fetch(symbol: str, interval: str = "1d", max_age: int | None = None, urgent: bool = False) -> list[Bar]:
    if not (_US.fullmatch(symbol) or symbol in _OTHER):
        raise ValueError(f"{symbol}: im kostenlosen Zugang von Twelve Data nicht enthalten")
    path = folder() / f"{re.sub(r'[^A-Z0-9-]', '_', symbol)}-{interval}.json"
    now = datetime.now(timezone.utc)
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        bars = [Bar(datetime.fromisoformat(r[0]), *r[1:]) for r in saved["bars"]]
        if bars and fresh(datetime.fromisoformat(saved["time"]), now, max_age):
            return bars
    except (OSError, ValueError, KeyError, TypeError):
        pass
    _spend(urgent)
    bars = _download(symbol, interval)
    tmp = path.with_suffix(f".{os.getpid()}-{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps({"time": now.isoformat(), "bars": [[b.time.isoformat(), *astuple(b)[1:]] for b in bars]}), encoding="utf-8")
    tmp.replace(path)
    return bars


def live(symbol: str, max_age: int = RECENT, urgent: bool = False) -> list[Bar]:
    """Minutenkerzen des letzten Handelstags."""
    bars = fetch(symbol, "1m", max_age, urgent)
    return [b for b in bars if b.time.date() == bars[-1].time.date()]


def meta(symbol: str) -> dict:
    """Währung, Art und Name einer Aktie in der Form, die Yahoo liefert."""
    name = symbol.replace("-", ".")
    _spend(urgent=False)
    for hit in _ask("symbol_search", symbol=name, outputsize=30)["data"]:
        if hit["symbol"] == name and hit["country"] == "United States":
            kind = hit["instrument_type"]
            return {"currency": hit["currency"], "type": "ETF" if kind == "ETF" else "EQUITY" if "Stock" in kind else kind.upper(),
                    "name": hit["instrument_name"]}
    raise ValueError(f"{symbol}: bei Twelve Data nicht als US-Aktie geführt")
