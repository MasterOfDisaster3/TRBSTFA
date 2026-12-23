"""Marktdaten ohne Broker-Konto.

Mit Schlüssel: Alpaca für US-Aktien, kostenlos mit einem reinen Papierkonto. Tageskerzen möglichst von allen Börsen,
Minutenkerzen in Echtzeit nur von der Börse IEX. Dort läuft ein kleiner Teil des Handels, Hoch und Tief können leicht abweichen.
Ohne Schlüssel: öffentliche Chart-Schnittstelle von Yahoo Finance. Sie ist inoffiziell, und Yahoos Nutzungsbedingungen
erlauben automatisierte Abrufe nur mit Erlaubnis. Sie ist deshalb nur eine Übergangslösung.
Optional: Twelve Data mit eigenem Schlüssel (TRBSTFA_TWELVEDATA_KEY, kostenloser Plan verfügbar).
"""

from __future__ import annotations

import csv
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import net, vault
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
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
           f"?range={range_}&interval=1d&events=div%2Csplits")
    return parse_events(_get_json(url)["chart"]["result"][0])


def fetch_twelvedata(symbol: str, outputsize: int = 1250, interval: str = "1day") -> list[Bar]:
    key = vault.lookup("TRBSTFA_TWELVEDATA_KEY")
    if not key:
        raise RuntimeError("Der Schlüssel für Twelve Data fehlt")
    query = urllib.parse.urlencode(
        {"symbol": symbol, "interval": interval, "outputsize": outputsize, "apikey": key, "order": "ASC"}
    )
    data = _get_json(f"https://api.twelvedata.com/time_series?{query}")
    if data.get("status") != "ok":
        raise RuntimeError(data.get("message", "Twelve Data Fehler"))
    return [
        Bar(
            datetime.fromisoformat(v["datetime"]).replace(tzinfo=timezone.utc),
            float(v["open"]), float(v["high"]), float(v["low"]), float(v["close"]), float(v.get("volume", 0)),
        )
        for v in data["values"]
    ]


ALPACA = "https://data.alpaca.markets"
_US = re.compile(r"[A-Z]{1,5}(-[A-Z])?")
_NEW_YORK = ZoneInfo("America/New_York")


def alpaca_access(symbol: str) -> dict | None:
    """Zugang zu Alpaca. None, wenn ein Schlüssel fehlt oder es keine US-Aktie ist."""
    if not _US.fullmatch(symbol):
        return None
    key, secret = vault.lookup("APCA_API_KEY_ID"), vault.lookup("APCA_API_SECRET_KEY")
    return {"apca-api-key-id": key, "apca-api-secret-key": secret} if key and secret else None


def _alpaca(symbol: str, headers: dict, timeframe: str, start: datetime, end: datetime | None, feed: str) -> list[Bar]:
    query = {"symbols": symbol.replace("-", "."), "timeframe": timeframe, "start": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
             "adjustment": "split", "feed": feed, "limit": 10000}
    if end:
        query["end"] = end.strftime("%Y-%m-%dT%H:%M:%SZ")
    bars = []
    while True:
        page = _get_json(f"{ALPACA}/v2/stocks/bars?{urllib.parse.urlencode(query)}", headers=headers)
        for row in (page.get("bars") or {}).get(query["symbols"], []):
            bars.append(Bar(datetime.fromisoformat(row["t"].replace("Z", "+00:00")), *(float(row[k]) for k in "ohlcv")))
        if not page.get("next_page_token"):
            return bars
        query["page_token"] = page["next_page_token"]


def fetch_alpaca(symbol: str, headers: dict, timeframe: str = "1Day", days: int = 5 * 365) -> list[Bar]:
    """Kerzen aller Börsen, kostenlos nur mit 15 Minuten Abstand. Gibt das Konto sie nicht her, dann von IEX."""
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days)
    try:
        bars = _alpaca(symbol, headers, timeframe, start, now - timedelta(minutes=16), "sip")
    except urllib.error.HTTPError as exc:
        if exc.code != 403:
            raise
        bars = _alpaca(symbol, headers, timeframe, start, None, "iex")
    return bars if timeframe == "1Day" else _session(bars)


def _session(bars: list[Bar]) -> list[Bar]:
    """Nur die reguläre Handelszeit in New York."""
    local = lambda b: b.time.astimezone(_NEW_YORK)
    return [b for b in bars if (9, 30) <= (local(b).hour, local(b).minute) < (16, 0)]


def fetch_bars(symbol: str, source: str = "auto") -> list[Bar]:
    if source == "auto":
        if access := alpaca_access(symbol):
            return fetch_alpaca(symbol, access)
        try:
            return fetch_yahoo(symbol)
        except Exception:
            if vault.lookup("TRBSTFA_TWELVEDATA_KEY") and "=" not in symbol:
                return fetch_twelvedata(symbol)
            raise
    if source == "yahoo":
        return fetch_yahoo(symbol)
    if source == "twelvedata":
        return fetch_twelvedata(symbol)
    raise ValueError(f"Unbekannte Datenquelle: {source}")


INTRADAY_RANGE = {"1m": "5d", "5m": "60d", "15m": "60d", "60m": "730d"}


def fetch_intraday(symbol: str, interval: str = "15m") -> list[Bar]:
    """Intraday-Kerzen (kostenlos nur begrenzt rückwirkend, siehe INTRADAY_RANGE)."""
    if access := alpaca_access(symbol):
        frame = {"60m": "1Hour"}.get(interval, interval.replace("m", "Min"))
        return fetch_alpaca(symbol, access, frame, int(INTRADAY_RANGE[interval][:-1]))
    return fetch_yahoo(symbol, INTRADAY_RANGE[interval], interval)


def fetch_live(symbol: str) -> list[Bar]:
    """Minutenkerzen des laufenden Handelstags (US-Werte nahezu in Echtzeit, europäische Börsen meist
    15 Min. verzögert). Der Bot wertet Hoch und Tief seit der letzten Prüfung aus."""
    if access := alpaca_access(symbol):
        bars = _session(_alpaca(symbol, access, "1Min", datetime.now(timezone.utc) - timedelta(days=5), None, "iex"))
        return [b for b in bars if b.time.date() == bars[-1].time.date()]  # wie bei Yahoo: der letzte Handelstag
    return fetch_yahoo(symbol, "1d", "1m")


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
