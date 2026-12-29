"""Was der Bot als Nächstes tut: bei welchem Kurs er kaufen oder verkaufen würde.

next_actions(state, symbol, bars) fragt dieselbe Entscheidungslogik, die im Betrieb läuft (RepertoireBrain),
mit angenommenen Kursen ab und sucht die Schwelle, ab der sich die Entscheidung ändert. Es wird nichts geraten
und nichts ausgeführt. Dazu kommen die stehenden Orders (Stop-Loss, Trailing-Stop, Take-Profit).

Ein Kaufsignal, das an der Grundregel 2:1 scheitert (levels.py), steht als gesperrter Kauf mit dem berechneten
Verhältnis in der Liste. So ist sichtbar, warum der Bot trotz Signal nicht kauft.

Die Schwelle gilt für die nächste Prüfung. Indikatoren wandern mit jeder Tageskerze, die Schwelle wandert mit.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import universe
from .explain import REGIME_TEXT, strategy_text
from .levels import plan_trade
from .models import Bar, MarketSnapshot, Mode, Side
from .paper_runner import DEFAULT_IPOS, WHY_TEXT, RepertoireBrain
from .risk_profile import annual_volatility, profile
from .schedule import VIENNA, WEEKDAYS, next_evaluation
from .strategies import MAX_SIGNAL_AGE, StrategySpec, _rsi, _sma, readable
from .tuning import default_path, tuned_profile

SPAN = 0.15   # so weit nach oben und unten wird gesucht (Anteil vom Kurs)
STEPS = 12    # Schritte je Richtung, danach wird die Schwelle eingegrenzt
WORDS = {"buy": "kaufen", "sell": "verkaufen", None: "halten", "refused": "kaufen"}  # refused: Signal ja, Grundregel 2:1 nein
_SESSIONS = {".DE": ("Europe/Berlin", 17, 30), ".VI": ("Europe/Vienna", 17, 30), "": ("America/New_York", 16, 0)}


def _load(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def next_check(now: datetime) -> str:
    """Strategieprüfung im Dauerbetrieb: stündlich im Handel (Mo–Fr 8–22 Uhr Wien), dazu der Tagesabschluss."""
    local = now.astimezone(VIENNA)
    close = next_evaluation(now)
    text = f"Tagesabschluss {WEEKDAYS[close.weekday()]} {close:%d.%m.} {close:%H:%M}"
    if local.weekday() < 5 and 8 <= local.hour < 22:
        return f"stündlich im Handel, dann {text}"
    return text


def _finished(symbol: str, bars: list[Bar], now: datetime) -> list[Bar]:
    """Nur fertige Tageskerzen: Während des Handels ersetzt der aktuelle Kurs die Kerze von heute."""
    zone, hour, minute = next((v for k, v in _SESSIONS.items() if k and symbol.endswith(k)), _SESSIONS[""])
    local = now.astimezone(ZoneInfo(zone))
    last = bars[-1].time.astimezone(ZoneInfo(zone)).date()
    return bars[:-1] if last == local.date() and (local.hour, local.minute) < (hour, minute) else bars


EXCLUDED_TEXT = "Aktie ausgeschlossen, der Bot kauft sie nicht"  # ohne Grund: der Chart landet auch im öffentlichen state


def blocked_reason(runner: dict, research: dict, symbol: str, today: str) -> str | None:
    """Warum der Bot diese Aktie gerade nicht kaufen darf (Reihenfolge wie in run_paper_step)."""
    until = runner.get("news_block", {}).get(symbol)
    if until and until >= today:
        why = next((n.get("reason", "") for n in reversed(runner.get("news_log", []))
                    if n.get("symbol") == symbol and n.get("decision") in ("kauf_pausieren", "verkaufen")), "")
        return f"Käufe pausiert bis {until[8:10]}.{until[5:7]}. wegen einer Nachricht" + (f": {why}" if why else "")
    if runner.get("sold_on", {}).get(symbol) == today:
        return "Heute verkauft, Rückkauf frühestens morgen"
    if (research.get(symbol) or {}).get("bias") == "negativ":
        return f"Lagebild negativ: {research[symbol].get('reason', '')}"
    return None


def money(v: float) -> str:
    return f"{v:,.2f}".replace(",", "\0").replace(".", ",").replace("\0", ".")


def refusal_text(code: str, trade: tuple | None) -> str:
    """Welche Regel gegen den Kauf spricht, mit den Zahlen dazu."""
    if trade is None:
        return WHY_TEXT[code]
    stop, target, ratio = trade
    return f"{WHY_TEXT[code]} ({ratio:.1f}".replace(".", ",") + f" zu 1, Stop {money(stop)}, Ziel {money(target)})"


def indicator_now(family: str, params, closes: list[float]) -> str:
    p = list(params)
    fmt = money
    if family in ("rsi_reversion", "trend_rsi"):
        value = _rsi(closes, p[0])[-1]
        text = f"RSI {p[0]} steht bei {fmt(value)[:-1]}" if value is not None else ""
        if family == "trend_rsi" and (avg := _sma(closes, p[3])[-1]) is not None:
            text += f", Durchschnitt {p[3]} Tage bei {fmt(avg)}"
        return text
    if family == "sma_cross" and None not in (a := (_sma(closes, p[0])[-1], _sma(closes, p[1])[-1])):
        return f"{p[0]}er-Durchschnitt bei {fmt(a[0])}, {p[1]}er bei {fmt(a[1])}"
    return ""


def next_actions(state: Path | str, symbol: str, bars: list[Bar], now: datetime | None = None) -> list[dict]:
    """Geplante Handlungen für eine Aktie, die wahrscheinlichste zuerst (nach Abstand zum Kurs).

    Jeder Eintrag:
      symbol
      action         "kaufen", "verkaufen" oder "halten"
      source         "strategie", "order" (stehende Order) oder "ipo"
      trigger_price  Kurs, ab dem die Handlung auslöst; None bei "halten"
      direction      "unter" oder "ueber": auf welcher Seite des trigger_price die Handlung gilt
      until_price    anderes Ende des Kursbereichs, None = bis zum Rand der Suche (±15 %) oder darüber hinaus
      distance_pct   Abstand vom aktuellen Kurs in Prozent
      strategy, regime, reason, next_check
      blocked        Text, falls ein Kauf gerade gesperrt ist oder an der Grundregel 2:1 scheitert, sonst None
      stop, target, ratio  Stop, Ziel und Verhältnis eines Kaufs an der Schwelle, sonst None
    Genau ein Eintrag ist "halten" oder die Handlung, die schon beim aktuellen Kurs gelten würde (now=True).
    Käufe gelten vorbehaltlich der Risikoprüfung (Positionsgröße, Cash-Reserve, Tagesverlust)."""
    state, now = Path(state), now or datetime.now(timezone.utc)
    runner, broker = _load(state / "runner.json", {}), _load(state / "broker.json", {})
    repertoire, research = _load(state / "repertoire.json", {}), _load(state / "research.json", {})
    pos = broker.get("positions", {}).get(symbol) or {}
    held, price = pos.get("quantity", 0), bars[-1].close
    today, check = now.date().isoformat(), next_check(now)
    excluded = {*universe.current(universe.default_path(state))["ausgeschlossen"], *universe.stored(state)["gesperrt"]}
    blocked = EXCLUDED_TEXT if symbol in excluded else blocked_reason(runner, research, symbol, today)
    base = {"symbol": symbol, "next_check": check, "blocked": None}
    out: list[dict] = []

    def entry(action, source, trigger, direction, reason, **extra):
        out.append({**base, "action": action, "source": source, "trigger_price": round(trigger, 4) if trigger else None,
                    "direction": direction, "until_price": None, "strategy": None, "regime": None,
                    "distance_pct": round((trigger / price - 1) * 100, 2) if trigger else 0.0,
                    "now": False, "stop": None, "target": None, "ratio": None, "reason": reason, **extra})
        out[-1]["strategy"] = readable(out[-1]["strategy"])

    ipo_cfg = _load(state / "ipo.json", DEFAULT_IPOS).get(symbol)
    if ipo_cfg:
        _ipo_actions(entry, runner.get("ipo", {}).get(symbol) or {}, held, price, ipo_cfg, blocked, now)
    else:
        _strategy_actions(entry, symbol, _finished(symbol, bars, now), price, held, repertoire, runner, blocked, now,
                          tuned_profile(profile(runner.get("risk_level", 5)), default_path(state), symbol),
                          [e["marktlage"] for e in _load(state / "lernbuch.json", {}).get("versuche", {}).values()])
    if held > 0 and pos.get("stop_loss"):
        trail = f"{pos['trail_pct'] * 100:.0f} % unter dem Höchstkurs seit dem Kauf, zieht nach oben nach" if pos.get("trail_pct") else "fester Stop-Loss"
        entry("verkaufen", "order", pos["stop_loss"], "unter", f"Stehende Stop-Order: {trail}", next_check="sofort, alle 5 Minuten geprüft")
    if held > 0 and pos.get("take_profit"):
        entry("verkaufen", "order", pos["take_profit"], "ueber", "Stehende Take-Profit-Order: Gewinn sichern",
              next_check="sofort, alle 5 Minuten geprüft")
    return sorted(out, key=lambda e: (not e["now"], abs(e["distance_pct"])))


def _strategy_actions(entry, symbol, done, price, held, repertoire, runner, blocked, now, prof, attempts: list[str]) -> None:
    brain = RepertoireBrain(repertoire, {symbol: held} if held else {})
    brain.profile, brain.opened = prof, runner.get("open", {})
    highs, lows = [b.high for b in done], [b.low for b in done]
    if runner.get("horizon_end"):
        brain.days_left = (date.fromisoformat(runner["horizon_end"]) - now.date()).days

    def ask(x: float) -> tuple:
        """(Handlung, Strategie, Marktlage, Grund laut Bot, (Stop, Ziel, Verhältnis)), wenn der Kurs bei der nächsten Prüfung bei x steht."""
        bar = Bar(now, x, x, x, x, 0.0)
        proposal = brain.propose(MarketSnapshot(symbol, "USD", x, {"1d": done + [bar]}, time=now), Mode.SINGLE_STOCK)
        side = {Side.BUY: "buy", Side.SELL: "sell"}[proposal.side] if proposal else None
        code, trade = brain.last_why.get(symbol), None
        if side == "buy" or code in ("ziel_zu_nah", "stop_zu_weit", "kein_stop"):
            if level := plan_trade(highs + [x], lows + [x], x, prof.stop_pct):
                trade = (round(level.stop, 4), round(level.target, 4), round(level.ratio, 2))
            side = side or "refused"
        return side, brain.last_strategy.get(symbol), brain.last_regime.get(symbol), code, trade

    grid = [price * (1 + SPAN * k / STEPS) for k in range(-STEPS, STEPS + 1)]
    answers = [ask(x) for x in grid]
    parts = [[grid[0], None, answers[0]]]  # Kursbereiche mit gleicher Handlung und Strategie
    for x0, a0, x1, a1 in zip(grid, answers, grid[1:], answers[1:]):
        if a0[:2] == a1[:2]:
            continue
        lo, hi = x0, x1
        while hi - lo > price * 0.0002:
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if ask(mid)[:2] == a0[:2] else (lo, mid)
        parts[-1][1] = lo
        parts.append([hi, None, ask(hi)])
    parts[-1][1] = grid[-1]
    current = ask(price)

    def why(answer: tuple) -> str:
        side, label, regime, code, _ = answer
        spec = StrategySpec.parse(label)
        rule = {"family": spec.family, "params": spec.params} if spec else None
        place = REGIME_TEXT.get(regime, "Marktlage unbekannt")
        if not rule:
            if side != "sell" and (n := attempts.count(regime)):
                return f"{place}: keine bewährte Strategie. Testbetrieb: Der Bot kauft, sobald einer von {n} Versuchen anschlägt und das Ziel mindestens 2:1 bringt."
            return f"{place}: keine geprüfte Strategie für diese Marktlage" + (", daher Verkauf" if side == "sell" else ", der Bot bleibt in Cash")
        buy, sell = strategy_text(rule["family"], rule["params"])
        note = indicator_now(rule["family"], rule["params"], [b.close for b in done])
        if side is None and not held and prof.max_volatility is not None:
            vol = annual_volatility([b.close for b in done])
            if vol > prof.max_volatility:
                return (f"{place}: Titel schwankt zu stark für Risikostufe {prof.level} ({vol * 100:.0f} % im Jahr, erlaubt "
                        f"{prof.max_volatility * 100:.0f} %)")
        if code == "signal_zu_alt":
            return f"Kaufsignal steht schon länger als {MAX_SIGNAL_AGE} Kerze, der Einstieg ist verpasst. Der Bot wartet auf das nächste neue Signal: {buy}. {note}"
        if held and code in WHY_TEXT:
            return f"{WHY_TEXT[code]}."
        return f"{sell if held else buy}. {note}".strip() + ("" if note.endswith(".") else ".")

    def levels(trade: tuple | None) -> dict:
        return dict(zip(("stop", "target", "ratio"), trade)) if trade else {}

    if current[0] == "refused":  # beim heutigen Kurs passiert nichts, der Grund ist die Grundregel und nicht das Signal
        entry("halten", "strategie", None, None, f"{refusal_text(current[3], current[4])}. {why(current)}",
              strategy=current[1], regime=current[2], now=True, **levels(current[4]))
    else:
        word = WORDS[current[0]]
        entry(word, "strategie", None, None, why(current), strategy=current[1], regime=current[2], now=True,
              blocked=blocked if word == "kaufen" else None, **levels(current[4]))
    merged: list[list] = []  # grenzen gleiche Handlungen aneinander, zählt die Schwelle, die der Kurs zuerst erreicht
    for lo, hi, answer in parts:
        if merged and merged[-1][2][0] == answer[0] and not merged[-1][0] <= price <= merged[-1][1] and not lo <= price <= hi:
            merged[-1][1] = hi
        else:
            merged.append([lo, hi, answer])
    for lo, hi, answer in merged:
        if answer[0] is None or lo <= price <= hi:
            continue
        below = hi < price
        at_edge = lo <= grid[0] if below else hi >= grid[-1]
        answer = ask(hi if below else lo)  # Grund und Verhältnis genau an der Schwelle
        entry(WORDS[answer[0]], "strategie", hi if below else lo, "unter" if below else "ueber", why(answer),
              strategy=answer[1], regime=answer[2], until_price=None if at_edge else round(lo if below else hi, 4),
              blocked=None if answer[0] == "sell" else blocked or (refusal_text(answer[3], answer[4]) if answer[0] == "refused" else None),
              **levels(answer[4]))


def _ipo_actions(entry, ipo: dict, held, price, cfg: dict, blocked, now) -> None:
    if not ipo.get("zone"):
        entry("halten", "ipo", None, None, "IPO: noch keine Analyse vorhanden", now=True, strategy="IPO-Regeln", regime="ipo")
        return
    from .ipo import in_event_window
    lo, hi = ipo["zone"]
    event = in_event_window(now.date(), cfg.get("events", []))
    stop = blocked or (f"Terminfenster: {event['what']} am {event['date'][8:10]}.{event['date'][5:7]}." if event else None)
    entry("halten", "ipo", None, None, ipo.get("why", ""), now=True, strategy="IPO-Regeln", regime="ipo")
    if held <= 0:
        above = price > hi
        entry("kaufen", "ipo", hi if above else lo, "unter" if above else "ueber",
              "Rücksetzer in die Kaufzone zwischen 5- und 10-Tage-Durchschnitt", strategy="IPO-Regeln", regime="ipo",
              until_price=lo if above else hi, blocked=stop)
    else:
        entry("verkaufen", "ipo", ipo["anchor"], "unter", "Kurs unter dem Durchschnittskurs seit Börsengang: IPO-Trend gebrochen",
              strategy="IPO-Regeln", regime="ipo")
