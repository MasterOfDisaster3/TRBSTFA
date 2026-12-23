"""Schattenbetrieb des Entscheiders: Er entscheidet bei jeder neuen Nachricht mit, der Bot führt nichts davon aus.

Gelesen wird nur, was der Bot ohnehin mitschreibt (news-JJJJ-MM.jsonl), geschrieben nur entscheider-JJJJ-MM.jsonl im selben
privaten Ordner. Jede Zeile enthält beide Antworten, die der heutigen Nachrichtenprüfung und die des Entscheiders.
Der Tagesabschluss trägt später nach, was der Kurs danach machte. Damit lässt sich messen, wer besser lag.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .decider import COMPANY, Situation, SystemOne, decide, settings_for, _words
from .tuning import default_path, value_of

MAX_AGE = timedelta(hours=2)   # ältere Nachrichten nach einer Pause nicht nachträglich bewerten
MAX_SECONDS = 60               # je Durchlauf, damit die Kursprüfung alle 5 Minuten pünktlich bleibt


def find_reports(symbol: str, headlines: list[dict], timeout: float = 15.0) -> list[dict]:
    """Sucht weitere Meldungen zum selben Ereignis (Google News, mit Herausgeber)."""
    name = re.sub(r"\(.*\)|^the ", "", COMPANY.get(symbol, symbol)).strip()
    own, out = _words(name) | {symbol.lower()}, []
    for h in headlines[:2]:
        words = [w for w in re.findall(r"[A-Za-z0-9]{3,}", h["title"]) if w.lower() in _words(h["title"]) - own][:5]
        url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
            {"q": f'"{name}" {" ".join(words)} when:3d', "hl": "en-US", "gl": "US", "ceid": "US:en"})
        req = urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0 (trbstfa paper-trading bot)"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            out += parse_reports(resp.read())
    return out


def parse_reports(xml: bytes, limit: int = 8) -> list[dict]:
    found = []
    for it in ET.fromstring(xml).iter("item"):
        source = (it.findtext("source") or "").strip()
        title = (it.findtext("title") or "").strip().removesuffix(f" - {source}")
        if title and source:
            found.append({"title": title[:300], "source": source[:80]})
    return found[:limit]


def _json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def dates_for(state: Path, symbol: str, today) -> list[dict]:
    """Bekannte Firmentermine ab heute, aus ipo.json und data/termine.json."""
    rows = _json(state / "ipo.json").get(symbol, {}).get("events", []) + _json(state.resolve().parent / "data" / "termine.json").get(symbol, [])
    out = []
    for r in rows:
        try:
            days = (datetime.fromisoformat(r["date"]).date() - today).days
        except (KeyError, TypeError, ValueError):
            continue
        if 0 <= days <= 60:
            out.append({"date": r["date"], "what": str(r.get("what", ""))[:120], "days": days})
    return sorted(out, key=lambda r: r["days"])


def advice_for(state: Path, symbol: str, today) -> tuple[dict | None, dict | None]:
    """Rat des mathematischen Systems (data/berater.json): einmal vollständig fürs Protokoll, einmal für das Modell.

    Das Modell sieht nur Aussagen, die ihren vorab festgelegten Prüfplan bestanden haben ("geprueft": true, je Aussage).
    Stände älter als vier Tage (langes Wochenende) zählen nicht."""
    data = _json(state.resolve().parent / "data" / "berater.json")
    try:
        advice = data["aktien"][symbol]
        if not 0 <= (today - datetime.fromisoformat(data["stand"]).date()).days <= 4:
            return None, None
        proven = {k: {x: y for x, y in v.items() if x not in ("geprueft", "beispiele")}
                  for k, v in advice.items() if isinstance(v, dict) and v.get("geprueft") is True}
    except (KeyError, TypeError, ValueError, AttributeError):
        return None, None
    return advice, {"horizon_trading_days": data.get("horizont_tage"), **proven} if proven else None


def step(state: Path, recorder, now: datetime | None = None, model=None, research=find_reports) -> int:
    """Bewertet neue Nachrichten. Fehler dürfen den Handel nie stören. Gibt die Zahl der Entscheidungen zurück."""
    try:
        return _step(Path(state), recorder, now or datetime.now(timezone.utc), model, research)
    except Exception as exc:
        print(f"Entscheider (Schatten) übersprungen: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        return 0


def _step(state: Path, recorder, now: datetime, model, research) -> int:
    if recorder is None:
        return 0
    if model is None:
        name = value_of(default_path(state), "entscheider.modell")
        if not name:
            return 0
        model = SystemOne(name, timeout=30)
    months = sorted({now.strftime("%Y-%m"), (now - MAX_AGE).strftime("%Y-%m")})
    done = {r["news_time"] for m in months for r in recorder.read(recorder.dir / f"entscheider-{m}.jsonl")}
    fresh = [r for m in months for r in recorder.read(recorder.dir / f"news-{m}.jsonl")
             if r["time"] not in done and now - datetime.fromisoformat(r["time"]) < MAX_AGE and any(i.get("relevant") for i in r["items"])]
    broker, count, started = _json(state / "broker.json"), 0, time.time()
    for row in sorted(fresh, key=lambda r: r["time"], reverse=True):  # Neuestes zuerst, falls die Zeit nicht für alle reicht
        if time.time() - started > MAX_SECONDS:
            break
        symbol = row["symbol"]
        advice, proven = advice_for(state, symbol, now.date())
        situation = Situation(
            symbol, [i for i in row["items"] if i.get("relevant")], held=broker.get("positions", {}).get(symbol, {}).get("quantity", 0) > 0,
            strategy=row.get("context") or "", dates=dates_for(state, symbol, now.date()),
            advice=proven,
            instruction=value_of(default_path(state), "anweisung.entscheider", symbol))
        verdict = decide(model, situation, research, settings_for(state, symbol))
        recorder.write("entscheider", {
            "id": f"{symbol}-{time.time_ns()}", "news_time": row["time"], "price": broker.get("last_prices", {}).get(symbol),
            "price_time": now.isoformat(), "held": situation.held, "heute": {k: row.get(k) for k in ("decision", "by", "reason")},
            "items": situation.headlines, "evidence": situation.evidence, "dates": situation.dates, "berater": advice,
            "schatten": True, **verdict})
        count += 1
    return count
