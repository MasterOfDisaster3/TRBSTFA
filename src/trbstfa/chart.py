"""Chart-Fenster: Kurs mit exakten Ein- und Ausstiegen, automatischen Zonen und den Gedanken der KI.

Drei Wege, dieselbe Oberfläche (assets/chart.js):
- open_chart(state, symbol) bzw. `trbstfa chart`: eigenes Fenster mit lokalem Server. Alle Zeitrahmen, Notizen an die KI.
- dashboard.py bettet den Chart mit Tageskerzen in das tägliche Dashboard ein.
- export_html(...) schreibt eine einzelne HTML-Datei zum Weitergeben, ohne Server.

Der Server hört nur auf 127.0.0.1. Jede Anfrage nach Daten braucht das Token dieses Starts, Host und Origin
werden geprüft: Eine fremde Webseite im selben Browser kommt so weder an die Daten noch kann sie Notizen schreiben.
"""

from __future__ import annotations

import json
import secrets
import tempfile
import threading
import time
import webbrowser
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse
from zoneinfo import ZoneInfo

from . import notes
from .explain import REGIME_TEXT, reason_text, strategy_text
from .fees import FeeModel
from .journal import Journal
from .models import Bar, Side
from .plan import next_actions
from .regime import classify
from .schedule import VIENNA
from .strategies import FAMILIES, StrategySpec, _rsi
from .zones import analyse, de

ASSETS = Path(__file__).parent / "assets"
NEW_YORK = ZoneInfo("America/New_York")
FRAMES = {"1d": {"name": "1 Tag", "visible": 400, "interval": None},
          "1h": {"name": "1 Stunde", "visible": 420, "interval": "60m"},
          "5m": {"name": "5 Minuten", "visible": 780, "interval": "5m"}}
REGIME_CODE = {"aufwaerts": "a", "abwaerts": "b", "seitwaerts": "s", "volatil": "v", None: "-"}
DECISION_TEXT = {"neu_pruefen": "Strategie neu prüfen", "kauf_pausieren": "Käufe pausieren", "verkaufen": "verkaufen",
                 "nachkaufen": "nachkaufen", "unveraendert": "nichts ändern", "nicht_gefragt": "nicht gefragt"}
MAX_BODY = 25_000_000  # Sprachaufnahme


def _load(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def _day(t: datetime) -> str:
    """Handelstag an der US-Börse: Eine Meldung um 1 Uhr nachts in Wien gehört noch zum Vortag."""
    return t.astimezone(NEW_YORK).date().isoformat()


def _stamp(t: datetime) -> dict:
    return {"t": int(t.timestamp()), "day": _day(t)}


def _short(day: str) -> str:
    return f"{day[8:10]}.{day[5:7]}."


def _parse(text: str) -> datetime:
    t = datetime.fromisoformat(text)
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------- Daten je Aktie

def _signal_since(order_reason: str, closes: list[float], days: list[str], day: str) -> dict | None:
    """Wann das Kaufsignal entstand und wo der Indikator beim Kauf stand, aus dem Order-Kürzel gerechnet."""
    try:
        head = order_reason.split(": ", 1)[1]
        family, raw = head.split("(", 1)
        params = tuple(float(x) if "." in x else int(x) for x in raw.split(")")[0].replace(" ", "").split(",") if x)
        at = days.index(day)
        signal = FAMILIES[family](*params)(closes[:at + 1])
    except (IndexError, KeyError, ValueError, TypeError):
        return None
    start = at
    while start > 0 and signal[start] == 1 and signal[start - 1] == 1:
        start -= 1
    rsi = _rsi(closes[:at + 1], params[0])[-1] if family in ("rsi_reversion", "trend_rsi") else None
    return {"since": days[start] if signal[at] == 1 else None, "rsi_period": params[0] if rsi is not None else None,
            "rsi": rsi}


def fills_for(symbol: str, fills, bars: list[Bar], closed: list[dict], fees: FeeModel) -> list[dict]:
    """Jede Ausführung mit exaktem Kurs, Kerze, Slippage und Ergebnis.

    Läuft der Bot nach Börsenschluss, trägt das Journal die Startzeit der Tageskerze, gehandelt wurde aber zum
    Schlusskurs. at_close sagt dem Chart, dass das X auf Minutenkerzen ans Ende des Tages gehört."""
    by_day = {_day(b.time): b for b in bars}
    days, closes = [_day(b.time) for b in bars], [b.close for b in bars]
    results = [c for c in closed if c["symbol"] == symbol]
    out, sells = [], 0
    for n, f in enumerate((f for f in fills if f.symbol == symbol), 1):
        buy, day = f.side is Side.BUY, _day(f.time)
        bar = by_day.get(day)
        slip = fees.slippage_bps / 10_000
        trigger = f.price / (1 + slip if buy else 1 - slip)
        row = {"id": f"trade-{n}", **_stamp(f.time), "side": "kauf" if buy else "verkauf", "qty": f.quantity,
               "price": round(f.price, 4), "trigger": round(trigger, 4), "slippage": round(abs(f.price - trigger), 4),
               "fees": round(f.fees, 2), "amount": round(f.quantity * f.price, 2), "currency": f.currency,
               "reason": reason_text(f.order_reason), "at_close": False}
        if bar:
            row["bar"] = [bar.open, bar.high, bar.low, bar.close]
            row["at_close"] = f.time == bar.time and abs(trigger / bar.close - 1) < 0.002
        if buy and (info := _signal_since(f.order_reason, closes, days, day)):
            row["signal_since"], row["rsi_period"] = info["since"], info["rsi_period"]
            row["rsi"] = round(info["rsi"], 1) if info["rsi"] is not None else None
        if not buy:
            if sells < len(results):
                row["pnl"] = results[sells]["pnl"]
                row["pnl_pct"] = round(results[sells]["pnl"] / results[sells]["cost"] * 100, 2) if results[sells].get("cost") else None
            sells += 1
            entry = next((r for r in reversed(out) if r["side"] == "kauf"), None)
            row["entry"] = entry["id"] if entry else None
        out.append(row)
    return out


def rsi_setting(entry: dict | None) -> dict | None:
    """RSI-Einstellung der aktiven Strategie, None = Standard 14 (30/70)."""
    if entry and entry["family"] in ("rsi_reversion", "trend_rsi"):
        p = entry["params"]
        return {"period": int(p[0]), "low": float(p[1]), "high": float(p[2])}
    return None


def rsi_reason(entry: dict | None, regime: str | None, closes: list[float], fees: FeeModel) -> str:
    """Warum der RSI vom Standard abweicht, mit dem Vergleich beider Einstellungen im selben Testzeitraum."""
    setting = rsi_setting(entry)
    place = REGIME_TEXT.get(regime, "unbekannt").split(" (")[0]
    if setting is None:
        return f"Standardeinstellung 14 (30/70). In der aktuellen Marktlage ({place}) nutzt der Bot keine RSI-Strategie."
    if (setting["period"], setting["low"], setting["high"]) == (14, 30.0, 70.0):
        return "Standardeinstellung 14 (30/70). Die aktive Strategie arbeitet genau damit."
    text = (f"Abweichend vom üblichen RSI 14 (30/70) rechnet die aktive Strategie mit RSI {setting['period']}, "
            f"Kauf unter {setting['low']:g}, Verkauf über {setting['high']:g}. ")
    text += (f"Ein RSI über nur {setting['period']} Tage reagiert schneller auf kurze Rücksetzer. " if setting["period"] < 14 else
             f"Ein RSI über {setting['period']} Tage reagiert ruhiger. " if setting["period"] > 14 else "Geändert sind nur die Schwellen. ")
    from .lab import WARMUP, _evaluate
    if len(closes) >= WARMUP + 300 and regime:
        p = tuple(entry["params"])
        regimes, split = classify(closes), WARMUP + int((len(closes) - WARMUP) * 0.7)
        own = _evaluate(StrategySpec(entry["family"], p), closes, regimes, regime, split, fees)
        std = _evaluate(StrategySpec(entry["family"], (14, 30, 70) + p[3:]), closes, regimes, regime, split, fees)
        if own and std:
            show = lambda r: f"{'+' if r.net_return_pct >= 0 else '−'}{de(abs(r.net_return_pct), 1)} % bei {r.trades} Trade{'' if r.trades == 1 else 's'}"
            text += f"Im Testzeitraum des Labors brachte das {show(own.test)}, der Standard {show(std.test)}. "
            if own.test.net_return_pct < std.test.net_return_pct:
                text += "Der Standard war hier also besser. "
            if min(own.test.trades, std.test.trades) < 30:
                text += "So wenige Trades beweisen nichts, der Unterschied kann Zufall sein."
    return text.strip()


def thoughts_for(symbol: str, runner: dict, repertoire: dict, research: dict, ipo_events: list[dict], regime: str | None) -> list[dict]:
    """Was die KI und das Labor zu dieser Aktie entschieden haben, je Tag ein Feld.

    level: 1 immer sichtbar, 2 bei mittlerem Zoom, 3 nur ganz nah."""
    out: list[dict] = []
    by_day: dict[str, list[dict]] = {}
    for n in runner.get("news_log", []):
        if n.get("symbol") == symbol and n.get("time"):
            by_day.setdefault(_day(_parse(n["time"])), []).append(n)
    for day, items in by_day.items():
        asked = [n for n in items if n["decision"] != "nicht_gefragt"]
        acted = [n for n in asked if n["decision"] != "unveraendert"]
        if not asked:
            continue
        counts: dict[str, int] = {}
        for n in acted:
            counts[DECISION_TEXT.get(n["decision"], n["decision"])] = counts.get(DECISION_TEXT.get(n["decision"], n["decision"]), 0) + 1
        title = ", ".join(f"{k}" + (f" ({v}×)" if v > 1 else "") for k, v in counts.items()) or "Nichts geändert"
        lines = []
        for n in sorted(asked, key=lambda n: (n["decision"] == "unveraendert", n["time"]))[:8]:
            head = (n.get("headlines") or [{}])[0].get("title", "")
            lines.append({"time": f"{_parse(n['time']).astimezone(VIENNA):%d.%m. %H:%M}", "head": DECISION_TEXT.get(n["decision"], n["decision"]),
                          "text": n.get("reason", ""), "source": head, "by": n.get("by", "")})
        out.append({"id": f"nachricht-{day}", "kind": "nachricht", **_stamp(_parse(items[-1]["time"])), "price": None,
                    "title": f"Nachrichten: {title[0].upper() + title[1:]}", "text": f"{len(asked)} Meldungen bewertet, {len(items) - len(asked)} "
                    "ohne Bezug zur Firma aussortiert.", "lines": lines, "level": 2 if acted else 3})
    for f in runner.get("falsify_log", []):
        if f.get("symbol") == symbol:
            out.append({"id": f"widerlegung-{f['time']}", "kind": "widerlegung", **_stamp(_parse(f["time"])), "price": None,
                        "title": "Strategie widerlegt" if f.get("widerlegt") else "Widerlegung geprüft, Strategie bleibt",
                        "text": f"{f.get('strategy')}: {'; '.join(f.get('trigger', []))}. {f.get('reason', '')}", "level": 1})
    labs: dict[str, list[dict]] = {}
    for h in repertoire.get("_history", []):
        if h.get("symbol") == symbol and h.get("action") != "keine":
            labs.setdefault(_day(_parse(h["time"])), []).append(h)
    for day, items in labs.items():
        lines = []
        for h in items[-8:]:
            lines.append({"time": f"{_parse(h['time']).astimezone(VIENNA):%d.%m. %H:%M}", "head": f"{REGIME_TEXT.get(h.get('regime'), h.get('regime') or '')}".split(" (")[0]
                          + f": {h['action']}", "text": f"{h.get('strategy') or ''} {h.get('note') or ''}".strip(), "source": "", "by": "Labor"})
        mine = any(h.get("regime") == regime for h in items)
        out.append({"id": f"labor-{day}", "kind": "labor", **_stamp(_parse(items[-1]["time"])), "price": None,
                    "title": f"Labor: {len(items)} Änderung{'en' if len(items) > 1 else ''} am Repertoire",
                    "text": "Strategien für diese Aktie, die im Backtest neu bestanden haben oder herausgefallen sind.",
                    "lines": lines, "level": 2 if mine else 3})
    r = research.get(symbol)
    if r and r.get("time"):
        out.append({"id": "lagebild", "kind": "lagebild", **_stamp(_parse(r["time"])), "price": None, "title": f"Lagebild: {r.get('bias', 'offen')}",
                    "text": r.get("reason", ""), "lines": [{"time": "", "head": "Risiko", "text": x, "source": "", "by": ""} for x in r.get("risks", [])[:4]],
                    "level": 2})
    for e in ipo_events:
        t = datetime.fromisoformat(e["date"]).replace(hour=15, tzinfo=timezone.utc)
        out.append({"id": f"termin-{e['date']}", "kind": "termin", **_stamp(t), "price": None, "title": f"Termin {_short(e['date'])}",
                    "text": f"{e['what']}. Von einem Handelstag davor bis zwei Tage danach kauft der Bot nicht.", "level": 1})
    return out


class ChartData:
    """Liest den Zustand des Bots und rechnet die Daten für den Chart. Ändert nichts am Zustand."""

    def __init__(self, state: Path | str, watchlist: list[str], fetch, fetch_intraday=None, now=None, ttl: int = 60):
        self.state, self.watchlist = Path(state), watchlist
        self._fetch, self._intraday, self._now, self.ttl = fetch, fetch_intraday, now, ttl
        self._cache: dict[tuple, tuple[float, list[Bar]]] = {}
        self._lock = threading.Lock()

    def now(self) -> datetime:
        return self._now or datetime.now(timezone.utc)

    def bars(self, symbol: str, tf: str) -> list[Bar]:
        key = (symbol, tf)
        with self._lock:
            hit = self._cache.get(key)
        if hit and time.monotonic() - hit[0] < self.ttl:
            return hit[1]
        bars = self._fetch(symbol) if tf == "1d" else self._intraday(symbol, FRAMES[tf]["interval"])
        with self._lock:
            self._cache[key] = (time.monotonic(), bars)
        return bars

    def _entry(self, symbol: str) -> tuple[dict | None, str | None]:
        regime = classify([b.close for b in self.bars(symbol, "1d")])[-1]
        return (_load(self.state / "repertoire.json", {}).get(symbol, {}).get(regime) if regime else None), regime

    def frame(self, symbol: str, tf: str = "1d", around: str | None = None) -> dict:
        """Kerzen und Einzeichnungen eines Zeitrahmens. around: ISO-Zeit eines Trades, der im Ausschnitt liegen soll."""
        if tf not in FRAMES:
            raise ValueError("Unbekannter Zeitrahmen")
        bars, visible = self.bars(symbol, tf), FRAMES[tf]["visible"]
        if around and tf != "1d":
            t = _parse(around)
            if bars and len(bars) > visible and t < bars[-visible].time:
                end = next((i for i, b in enumerate(bars) if b.time > t + timedelta(days=3)), len(bars))
                bars = bars[:max(end, min(visible, len(bars)))]
        entry, _ = self._entry(symbol)
        zones = analyse(bars, rsi_setting(entry), tf, visible)
        offset = zones.get("offset", 0)
        part = bars[offset:]
        out = {"tf": tf, "name": FRAMES[tf]["name"], "zones": zones,
               "bars": [[_day(b.time) if tf == "1d" else int(b.time.timestamp()), round(b.open, 4), round(b.high, 4),
                         round(b.low, 4), round(b.close, 4), int(b.volume)] for b in part]}
        if tf == "1d":
            out["regimes"] = "".join(REGIME_CODE[r] for r in classify([b.close for b in bars])[offset:])
        return out

    def info(self, symbol: str) -> dict:
        """Alles, was nicht am Zeitrahmen hängt: Trades, Portfolio, geplante Handlungen, Gedanken der KI."""
        from .paper_runner import DEFAULT_IPOS
        runner, broker = _load(self.state / "runner.json", {}), _load(self.state / "broker.json", {})
        repertoire, research = _load(self.state / "repertoire.json", {}), _load(self.state / "research.json", {})
        db = self.state / "journal.sqlite"
        fills = Journal(db).fills() if db.exists() else []
        bars, fees = self.bars(symbol, "1d"), FeeModel()
        entry, regime = self._entry(symbol)
        pos = broker.get("positions", {}).get(symbol)
        price = bars[-1].close
        ipo = _load(self.state / "ipo.json", DEFAULT_IPOS).get(symbol) or {}
        return {
            "symbol": symbol, "price": price, "regime": regime, "regime_text": REGIME_TEXT.get(regime, "Noch keine Marktlage bestimmbar"),
            "fills": fills_for(symbol, fills, bars, runner.get("closed", []), fees),
            "position": {"qty": pos["quantity"], "avg": pos["avg_price"], "stop": pos.get("stop_loss"), "target": pos.get("take_profit"),
                         "trail_pct": pos.get("trail_pct"), "pnl_pct": round((price / pos["avg_price"] - 1) * 100, 2)} if pos else None,
            "plan": next_actions(self.state, symbol, bars, self.now()),
            "strategy": {"label": f"{entry['family']}{tuple(entry['params'])}", "buy": strategy_text(entry["family"], entry["params"])[0],
                         "sell": strategy_text(entry["family"], entry["params"])[1]} if entry else None,
            "rsi_why": rsi_reason(entry, regime, [b.close for b in bars], fees),
            "thoughts": thoughts_for(symbol, runner, repertoire, research, ipo.get("events", []), regime),
        }

    def symbol(self, symbol: str, frames=("1d",)) -> dict:
        return {**self.info(symbol), "frames": {tf: self.frame(symbol, tf) for tf in frames}}

    def overview(self) -> list[dict]:
        """Aktien für die Auswahl: erst das Portfolio, dann gehandelte, dann der Rest."""
        broker = _load(self.state / "broker.json", {})
        db = self.state / "journal.sqlite"
        traded = {f.symbol for f in Journal(db).fills()} if db.exists() else set()
        held = set(broker.get("positions", {}))
        rank = lambda s: 0 if s in held else 1 if s in traded else 2
        return [{"symbol": s, "group": ("Portfolio", "Schon gehandelt", "Beobachtet")[rank(s)]}
                for s in sorted(dict.fromkeys([*held, *self.watchlist]), key=rank)]


# ---------------------------------------------------------------- Seite

def assets() -> tuple[str, str, str]:
    """(Chart-Bibliothek, chart.js, chart.css), sicher zum Einbetten in <script> und <style>."""
    lib = (ASSETS / "lightweight-charts.standalone.production.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
    return lib, (ASSETS / "chart.js").read_text(encoding="utf-8"), (ASSETS / "chart.css").read_text(encoding="utf-8")


def embed(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


_PAGE = """<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TRB-STFA Chart</title>
<meta name="claude:search" content="Interaktiver Aktienchart eines Trading-Bots im Paper Trading. Zeigt Kauf und Verkauf als X auf dem exakten Ausführungskurs, dazu Widerstände, Fibonacci, Volumenzonen, Swings, Trendkanal, Gefahrenzonen und RSI. Ein KI-Modus verbindet Entscheidungen durch Striche mit aufklappbaren Textfeldern, Notizen lassen sich per Klick in den Chart setzen.">
<style>__CSS__</style></head><body class="trb-page">
<main><div id="chart" class="trb"></div>
<footer>Spielgeld, keine echten Orders, keine Anlageberatung. Charts: <a href="https://www.tradingview.com/lightweight-charts/" rel="noopener">TradingView Lightweight Charts™</a> (Apache-2.0).</footer></main>
__DATA__
<script>__LIB__</script>
<script>__JS__</script>
<script>__START__</script>
</body></html>
"""


def _page(data: str, start: str) -> str:
    lib, js, css = assets()
    out = _PAGE
    for key, value in (("__CSS__", css), ("__START__", start), ("__JS__", js), ("__LIB__", lib), ("__DATA__", data)):  # Daten zuletzt
        out = out.replace(key, value, 1)
    return out


def static_payload(data: ChartData, frames=("1d",)) -> dict:
    """Daten aller Aktien für eine Seite ohne Server. Aktien ohne Kursdaten fehlen, Zeitrahmen ohne Kerzen auch."""
    symbols = {}
    for row in data.overview():
        try:
            item = data.symbol(row["symbol"], ("1d",))
        except Exception:
            continue
        for tf in frames:
            if tf == "1d":
                continue
            try:
                item["frames"][tf] = data.frame(row["symbol"], tf)
            except Exception:
                pass
        symbols[row["symbol"]] = item
    return {"overview": [r for r in data.overview() if r["symbol"] in symbols], "symbols": symbols,
            "generated": f"{data.now().astimezone(VIENNA):%d.%m.%Y %H:%M}"}


def export_html(data: ChartData, out: Path | str, frames=("1d", "1h", "5m")) -> Path:
    body = f'<script id="chart-data" type="application/json">{embed(static_payload(data, frames))}</script>'
    start = "TRBChart.mount(document.getElementById('chart'), TRBChart.staticSource(JSON.parse(document.getElementById('chart-data').textContent)));"
    Path(out).write_text(_page(body, start), encoding="utf-8")
    return Path(out)


# ---------------------------------------------------------------- lokaler Server

def _transcriber():
    try:
        from .assistant.transcribe import transcribe  # kommt mit der CLI, freiwillig
        return transcribe
    except ImportError:
        return None


class ChartServer:
    def __init__(self, data: ChartData, notes_path: Path | None = None, port: int = 0):
        self.data, self.notes_path = data, notes_path or notes.default_path(data.state)
        self.token = secrets.token_urlsafe(24)
        handler = type("Handler", (_Handler,), {"app": self})
        self.http = ThreadingHTTPServer(("127.0.0.1", port), handler)
        self.http.daemon_threads = True
        self.port = self.http.server_address[1]
        self.page = _page("", "TRBChart.mount(document.getElementById('chart'), TRBChart.serverSource());")

    def url(self, symbol: str | None = None, focus: str | None = None) -> str:
        """Token hinter #: Der Teil bleibt im Browser und taucht in keiner Anfrage und keinem Protokoll auf."""
        return f"http://127.0.0.1:{self.port}/#token={self.token}" + (f"&symbol={quote(symbol)}" if symbol else "") + (f"&focus={quote(focus)}" if focus else "")

    def start(self) -> "ChartServer":
        threading.Thread(target=self.http.serve_forever, daemon=True, name="trbstfa-chart").start()
        return self

    def stop(self) -> None:
        self.http.shutdown()
        self.http.server_close()


class _Handler(BaseHTTPRequestHandler):
    app: ChartServer
    server_version = "trbstfa"

    def log_message(self, *args) -> None:  # die CLI zeichnet im selben Terminal
        pass

    def _send(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                         "connect-src 'self'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, value, status: int = 200) -> None:
        self._send(status, json.dumps(value, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def _allowed(self) -> bool:
        """Host prüfen (DNS-Rebinding), Origin prüfen (fremde Seite), Token vergleichen."""
        hosts = {f"127.0.0.1:{self.app.port}", f"localhost:{self.app.port}"}
        origin = self.headers.get("Origin")
        if self.headers.get("Host") not in hosts or (origin and origin not in {f"http://{h}" for h in hosts}):
            return False
        return secrets.compare_digest(self.headers.get("X-TRB-Token", "").encode(), self.app.token.encode())

    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path == "/":
            self._send(200, self.app.page.encode(), "text/html; charset=utf-8")
            return
        if not self._allowed():
            self._json({"error": "Kein Zugriff"}, 403)
            return
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        data = self.app.data
        try:
            if url.path == "/api/overview":
                self._json({"overview": data.overview(), "transcribe": _transcriber() is not None})
                return
            symbol = q.get("symbol", "")
            if symbol not in {r["symbol"] for r in data.overview()}:
                self._json({"error": "Unbekannte Aktie"}, 404)
            elif url.path == "/api/symbol":
                self._json(data.symbol(symbol))
            elif url.path == "/api/frame":
                self._json(data.frame(symbol, q.get("tf", "1d"), q.get("around")))
            elif url.path == "/api/notes":
                self._json(notes.all_notes(self.app.notes_path, symbol))
            else:
                self._json({"error": "Nicht gefunden"}, 404)
        except ValueError as exc:
            self._json({"error": str(exc)}, 400)
        except Exception as exc:
            self._json({"error": f"{type(exc).__name__}: {exc}"}, 502)

    def do_POST(self) -> None:
        if not self._allowed():
            self._json({"error": "Kein Zugriff"}, 403)
            return
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = -1
        if not 0 < size <= MAX_BODY:
            self._json({"error": "Zu groß oder leer"}, 413)
            return
        body = self.rfile.read(size)
        try:
            if self.path == "/api/notes":
                row = json.loads(body)
                if row.get("symbol") not in {r["symbol"] for r in self.app.data.overview()}:
                    raise ValueError("Unbekannte Aktie")
                self._json(notes.add(self.app.notes_path, row["symbol"], row.get("text", ""), row.get("anchor"), row.get("context")), 201)
            elif self.path == "/api/transcribe":
                transcribe = _transcriber()
                if transcribe is None:
                    self._json({"error": "Transkription ist nicht eingerichtet"}, 501)
                    return
                suffix = ".mp4" if "mp4" in self.headers.get("Content-Type", "") else ".webm"
                with tempfile.NamedTemporaryFile(suffix=suffix) as fh:
                    fh.write(body)
                    fh.flush()
                    self._json({"text": transcribe(fh.name)})
            else:
                self._json({"error": "Nicht gefunden"}, 404)
        except (ValueError, KeyError, AttributeError) as exc:
            self._json({"error": str(exc)}, 400)
        except Exception as exc:
            self._json({"error": f"{type(exc).__name__}: {exc}"}, 502)


_servers: dict[Path, ChartServer] = {}


def _live_data(state: Path, watchlist: list[str] | None) -> ChartData:
    from .data import fetch_bars, fetch_intraday
    from .paper_runner import DEFAULT_WATCHLIST
    return ChartData(state, watchlist or DEFAULT_WATCHLIST, fetch_bars, fetch_intraday)


def open_chart(state: Path | str, symbol: str | None = None, focus: str | None = None, watchlist: list[str] | None = None,
               browser: bool = True) -> str:
    """Öffnet den Chart im Browser und gibt die Adresse zurück. Der Server läuft im Hintergrund dieses Programms weiter,
    ein zweiter Aufruf für denselben state-Ordner verwendet ihn wieder. focus: id eines Trades, z. B. "trade-2"."""
    key = Path(state).resolve()
    if key not in _servers:
        _servers[key] = ChartServer(_live_data(key, watchlist)).start()
    url = _servers[key].url(symbol, focus)
    if browser:
        webbrowser.open(url)
    return url


def run_chart(state: Path, watchlist: list[str], symbol: str | None = None, export: str | None = None) -> int:
    """`trbstfa chart`: öffnet das Chart-Fenster und hält den Server, bis man mit Strg+C beendet."""
    if export:
        print(export_html(_live_data(state, watchlist), export))
        return 0
    print(f"Chart: {open_chart(state, symbol, watchlist=watchlist)}\nBeenden mit Strg+C.")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        _servers.pop(Path(state).resolve()).stop()
    return 0
