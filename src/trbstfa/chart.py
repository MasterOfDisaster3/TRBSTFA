"""Daten für den Chart: Kurs mit exakten Ein- und Ausstiegen, automatischen Zonen und den Gedanken der KI.

Gezeichnet wird in assets/chart.js, als Bereich der App (app.py) oder in einer HTML-Datei ohne Server (app.export_app).
"""

from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from .explain import REGIME_TEXT, strategy_text
from .fees import FeeModel
from .models import Bar
from .regime import classify
from .schedule import VIENNA
from .strategies import FAMILIES, StrategySpec, _rsi
from .trades import ratio, trade_rows
from .view import next_actions, strategies
from .zones import analyse, de

ASSETS = Path(__file__).parent / "assets"
NEW_YORK = ZoneInfo("America/New_York")
FRAMES = {"1d": {"name": "1 Tag", "visible": 400, "interval": None},
          "1h": {"name": "1 Stunde", "visible": 420, "interval": "60m"},
          "5m": {"name": "5 Minuten", "visible": 780, "interval": "5m"}}
REGIME_CODE = {"aufwaerts": "a", "abwaerts": "b", "seitwaerts": "s", "volatil": "v", None: "-"}
DECISION_TEXT = {"neu_pruefen": "Strategie neu prüfen", "kauf_pausieren": "Käufe pausieren", "verkaufen": "verkaufen",
                 "nachkaufen": "nachkaufen", "unveraendert": "nichts ändern", "nicht_gefragt": "nicht gefragt"}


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


def next_resistance(bars: list[Bar], price: float) -> float | None:
    """Untere Kante des nächsten Widerstands über dem Kurs, nur mit den Kerzen bis dahin."""
    zones = analyse(bars, None, "1d", FRAMES["1d"]["visible"])
    return min((z["low"] for z in zones.get("levels", []) if z["low"] > price), default=None)


def fills_for(rows: list[dict], bars: list[Bar]) -> list[dict]:
    """Trades einer Aktie (siehe trades.trade_rows), ergänzt um das, was nur mit Kerzen geht: Tageskerze, Signal, Widerstand.

    at_close sagt dem Chart, dass das X auf Minutenkerzen ans Ende des Tages gehört, siehe trades.trade_rows."""
    by_day = {_day(b.time): b for b in bars}
    days, closes = [_day(b.time) for b in bars], [b.close for b in bars]
    out = []
    for row in rows:
        row, bar = {k: v for k, v in row.items() if k != "symbol"}, by_day.get(row["day"])
        code = row.pop("code")
        if bar:
            row["bar"] = [bar.open, bar.high, bar.low, bar.close]
            row["at_close"] = row["t"] == int(bar.time.timestamp()) and abs(row["trigger"] / bar.close - 1) < 0.002
        if row["side"] == "kauf":
            if info := _signal_since(code, closes, days, row["day"]):
                row["signal_since"], row["rsi_period"] = info["since"], info["rsi_period"]
                row["rsi"] = round(info["rsi"], 1) if info["rsi"] is not None else None
            known = [b for b in bars if _day(b.time) < row["day"] or (row["at_close"] and _day(b.time) == row["day"])]
            wall = next_resistance(known, row["price"]) if known else None
            if wall and row.get("stop"):
                row["resistance"], row["resistance_ratio"] = round(wall, 4), ratio(row["price"], row["stop"], wall)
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
        bars, fees = self.bars(symbol, "1d"), FeeModel()
        entry, regime = self._entry(symbol)
        pos = broker.get("positions", {}).get(symbol)
        price = bars[-1].close
        ipo = _load(self.state / "ipo.json", DEFAULT_IPOS).get(symbol) or {}
        return {
            "symbol": symbol, "price": price, "regime": regime, "regime_text": REGIME_TEXT.get(regime, "Noch keine Marktlage bestimmbar"),
            "fills": fills_for([t for t in trade_rows(self.state, fees) if t["symbol"] == symbol], bars),
            "position": {"qty": pos["quantity"], "avg": pos["avg_price"], "stop": pos.get("stop_loss"), "target": pos.get("take_profit"),
                         "trail_pct": pos.get("trail_pct"), "pnl_pct": round((price / pos["avg_price"] - 1) * 100, 2)} if pos else None,
            "plan": self.plan(symbol), "strategies": self.strategies(symbol),
            "strategy": {"label": f"{entry['family']}{tuple(entry['params'])}", "buy": strategy_text(entry["family"], entry["params"])[0],
                         "sell": strategy_text(entry["family"], entry["params"])[1]} if entry else None,
            "rsi_why": rsi_reason(entry, regime, [b.close for b in bars], fees),
            "thoughts": thoughts_for(symbol, runner, repertoire, research, ipo.get("events", []), regime),
        }

    def plan(self, symbol: str) -> list[dict]:
        return next_actions(self.state, symbol, self.bars(symbol, "1d"), self.now())

    def strategies(self, symbol: str) -> list[dict]:
        """Was das Labor je Marktlage für diese Aktie bereithält."""
        return [{"regime": s.regime, "buy": s.buy_when, "sell": s.sell_when, "test_pct": s.test.get("net_return_pct"),
                 "hold_pct": s.test_buy_hold.get("net_return_pct"), "refuted": s.refuted_when, "since": s.since}
                for s in strategies(self.state, symbol)]

    def symbol(self, symbol: str, frames=("1d",)) -> dict:
        return {**self.info(symbol), "frames": {tf: self.frame(symbol, tf) for tf in frames}}

    def overview(self) -> list[dict]:
        """Aktien für die Auswahl: erst das Portfolio, dann gehandelte, dann der Rest."""
        broker = _load(self.state / "broker.json", {})
        traded = {t["symbol"] for t in trade_rows(self.state)}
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


# ---------------------------------------------------------------- Fenster

def open_chart(state: Path | str, symbol: str | None = None, focus: str | None = None, watchlist: list[str] | None = None,
               browser: bool = True) -> str:
    """Öffnet die App im Bereich Chart (siehe app.open_app)."""
    from .app import open_app
    return open_app(state, "chart", symbol, focus, browser, watchlist)


def run_chart(state: Path, watchlist: list[str], symbol: str | None = None, export: str | None = None) -> int:
    """`trbstfa chart`: öffnet das Fenster und hält den Server, bis man mit Strg+C beendet. export: eine Datei ohne Server."""
    from .app import close_apps, export_app, live_data
    if export:
        print(export_app(live_data(state, watchlist), export, ("1d", "1h", "5m")))
        return 0
    print(f"Chart: {open_chart(state, symbol, watchlist=watchlist)}\nBeenden mit Strg+C.")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        close_apps()
    return 0
