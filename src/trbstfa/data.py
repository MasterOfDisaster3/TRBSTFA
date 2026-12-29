"""Marktdaten ohne Broker-Konto.

Mit Schlüssel: Twelve Data (twelve.py), kostenlos und für den eigenen automatischen Handel erlaubt. Dann fragt der Bot Yahoo nicht mehr
nach Kursen. Rohstoffe, Volatilitätsindex und europäische Aktien fehlen dort im kostenlosen Zugang.
Ohne Schlüssel: öffentliche Chart-Schnittstelle von Yahoo Finance. Sie ist inoffiziell, und Yahoos Nutzungsbedingungen
erlauben automatisierte Abrufe nur mit Erlaubnis. Sie ist deshalb nur eine Übergangslösung.
"""

from __future__ import annotations

import csv
import json
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import net, twelve
from .models import Bar

_UA = {"user-agent": net.BOT}


def _get_json(url: str, timeout: float = 30.0, headers: dict | None = None) -> dict:
    req = urllib.request.Request(url, headers={**_UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def _closing_price(meta: dict, start: int, now: datetime) -> float | None:
    """Nach Börsenschluss fehlt bei Yahoo manchmal stundenlang nur der Schlusskurs der letzten Kerze. Der letzte reguläre
    Kurs steht dann schon in `meta`. Er zählt nur am selben Börsentag und nur, wenn der Handel vorbei ist."""
    price, seen = meta.get("regularMarketPrice"), meta.get("regularMarketTime")
    if not price or not seen:
        return None
    zone = ZoneInfo(meta.get("exchangeTimezoneName") or "America/New_York")
    last, day = datetime.fromtimestamp(seen, zone), datetime.fromtimestamp(start, zone).date()
    closed = now - last > timedelta(minutes=45) or (zone.key == "America/New_York" and last.hour >= 16)  # 45 Min.: auch an kurzen Handelstagen
    return float(price) if last.date() == day and closed else None


def fetch_yahoo(symbol: str, range_: str = "5y", interval: str = "1d") -> list[Bar]:
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
        f"?range={range_}&interval={interval}&includePrePost=false"
    )
    data = _get_json(url)["chart"]["result"][0]
    quote = data["indicators"]["quote"][0]
    bars, stamps = [], data.get("timestamp", [])
    for i, ts in enumerate(stamps):
        o, h, l, c, v = (quote[k][i] for k in ("open", "high", "low", "close", "volume"))
        if c is None and interval == "1d" and i == len(stamps) - 1:
            c = _closing_price(data.get("meta") or {}, ts, datetime.now(timezone.utc))
        if None in (o, h, l, c):
            continue  # Lücken (Feiertage, unvollständige Kerzen) überspringen
        bars.append(Bar(datetime.fromtimestamp(ts, tz=timezone.utc), o, h, l, c, v or 0.0))
    return bars


def fetch_meta(symbol: str) -> dict:
    """Währung, Art und Name einer Aktie, wie Yahoo sie führt."""
    if twelve.key():
        return twelve.meta(symbol)
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?range=5d&interval=1d"
    meta = _get_json(url)["chart"]["result"][0]["meta"]
    return {"currency": meta.get("currency"), "type": meta.get("instrumentType"),
            "name": meta.get("longName") or meta.get("shortName") or symbol}


def parse_events(result: dict) -> list[dict]:
    """Splits und Dividenden aus einer Yahoo-Antwort, älteste zuerst."""
    raw = result.get("events") or {}
    day = lambda e: datetime.fromtimestamp(e["date"], tz=timezone.utc).date().isoformat()
    events = [{"type": "dividende", "day": day(e), "amount": e["amount"]} for e in (raw.get("dividends") or {}).values()]
    events += [{"type": "split", "day": day(e), "numerator": e["numerator"], "denominator": e["denominator"]}
               for e in (raw.get("splits") or {}).values()]
    return sorted(events, key=lambda e: (e["day"], e["type"]))


def fetch_events(symbol: str, range_: str = "5y") -> list[dict]:
    if twelve.key():
        return []  # kostet dort 20 Abrufe je Aktie; die Kurse sind schon um Splits bereinigt
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
           f"?range={range_}&interval=1d&events=div%2Csplits")
    return parse_events(_get_json(url)["chart"]["result"][0])


def fetch_bars(symbol: str) -> list[Bar]:
    return twelve.fetch(symbol) if twelve.key() else fetch_yahoo(symbol)


def fetch_long(symbol: str) -> list[Bar]:
    """Tageskerzen der letzten zehn Jahre, zum Entwickeln von Strategien (werkstatt.py)."""
    return twelve.fetch(symbol, "1d-lang") if twelve.key() else fetch_yahoo(symbol, "10y")


INTRADAY_RANGE = {"1m": "5d", "5m": "60d", "15m": "60d", "60m": "730d"}


def fetch_intraday(symbol: str, interval: str = "15m") -> list[Bar]:
    """Intraday-Kerzen (kostenlos nur begrenzt rückwirkend, siehe INTRADAY_RANGE)."""
    if twelve.key():
        return twelve.fetch(symbol, interval, twelve.RECENT)
    return fetch_yahoo(symbol, INTRADAY_RANGE[interval], interval)


def fetch_live(symbol: str, max_age: int = twelve.RECENT, urgent: bool = False) -> list[Bar]:
    """Minutenkerzen der letzten fünf Handelstage (US-Werte nahezu in Echtzeit, europäische Börsen meist
    15 Min. verzögert). Der Bot wertet Hoch und Tief seit der letzten Prüfung aus, auch wenn der Rechner Tage aus war.
    max_age (Sekunden) und urgent teilen bei Twelve Data das Kontingent ein, Yahoo liefert immer frisch."""
    if twelve.key():
        return twelve.live(symbol, max_age, urgent)
    return fetch_yahoo(symbol, "5d", "1m")


def save_csv(bars: list[Bar], path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time", "open", "high", "low", "close", "volume"])
        for b in bars:
            w.writerow([b.time.isoformat(), b.open, b.high, b.low, b.close, b.volume])


def load_csv(path: str | Path) -> list[Bar]:
    with open(path, newline="") as fh:
        return [
            Bar(datetime.fromisoformat(r["time"]), float(r["open"]), float(r["high"]),
                float(r["low"]), float(r["close"]), float(r["volume"]))
            for r in csv.DictReader(fh)
        ]
