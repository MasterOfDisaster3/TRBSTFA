"""Was auf den Seiten steht. Reine Funktionen: Daten und Breite hinein, Zeilen heraus."""

from __future__ import annotations

import json
import re
import textwrap
from dataclasses import dataclass
from datetime import datetime, timezone

from rich.text import Text

from .. import settings, tuning, view
from ..assistant import memory
from ..assistant.home import Home
from ..models import Bar
from ..settings import money, number
from .draw import AXIS, candles, change, curve, day_name, layout, leader, level_bar, share_bar, signed, tone, track
from .theme import Palette

STRATEGY = {"rsi_reversion": "Rücksetzer", "trend_rsi": "Rücksetzer im Trend", "sma_cross": "Trendfolge", "breakout": "Ausbruch"}
DECISION = {"unveraendert": "bleibt dabei", "kauf_pausieren": "kauft vorerst nicht", "neu_pruefen": "prüft die Strategie neu",
            "verkaufen": "verkauft", "nachkaufen": "kauft nach"}
LEARNED = {"verworfen": "Strategie verworfen", "neu": "Neue Strategie", "ersetzt": "Strategie ersetzt", "verbessert": "Strategie verbessert"}
KNOB = {"mathe.gewicht": "Positionsgröße", "mathe.stop_faktor": "Stop-Abstand", "mathe.ziel_faktor": "Kursziel",
        "anweisung.nachrichten": "Anweisung für Nachrichten", "anweisung.widerlegung": "Anweisung für die Widerlegung",
        "anweisung.lagebild": "Anweisung fürs Lagebild", "anweisung.ideen": "Anweisung für Strategie-Ideen",
        "anweisung.nachbetrachtung": "Anweisung für die Nachbetrachtung", "anweisung.entscheider": "Anweisung fürs Entscheidungsmodell"}
FILTERS = ("alles", "Trades", "Denker", "Nachrichten")


def strategy_name(label: str | None) -> str:
    """trend_rsi(5, 20, 50, 80) -> Rücksetzer im Trend 5/20/50/80"""
    if not label or "(" not in label:
        return label or "keine Strategie"
    family, _, rest = label.partition("(")
    return f"{STRATEGY.get(family, family)} {'/'.join(x.strip() for x in rest.rstrip(')').split(',') if x.strip())}"


def german(text: str) -> str:
    """Dezimalpunkte in übernommenen Texten durch Kommas ersetzen: -39.1 % -> −39,1 %"""
    return re.sub(r"(?<!\S)-(?=\d)", "−", re.sub(r"(?<![\d.,])(\d+)\.(\d{1,2})(?![\d.,])", r"\1,\2", text))


def heading(text: str, width: int, p: Palette, right: str = "") -> Text:
    room = width - len(text) - len(right) - (2 if right else 1)
    return Text.assemble((text, f"bold {p.text}"), " ", ("─" * max(0, room), p.rule), *([" ", (right, p.dim)] if right else []))


def wrap(text: str, width: int, style: str = "", indent: int = 0) -> list[Text]:
    pad = " " * indent
    return [Text(pad + line, style) for part in str(text).split("\n") for line in textwrap.wrap(part, max(10, width - indent)) or [""]]


def ago(moment: datetime | None) -> str:
    if moment is None:
        return "noch nie"
    minutes = int((datetime.now(timezone.utc) - moment).total_seconds() // 60)
    if minutes < 1:
        return "gerade eben"
    if minutes < 60:
        return f"vor {minutes} Minute{'n' if minutes != 1 else ''}"
    if minutes < 48 * 60:
        hours = minutes // 60
        return f"vor {hours} Stunde{'n' if hours != 1 else ''}"
    return f"am {moment.astimezone(view.VIENNA):%d.%m.}"


def big_number(text: str, style: str) -> list[Text]:
    """Dreizeilige Ziffern."""
    from textual.renderables.digits import DIGITS, DIGITS3X3
    lines = ["", "", ""]
    for char in text:
        if char in DIGITS:
            at = DIGITS.index(char) * 3
            for i in range(3):
                lines[i] += DIGITS3X3[at + i].ljust(3)
        else:
            lines = [lines[0] + " " * len(char), lines[1] + " " * len(char), lines[2] + char]
    return [Text(line, style) for line in lines]


# Auftakt und Stand

def headline(s: view.Snapshot) -> str:
    if s.loss_halt:
        return "Die Verlustgrenze ist erreicht. Der Bot hat alles verkauft."
    if round(s.pnl, 2) == 0:
        return "Dein Depot steht genau da, wo es angefangen hat."
    return f"Dein Depot liegt {number(abs(s.pnl), 2)} $ im {'Plus' if s.pnl > 0 else 'Minus'}."


def opening(s: view.Snapshot, waiting: list[str], width: int, p: Palette, height: int = 6, plans: dict | None = None) -> list[Text]:
    if not s.exists:
        return [Text("Noch gibt es kein Depot.", f"bold {p.text}"), Text(),
                *wrap("Erzähl mir unten, was du vorhast: wie viel Geld, wie lange, welcher Verlust auszuhalten wäre. Ich stelle den Bot danach ein. "
                      "Gehandelt wird mit Spielgeld, sobald er läuft (trbstfa watch).", width, p.dim)]
    days = (datetime.now(view.VIENNA).date() - datetime.fromisoformat(s.start_date).date()).days if s.start_date else 0
    since = f"nach {days} Tag{'en' if days != 1 else ''}" if days else "seit heute"
    lines = [Text(headline(s), f"bold {p.text}"),
             Text(f"{number(s.total, 2)} $ {since} Paper-Trading, davon {number(s.cash, 2)} $ Liquidität.", p.dim), Text()]
    if len(s.equity) > 1:
        lines += [*curve([v for _, v in s.equity], width, height, p, base=s.start), Text()]
    soon = [x for x in plan_rows(plans or {}) if x[2]["action"] != "halten" and not x[2]["blocked"]][:3]
    if soon:
        held = {q.symbol for q in s.positions}
        lines += [heading("Als Nächstes", width, p, soon[0][2]["next_check"]), *[plan_line(a, b, c, a in held, width, False, p) for a, b, c in soon], Text()]
    if waiting:
        lines += [Text.assemble(("● ", p.accent), (w, p.text)) for w in waiting] + [Text()]
    return lines


def waiting_for_you(home: Home, s: view.Snapshot) -> list[str]:
    """Was der Anwender wissen oder tun sollte."""
    from .. import notes
    out = []
    if home.pending.exists():
        out.append("Ein Vorschlag für neue Einstellungen wartet auf dich: /vorschlag")
    if n := len(notes.open_notes(home.notes)):
        out.append(f"{n} Notiz{'en' if n != 1 else ''} aus dem Chart {'sind' if n != 1 else 'ist'} noch offen: /notizen")
    if s.exists and s.stale:
        out.append(f"Der Bot läuft gerade nicht, letzter Stand {ago(s.updated)}. Starten mit: trbstfa watch")
    return out


def position_lines(q: view.Position, width: int, p: Palette, detail: bool = True) -> list[Text]:
    left = Text.assemble((f"{q.symbol:<6}", f"bold {p.text}"), (f"{q.quantity:g} Stück", p.dim))
    right = Text.assemble((f"{number(q.value, 2)} $", p.text), "  ", change(q.pnl_pct, p))
    lines = [leader(left, right, width, p)]
    if detail:
        ends = (f"Stop {number(q.stop, 2)}" if q.stop else "kein Stop", f"Ziel {number(q.target, 2)}" if q.target else "kein Ziel")
        room = width - 6 - len(ends[0]) - len(ends[1]) - 2
        lines.append(Text.assemble(" " * 6, (ends[0], p.dim), " ", track(q.stop, q.avg_price, q.price, q.target, max(10, room), p), " ", (ends[1], p.dim)))
        lines += wrap(f"Gekauft zu {number(q.avg_price, 2)}, {view.REGIME_SHORT.get(q.regime, q.regime or 'Marktlage offen')}, {strategy_name(q.strategy)}",
                      width, p.dim, 6)
    else:
        lines.append(track(q.stop, q.avg_price, q.price, q.target, width, p))
    return lines


def side(s: view.Snapshot, cfg: settings.Settings, width: int, p: Palette) -> list[Text]:
    """Randspalte neben dem Gespräch."""
    lines = [heading("Portfolio", width, p)]
    for q in s.positions:
        lines += [Text(), *position_lines(q, width, p, detail=False)]
    if not s.positions:
        lines.append(Text("leer", p.dim))
    cash = s.cash / s.total * 100 if s.total else 0
    lines += [Text(), leader(Text("Liquidität", p.dim), Text(f"{number(s.cash, 2)} $", p.text), width, p), share_bar(cash, width, p, p.rule),
              Text(), heading("Einstellungen", width, p), Text(),
              leader(Text("Risiko", p.dim), Text.assemble(level_bar(cfg.risk_level, p), f" {cfg.risk_level}"), width, p),
              leader(Text("Horizont", p.dim), Text(f"{cfg.horizon_days} Tage" if cfg.horizon_days else "unbefristet", p.text), width, p),
              leader(Text("Verlustgrenze", p.dim), Text(settings.loss_text(cfg), p.text), width, p)]
    return lines


def stand(s: view.Snapshot, cfg: settings.Settings, home: Home, width: int, p: Palette) -> list[Text]:
    if not s.exists:
        return opening(s, [], width, p)
    since = day_name(datetime.fromisoformat(s.start_date)) if s.start_date else ""
    lines = [*big_number(f"{number(s.total, 2)} $", p.text), Text()]
    today = s.day_change
    facts = [Text.assemble(("gesamt ", p.dim), change(s.return_pct, p), (f"  {signed(s.pnl)} $", tone(s.pnl, p)))]
    if today is not None:
        facts.append(Text.assemble(("heute ", p.dim), change(today, p, unit=" $")))
    facts.append(Text.assemble(("größter Rückgang ", p.dim), (f"{number(s.max_drawdown_pct, 2)} %", p.text)))
    lines += [Text("    ").join(facts), Text()]
    if len(s.equity) > 1:
        lines += [*curve([v for _, v in s.equity], width, 8, p, base=s.start),
                  leader(Text(since, p.dim), Text(f"┈ Startkapital {money(s.start)} $", p.dim), width, p), Text()]
    lines += [heading("Portfolio", width, p, f"{len(s.positions)} Aktie{'n' if len(s.positions) != 1 else ''}")]
    for q in s.positions:
        lines += [Text(), *position_lines(q, width, p)]
    cash = s.cash / s.total * 100 if s.total else 0
    lines += [Text(), leader(Text("Liquidität", f"bold {p.text}"), Text(f"{number(s.cash, 2)} $  {number(cash, 0)} %", p.text), width, p), Text()]
    lines += [heading("So ist der Bot eingestellt", width, p), Text(), *setting_lines(s, cfg, home, width, p)]
    return lines


def setting_lines(s: view.Snapshot, cfg: settings.Settings, home: Home, width: int, p: Palette) -> list[Text]:
    from ..assistant import thinker
    from ..risk_profile import profile
    prof = profile(cfg.risk_level)
    try:
        daily = thinker.config(home.config)[0]
    except (OSError, ValueError):
        daily = False
    rounds = memory.reports(home.thinker_log)
    last = f"zuletzt {ago(datetime.fromisoformat(rounds[-1]['time']))}" if rounds else "noch kein Rundgang"
    rows = [("Risiko", Text.assemble(level_bar(cfg.risk_level, p), (f"  Stufe {cfg.risk_level}: bis {prof.max_position_pct:.0f} % je Aktie, Stop "
                                      f"{prof.stop_pct * 100:.0f} %, Ziel {prof.target_pct * 100:.0f} %", p.text))),
            ("Horizont", Text(settings.horizon_text(cfg), p.text)),
            ("Verlustgrenze", Text(f"{settings.loss_text(cfg)}. Dann verkauft der Bot alles und stoppt." if cfg.max_loss_pct
                                   else "keine. Der Bot handelt auch bei großen Verlusten weiter.", p.text)),
            ("Denker", Text(f"täglicher Rundgang {'an' if daily else 'aus'}, {last}", p.text)),
            ("Bot", Text(f"steht, letzte Prüfung {ago(s.updated)}", p.loss) if s.stale else Text(f"läuft, letzte Prüfung {ago(s.updated)}", p.text))]
    out = []
    for name, value in rows:
        parts = value.wrap(_console(), max(20, width - 16))
        out += [Text.assemble((f"{name if i == 0 else '':<16}", p.dim), part) for i, part in enumerate(parts)]
    return out


def _console():
    from rich.console import Console
    global _CONSOLE
    try:
        return _CONSOLE
    except NameError:
        _CONSOLE = Console()
        return _CONSOLE


# Verlauf

@dataclass(frozen=True)
class Entry:
    time: datetime
    kind: str       # einer aus FILTERS[1:]
    title: str
    symbol: str
    text: str
    value: float | None = None


def _when(value: str) -> datetime:
    t = datetime.fromisoformat(value)
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def journal(home: Home, s: view.Snapshot) -> list[Entry]:
    """Alles, was passiert ist, neueste zuerst: Trades, Eingriffe des Denkers, Nachrichten."""
    out = []
    results = {(c.symbol, c.day): c.pnl for c in s.closed}
    for t in s.trades:
        day = t.time.date().isoformat()
        out.append(Entry(t.time, "Trades", t.side, t.symbol, f"{t.quantity:g} Stück zu {number(t.price, 2)} $\n{t.reason}",
                         results.get((t.symbol, day)) if t.side == "Verkauf" else None))
    for r in tuning.history(tuning.default_path(home.state)):
        show = lambda v: number(v, 2) if isinstance(v, float) else f"„{v}“" if isinstance(v, str) else str(v)
        new = "zurück auf Standard" if r.get("value") is None else show(r["value"]) if isinstance(r["value"], str) else f"{show(r.get('before'))} → {show(r['value'])}"
        out.append(Entry(_when(r["time"]), "Denker", KNOB.get(r["key"], r["key"]), r.get("symbol") or "alle Aktien", f"{new}\n{r.get('reason', '')}"))
    for r in memory.reports(home.thinker_log):
        out.append(Entry(_when(r["time"]), "Denker", "Rundgang", "", r["bericht"] or r.get("fehler", "")))
    for h in view.load(home.state / "repertoire.json", {}).get("_history", []):
        if h.get("action") not in (None, "keine", "behalten"):
            regime = view.REGIME_SHORT.get(h.get("regime"), h.get("regime") or "")
            out.append(Entry(_when(h["time"]), "Denker", LEARNED.get(h["action"], str(h["action"]).capitalize()), h.get("symbol", ""),
                             f"{regime}: {strategy_name(h.get('strategy'))}" + (f"\n{h['note']}" if h.get("note") else "")))
    for n in view.load(home.state / "runner.json", {}).get("news_log", []):
        if n.get("decision") == "nicht_gefragt":
            continue
        title, reason = next((h.get("title", "") for h in n.get("headlines", [])), ""), n.get("reason", "")
        if title and reason.startswith(title[:40]):
            reason = reason[len(title):].lstrip(" .")
        out.append(Entry(_when(n["time"]), "Nachrichten", DECISION.get(n.get("decision"), str(n.get("decision"))), n.get("symbol", ""),
                         f"{title}\n{reason}"))
    return sorted(out, key=lambda e: e.time, reverse=True)


def journal_lines(entries: list[Entry], kind: str, width: int, p: Palette, limit: int = 200) -> list[Text]:
    """„alles“ zeigt eine Zeile je Ereignis, die einzelnen Rubriken den vollen Text."""
    tabs = Text()
    for name in FILTERS:
        tabs.append(f" {name} ", f"bold {p.ground} on {p.accent}" if name == kind else p.dim)
        tabs.append(" ")
    lines, day, short = [tabs, Text()], None, kind == FILTERS[0]
    shown = [e for e in entries if short or e.kind == kind][:limit]
    if not shown:
        return lines + [Text("Hier ist noch nichts passiert.", p.dim)]
    for e in shown:
        local = e.time.astimezone(view.VIENNA)
        if local.date() != day:
            lines += [*([Text()] if day and short else []), heading(day_name(local), width, p), *([] if short else [Text()])]
            day = local.date()
        color = p.accent if e.kind == "Denker" else p.text if e.kind == "Trades" else p.dim
        head = Text.assemble((f"{local:%H:%M}  ", p.dim), (f"{e.symbol[:11]:<8}", f"bold {p.text}"), (e.title, f"bold {color}" if e.kind != "Nachrichten" else color))
        first, *rest = [x for x in e.text.split("\n") if x] or [""]
        right = change(e.value, p, unit=" $") if e.value is not None else None
        if short:
            head.append(f"  {first}", p.dim if e.kind == "Nachrichten" else p.text)
            head.truncate(width - (right.cell_len + 3 if right else 0), overflow="ellipsis")
            lines.append(leader(head, right, width, p) if right else head)
            continue
        lines.append(leader(head, right, width, p) if right else head)
        lines += [x for n, part in enumerate([first, *rest]) for x in wrap(part, width, p.dim if n else p.text, 15)] + [Text()]
    return lines


# Plan

def plan_text(row: dict, p: Palette, held: bool = False) -> Text:
    """Ein Satz: was der Bot tut und wann."""
    verb = {"kaufen": "kauft", "verkaufen": "verkauft", "halten": "hält" if held else "wartet"}[row["action"]]
    color = {"kaufen": p.gain, "verkaufen": p.loss, "halten": p.dim}[row["action"]]
    if row["blocked"]:
        return Text(f"würde {row['action']}, ist aber gesperrt", p.dim)
    if row["now"] or row["trigger_price"] is None:
        return Text(verb if row["action"] == "halten" else f"{verb} bei der nächsten Prüfung", color)
    return Text.assemble((verb, color), (f" {'unter' if row['direction'] == 'unter' else 'über'} {number(row['trigger_price'], 2)}", p.text))


def next_trigger(rows: list[dict]) -> dict | None:
    """Die nächstliegende Handlung, die nicht bloß Warten ist."""
    active = [r for r in rows if r["action"] != "halten" and not r["blocked"]]
    return min(active, key=lambda r: 0 if r["now"] else abs(r["distance_pct"]), default=None)


def plan_rows(plans: dict[str, tuple[float, list[dict]]]) -> list[tuple[str, float, dict]]:
    """(Aktie, Kurs, nächste Handlung), die mit dem kürzesten Weg zuerst."""
    out = [(sym, price, next_trigger(rows) or rows[0]) for sym, (price, rows) in plans.items() if rows]
    rank = lambda r: (r["action"] == "halten", 0 if r["now"] else abs(r["distance_pct"] or 0))
    return sorted(out, key=lambda x: rank(x[2]))


def plan_line(symbol: str, price: float, row: dict, held: bool, width: int, selected: bool, p: Palette) -> Text:
    name = Text.assemble(("▸ " if selected else "  ", p.accent), (f"{symbol:<7}", f"bold {p.accent if selected else p.text}"),
                         (f"{number(price, 2):>9} ", p.text), ("● " if held else "  ", p.gain), plan_text(row, p, held))
    if row["action"] == "halten" or row["blocked"] or row["now"]:
        name.append(f"  {row['blocked'] or row['reason']}", p.dim)
        name.truncate(width, overflow="ellipsis")
        return name
    return leader(name, Text(f"{signed(row['distance_pct'], 1)} %", p.dim), width, p)


def plan_detail(symbol: str, rows: list[dict], strategies: list[view.Strategy], held: bool, width: int, p: Palette) -> list[Text]:
    lines = [heading(symbol, width, p, "nächste Prüfung"), Text(rows[0]["next_check"], p.dim), Text()]
    for r in rows:
        lines.append(plan_text(r, p, held))
        if r["blocked"]:
            lines += wrap(r["blocked"], width, p.text, 2)
        lines += [*wrap(r["reason"], width, p.dim, 2), Text()]
    lines += [heading("Strategien", width, p, "je Marktlage"), Text()]
    if not strategies:
        lines += wrap("Keine Strategie hat hier den Test bestanden. Der Bot lässt die Aktie liegen.", width, p.dim)
    now = rows[0].get("regime")
    for x in strategies:
        mark = Text.assemble((view.REGIME_SHORT.get(x.regime, x.regime), f"bold {p.accent}" if x.regime == now else f"bold {p.text}"),
                             (" (jetzt)" if x.regime == now else "", p.dim))
        lines += [leader(mark, change(x.test["net_return_pct"], p, 1), width, p),
                  *wrap(f"{strategy_name(x.label)}. {x.buy_when}. Raus: {x.sell_when}.", width, p.text, 2),
                  *wrap(f"Widerlegt: {german(x.refuted_when)}", width, p.dim, 2), Text()]
    return lines


# Markt

ZOOMS = (20, 30, 45, 70, 110, 180, 300)


def market_chart(symbol: str, bars: list[Bar], zones: dict, s: view.Snapshot, zoom: int, width: int, height: int, p: Palette) -> list[Text]:
    held = next((q for q in s.positions if q.symbol == symbol), None)
    levels = [(x["mid"], x["name"]) for x in zones["levels"]] if zones.get("ok") else []
    lines = [(price, name, p.rule) for price, name in levels]
    if held:
        lines += [(v, n, c) for v, n, c in ((held.stop, "Stop", p.loss), (held.target, "Ziel", p.gain)) if v]
    trades = [(t.time, t.price, t.side) for t in s.trades if t.symbol == symbol]
    last, before = bars[-1], bars[-2] if len(bars) > 1 else bars[-1]
    days = layout(len(bars), width, ZOOMS[zoom])[2]
    title = Text.assemble((symbol, f"bold {p.text}"), (f"  {number(last.close, 2)}  ", f"bold {p.text}"), change((last.close / before.close - 1) * 100, p),
                          (f"   {days} Handelstage", p.dim), ("   × Trade" if trades else "", p.dim))
    rsi_height = 4 if height >= 24 else 0
    out = [title, Text(), *candles(bars, width, height - 2 - (rsi_height + 1 if rsi_height else 0), p, ZOOMS[zoom], lines, trades)]
    if rsi_height and zones.get("ok"):
        r = zones["rsi"]
        plot = width - AXIS
        values = [v for v in r["values"][-days:] if v is not None]
        low, high = min(20, *values), max(80, *values)
        rows = curve(values, plot, rsi_height, p, low=low, high=high, color=p.accent, marks=(r["low"], r["high"]))
        labels = {round((high - v) / (high - low) * (rsi_height * 4 - 1)) // 4: (f"{v:.0f}", c) for v, c in ((r["now"], p.accent), (r["low"], p.dim), (r["high"], p.dim))}
        out.append(Text.assemble((f"RSI über {r['period']} Tage" + (", an die Strategie angepasst" if r["custom"] else ""), p.dim), (f"  {number(r['now'], 0)}", p.accent)))
        for y, row in enumerate(rows):
            label, color = labels.get(y, ("", p.dim))
            out.append(Text.assemble(row, " " * max(0, plot - row.cell_len), (label.rjust(AXIS), color)))
    return out


def market_notes(zones: dict, width: int, p: Palette) -> list[Text]:
    """Warum die Linien dort liegen, in Worten."""
    if not zones.get("ok"):
        return wrap(zones.get("why", ""), width, p.dim)
    lines = [heading("Was der Chart zeigt", width, p), Text(), *wrap(zones["structure"], width, p.text), Text()]
    for x in zones["danger"]:
        lines += [Text(x["name"], f"bold {p.loss}"), *wrap(x["why"], width, p.dim), Text()]
    for x in sorted(zones["levels"], key=lambda x: abs(x["distance_pct"]))[:3]:
        lines += [leader(Text(x["name"], f"bold {p.text}"), Text(f"{number(x['low'], 2)}–{number(x['high'], 2)}", p.text), width, p),
                  *wrap(x["why"], width, p.dim), Text()]
    if zones["channel"].get("why"):
        lines += [Text(zones["channel"].get("name", "Trendkanal"), f"bold {p.text}"), *wrap(zones["channel"]["why"], width, p.dim), Text()]
    if zones["fibonacci"].get("why"):
        lines += [Text("Fibonacci", f"bold {p.text}"), *wrap(zones["fibonacci"]["why"], width, p.dim)]
    return lines


# Vorschlag

def proposal_lines(q: settings.Proposal, width: int, p: Palette) -> list[Text]:
    lines = [Text("Vorschlag", f"bold {p.accent}"), Text()]
    for name, before, after in q.changes():
        same = before == after
        lines.append(Text.assemble((f"{name:<16}", p.dim), (before, p.dim if not same else p.text),
                                   *([] if same else [("  →  ", p.accent), (after, f"bold {p.text}")])))
    if q.target and q.capital and q.new.horizon_days:
        from ..odds import chance_text, odds
        o = odds(q.new.risk_level, q.capital, q.target, q.new.horizon_days, q.new.max_loss_pct)
        bar = width - 34
        lines += [Text(), Text(f"Aus {money(q.capital)} werden {money(q.target)} in {q.new.horizon_days} Tagen?", f"bold {p.text}")]
        rows = [("Ziel erreicht", o.target_pct, p.gain, chance_text(o.target_pct))]
        if q.new.max_loss_pct:
            rows.append(("Verlustgrenze erreicht", o.loss_pct, p.loss, chance_text(o.loss_pct)))
        rows.append(("weder noch", o.between_pct, p.rule, chance_text(o.between_pct)))
        for name, pct, color, label in rows:
            lines.append(Text.assemble((f"{name:<23}", p.dim), share_bar(pct, max(8, bar), p, color), " ", (label, p.text)))
        lines += wrap(f"In einem von zehn Fällen bleiben weniger als {money(o.low)}. Ohne Vorsprung durch die Strategien gerechnet, große "
                      "Einbrüche sind in echt häufiger.", width, p.dim)
    if q.reason:
        lines += [Text(), *wrap(q.reason, width, p.text)]
    return lines


def tool_summary(name: str, args: object) -> str:
    """Kurzer Zusatz zum Werkzeugnamen, etwa die Aktie."""
    if not isinstance(args, dict):
        return ""
    if name == "stellschraube_setzen":
        return f"{args.get('name', '')}{' für ' + args['symbol'] if args.get('symbol') else ''}"
    if name in ("strategie_testen", "strategie_vormerken"):
        return strategy_name(f"{args.get('baustein', '')}({', '.join(f'{x:g}' if isinstance(x, (int, float)) else str(x) for x in args.get('parameter', []) or [])})")
    return str(args.get("symbol") or "")


def dump(value: object) -> str:
    return json.dumps(value, ensure_ascii=False)
