"""Dashboard als eine einzige HTML-Datei (ohne Server, auch am Handy lesbar).

Charts: TradingView Lightweight Charts™ (Apache-2.0, https://www.tradingview.com/lightweight-charts/),
eingebettet aus assets/. Alle Daten stehen als JSON in der Seite; Texte werden per textContent
gesetzt, nicht als HTML.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .explain import REGIME_TEXT, reason_text, strategy_text
from .journal import Journal
from .regime import REGIMES, classify

ASSET = Path(__file__).parent / "assets" / "lightweight-charts.standalone.production.js"
REGIME_COLORS = {"aufwaerts": "#2e7d32", "abwaerts": "#c62828", "seitwaerts": "#9e9e9e", "volatil": "#ef6c00"}


def _load(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def _settings(runner: dict) -> dict:
    from .risk_profile import profile
    level = runner.get("risk_level", 5)
    prof = profile(level)
    from datetime import datetime, timezone
    from .schedule import evaluation_text
    pending = runner.get("relab_pending", {})
    return {"level": level, "position": prof.max_position_pct, "stop": prof.stop_pct * 100,
            "reserve": prof.cash_reserve_pct, "dip": prof.dip_buy, "horizon_end": runner.get("horizon_end"),
            "next_eval": evaluation_text(datetime.now(timezone.utc)),
            "pending": [{"symbol": s, "count": p.get("count", 1), "since": p.get("since", ""), "reason": p.get("reason", "")}
                        for s, p in sorted(pending.items())]}


def next_eval_text(runner: dict, symbol: str) -> str:
    """Wann die Strategie dieser Aktie das nächste Mal neu bewertet wird, mit Vormerkung aus Nachrichten."""
    from datetime import datetime, timezone
    from .schedule import evaluation_text
    when = evaluation_text(datetime.now(timezone.utc))
    p = runner.get("relab_pending", {}).get(symbol)
    if p:
        return f"{when}, vorgemerkt wegen {p.get('count', 1)} Meldung(en): {p.get('reason', '')}"
    return f"{when}, laufende Prüfung"


def _rule_text(entry: dict | None) -> str:
    rule = (entry or {}).get("widerlegt_wenn") or {}
    if not rule:
        return "–"
    parts = []
    if rule.get("verluste_in_folge"):
        parts.append(f"{rule['verluste_in_folge']} Verluste in Folge")
    if rule.get("verlust_pct") is not None:
        parts.append(f"Verlust ab {rule['verlust_pct']:.1f} %")
    return " oder ".join(parts) + (f" ({entry.get('quelle')})" if entry.get("quelle") else "")


def _events(runner: dict) -> list[dict]:
    ev = [{"time": n.get("time", ""), "kind": "Meldung", "symbol": "–", "text": f"{n['title']}: {n['body']}"}
          for n in runner.get("notifications", [])]
    ev += [{"time": n.get("time", ""), "kind": "Nachricht, nicht gefragt" if n.get("decision") == "nicht_gefragt"
            else "Nachricht", "symbol": n.get("symbol", ""),
            "text": f"{n.get('decision')} ({n.get('by')}): {n.get('reason')} – "
                    + "; ".join(h['title'] for h in n.get('headlines', [])[:2])} for n in runner.get("news_log", [])]
    ev += [{"time": f.get("time", ""), "kind": "Widerlegung", "symbol": f.get("symbol", ""),
            "text": f"{f.get('strategy')}: {'widerlegt' if f.get('widerlegt') else 'nicht widerlegt'} – {f.get('reason')}"}
           for f in runner.get("falsify_log", [])]
    return sorted(ev, key=lambda e: e["time"], reverse=True)[:40]


def collect(state_dir: Path, watchlist: list[str], fetch, history_days: int = 300) -> dict:
    runner = _load(state_dir / "runner.json", {})
    broker = _load(state_dir / "broker.json", {})
    repertoire = _load(state_dir / "repertoire.json", {})
    fills = Journal(state_dir / "journal.sqlite").fills() if (state_dir / "journal.sqlite").exists() else []

    start = runner.get("start_capital", 10_000.0)
    cash = broker.get("cash", start)
    prices = broker.get("last_prices", {})
    positions = []
    for sym, p in sorted(broker.get("positions", {}).items()):
        price = prices.get(sym, p["avg_price"])
        positions.append({"symbol": sym, "qty": p["quantity"], "avg": p["avg_price"], "price": price,
                          "value": p["quantity"] * price, "pnl_pct": (price / p["avg_price"] - 1) * 100,
                          "stop": p.get("stop_loss"), "target": p.get("take_profit"),
                          "trail": p.get("trail_pct"), "high_water": p.get("high_water")})
    pos_value = sum(p["value"] for p in positions)
    total = cash + pos_value

    symbols = {}
    for sym in watchlist:
        try:
            bars = fetch(sym)
        except Exception:
            continue
        closes = [b.close for b in bars]
        regimes = classify(closes)
        bars, regimes = bars[-history_days:], regimes[-history_days:]
        symbols[sym] = {
            "bars": [{"time": b.time.date().isoformat(), "open": round(b.open, 4), "high": round(b.high, 4),
                      "low": round(b.low, 4), "close": round(b.close, 4)} for b in bars],
            "regimes": [{"time": b.time.date().isoformat(), "value": 1,
                         "color": REGIME_COLORS.get(r or "", "#e0e0e0")} for b, r in zip(bars, regimes)],
            "current_regime": regimes[-1] if regimes else None,
            "markers": [{"time": f.time.date().isoformat(),
                         "position": "belowBar" if f.side.value == "buy" else "aboveBar",
                         "color": "#1565c0" if f.side.value == "buy" else "#ad1457",
                         "shape": "arrowUp" if f.side.value == "buy" else "arrowDown",
                         "text": ("Kauf " if f.side.value == "buy" else "Verkauf ") + f"{f.quantity:g}"}
                        for f in fills if f.symbol == sym],
            "repertoire": {r: repertoire.get(sym, {}).get(r) for r in REGIMES},
            "rules": {r: _rule_text(repertoire.get(sym, {}).get(r)) for r in REGIMES},
            "next_eval": next_eval_text(runner, sym),
        }

    for p in positions:
        buys = [f for f in fills if f.symbol == p["symbol"] and f.side.value == "buy"]
        p["why_buy"] = reason_text(buys[-1].order_reason) if buys else "–"
        p["next_eval"] = next_eval_text(runner, p["symbol"])
        ipo = runner.get("ipo", {}).get(p["symbol"])
        if ipo:
            p["hold"] = (f"IPO-Regeln: {ipo.get('why')}. Verkauf bei Schlusskurs unter dem Anker {ipo.get('anchor')} $ "
                         "(VWAP seit Börsengang) oder über den Trailing-Stop (2 x Tagesspanne).")
            continue
        regime = symbols.get(p["symbol"], {}).get("current_regime")
        entry = repertoire.get(p["symbol"], {}).get(regime) if regime else None
        if entry:
            p["hold"] = (f"Aktuell {REGIME_TEXT.get(regime, regime)}. Halten, solange die Strategie investiert bleibt. "
                         f"Verkaufsbedingung: {strategy_text(entry['family'], entry['params'])[1]}.")
        else:
            p["hold"] = (f"Aktuell {REGIME_TEXT.get(regime, regime or 'unbekannt')}: keine geprüfte Strategie für diese "
                         "Marktlage, daher Verkauf beim nächsten Prüflauf.")
        p["hold"] += f" Stop-Loss {p['stop']:,.2f} $, Kursziel {p['target']:,.2f} $." if p.get("stop") and p.get("target") else ""
    spy_curve = []
    if "SPY" in symbols and runner.get("benchmark_start"):
        base = runner["benchmark_start"]
        spy_curve = [{"time": int(datetime.fromisoformat(b["time"] + "T21:00:00+00:00").timestamp()),
                      "value": round(start * b["close"] / base, 2)}
                     for b in symbols["SPY"]["bars"] if b["time"] >= runner.get("start_date", "")]
    equity = {}
    for point in runner.get("equity_curve", []):
        ts = int(datetime.fromisoformat(point["time"]).timestamp())
        equity[ts] = point["equity"]

    return {
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "start_date": runner.get("start_date"),
        "summary": {"start": start, "positions": pos_value, "cash": cash, "total": total,
                    "return_pct": (total / start - 1) * 100, "fx": broker.get("fx_rate_to_eur") or runner.get("fx_rate_to_eur", 0.92)},
        "equity": [{"time": t, "value": v} for t, v in sorted(equity.items())],
        "spy": spy_curve,
        "positions": positions,
        "closed": runner.get("closed", [])[-50:],
        "trades": [{"day": f.time.date().isoformat(), "symbol": f.symbol,
                    "side": "Kauf" if f.side.value == "buy" else "Verkauf", "qty": f.quantity, "price": f.price,
                    "amount": f.quantity * f.price, "fees": f.fees, "reason": reason_text(f.order_reason)}
                   for f in reversed(fills)][:200],
        "symbols": symbols,
        "history": [h for h in repertoire.get("_history", []) if h.get("action") != "keine"][-40:],
        "settings": _settings(runner),
        "ipo": [{"symbol": k, **v} for k, v in runner.get("ipo", {}).items()],
        "events": _events(runner),
        "research": [{"symbol": k, "bias": v.get("bias"), "reason": v.get("reason"), "time": v.get("time", "")[:10]}
                     for k, v in _load(state_dir / "research.json", {}).items() if not k.startswith("_")],
        "lessons": (_load(state_dir / "learnings.json", [{}]) or [{}])[-1],
    }


_PAGE = """<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TRBSTFA Dashboard</title>
<meta name="claude:search" content="Dashboard eines Aktien-Trading-Bots im Paper-Trading mit Spielgeld. Zeigt Startkapital, Cash, Gesamtwert und Rendite, die Wertentwicklung gegen den S&amp;P 500 sowie Kerzencharts je Aktie mit Kauf- und Verkaufspfeilen und farbiger Marktlage. Darunter Strategie-Repertoire, offene und abgeschlossene Trades und die Laborhistorie.">
<style>
:root{--bg:#f7f7f5;--card:#fff;--ink:#1d1d1b;--mute:#6b6b66;--line:#e4e4df;--pos:#2e7d32;--neg:#c62828}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--ink)}
main{max-width:1100px;margin:0 auto;padding:16px}h1{font-size:22px;margin:4px 0}h2{font-size:17px;margin:0 0 10px}
.sub{color:var(--mute);font-size:13px}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;margin:14px 0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}
.kpi .l{color:var(--mute);font-size:12px}.kpi .v{font-size:20px;font-weight:600;font-variant-numeric:tabular-nums}.kpi .e{color:var(--mute);font-size:12px}
.pos{color:var(--pos)}.neg{color:var(--neg)}
td.why{min-width:240px;max-width:380px;white-space:normal;font-size:12px;line-height:1.4}
table{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:6px;border-bottom:1px solid var(--line)}
th{color:var(--mute);font-weight:500}.scroll{overflow-x:auto}
.chart{height:340px}.small{height:240px}
select{font:inherit;padding:6px 8px;border-radius:8px;border:1px solid var(--line);background:#fff}
.legend span{display:inline-block;margin-right:12px;font-size:12px}.dot{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}
footer{color:var(--mute);font-size:12px;margin:20px 0}a{color:#1565c0}
</style></head><body><main>
<h1>TRBSTFA – Paper-Trading</h1>
<div class="sub" id="meta"></div>
<div class="kpis" id="kpis"></div>

<section class="card"><h2>Transaktionen (Trades)</h2><div class="sub" id="tradecount"></div><div class="scroll"><table id="trades"></table></div></section>

<section class="card"><h2>Wertentwicklung</h2><div class="sub">Depotwert gesamt gegen S&amp;P 500 (SPY) mit gleichem Startkapital</div><div id="equity" class="chart small"></div></section>

<section class="card"><h2>Kurs, Trades und Marktlage</h2>
<select id="sym"></select> <span class="sub" id="regnow"></span>
<div class="legend" id="legend"></div>
<div id="price" class="chart"></div>
<div class="sub" id="nexteval"></div><div class="scroll"><table id="rep"></table></div></section>

<section class="card"><h2>Einstellungen des Bots</h2><div class="sub" id="settings"></div></section>
<section class="card"><h2>Portfolio</h2><div class="sub">Gehaltene Wertpapiere aus ausgeführten Kauforders</div><div class="scroll"><table id="positions"></table></div></section>
<section class="card"><h2>Offene Orders</h2><div class="sub">Erteilte, noch nicht ausgeführte Orders, die auf ihren Auslösekurs warten</div><div class="scroll"><table id="orders"></table></div></section>
<section class="card"><h2>Realisierte Gewinne und Verluste</h2><div class="sub">Geschlossene Positionen: gekauft und wieder verkauft, Ergebnis nach Gebühren</div><div class="scroll"><table id="closed"></table></div></section>
<section class="card"><h2>Meldungen, Nachrichten und Widerlegungen</h2><div class="sub">Was der Bot selbst bemerkt und wie er reagiert hat</div><div class="scroll"><table id="events"></table></div></section>
<section class="card"><h2>Frische Börsengänge (IPO-Regeln)</h2><div class="sub">Eigene feste Regeln, solange die Historie für das Labor zu kurz ist. Kauf nur in der Kaufzone oder bei Ausbruch mit hohem Volumen, nie rund um Indexaufnahme oder Lock-up-Ende.</div><div class="scroll"><table id="ipo"></table></div></section>
<section class="card"><h2>Lagebild je Aktie</h2><div class="sub">Einschätzung des Sprachmodells aus Makrolage, Geopolitik und Abhängigkeiten. „negativ“ sperrt neue Käufe.</div><div class="scroll"><table id="research"></table></div></section>
<section class="card"><h2>Letzte Nachbetrachtung</h2><div class="sub" id="lessons"></div></section>
<section class="card"><h2>Labor: letzte Änderungen am Repertoire</h2><div class="scroll"><table id="history"></table></div></section>
<footer>Spielgeld, keine echten Orders, keine Anlageberatung. Lizenz PolyForm Noncommercial 1.0.0 – Fabian (MasterOfDisaster3) und Stanislaus (Teydra).
Charts: <a href="https://www.tradingview.com/lightweight-charts/" rel="noopener">TradingView Lightweight Charts™</a> (Apache-2.0).</footer>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>__LIB__</script>
<script>
(function(){
const D = JSON.parse(document.getElementById('data').textContent);
const LC = window.LightweightCharts;
const fmt = (v, d=2) => Number(v).toLocaleString('de-AT', {minimumFractionDigits:d, maximumFractionDigits:d});
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e; };
const REG = {aufwaerts:['Aufwärts','#2e7d32'], abwaerts:['Abwärts','#c62828'], seitwaerts:['Seitwärts','#9e9e9e'], volatil:['Volatil','#ef6c00']};

document.getElementById('meta').textContent = 'Depot eröffnet am ' + (D.start_date || '–') + ' · Stand ' + D.generated;
const s = D.summary, fx = s.fx;
const kpis = [['Startkapital', s.start], ['Marktwert Portfolio', s.positions], ['Liquidität (Cash)', s.cash], ['Depotwert gesamt', s.total]];
const k = document.getElementById('kpis');
for (const [label, v] of kpis) { const d = el('div', undefined, 'kpi'); d.append(el('div', label, 'l'), el('div', fmt(v) + ' $', 'v'), el('div', '≈ ' + fmt(v*fx) + ' €', 'e')); k.append(d); }
const r = el('div', undefined, 'kpi'); r.append(el('div', s.return_pct >= 0 ? 'Performance seit Start' : 'Performance seit Start', 'l'),
  el('div', (s.return_pct >= 0 ? '+' : '') + fmt(s.return_pct) + ' %', 'v ' + (s.return_pct >= 0 ? 'pos' : 'neg')),
  el('div', (s.total - s.start >= 0 ? '+' : '') + fmt(s.total - s.start) + ' $', 'e')); k.append(r);

const base = {layout:{background:{color:'#fff'}, textColor:'#1d1d1b', attributionLogo:true}, grid:{vertLines:{color:'#f0f0ec'}, horzLines:{color:'#f0f0ec'}},
  rightPriceScale:{borderColor:'#e4e4df'}, timeScale:{borderColor:'#e4e4df'}, autoSize:true};

const eq = LC.createChart(document.getElementById('equity'), base);
eq.addSeries(LC.LineSeries, {color:'#1565c0', lineWidth:2, title:'Bot'}).setData(D.equity);
if (D.spy.length) eq.addSeries(LC.LineSeries, {color:'#9e9e9e', lineWidth:1, title:'SPY'}).setData(D.spy);
eq.timeScale().fitContent();

const legend = document.getElementById('legend');
for (const [key, [name, color]] of Object.entries(REG)) { const sp = el('span'); const dot = el('span', undefined, 'dot'); dot.style.background = color; sp.append(dot, document.createTextNode(name)); legend.append(sp); }

const pc = LC.createChart(document.getElementById('price'), base);
const candles = pc.addSeries(LC.CandlestickSeries, {upColor:'#2e7d32', downColor:'#c62828', borderVisible:false, wickUpColor:'#2e7d32', wickDownColor:'#c62828'});
const regime = pc.addSeries(LC.HistogramSeries, {priceScaleId:'regime', lastValueVisible:false, priceLineVisible:false});
pc.priceScale('regime').applyOptions({scaleMargins:{top:0.93, bottom:0}, visible:false});
const markers = LC.createSeriesMarkers(candles, []);

const sel = document.getElementById('sym');
for (const sym of Object.keys(D.symbols)) sel.append(el('option', sym));
function show(sym) {
  const x = D.symbols[sym]; if (!x) return;
  candles.setData(x.bars); regime.setData(x.regimes); markers.setMarkers(x.markers); pc.timeScale().fitContent();
  document.getElementById('regnow').textContent = 'Aktuelle Marktlage: ' + (REG[x.current_regime] ? REG[x.current_regime][0] : '–');
  const t = document.getElementById('rep'); t.replaceChildren();
  const h = el('tr'); for (const c of ['Marktlage','Strategie im Repertoire','Test netto %','Kaufen-und-Halten %','Seit','Widerlegt wenn']) h.append(el('th', c)); t.append(h);
  for (const [key, [name]] of Object.entries(REG)) {
    const e = x.repertoire[key]; const tr = el('tr');
    tr.append(el('td', name), el('td', e ? e.family + '(' + e.params.join(', ') + ')' : '– (bleibt in Cash)'),
      el('td', e ? fmt(e.test.net_return_pct) : '–'), el('td', e ? fmt(e.test_buy_hold.net_return_pct) : '–'), el('td', e ? e.since.slice(0,10) : '–'), el('td', e ? x.rules[key] : '–'));
    t.append(tr);
  }
  document.getElementById('nexteval').textContent = 'Nächste Prüfung der Strategien: ' + x.next_eval;
}
sel.addEventListener('change', () => show(sel.value));
if (sel.options.length) show(sel.value);

function table(id, cols, rows, empty) {
  const t = document.getElementById(id); const h = el('tr'); for (const c of cols) h.append(el('th', c)); t.append(h);
  if (!rows.length) { const tr = el('tr'); const td = el('td', empty); td.colSpan = cols.length; tr.append(td); t.append(tr); }
  for (const row of rows) { const tr = el('tr'); for (const [v, cls] of row) tr.append(el('td', v, cls)); t.append(tr); }
}
table('positions', ['Wertpapier','Stück','Einstandskurs $','Aktueller Kurs $','Marktwert $','Unrealisierter G/V %','Warum gekauft','Warum gehalten / wann verkauft','Nächste Prüfung'],
  D.positions.map(p => [[p.symbol],[fmt(p.qty,0)],[fmt(p.avg)],[fmt(p.price)],[fmt(p.value)],[(p.pnl_pct>=0?'+':'')+fmt(p.pnl_pct), p.pnl_pct>=0?'pos':'neg'],[p.why_buy,'why'],[p.hold,'why'],[p.next_eval,'why']]), 'Portfolio leer');
const orders = [];
for (const p of D.positions) {
  if (p.stop) orders.push([[p.symbol],[p.trail ? 'Trailing-Stop-Order (Verkauf), ' + fmt(p.trail*100,0) + ' % unter Höchstkurs ' + fmt(p.high_water) + ' $' : 'Stop-Loss-Order (Verkauf)'],[fmt(p.qty,0)],['bei ' + fmt(p.stop) + ' $ oder tiefer'],[fmt((p.stop/p.price-1)*100) + ' %']]);
  if (p.target) orders.push([[p.symbol],['Take-Profit-Order (Limit-Verkauf)'],[fmt(p.qty,0)],['bei ' + fmt(p.target) + ' $ oder höher'],['+' + fmt((p.target/p.price-1)*100) + ' %']]);
}
table('orders', ['Wertpapier','Ordertyp','Stück','Auslösekurs','Abstand zum aktuellen Kurs'], orders, 'Keine offenen Orders');
const nb = D.trades.filter(t => t.side === 'Kauf').length, ns = D.trades.length - nb;
document.getElementById('tradecount').textContent = 'Jede ausgeführte Order, Kauf oder Verkauf, ist eine Transaktion. Bisher ' + D.trades.length + ': ' + nb + ' Käufe, ' + ns + ' Verkäufe.';
table('trades', ['Datum','Wertpapier','Art','Stück','Ausführungskurs $','Kurswert $','Gebühr $','Grund'],
  D.trades.map(t => [[t.day],[t.symbol],[t.side, t.side === 'Kauf' ? 'pos' : 'neg'],[fmt(t.qty,0)],[fmt(t.price)],[fmt(t.amount)],[fmt(t.fees)],[t.reason || '–','why']]), 'Noch keine Transaktionen');
table('closed', ['Verkauft am','Wertpapier','Marktlage','Strategie','Realisierter G/V $'],
  D.closed.slice().reverse().map(c => [[c.day],[c.symbol],[c.regime||'–'],[c.strategy||'–'],[(c.pnl>=0?'+':'')+fmt(c.pnl), c.pnl>=0?'pos':'neg']]), 'Noch keine realisierten Gewinne oder Verluste');
table('history', ['Zeit','Aktie','Marktlage','Aktion','Strategie','Hinweis'],
  D.history.slice().reverse().map(h => [[h.time.slice(0,16).replace('T',' ')],[h.symbol],[h.regime],[h.action],[h.strategy||'–'],[h.note]]), 'Noch keine Laborläufe');
const st = D.settings;
document.getElementById('settings').textContent = 'Risikostufe ' + st.level + '/10 · bis ' + fmt(st.position,0) + ' % je Aktie · Stop höchstens ' + fmt(st.stop,0) + ' % unter dem Kauf, Ziel mindestens das Doppelte · Cash-Reserve ' + fmt(st.reserve,0) + ' % · Nachkauf bei Panik: ' + (st.dip ? 'ja' : 'nein') + ' · Anlagehorizont: ' + (st.horizon_end ? 'bis ' + st.horizon_end : 'unbefristet') + ' · Nur Spot, kein Leerverkauf. Je höher die Risikostufe, desto wahrscheinlicher sind große Verluste.'
  + ' · Strategien rechnen auf Tageskerzen, nächste Prüfung: ' + st.next_eval
  + (st.pending.length ? ' · Zur Neuprüfung vorgemerkt: ' + st.pending.map(p => p.symbol + ' (' + p.count + ' Meldung' + (p.count > 1 ? 'en' : '') + ')').join(', ') : ' · Nichts zur Neuprüfung vorgemerkt');
table('events', ['Zeit','Art','Aktie','Inhalt'], D.events.map(e => [[e.time.slice(0,16).replace('T',' ')],[e.kind],[e.symbol],[e.text,'why']]), 'Noch keine Ereignisse');
table('research', ['Aktie','Einschätzung','Begründung','Stand'], D.research.map(r => [[r.symbol],[r.bias||'–', r.bias==='positiv'?'pos':r.bias==='negativ'?'neg':''],[r.reason||'–','why'],[r.time]]), 'Noch kein Lagebild (braucht das Sprachmodell)');
table('ipo', ['Aktie','Kurs $','Anker $','Kaufzone $','Entscheidung','Begründung','Nullhypothese'], D.ipo.map(i => [[i.symbol],[fmt(i.last)],[fmt(i.anchor)],[i.zone ? fmt(i.zone[0]) + '–' + fmt(i.zone[1]) : '–'],[i.action],[i.why,'why'],[i.refuted ? 'widerlegt: ' + i.refuted : 'intakt']]), 'Noch keine IPO-Analyse');
const L = D.lessons || {};
const LL = [].concat(L.lessons||[], L.missing_info||[], L.missed||[]);
document.getElementById('lessons').textContent = L.time ? (L.time.slice(0,10) + ' (' + L.by + '): ' + (LL.length ? LL.join(' · ') : 'keine Auffälligkeiten')) : 'Noch keine Nachbetrachtung';
})();
</script></body></html>
"""


def render(data: dict) -> str:
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    lib = ASSET.read_text(encoding="utf-8").replace("</script", "<\\/script")
    return _PAGE.replace("__DATA__", payload).replace("__LIB__", lib)


def build_dashboard(state_dir: Path, watchlist: list[str], fetch, out: Path | None = None) -> Path:
    out = out or state_dir / "dashboard.html"
    out.write_text(render(collect(state_dir, watchlist, fetch)), encoding="utf-8")
    return out
