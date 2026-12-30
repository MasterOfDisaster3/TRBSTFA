"""Die App: eine Oberfläche mit Übersicht, Portfolio, Chart, Verlauf, Strategie, KI-Chat und Profil.

Zwei Wege führen in dieselbe Oberfläche (assets/app.js):
- `AppServer` läuft auf dem eigenen Rechner (127.0.0.1, zufälliges Token) und liefert laufend frische Daten.
- `export_app` schreibt eine einzelne HTML-Datei ohne Server, zum Beispiel das tägliche Dashboard.

Depotzahlen kommen aus view.snapshot, damit Terminal, App und Dashboard dasselbe zeigen.
"""

from __future__ import annotations

import json
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse
from zoneinfo import ZoneInfo

from . import betrieb, mitteilungen, notes, strategien, view
from .account import Account
from .assistant.home import Home, broker_name
from .broker import accounts, profiles
from .chart import ASSETS, DECISION_TEXT, ChartData, _parse, assets, embed, fills_for, static_payload
from .paths import account_dir, broker_of
from .plan import next_check
from .regime import classify
from .strategies import readable
from .trades import MIN_RATIO, TOLERANCE, summary, trade_rows

AREAS = ("home", "portfolio", "chart", "history", "plan", "chat", "profile")
PORT = 47823  # fester Port, damit sich der Browser Einstellungen merkt; ist er belegt, nimmt das System einen freien
MAX_BODY = 25_000_000  # Sprachaufnahme
NEW_YORK = ZoneInfo("America/New_York")
FEED_ROWS = 100  # je Reiter im Verlauf
NAMES = {"SPY": "S&P 500", "SH": "S&P 500 Short", "PSQ": "Nasdaq 100 Short", "TSLA": "Tesla", "PLTR": "Palantir", "COIN": "Coinbase",
         "SMCI": "Super Micro"}


def name_of(symbol: str) -> str:
    from .news import NAMES as companies
    return NAMES.get(symbol) or (companies.get(symbol) or [symbol])[0]


# ---------------------------------------------------------------- Daten

def thin_curve(points: list[tuple[datetime, float]], now: datetime) -> list[list]:
    """Depotverlauf: die letzten drei Tage genau, davor ein Wert je Stunde, nach 60 Tagen einer je Tag."""
    kept: dict = {}
    for t, value in points:
        age = now - t
        key = t if age < timedelta(days=3) else t.replace(minute=0, second=0, microsecond=0) if age < timedelta(days=60) else t.date()
        kept[key] = [int(t.timestamp()), round(value, 2)]
    return sorted(kept.values())


def feed(state: Path, runner: dict) -> list[dict]:
    """Was außer den Trades passiert ist, neueste zuerst: Nachrichten, Widerlegungen, Änderungen des Labors."""
    seconds = lambda text: int(_parse(text).timestamp())
    out = [{"t": seconds(n["time"]), "kind": "nachricht", "symbol": n.get("symbol"), "title": DECISION_TEXT.get(n["decision"], n["decision"]),
            "text": n.get("reason", ""), "by": n.get("by", ""), "source": (n.get("headlines") or [{}])[0].get("title", ""),
            "acted": n["decision"] not in ("unveraendert", "nicht_gefragt")}
           for n in runner.get("news_log", []) if n.get("time") and n.get("decision") != "nicht_gefragt"]
    out += [{"t": seconds(f["time"]), "kind": "widerlegung", "symbol": f.get("symbol"), "text": f.get("reason", ""), "code": readable(f.get("strategy")),
             "title": "Strategie widerlegt" if f.get("widerlegt") else "Strategie bestätigt", "acted": bool(f.get("widerlegt"))}
            for f in runner.get("falsify_log", []) if f.get("time")]
    out += [{"t": seconds(h["time"]), "kind": "labor", "symbol": h.get("symbol"), "regime": h.get("regime"), "code": readable(h.get("weg") if h["action"] == "verworfen" else h.get("strategy")),
             "title": {"neu": "Neue Strategie", "verbessert": "Strategie verbessert", "verworfen": "Strategie verworfen"}[h["action"]],
             "text": h.get("note", ""), "acted": True}
            for h in strategien.history(view.load(state / "repertoire.json", {})) if h.get("action") in ("neu", "verbessert", "verworfen")]
    out.sort(key=lambda e: e["t"], reverse=True)
    news = [e for e in out if e["kind"] == "nachricht"]
    lab = [e for e in out if e["kind"] in ("labor", "widerlegung")]
    return sorted(news[:FEED_ROWS] + lab[:FEED_ROWS], key=lambda e: e["t"], reverse=True)  # getrennt gekürzt, sonst verdrängen Nachrichten das Labor


def thinker_feed(home: Home) -> list[dict]:
    """Was die KI selbst geändert hat. Nur für den eigenen Rechner: Die Gründe können Wünsche des Anwenders enthalten,
    die Seite ohne Server liegt aber im öffentlichen state-Ordner."""
    from .assistant.present import interventions
    return [{"t": int(e["time"].timestamp()), "kind": "ki", "symbol": e["symbol"] or None, "title": e["title"], "text": e["text"], "acted": True}
            for e in interventions(home)[:60]]


def _position(p: view.Position) -> dict:
    return {"symbol": p.symbol, "name": name_of(p.symbol), "qty": p.quantity, "avg": p.avg_price, "price": p.price, "value": p.value,
            "pnl": p.pnl, "pnl_pct": p.pnl_pct, "stop": p.stop, "target": p.target, "trail_pct": p.trailing_pct}


def winding_down(state: Path) -> list[dict]:
    """Was nach einem Brokerwechsel noch im früheren Konto liegt."""
    folders = accounts.winding_down(state, broker_of(state))
    return [{"broker": profiles.get(broker_of(f)).name, "verkaufen": bool((view.load(f / "runner.json", {}).get("auslauf") or {}).get("verkaufen")),
             "positionen": [_position(p) for p in view.snapshot(f).positions]} for f in folders]


def account(state: Path, now: datetime) -> dict:
    """Alles, was ohne Kursabruf feststeht: Konto, Portfolio, Trades, Ereignisse, Einstellungen."""
    from .risk_profile import profile
    snap, runner, rows = view.snapshot(state), view.load(state / "runner.json", {}), trade_rows(state)
    prof, latest = profile(snap.risk_level), {}
    for row in rows:
        if row["side"] == "kauf":
            latest[row["symbol"]] = row
    return {
        "exists": snap.exists, "start": snap.start, "start_date": snap.start_date, "cash": snap.cash, "total": snap.total,
        "invested": snap.total - snap.cash, "pnl": snap.pnl, "return_pct": snap.return_pct, "day_change": snap.day_change,
        "drawdown_pct": snap.max_drawdown_pct, "fx": snap.fx_to_eur, "halt": snap.loss_halt, "stale": snap.stale,
        "updated": int(snap.updated.timestamp()) if snap.updated else None, "curve": thin_curve(snap.equity, now),
        "positions": [{**_position(p), "ratio": latest.get(p.symbol, {}).get("ratio"), "since": latest.get(p.symbol, {}).get("day"), "why": p.why,
                       "versuch": latest.get(p.symbol, {}).get("versuch", False)}
                      for p in sorted(snap.positions, key=lambda p: -p.value)],
        "auslauf": winding_down(state),
        "trades": [{k: v for k, v in row.items() if k != "code"} for row in reversed(rows)], "stats": summary(rows),
        "rule": {"min": MIN_RATIO, "tolerance": TOLERANCE}, "feed": feed(state, runner), "mitteilungen": mitteilungen.overview(state),
        "settings": {"level": snap.risk_level, "position_pct": prof.max_position_pct, "stop_pct": prof.stop_pct * 100, "reserve_pct": prof.cash_reserve_pct,
                     "horizon_end": snap.horizon_end, "dip_buy": prof.dip_buy},
        "pruefung": view.pruefung(state, now), "next_check": next_check(now), "names": {s: name_of(s) for s in {*snap.watchlist, *(t["symbol"] for t in rows)}},
    }


class AppData(ChartData):
    """ChartData plus Markt und Plan. Beides braucht Kurse und kommt deshalb getrennt von `account`."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._plans: dict[str, tuple[tuple, list[dict]]] = {}

    def symbols(self) -> list[str]:
        return [r["symbol"] for r in self.overview()]

    def _load(self, symbols: list[str]) -> dict:
        """Tageskerzen gleichzeitig holen. Aktien ohne Kurse fehlen im Ergebnis."""
        def one(symbol):
            try:
                return symbol, self.bars(symbol, "1d")
            except Exception:
                return symbol, None
        with ThreadPoolExecutor(8) as pool:
            return {s: b for s, b in pool.map(one, symbols) if b}

    def market(self) -> dict:
        groups, runner = {r["symbol"]: r["group"] for r in self.overview()}, view.load(self.state / "runner.json", {})
        rows, bars = [], self._load([*groups, *(["SPY"] if "SPY" not in groups else [])])
        for symbol, group in groups.items():
            b = bars.get(symbol)
            rows.append({"symbol": symbol, "name": name_of(symbol), "group": group, **({
                "price": b[-1].close, "day_pct": round((b[-1].close / b[-2].close - 1) * 100, 2) if len(b) > 1 else None,
                "spark": [round(x.close, 2) for x in b[-30:]], "regime": classify([x.close for x in b])[-1]} if b else {"price": None})})
        base, start, first = runner.get("benchmark_start"), runner.get("start_capital", 10_000.0), runner.get("start_date", "")
        spy = [[int(datetime.combine(day, datetime.min.time(), NEW_YORK).replace(hour=16).timestamp()), round(start * x.close / base, 2)]
               for x in bars.get("SPY", []) if (day := x.time.astimezone(NEW_YORK).date()).isoformat() >= first] if base else []
        return {"watch": rows, "spy": spy, "walls": self.walls(bars)}

    def walls(self, bars: dict) -> dict:
        """Je Kauf der nächste Widerstand darüber und das Verhältnis bis dorthin (siehe chart.fills_for)."""
        rows = trade_rows(self.state)
        return {f"{s}/{f['id']}": {"price": f["resistance"], "ratio": f["resistance_ratio"]} for s in {r["symbol"] for r in rows} & set(bars)
                for f in fills_for([r for r in rows if r["symbol"] == s], bars[s]) if "resistance" in f}

    def plan(self, symbol: str) -> list[dict]:
        bars = self.bars(symbol, "1d")
        files = [self.state / n for n in ("runner.json", "broker.json", "repertoire.json", "research.json")]
        key = (bars[-1].close, len(bars), *(f.stat().st_mtime_ns if f.exists() else 0 for f in files))
        hit = self._plans.get(symbol)
        if not hit or hit[0] != key:
            hit = self._plans[symbol] = (key, super().plan(symbol))
        return hit[1]

    def plans(self) -> dict:
        return {s: self.plan(s) for s in self._load(self.symbols())}


def live_data(state: Path, watchlist: list[str] | None = None) -> AppData:
    from .data import fetch_bars, fetch_intraday
    from .paper_runner import DEFAULT_WATCHLIST
    return AppData(state, watchlist or view.snapshot(state).watchlist or DEFAULT_WATCHLIST, fetch_bars, fetch_intraday)


# ---------------------------------------------------------------- Seite

_PAGE = """<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TRB-STFA</title>
<meta name="claude:search" content="Trading-App eines Aktien-Bots im Paper Trading. Zeigt Depotwert, Rendite seit Start, freies Kapital und den Verlauf, dazu Portfolio mit Stop und Ziel, Charts mit Kauf und Verkauf als X, Fibonacci, Widerständen und KI-Modus, alle Trades und die nächsten geplanten Orders. Aufgebaut wie eine Handelsplattform mit Navigationsleiste und Symbolen.">
<meta name="theme-color" content="#f3f4f6" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#0b0d11" media="(prefers-color-scheme: dark)">
<style>__CSS__</style></head><body>
<div id="app" class="trb trb-app"></div>
__DATA__
<script>__LIB__</script>
<script>__CHART__</script>
<script>__APP__</script>
<script>__START__</script>
</body></html>
"""


def page(data: str = "", start: str = "TRBApp.mount(document.getElementById('app'), TRBApp.serverSource());") -> str:
    lib, chart_js, chart_css = assets()
    app_js, app_css = ((ASSETS / f"app.{kind}").read_text(encoding="utf-8") for kind in ("js", "css"))
    out = _PAGE
    for key, value in (("__CSS__", chart_css + app_css), ("__START__", start), ("__APP__", app_js), ("__CHART__", chart_js),
                       ("__LIB__", lib), ("__DATA__", data)):  # Daten zuletzt
        out = out.replace(key, value, 1)
    return out


def app_payload(data: AppData, frames=("1d",)) -> dict:
    """Alle Daten für eine Seite ohne Server. Fällt der Chart aus, bleiben Konto und Verlauf trotzdem sichtbar."""
    # Ohne Server wäre die Warnung nach kurzer Zeit falsch
    out = {"account": {**account(data.state, data.now()), "pruefung": None}, "strategien": strategien.overview(data.state), "generated": int(data.now().timestamp())}
    try:
        out |= {"market": data.market(), "charts": static_payload(data, frames)}
    except Exception as exc:
        out |= {"market": {"watch": [], "spy": [], "walls": {}}, "charts": {"overview": [], "symbols": {}},
                "error": f"Chart konnte nicht berechnet werden: {type(exc).__name__}: {exc}"}
    return out


def export_app(data: AppData, out: Path | str, frames=("1d",)) -> Path:
    body = f'<script id="app-data" type="application/json">{embed(app_payload(data, frames))}</script>'
    start = "TRBApp.mount(document.getElementById('app'), TRBApp.staticSource(JSON.parse(document.getElementById('app-data').textContent)));"
    Path(out).write_text(page(body, start), encoding="utf-8")
    return Path(out)


# ---------------------------------------------------------------- Server

def _transcriber():
    from .assistant import transcribe
    return transcribe if transcribe.engine() else None


def _chat(home: Home):
    try:
        from .assistant.web import Chat
    except ImportError:
        return None
    return Chat(home)


def _engines(home: Home):
    try:
        from .assistant.anbieter import Anbieter
    except ImportError:
        return None
    return Anbieter(home)


class AppServer:
    """Server der App. `last_seen` ist der Zeitpunkt (time.monotonic) der letzten Anfrage."""

    def __init__(self, home: Home, data: AppData | None = None, port: int = PORT, chat=None):
        self._broker, self._switching = broker_name(home.config), threading.Lock()
        self.version, self.newest = betrieb.version(), betrieb.Newest(home.data)
        self._show(home, data or live_data(home.state), chat if chat is not None else _chat(home))
        self.token, self.last_seen = secrets.token_urlsafe(24), time.monotonic()
        handler = type("Handler", (_Handler,), {"app": self})
        try:
            self.http = _Http(("127.0.0.1", port), handler)
        except OSError:
            self.http = _Http(("127.0.0.1", 0), handler)
        self.port = self.http.server_address[1]
        self.page = page().encode()

    def _show(self, home: Home, data: AppData, chat) -> None:
        self.home, self.data, self.chat = home, data, chat
        self.person, self.engines = Account(home), _engines(home)  # Profil, Einstellungen, Zugänge und KI-Anbieter je Aufgabe

    def follow(self) -> None:
        """Zeigt nach einem Brokerwechsel das neue Konto, egal ob in der App oder am Terminal gewechselt wurde."""
        with self._switching:
            broker = broker_name(self.home.config, self._broker)
            if broker == self._broker:
                return
            home, before, self._broker = Home(self.home.config, account_dir(self.home.state, broker)), self.chat, broker
            self._show(home, live_data(home.state), _chat(home))
        if before is not None:
            before.stop_all()
        if self.chat is not None:
            self.chat.start()

    def switch(self, broker: str, sell: bool, confirmed: bool) -> dict:
        answer = self.person.broker_wechseln(broker, sell, confirmed)
        self.follow()
        return answer

    def url(self, area: str | None = None, symbol: str | None = None, focus: str | None = None) -> str:
        """Token hinter #: Der Teil bleibt im Browser und taucht in keiner Anfrage und keinem Protokoll auf."""
        extra = "".join(f"&{k}={quote(v)}" for k, v in (("area", area), ("symbol", symbol), ("focus", focus)) if v)
        return f"http://127.0.0.1:{self.port}/#token={self.token}{extra}"

    def start(self) -> "AppServer":
        threading.Thread(target=self.http.serve_forever, daemon=True, name="trbstfa-app").start()
        if self.chat is not None:
            self.chat.start()
        return self

    def stop(self) -> None:
        if self.chat is not None:
            self.chat.stop_all()
        self.http.shutdown()
        self.http.server_close()


class _Http(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # sonst könnten sich unter macOS zwei Fenster denselben Port teilen


class _Handler(BaseHTTPRequestHandler):
    app: AppServer
    server_version = "trbstfa"

    def log_message(self, *args) -> None:  # das Terminal gehört der CLI
        pass

    def _head(self, status: int, kind: str, size: int | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        if size is not None:
            self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                         "connect-src 'self'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers()

    def _json(self, value, status: int = 200) -> None:
        body = json.dumps(value, ensure_ascii=False).encode()
        self._head(status, "application/json; charset=utf-8", len(body))
        self.wfile.write(body)

    def _allowed(self) -> bool:
        """Host prüfen (DNS-Rebinding), Origin prüfen (fremde Seite), Token vergleichen."""
        hosts = {f"127.0.0.1:{self.app.port}", f"localhost:{self.app.port}"}
        origin = self.headers.get("Origin")
        if self.headers.get("Host") not in hosts or (origin and origin not in {f"http://{h}" for h in hosts}):
            return False
        if not secrets.compare_digest(self.headers.get("X-TRB-Token", "").encode(), self.app.token.encode()):
            return False
        self.app.last_seen = time.monotonic()
        return True

    def _run(self, work) -> None:
        try:
            work()
        except (BrokenPipeError, ConnectionResetError):
            pass  # Fenster geschlossen
        except (ValueError, KeyError, AttributeError, TypeError) as exc:
            self._json({"error": str(exc)}, 400)
        except Exception as exc:
            self._json({"error": f"{type(exc).__name__}: {exc}"}, 502)

    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path == "/":
            self._head(200, "text/html; charset=utf-8", len(self.app.page))
            self.wfile.write(self.app.page)
        elif not self._allowed():
            self._json({"error": "Kein Zugriff"}, 403)
        else:
            self._run(lambda: self._get(url.path, {k: v[0] for k, v in parse_qs(url.query).items()}))

    def _get(self, path: str, q: dict) -> None:
        data, chat = self.app.data, self.app.chat
        if path == "/api/account":
            now = account(data.state, data.now())
            now["feed"] += thinker_feed(self.app.home)
            now["betrieb"] = betrieb.overview(data.state, self.app.home.data, data.now(), self.app.version, self.app.newest.commit)
            now["pruefung"] = betrieb.explain(now["pruefung"], now["betrieb"], [p["symbol"] for p in now["positions"]], data.now())
            return self._json({**now, "chat": chat is not None, "ki": self.app.engines is not None, "transcribe": _transcriber() is not None})
        if path == "/api/market":
            return self._json(data.market())
        if path == "/api/strategien":
            return self._json(strategien.overview(data.state, self.app.home.ideas, self.app.home.versuche))
        if path == "/api/plans":
            return self._json(data.plans())
        if path == "/api/chat" and chat is not None:
            return self._json({**chat.status(), "verlauf": chat.verlauf(), "befehle": chat.befehle()})
        if path == "/api/profile":
            return self._json(self.app.person.lesen())
        if path == "/api/sprache":
            from .assistant import transcribe
            found = transcribe.engine()
            return self._json({"hoeren": found is not None, "text": f"{found.name} auf diesem Rechner" if found else "Whisper fehlt auf diesem Rechner"})
        if path == "/api/ki" and self.app.engines is not None:
            return self._json(self.app.engines.lesen())
        if path in ("/api/symbol", "/api/frame", "/api/notes"):
            symbol = q.get("symbol", "")
            if symbol not in data.symbols():
                return self._json({"error": "Unbekannte Aktie"}, 404)
            if path == "/api/symbol":
                return self._json(data.symbol(symbol))
            if path == "/api/frame":
                return self._json(data.frame(symbol, q.get("tf", "1d"), q.get("around")))
            return self._json(notes.all_notes(self.app.home.notes, symbol))
        return self._json({"error": "Nicht gefunden"}, 404)

    def do_POST(self) -> None:
        if not self._allowed():
            return self._json({"error": "Kein Zugriff"}, 403)
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = -1
        if not 0 < size <= MAX_BODY:
            return self._json({"error": "Zu groß oder leer"}, 413)
        body = self.rfile.read(size)
        self._run(lambda: self._post(self.path, body))

    def _post(self, path: str, body: bytes) -> None:
        if path == "/api/transcribe":
            return self._transcribe(body)
        row = json.loads(body)
        if path == "/api/sprache/bereit":  # beim Druck aufs Mikrofon, damit das Modell geladen ist, wenn der Satz zu Ende ist
            from .assistant import transcribe
            return self._json(transcribe.warm())
        if path == "/api/notes":
            if row.get("symbol") not in self.app.data.symbols():
                raise ValueError("Unbekannte Aktie")
            return self._json(notes.add(self.app.home.notes, row["symbol"], row.get("text", ""), row.get("anchor"), row.get("context")), 201)
        if path.startswith("/api/profile/"):
            return self._person(path.removeprefix("/api/profile/"), row)
        if path.startswith("/api/ki/") and self.app.engines is not None:
            return self._engine(path.removeprefix("/api/ki/"), row)
        chat = self.app.chat
        if chat is None or not path.startswith("/api/chat/"):
            return self._json({"error": "Nicht gefunden"}, 404)
        if path == "/api/chat/send":
            return self._stream(chat.send(str(row["text"]), str(row.get("sichtbar", "")), row.get("gesprochen") is True))
        actions = {"/api/chat/stop": lambda: chat.stop(), "/api/chat/neu": lambda: chat.neu(),
                   "/api/chat/modell": lambda: chat.waehle(str(row["id"])),
                   "/api/chat/entscheide": lambda: chat.entscheide(row["ja"] is True, row.get("risiko") is True, str(row.get("id", "")))}
        if path not in actions:
            return self._json({"error": "Nicht gefunden"}, 404)
        return self._json(actions[path]() or {"ok": True})

    def _person(self, action: str, row: dict) -> None:
        """Änderungen des Menschen an Profil, Einstellungen und Zugängen. Schlüssel gehen nur hinein, keine Antwort enthält sie."""
        person = self.app.person
        actions = {"name": lambda: person.profil_aendern({"name": row["name"]}),
                   "handel": lambda: person.handel_aendern(dict(row["werte"]), risiko_bestaetigt=row.get("risiko") is True),
                   "broker": lambda: self.app.switch(str(row["id"]), row.get("verkaufen") is True, row.get("bestaetigt") is True),
                   "broker-paket": lambda: person.broker_paket(str(row["id"])),
                   "denker": lambda: person.denker_aendern({"taeglich": row["taeglich"]}),
                   "merken": lambda: person.merken(str(row["text"])), "vergessen": lambda: person.vergessen(str(row["id"])),
                   "schluessel": lambda: person.schluessel_setzen(str(row["id"]), str(row["wert"])),
                   "schluessel-loeschen": lambda: person.schluessel_loeschen(str(row["id"])),
                   "schluessel-pruefen": lambda: person.schluessel_pruefen(str(row["id"]))}
        if action not in actions:
            return self._json({"error": "Nicht gefunden"}, 404)
        return self._json(actions[action]())

    def _engine(self, action: str, row: dict) -> None:
        """Welcher KI-Anbieter welche Aufgabe übernimmt. Installieren und Anmelden laufen im Hintergrund, lesen() zeigt den Stand."""
        ki = self.app.engines
        actions = {"anbieter": lambda: ki.schalten(str(row["id"]), row["an"] is True), "modell": lambda: ki.modell(str(row["id"]), str(row["modell"])),
                   "reihenfolge": lambda: ki.reihenfolge(str(row["rolle"]), [str(i) for i in row["ids"]]),
                   "aktion": lambda: ki.aktion(str(row["id"]), str(row["aktion"]))}
        if action not in actions:
            return self._json({"error": "Nicht gefunden"}, 404)
        return self._json(actions[action]())

    def _stream(self, events) -> None:
        """Antwort der KI als JSON-Zeilen, sobald sie entsteht. Geht das Fenster zu, endet auch die Antwort (close)."""
        self._head(200, "application/x-ndjson; charset=utf-8")
        try:
            for event in events:
                self.wfile.write(json.dumps(event, ensure_ascii=False).encode() + b"\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # Kopf ist schon gesendet, deshalb als Ereignis melden
            self.wfile.write(json.dumps({"art": "fehler", "text": f"{type(exc).__name__}: {exc}", "hinweis": ""}, ensure_ascii=False).encode() + b"\n")
        finally:
            events.close()

    def _transcribe(self, body: bytes) -> None:
        transcribe = _transcriber()
        if transcribe is None:
            return self._json({"error": "Transkription ist nicht eingerichtet"}, 501)
        kind = self.headers.get("Content-Type", "")
        suffix = next((f".{s}" for s in ("wav", "mp4") if s in kind), ".webm")
        with tempfile.NamedTemporaryFile(suffix=suffix) as fh:
            fh.write(body)
            fh.flush()
            self._json({"text": transcribe.transcribe(fh.name)})


_servers: dict[Path, AppServer] = {}


def open_window(url: str) -> None:
    """Am Mac möglichst als eigenes Fenster ohne Adressleiste (Chrome, Edge, Brave), sonst im Standardbrowser."""
    if sys.platform == "darwin":
        for name in ("Google Chrome", "Microsoft Edge", "Brave Browser"):
            if Path(f"/Applications/{name}.app").exists():
                if subprocess.run(["open", "-na", name, "--args", f"--app={url}"], check=False).returncode == 0:
                    return
    webbrowser.open(url)


def open_app(home: Home | Path | str, area: str | None = None, symbol: str | None = None, focus: str | None = None, browser: bool = True,
             watchlist: list[str] | None = None) -> str:
    """Öffnet die App und gibt die Adresse zurück. Der Server läuft im Hintergrund dieses Programms weiter, ein zweiter Aufruf
    für denselben state-Ordner verwendet ihn wieder. focus: Kennung eines Trades, z. B. "trade-2"."""
    if not isinstance(home, Home):
        state = Path(home).resolve()
        home = Home(state.parent / "config.toml", state)
    if home.state not in _servers:
        _servers[home.state] = AppServer(home, live_data(home.state, watchlist)).start()
    url = _servers[home.state].url(area, symbol, focus)
    if browser:
        open_window(url)
    return url


def close_apps() -> None:
    while _servers:
        _servers.popitem()[1].stop()
