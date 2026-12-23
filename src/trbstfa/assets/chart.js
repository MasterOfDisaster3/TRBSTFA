/* Chart-Oberfläche von TRB-STFA.
 *
 * Zeichnet auf TradingView Lightweight Charts (window.LightweightCharts). Gerechnet wird in Python (zones.py,
 * plan.py, chart.py); hier wird nur dargestellt. Positionen "i" sind Kerzennummern im Ausschnitt und zugleich
 * die logischen Positionen der Chart-Bibliothek.
 *
 * Texte aus Daten kommen nur per textContent in die Seite, nie als HTML.
 */
const TRBChart = (() => {
'use strict';
const LC = window.LightweightCharts;
const VIENNA = 'Europe/Vienna', NEW_YORK = 'America/New_York';
const LAYERS = [
  ['trades', 'Trades'], ['plan', 'Orders'], ['levels', 'Widerstände'], ['fib', 'Fibonacci'],
  ['volume', 'Volumen'], ['waves', 'Wellen'], ['channel', 'Trendkanäle'], ['danger', 'Gefahrenzonen'], ['rsi', 'RSI'],
];
const WAVES = {klein: 'kleine Welle', mittel: 'mittlere Welle', gross: 'große Welle'};
const REGIMES = {a: ['Aufwärts', '--reg-a'], b: ['Abwärts', '--reg-b'], s: ['Seitwärts', '--reg-s'], v: ['Volatil', '--reg-v']};
const QUICK = ['Warum hast du das hier so entschieden?', 'Hätten wir hier nicht kaufen sollen?',
  'Such ähnliche Situationen und teste sie im Paper Trading.'];

const num = (v, d = 2) => Number(v).toLocaleString('de-DE', {minimumFractionDigits: d, maximumFractionDigits: d});
const signed = (v, d = 1) => (v > 0 ? '+' : v < 0 ? '−' : '') + num(Math.abs(v), d);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const svg = (tag, attrs) => { const e = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem('trbstfa.' + k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem('trbstfa.' + k, JSON.stringify(v)); } catch { /* ohne Speicher geht es auch */ } },
};
const dayOf = (() => { const f = new Intl.DateTimeFormat('en-CA', {timeZone: NEW_YORK}); return t => f.format(new Date(t * 1000)); })();
const clock = (t, opts) => new Intl.DateTimeFormat('de-AT', {timeZone: VIENNA, ...opts}).format(new Date(t * 1000));
const dayText = d => `${d.slice(8, 10)}.${d.slice(5, 7)}.${d.slice(2, 4)}`;
const when = (f) => f.at_close ? `${dayText(f.day)}, zum Tagesschluss` : `${dayText(f.day)}, ${clock(f.t, {hour: '2-digit', minute: '2-digit'})} Uhr`;

/* Kleines Zeichen je Ebene: in der Leiste, in den Listen und als Legende dasselbe */
function key(kind) {
  const s = svg('svg', {viewBox: '0 0 16 12', class: 'trb-key', 'aria-hidden': 'true'});
  const c = v => `var(--${v})`;
  const line = (x1, y1, x2, y2, stroke, more = {}) => s.append(svg('line', {x1, y1, x2, y2, stroke: c(stroke), 'stroke-width': 1.8, 'stroke-linecap': 'round', ...more}));
  const cross = (x, col) => { line(x - 3, 3, x + 3, 9, col, {'stroke-width': 2.2}); line(x - 3, 9, x + 3, 3, col, {'stroke-width': 2.2}); };
  if (kind === 'trades') { cross(4, 'buy'); cross(12, 'sell'); }
  else if (kind === 'kauf') cross(8, 'buy');
  else if (kind === 'verkauf') cross(8, 'sell');
  else if (kind === 'plan') line(1, 6, 15, 6, 'ink', {'stroke-dasharray': '1.5 3'});
  else if (kind === 'levels') s.append(svg('rect', {x: 0, y: 3, width: 16, height: 6, fill: c('level'), opacity: .55}));
  else if (kind === 'fib') { line(1, 2, 15, 2, 'fib', {'stroke-width': 1.2}); line(1, 6, 15, 6, 'fib', {'stroke-width': 1.2}); line(1, 10, 15, 10, 'fib', {'stroke-width': 1.2}); }
  else if (kind === 'volume') { [[0, 5], [4, 10], [8, 16]].forEach(([y, w]) => s.append(svg('rect', {x: 0, y, width: w, height: 3, fill: c('vol')}))); }
  else if (kind === 'waves') s.append(svg('polyline', {points: '1,10 5,3 9,8 15,1', fill: 'none', stroke: c('ink'), 'stroke-width': 1.4}));
  else if (kind === 'channel') { line(1, 7, 14, 1, 'mute', {'stroke-dasharray': '3 2'}); line(1, 11, 14, 5, 'mute', {'stroke-dasharray': '3 2'}); }
  else if (kind === 'danger') { s.append(svg('rect', {x: .5, y: .5, width: 15, height: 11, fill: 'none', stroke: c('danger')})); line(3, 11, 9, 1, 'danger', {'stroke-width': 1}); line(8, 11, 14, 1, 'danger', {'stroke-width': 1}); }
  else if (kind === 'rsi') s.append(svg('path', {d: 'M1 8 C4 1 6 1 8 6 S12 11 15 4', fill: 'none', stroke: c('buy'), 'stroke-width': 1.6}));
  return s;
}

/* ---------------------------------------------------------------- Zeichnen auf dem Kursbereich */
class Overlay {
  constructor(app, bottom) { this.app = app; this.bottom = bottom; const self = this;
    this.view = {zOrder: () => bottom ? 'bottom' : 'top', renderer: () => ({draw: t => t.useMediaCoordinateSpace(s => self.draw(s.context, s.mediaSize))})}; }
  attached(p) { this.update = p.requestUpdate; }
  updateAllViews() {}
  paneViews() { return [this.view]; }
  draw(ctx, size) {
    const a = this.app; if (!a.frame || !a.frame.zones.ok) return;
    const ts = a.chart.timeScale();
    const g = {ctx, w: size.width, h: size.height, c: a.colors, z: a.frame.zones, n: a.frame.bars.length, bs: ts.options().barSpacing,
      x: i => ts.logicalToCoordinate(i), y: p => a.candles.priceToCoordinate(p), on: k => a.layers[k], hi: a.highlight, taken: [[0, 0, a.plot.clientWidth < 620 ? 190 : 570, 26]]};
    ctx.save(); ctx.lineJoin = 'round'; ctx.textBaseline = 'middle'; ctx.font = FONT;
    if (this.bottom) drawBack(g, a); else drawFront(g, a);
    ctx.restore();
  }
}
const FONT = '12px system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';

function band(g, x0, x1, low, high, color, alpha, minH = 3) {
  const y0 = g.y(high), y1 = g.y(low); if (y0 === null || y1 === null) return null;
  const h = Math.max(minH, y1 - y0), top = (y0 + y1) / 2 - h / 2;
  g.ctx.globalAlpha = alpha; g.ctx.fillStyle = color; g.ctx.fillRect(x0, top, x1 - x0, h); g.ctx.globalAlpha = 1;
  return [top, h];
}
function stroke(g, pts, color, width = 1, dash = [], alpha = 1) {
  const {ctx} = g; ctx.beginPath(); pts.forEach(([x, y], k) => k ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
  ctx.globalAlpha = alpha; ctx.strokeStyle = color; ctx.lineWidth = width; ctx.setLineDash(dash); ctx.stroke(); ctx.setLineDash([]); ctx.globalAlpha = 1;
}
/* Text nur zeichnen, wo noch nichts steht */
function free(g, x, y, w, h = 14) {
  const r = [x - w / 2, y - h / 2, w, h]; if (g.taken.some(q => r[0] < q[0] + q[2] && r[0] + w > q[0] && r[1] < q[1] + q[3] && r[1] + h > q[1])) return false;
  g.taken.push(r); return true;
}
const dim = (g, id) => g.hi && g.hi !== id ? .3 : 1;

function drawBack(g, a) {
  const {ctx, z, c, w, h, n} = g, last = g.x(n - 1);
  if (a.frame.regimes) { // Marktlage als schmaler Streifen am unteren Rand
    const r = a.frame.regimes; let s = 0;
    for (let i = 1; i <= n; i++) if (i === n || r[i] !== r[s]) {
      if (REGIMES[r[s]]) { ctx.fillStyle = c[REGIMES[r[s]][1].slice(2)]; ctx.fillRect(g.x(s) - g.bs / 2, h - 4, (i - s) * g.bs, 4); }
      s = i;
    }
  }
  if (g.on('volume') && z.volume.found) { // Volumenprofil am linken Rand
    const v = z.volume, max = w * .17;
    v.bins.forEach((b, k) => {
      const low = v.low + k * v.step, mid = low + v.step / 2, y0 = g.y(low + v.step), y1 = g.y(low);
      const strong = v.nodes.some(q => mid >= q.low && mid <= q.high);
      ctx.globalAlpha = (strong ? .42 : .17) * (g.hi && !g.hi.startsWith('volumen') ? .4 : 1); ctx.fillStyle = c.vol;
      ctx.fillRect(0, y0 + .5, max * b, Math.max(1, y1 - y0 - 1));
    });
    ctx.globalAlpha = 1;
  }
  if (g.on('danger')) for (const d of z.danger) { // schraffiert, nur rund um den aktuellen Kurs
    const x0 = Math.max(0, g.x(d.from ?? n - 22)), y0 = Math.max(0, g.y(d.high)), y1 = Math.min(h, g.y(d.low));
    if (y1 <= y0 || x0 >= w) continue;
    const below = d.high <= a.info.price, tall = y1 - y0 > 110, a0 = tall && !below ? y1 - 110 : y0, a1 = tall && below ? y0 + 110 : y1; // hohe Zonen laufen aus, statt das Bild zu füllen
    ctx.save(); ctx.beginPath(); ctx.rect(x0, a0, w - x0, a1 - a0); ctx.clip();
    let paint = c.danger; if (tall) { paint = ctx.createLinearGradient(0, below ? a0 : a1, 0, below ? a1 : a0); paint.addColorStop(0, c.danger); paint.addColorStop(1, c.danger + '00'); }
    ctx.globalAlpha = .08 * dim(g, d.id); ctx.fillStyle = paint; ctx.fillRect(x0, a0, w - x0, a1 - a0);
    ctx.globalAlpha = .38 * dim(g, d.id); ctx.strokeStyle = paint; ctx.lineWidth = 1; ctx.beginPath(); const dh = a1 - a0;
    for (let x = x0 - dh - (x0 % 9); x < w; x += 9) { ctx.moveTo(x, a1); ctx.lineTo(x + dh, a0); }
    ctx.stroke(); ctx.restore();
  }
  if (g.on('levels')) for (const l of z.levels) {
    const x0 = Math.max(0, g.x(l.first)), f = dim(g, l.id), on = g.hi === l.id;
    band(g, x0, w, l.low, l.high, c.level, (on ? .4 : .2) * f, 4);
  }
  const wave = a.wave();
  if (g.on('fib') && wave) band(g, Math.max(0, g.x(wave.to.i)), w, wave.zone.low, wave.zone.high, c.fib, .13 * (g.hi && !/^(fibonacci|retracement)/.test(g.hi) ? .3 : 1));
  const deal = g.on('trades') && a.deal(); // Risiko rot, Chance grün, wie das Werkzeug „Long-Position“ auf Handelsplattformen
  if (deal) {
    const {buy, sell} = deal, x0 = g.x(buy.i), x1 = Math.max(x0 + 70, sell ? g.x(sell.i) : last); band(g, x0, x1, buy.stop, buy.price, c.down, .16, 1); if (buy.target) band(g, x0, x1, buy.price, buy.target, c.up, .14, 1);
  } else if (g.on('trades') && a.info.position && last !== null) { // Gewinn oder Verlust seit dem Kauf
    const p = a.info.position, buy = a.fills.filter(f => f.side === 'kauf' && f.i >= 0).at(-1);
    if (buy) band(g, g.x(buy.i), last, Math.min(p.avg, a.info.price), Math.max(p.avg, a.info.price), a.info.price >= p.avg ? c.up : c.down, .12, 1);
  }
}

function drawFront(g, a) {
  const {ctx, z, c, w, h, n} = g, last = g.x(n - 1), labels = [];
  const right = (price, text, color, id, short, strong) => { const y = g.y(price); if (y !== null) labels.push({y, price, text, short, color, id, strong}); };
  const wave = a.wave(), trades = g.on('trades') ? layTrades(g, a) : [];
  if (g.on('channel')) for (const k of z.channels) drawChannel(g, a, k, z.contacts.filter(q => q.small === k.id || q.big === k.id));
  if (g.on('channel')) for (const q of z.contacts) { // erwarteter Kontakt zweier Kanäle, nur wenn er ins Bild passt
    const x = xAt(g, q.i), y = g.y(q.price); if (x > w - 8 || y === null || y < 6 || y > h - 10) continue; const f = dim(g, q.id);
    ctx.globalAlpha = f; ctx.beginPath(); ctx.arc(x, y, 5.5, 0, 7); ctx.fillStyle = c.card; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = c.ink; ctx.stroke(); ctx.globalAlpha = 1;
    if (free(g, x, y - 16, 86)) halo(g, `Kontakt ${num(q.price)}`, x, y - 16, c.ink, f);
  }
  if (g.on('waves')) {
    const f = g.hi && !/^(swing|welle|elliott)/.test(g.hi) ? .25 : 1;
    if (z.waves.length > 1) stroke(g, z.waves.map(p => [g.x(p.i), g.y(p.price)]), c.ink, 1.2, [], .45 * f);
    ctx.textAlign = 'center';
    for (const p of z.swings) {
      const x = g.x(p.i), y = g.y(p.price); if (x < -20 || x > w + 20) continue;
      const up = p.kind === 'hoch', s = up ? -1 : 1;
      ctx.globalAlpha = .75 * f; ctx.fillStyle = c.ink; ctx.beginPath(); ctx.arc(x, y + s * 5, p.confirmed ? 1.8 : 1.2, 0, 7); ctx.fill();
      if (g.bs >= 6 && p.label && free(g, x, y + s * 16, 18)) { ctx.fillStyle = c.mute; ctx.globalAlpha = f; ctx.fillText(p.label, x, y + s * 16); }
      ctx.globalAlpha = 1;
    }
    if (g.bs >= 3) z.waves.slice(1).forEach((p, k) => { // Größe jeder Welle an ihrem Ende
      const q = z.waves[k], x = g.x(p.i), s = p.kind === 'hoch' ? -1 : 1; if (x < 0 || x > w) return;
      const y = g.y(p.price) + s * (g.bs >= 6 ? 31 : 17); if (free(g, x, y, 40)) halo(g, `${signed((p.price / q.price - 1) * 100, 0)} %`, x, y, c.ink, f);
    });
    if (g.bs >= 4.5 && z.elliott.found) for (const p of z.elliott.labels) if (p.label !== '0') { // Deutung: gestrichelter Kreis
      const x = g.x(p.i), y = g.y(p.price) + (p.kind === 'hoch' ? -48 : 48); if (x < 0 || x > w || !free(g, x, y, 18, 18)) continue;
      ctx.beginPath(); ctx.arc(x, y, 9, 0, 7); ctx.fillStyle = c.card; ctx.fill(); ctx.strokeStyle = c.mute; ctx.lineWidth = 1; ctx.setLineDash([2, 2]); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = c.mute; ctx.fillText(p.label, x, y + .5);
    }
  }
  if (g.on('levels')) for (const l of z.levels) {
    const f = dim(g, l.id), y = g.y(l.mid);
    ctx.fillStyle = c.level; ctx.globalAlpha = f;
    if (g.bs >= 3) for (const i of l.turns) { const x = g.x(i); if (x > 0) { ctx.beginPath(); ctx.moveTo(x - 4, y); ctx.lineTo(x, y - 4); ctx.lineTo(x + 4, y); ctx.lineTo(x, y + 4); ctx.fill(); } }
    ctx.globalAlpha = 1;
    right(l.mid, `${l.name}  ${num(l.mid)}`, c.level, l.id, `${l.kind === 'widerstand' ? 'W' : 'U'}${l.name.slice(-1)} ${num(l.mid)}`, true);
  }
  if (g.on('fib') && wave) {
    const x0 = g.x(wave.from.i), f = g.hi && !/^(fibonacci|retracement)/.test(g.hi) ? .3 : 1;
    stroke(g, [[x0, g.y(wave.from.price)], [g.x(wave.to.i), g.y(wave.to.price)]], c.fib, 1.5, [2, 4], .9 * f);
    for (const l of wave.levels) {
      const y = g.y(l.price), main = l.f === .5 || l.f === .618;
      stroke(g, [[Math.max(0, l.f === 0 ? g.x(wave.to.i) : x0), y], [w, y]], c.fib, main ? 1.5 : 1, [], (main ? .95 : .6) * f);
      right(l.price, `Fib ${num(l.f * 100, 1)} %  ${num(l.price)}`, c.fib, wave.id, `${num(l.f * 100, 1)} %`);
    }
  }
  if (g.on('volume') && z.volume.found && g.bs >= 4) { // Kerzen mit auffällig hohem Volumen
    ctx.textAlign = 'center'; ctx.fillStyle = c.mute;
    for (const s of z.spikes) { const x = g.x(s.i); const y = h - 4 - h * .13 - 8; if (x > 0 && x < w && free(g, x, y, 28)) ctx.fillText(`${num(s.factor, 1)}×`, x, y); }
  }
  if (g.on('plan')) for (const p of a.info.plan) {
    if (!p.trigger_price) continue;
    const y = g.y(p.trigger_price), col = p.action === 'kaufen' ? c.buy : c.sell, order = p.source === 'order';
    if (inZone(p, a.info.price)) { // Kurs liegt schon in der Zone: Bereich statt Schwelle
      const [lo, hi] = [p.trigger_price, p.until_price].sort((u, v) => u - v); band(g, last, w, lo, hi, col, .13 * dim(g, p.id)); for (const q of [lo, hi]) stroke(g, [[last, g.y(q)], [w, g.y(q)]], col, 1.5, [1.5, 4], .8 * dim(g, p.id));
      right(hi, `${p.action === 'kaufen' ? 'Kaufzone' : 'Verkaufszone'} bis  ${num(hi)}`, col, p.id, `Zone ${num(hi)}`, true); right(lo, `${p.action === 'kaufen' ? 'Kaufzone' : 'Verkaufszone'} ab  ${num(lo)}`, col, p.id, `Zone ${num(lo)}`, true); continue;
    }
    const start = order && a.fills.length ? g.x(Math.max(0, a.fills.filter(f => f.side === 'kauf').at(-1)?.i ?? n - 1)) : last;
    const f = dim(g, p.id), from = Math.max(0, Math.min(start, w - 40));
    stroke(g, [[from, y], [w, y]], col, 1.5, order ? [7, 4] : [1.5, 4], (p.blocked ? .5 : 1) * f);
    const edge = p.direction === 'unter' ? 1 : -1; // kleiner Pfeil: auf dieser Seite wird gehandelt
    if (y > 0 && y < h) { ctx.fillStyle = col; ctx.globalAlpha = f; const ax = Math.max(from + 10, last + 14); ctx.beginPath(); ctx.moveTo(ax - 4, y + edge * 3); ctx.lineTo(ax + 4, y + edge * 3); ctx.lineTo(ax, y + edge * 9); ctx.fill(); ctx.globalAlpha = 1; }
    const name = planName(p); right(p.trigger_price, `${name}  ${num(p.trigger_price)}`, col, p.id, `${name.split(' ')[0]} ${num(p.trigger_price)}`, true);
  }
  const deal = g.on('trades') && a.deal(); if (deal) drawDeal(g, a, deal, last);
  drawLabels(g, a, labels, last);
  drawTrades(g, a, trades); // zuletzt: das X wird von nichts verdeckt
  if (a.ai) for (const p of a.pins()) { // eigene Notizen als kleine Quadrate
    const x = g.x(p.i), y = g.y(p.price); if (x === null || y === null) continue;
    ctx.fillStyle = c.card; ctx.strokeStyle = c.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.rect(x - 5, y - 5, 10, 10); ctx.fill(); ctx.stroke();
    if (p.draft) { ctx.fillStyle = c.ink; ctx.fillRect(x - 2, y - 2, 4, 4); }
  }
}
/* Position zwischen und hinter den Kerzen. Die Bibliothek kennt nur ganze Kerzennummern. */
const xAt = (g, i) => g.x(g.n - 1) + (i - g.n + 1) * g.bs;
/* Laufender Kanal: beide Linien verlängert in die Zukunft, der Hauptkanal kräftiger. Gebrochener Kanal: blass, endet an der Bruchstelle. */
function drawChannel(g, a, k, contacts) {
  const {ctx, c, w} = g, f = dim(g, k.id), len = k.to - k.from || 1, near = contacts.filter(q => q.ahead <= 40).map(q => q.i), ahead = k.running ? Math.max(12, ...near.map(i => i - k.to + 2)) : 0, end = k.to + ahead;
  const at = (line, i) => line[0] + (line[1] - line[0]) * (i - k.from) / len, x0 = xAt(g, k.from), x1 = xAt(g, end), col = k.running ? k.direction === 'aufwaerts' ? c.up : c.down : c.mute; if (x1 < 0) return;
  const edge = (line, i) => [xAt(g, i), g.y(at(line, i))], strong = k.running ? k.main ? 1.75 : 1.25 : 1;
  if (k.running) { ctx.globalAlpha = (k.main ? .045 : .07) * f; ctx.fillStyle = col; ctx.beginPath(); [edge(k.upper, k.from), edge(k.upper, end), edge(k.lower, end), edge(k.lower, k.from)].forEach(([x, y], n) => n ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.fill(); ctx.globalAlpha = 1; }
  for (const line of [k.upper, k.lower]) { stroke(g, [edge(line, k.from), edge(line, k.to)], col, strong, k.running ? [] : [5, 4], (k.running ? .85 : .5) * f); if (ahead) stroke(g, [edge(line, k.to), edge(line, end)], col, strong, [4, 4], .85 * f); }
  if (k.main) stroke(g, [edge(k.middle, k.from), edge(k.middle, end)], col, 1, [2, 5], .45 * f);
  if (!k.running && k.broken !== 'veraltet') { // Bruchstelle
    const [x, y] = edge(k.broken === 'unten' ? k.lower : k.upper, k.to); if (x < 0 || x > w || y === null) return; const s = k.broken === 'unten' ? 1 : -1;
    ctx.globalAlpha = f; ctx.beginPath(); ctx.arc(x, y, 4, 0, 7); ctx.fillStyle = c.card; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = c.danger; ctx.stroke(); ctx.globalAlpha = 1; if (free(g, x, y + s * 17, 78)) halo(g, 'Kanal gebrochen', x, y + s * 17, c.danger, f);
  }
}
/* Beschriftung von Stop, Mindestziel und Ziel am angeklickten Geschäft */
function drawDeal(g, a, {buy, sell}, last) {
  const {c, h, ctx} = g, x0 = g.x(buy.i), x1 = Math.max(x0 + 70, sell ? g.x(sell.i) : last), pct = p => `${signed((p / buy.price - 1) * 100, 1)} %`, least = buy.price + 2 * (buy.price - buy.stop);
  const put = (price, text, color, dash) => { const y = g.y(price); if (y === null) return; if (y > 0 && y < h) stroke(g, [[x0, y], [x1, y]], color, 1.5, dash); const ty = clamp(y, 40, h - 14) + (y < 40 || y > h - 14 ? 0 : price > buy.price ? -9 : 10); ctx.font = '600 ' + FONT; const w = ctx.measureText(text).width; if (free(g, x0 + 4 + w / 2, ty, w + 8)) halo(g, text, x0 + 4, ty, color, 1, 'left'); ctx.font = FONT; };
  put(buy.stop, `Stop ${num(buy.stop)}  ${pct(buy.stop)}`, c.down, []); if (buy.target) put(buy.target, `Ziel ${num(buy.target)}  ${pct(buy.target)}  ${num(buy.ratio, 1)} : 1`, c.up, []); if (!buy.target || Math.abs(g.y(least) - g.y(buy.target)) > 18) put(least, `2 : 1 ab ${num(least)}`, c.up, [4, 4]);
}
const inZone = (p, price) => !!p.until_price && (price - p.trigger_price) * (price - p.until_price) <= 0;
const planName = p => p.source === 'order' ? (p.direction === 'unter' ? 'Stop-Order' : 'Take-Profit') : `${p.action === 'kaufen' ? 'Kauf' : 'Verkauf'} ${p.direction === 'unter' ? 'unter' : 'ab'}`;

function halo(g, text, x, y, color, alpha = 1, align = 'center') {
  const {ctx, c} = g; ctx.textAlign = align; ctx.globalAlpha = alpha; ctx.lineWidth = 4; ctx.strokeStyle = c.card; ctx.strokeText(text, x, y); ctx.fillStyle = color; ctx.fillText(text, x, y); ctx.globalAlpha = 1;
}

function plate(g, text, x, y, alpha) {
  const {ctx, c} = g, w = ctx.measureText(text).width; ctx.globalAlpha = .92 * alpha; ctx.fillStyle = c.card; ctx.fillRect(x, y - 7.5, w + 8, 15); ctx.globalAlpha = alpha; ctx.textAlign = 'left'; ctx.fillStyle = c.ink; ctx.fillText(text, x + 4, y + .5); ctx.globalAlpha = 1;
}
/* Plätze der Trade-Beschriftungen, bevor alles andere Text bekommt */
function layTrades(g, a) {
  const {ctx, w, h} = g, out = []; ctx.font = '600 ' + FONT;
  for (const f of a.fills) {
    if (f.i < 0) continue;
    const x = g.x(f.i), y = g.y(f.price); if (x < -30 || x > w + 30 || y === null) continue;
    const buy = f.side === 'kauf', bar = a.frame.bars[f.i], word = buy ? 'Kauf' : 'Verkauf', s = clamp(g.bs * .42, 5, 9) + (g.hi === f.id ? 2 : 0);
    const text = g.bs < 3 && a.fills.length > 6 ? word : g.bs < 9 ? `${word} ${num(f.price)}` : `${word} ${num(f.qty, f.qty % 1 ? 2 : 0)} Stück zu ${num(f.price)} $`;
    const tw = ctx.measureText(text).width + 12, th = 20, bx = clamp(x - tw - 14, 4, w - tw - 4);
    let by = clamp(buy ? g.y(bar[3]) + 16 : g.y(bar[2]) - 16 - th, 28, h - th - 8);
    for (let k = 0; k < 6 && g.taken.some(r => bx < r[0] + r[2] && bx + tw > r[0] && by < r[1] + r[3] + 2 && by + th + 2 > r[1]); k++) by += buy ? th + 3 : -th - 3;
    g.taken.push([bx, by, tw, th], [x - s, y - s, 2 * s, 2 * s]); out.push({f, x, y, s, buy, bar, text, tw, th, bx, by});
  }
  ctx.font = FONT; a.tradeHits = Object.fromEntries(out.map(t => [t.f.id, t])); return out;
}
/* Das X sitzt genau auf dem Ausführungskurs, der Text daneben mit einem kurzen Strich */
function drawTrades(g, a, list) {
  const {ctx, c} = g;
  if (g.on('trades')) for (const f of a.fills) if (f.side === 'verkauf' && f.entry) { // Kauf und Verkauf desselben Geschäfts verbinden
    const b = a.fills.find(k => k.id === f.entry); if (!b || b.i < 0 || f.i < 0) continue;
    stroke(g, [[g.x(b.i), g.y(b.price)], [g.x(f.i), g.y(f.price)]], (f.pnl ?? 0) >= 0 ? c.up : c.down, 1.5, [3, 3]);
  }
  for (const {f, x, y, s, buy, bar, text, tw, th, bx, by} of list) {
    const col = buy ? c.buy : c.sell, alpha = dim(g, f.id);
    ctx.globalAlpha = alpha; ctx.lineCap = 'round';
    for (const [width, color] of [[s * .62 + 4, c.card], [s * .62, col]]) {
      ctx.lineWidth = width; ctx.strokeStyle = color; ctx.beginPath(); ctx.moveTo(x - s, y - s); ctx.lineTo(x + s, y + s); ctx.moveTo(x - s, y + s); ctx.lineTo(x + s, y - s); ctx.stroke();
    }
    ctx.lineCap = 'butt'; ctx.globalAlpha = 1;
    stroke(g, [[bx + tw - 6, buy ? by : by + th], [x - s * .7, y + (buy ? s : -s) * .9]], col, 1.25, [], alpha);
    ctx.globalAlpha = alpha; ctx.fillStyle = col; ctx.beginPath(); ctx.roundRect(bx, by, tw, th, 4); ctx.fill();
    ctx.font = '600 ' + FONT; ctx.fillStyle = c.card; ctx.textAlign = 'left'; ctx.fillText(text, bx + 6, by + th / 2 + .5); ctx.font = FONT; ctx.globalAlpha = 1;
    if (g.bs >= 26) { // nah dran: Hoch, Tief, Eröffnung und Schluss der Kerze zum Vergleich
      const rows = [['Hoch', bar[2]], ['Tief', bar[3]], ['Eröffnung', bar[1]], ['Schluss', bar[4]]].map(([m, p]) => ({m, p, y: g.y(p)})).sort((p, q) => p.y - q.y);
      let min = -1e9; for (const r of rows) { r.ty = Math.max(r.y, min + 15); min = r.ty; plate(g, `${r.m} ${num(r.p)}`, x + g.bs * .42 + 4, r.ty, alpha); }
    }
  }
}

/* Beschriftungen am rechten Rand, ohne dass sie sich überdecken */
function drawLabels(g, a, labels, last) {
  const {ctx, c, w, h} = g, gap = 16, off = [];
  let list = labels.filter(l => { if (l.y >= 4 && l.y <= h - 8) return true; if (l.strong) off.push(l); return false; });
  const gone = off.filter(l => l.color !== c.level), above = gone.filter(l => l.y < 4).sort((p, q) => q.y - p.y).slice(0, 2).reverse(), below = gone.filter(l => l.y > h - 8).sort((p, q) => p.y - q.y).slice(0, 2).reverse(); // Schwellen außerhalb des Bildes, die nächsten zuerst
  const minY = above.length ? 24 + above.length * gap : 6, maxY = h - 12 - below.length * gap;
  const room = w - Math.max(0, last) - 14, narrow = a.ai || room < 130;
  if (last > w - 40) list = list.filter(l => l.strong); // die letzte Kerze liegt rechts außerhalb: keine freie Fläche für viel Text
  const max = Math.floor((maxY - minY) / gap); if (list.length > max) list = [...list.filter(l => l.strong), ...list.filter(l => !l.strong)].slice(0, max);
  list.sort((p, q) => p.y - q.y); list.forEach(l => { l.ty = Math.max(l.y, minY); });
  for (let k = 1; k < list.length; k++) list[k].ty = Math.max(list[k].ty, list[k - 1].ty + gap);
  if (list.length && list.at(-1).ty > maxY) { list.at(-1).ty = maxY; for (let k = list.length - 2; k >= 0; k--) list[k].ty = Math.min(list[k].ty, list[k + 1].ty - gap); }
  ctx.textAlign = 'right'; const before = a.labelKey; a.labelHits = [];
  for (const l of list) {
    const text = narrow ? l.short : l.text, tw = ctx.measureText(text).width, f = dim(g, l.id);
    if (last <= w - 40) { ctx.globalAlpha = .88 * f; ctx.fillStyle = c.card; ctx.fillRect(w - tw - 17, l.ty - 8, tw + 17, 16); } ctx.globalAlpha = f; // über Kerzen keine Fläche, nur Text mit Rand
    ctx.fillStyle = l.color; ctx.fillRect(w - 5, l.ty - 6, 3, 12); if (Math.abs(l.ty - l.y) > 2) stroke(g, [[w - tw - 24, l.y], [w - tw - 15, l.ty]], l.color, 1, [], .8 * f);
    halo(g, text, w - 10, l.ty + .5, c.ink, f, 'right');
    a.labelHits.push({id: l.id, x0: w - tw - 17, y0: l.ty - 8, y1: l.ty + 8, price: l.price});
  }
  for (const [side, y0, step, arrow] of [[above, 30, gap, '▲'], [below, h - 12, -gap, '▼']]) side.forEach((l, k) => {
    const y = y0 + k * step, text = `${arrow} ${narrow ? l.short : l.text}`; halo(g, text, w - 10, y, l.color, 1, 'right');
    a.labelHits.push({id: l.id, x0: w - 17 - ctx.measureText(text).width, y0: y - 8, y1: y + 8, price: l.price});
  });
  a.labelKey = a.labelHits.map(l => l.id + Math.round(l.y0)).join(); if (a.ai && a.labelKey !== before) a.sync();
}

/* RSI-Bereich: Zonen, auffällige Punkte, Divergenzen */
class RsiOverlay {
  constructor(app) { const self = this; this.app = app; this.view = {zOrder: () => 'top', renderer: () => ({draw: t => t.useMediaCoordinateSpace(s => self.draw(s.context, s.mediaSize))})}; }
  updateAllViews() {}
  paneViews() { return [this.view]; }
  draw(ctx, {width: w}) {
    const a = this.app, r = a.frame?.zones.rsi; if (!r || !a.layers.rsi) return;
    const c = a.colors, ts = a.chart.timeScale(), y = v => a.rsi.priceToCoordinate(v), x = i => ts.logicalToCoordinate(i);
    ctx.save(); ctx.globalAlpha = .1; ctx.fillStyle = c.buy; ctx.fillRect(0, y(r.low), w, y(0) - y(r.low)); ctx.fillStyle = c.sell; ctx.fillRect(0, y(100), w, y(r.high) - y(100)); ctx.globalAlpha = 1;
    ctx.font = FONT; ctx.textBaseline = 'middle'; ctx.textAlign = 'right'; ctx.fillStyle = c.mute;
    ctx.fillText(`Verkauf über ${num(r.high, 0)}`, w - 6, y(r.high) - 8); ctx.fillText(`Kauf unter ${num(r.low, 0)}`, w - 6, y(r.low) + 8);
    for (const p of r.points) {
      const px = x(p.i); if (px < 0 || px > w) continue;
      const v = p.kind.startsWith('divergenz') ? (r.standard || r.values)[p.i] : r.values[p.i], py = y(v);
      if (p.kind.startsWith('divergenz')) { // verbindet die beiden RSI-Punkte, die dem Kurs widersprechen
        const q = (r.standard || r.values)[p.from]; ctx.strokeStyle = p.kind.endsWith('oben') ? c.sell : c.buy; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x(p.from), y(q)); ctx.lineTo(px, py); ctx.stroke();
      } else { const low = p.kind === 'ueberverkauft', s = low ? 1 : -1; ctx.fillStyle = low ? c.buy : c.sell; ctx.beginPath(); ctx.moveTo(px, py + s * 4); ctx.lineTo(px - 4, py + s * 11); ctx.lineTo(px + 4, py + s * 11); ctx.fill(); }
    }
    ctx.restore();
  }
}

/* ---------------------------------------------------------------- Anwendung */
class App {
  constructor(root, source, options) {
    Object.assign(this, {root, source, options, ai: false, highlight: null, open: new Set(), draft: null, notes: [], fills: [], labelHits: [], tradeHits: {}, waveChoice: 'auto', raf: 0, req: 0});
    this.layers = {...Object.fromEntries(LAYERS.map(([k]) => [k, true])), ...store.get('layers', {})};
    this.build(); this.theme(); this.makeChart();
    const again = () => { this.theme(); this.paint(); };
    matchMedia('(prefers-color-scheme:dark)').addEventListener('change', again);
    new MutationObserver(again).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
    new ResizeObserver(() => this.sync()).observe(this.stage);
    this.start();
  }

  build() {
    const r = this.root; r.replaceChildren();
    const bar = el('div', 'trb-bar'); this.tfs = el('div', 'trb-seg'); this.tfs.setAttribute('role', 'group'); this.tfs.setAttribute('aria-label', 'Dauer einer Kerze');
    const zoom = el('div', 'trb-seg'); zoom.setAttribute('role', 'group'); zoom.setAttribute('aria-label', 'Zoom');
    for (const [t, l, f] of [['−', 'Herauszoomen', () => this.zoom(1.5)], ['+', 'Hineinzoomen', () => this.zoom(1 / 1.5)], ['Alles', 'Alles zeigen', () => this.zoom(0)]]) { const b = el('button', '', t); b.type = 'button'; b.setAttribute('aria-label', l); b.onclick = f; zoom.append(b); }
    this.aiBtn = el('button', 'trb-ai', 'KI-Modus'); this.aiBtn.type = 'button'; this.aiBtn.onclick = () => this.setAi(!this.ai);
    bar.append(this.tfs, zoom, el('div', 'trb-space'), this.aiBtn);
    this.layerBar = el('div', 'trb-layers'); this.layerBar.setAttribute('role', 'group'); this.layerBar.setAttribute('aria-label', 'Einzeichnungen ein- und ausschalten');
    for (const [k, name] of LAYERS) { const b = el('button'); b.type = 'button'; b.append(key(k), name); b.setAttribute('aria-pressed', this.layers[k]); b.onclick = () => { this.layers[k] = !this.layers[k]; b.setAttribute('aria-pressed', this.layers[k]); store.set('layers', this.layers); this.applyLayers(); }; this.layerBar.append(b); }
    this.stage = el('div', 'trb-stage'); this.plot = el('div', 'trb-plot'); this.lc = el('div', 'trb-lc'); this.read = el('div', 'trb-read');
    this.rsiBtn = el('button', 'trb-rsi'); this.rsiBtn.type = 'button'; this.rsiBtn.onclick = () => this.jump('rsi');
    this.tip = el('div', 'trb-tip'); this.tip.hidden = true; this.msg = el('div', 'trb-msg', 'Kurse werden geladen …');
    this.plot.append(this.lc, this.read, this.rsiBtn, this.tip, this.msg);
    this.side = el('aside', 'trb-side'); this.side.hidden = true; this.side.setAttribute('aria-label', 'Gedanken der KI und deine Notizen');
    this.ask = el('div', 'trb-ask'); this.fields = el('div', 'trb-fields'); this.more = el('div', 'trb-more'); this.side.append(this.ask, this.fields, this.more);
    this.side.addEventListener('scroll', () => this.sync(), {passive: true}); this.lines = svg('svg', {class: 'trb-lines', 'aria-hidden': 'true'}); this.stage.append(this.plot, this.side, this.lines);
    this.below = el('div', 'trb-below'); r.append(bar, this.layerBar, this.stage, this.below);
  }

  theme() {
    const s = getComputedStyle(this.root), names = ['card', 'ink', 'mute', 'line', 'grid', 'soft', 'up', 'down', 'buy', 'sell', 'level', 'fib', 'danger', 'vol', 'reg-a', 'reg-b', 'reg-s', 'reg-v'];
    this.colors = Object.fromEntries(names.map(n => [n, s.getPropertyValue('--' + n).trim()]));
    if (!this.chart) return;
    const c = this.colors;
    this.chart.applyOptions(this.chartOptions()); this.candles.applyOptions({upColor: c.up, downColor: c.down, wickUpColor: c.up, wickDownColor: c.down});
    this.rsi.applyOptions({color: c.buy}); this.rsi14.applyOptions({color: c.mute}); if (this.frame) this.setVolume();
  }
  chartOptions() {
    const c = this.colors;
    return {layout: {background: {color: c.card}, textColor: c.mute, attributionLogo: true, fontSize: 12, panes: {separatorColor: c.line, separatorHoverColor: c.line}},
      grid: {vertLines: {color: c.grid}, horzLines: {color: c.grid}}, rightPriceScale: {borderColor: c.line, scaleMargins: {top: .13, bottom: .17}}, crosshair: {mode: LC.CrosshairMode.Normal},
      timeScale: {borderColor: c.line, timeVisible: true, secondsVisible: false, minBarSpacing: 1, maxBarSpacing: 120, tickMarkFormatter: (t, type) => typeof t !== 'number' ? null : type >= 3 ? clock(t, {hour: '2-digit', minute: '2-digit'}) : clock(t, {day: '2-digit', month: '2-digit'})},
      localization: {locale: 'de-DE', priceFormatter: p => num(p), timeFormatter: t => typeof t === 'number' ? clock(t, {day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'}) : dayText(typeof t === 'string' ? t : `${t.year}-${String(t.month).padStart(2, '0')}-${String(t.day).padStart(2, '0')}`)},
      handleScroll: {vertTouchDrag: false}, autoSize: true};
  }
  makeChart() {
    const c = this.colors; this.chart = LC.createChart(this.lc, this.chartOptions());
    this.volume = this.chart.addSeries(LC.HistogramSeries, {priceScaleId: 'vol', priceLineVisible: false, lastValueVisible: false, priceFormat: {type: 'volume'}});
    this.chart.priceScale('vol').applyOptions({scaleMargins: {top: .87, bottom: .01}, visible: false});
    this.candles = this.chart.addSeries(LC.CandlestickSeries, {upColor: c.up, downColor: c.down, borderVisible: false, wickUpColor: c.up, wickDownColor: c.down,
      autoscaleInfoProvider: original => { const r = original(), d = this.frame && this.deal(); if (r?.priceRange && d) { const least = d.buy.price + 2.2 * (d.buy.price - d.buy.stop); r.priceRange.minValue = Math.min(r.priceRange.minValue, d.buy.stop); r.priceRange.maxValue = Math.max(r.priceRange.maxValue, Math.min(least, d.buy.target || least)); } return r; }});
    this.back = new Overlay(this, true); this.front = new Overlay(this, false); this.candles.attachPrimitive(this.back); this.candles.attachPrimitive(this.front);
    const scale = {autoscaleInfoProvider: () => ({priceRange: {minValue: 0, maxValue: 100}}), priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false};
    this.rsi14 = this.chart.addSeries(LC.LineSeries, {color: c.mute, lineWidth: 1, lineStyle: 2, ...scale}, 1);
    this.rsi = this.chart.addSeries(LC.LineSeries, {color: c.buy, lineWidth: 2, ...scale, lastValueVisible: true}, 1);
    this.rsi.attachPrimitive(new RsiOverlay(this)); this.rsiLines = [];
    this.chart.panes()[0].setStretchFactor(4); this.chart.panes()[1].setStretchFactor(1);
    this.chart.timeScale().subscribeVisibleLogicalRangeChange(() => this.sync());
    this.chart.subscribeCrosshairMove(p => this.hover(p)); this.chart.subscribeClick(p => this.click(p));
    for (const e of ['wheel', 'pointermove', 'pointerup']) this.lc.addEventListener(e, () => this.sync(), {passive: true});
  }

  start() {
    this.canTranscribe = !!this.source.transcribes && !!navigator.mediaDevices && !!window.MediaRecorder; if (store.get('ai', false)) this.setAi(true);
    if (this.source.live) { setInterval(() => this.visible() && this.loadNotes(), 5000); setInterval(() => this.visible() && this.refresh(), 60000); }
  }
  visible() { return !document.hidden && this.plot.clientWidth > 0; }
  message(text) { this.msg.hidden = !text; this.msg.textContent = text || ''; }

  async load(symbol, focus) {
    const req = ++this.req; this.message('Kurse werden geladen …'); this.picked = null;
    try {
      const d = await this.source.symbol(symbol); if (req !== this.req) return;
      this.info = d; this.info.plan.forEach((p, k) => { p.id = `plan-${k}`; }); this.frames = d.frames; this.draft = null; this.open.clear(); this.highlight = null; this.waveChoice = 'auto';
      this.notes = []; this.noteSig = ''; this.loadNotes(); await this.show('1d', focus);
    } catch (e) { if (req === this.req) this.message(`${symbol}: ${e.message}`); }
  }
  async show(tf, focus, around) {
    const req = ++this.req, key = tf + (around ? '@' + around : '');
    if (!this.frames[key]) { this.message('Kerzen werden geladen …'); try { this.frames[key] = await this.source.frame(this.info.symbol, tf, around); } catch (e) { if (req === this.req) this.message(e.message); return; } }
    if (req !== this.req) return;
    this.tf = tf; this.frame = this.frames[key]; this.message(''); this.setData(); this.renderHead(); this.renderBelow();
    if (focus) this.focus(focus); else this.initialRange(); this.sync(true);
  }

  async refresh() { // neue Kurse und Trades holen, Ausschnitt und Eingaben bleiben stehen
    if (!this.info || this.draft || document.hidden) return; const req = this.req, symbol = this.info.symbol, tf = this.tf, range = this.chart.timeScale().getVisibleLogicalRange();
    try {
      const d = await this.source.symbol(symbol), frame = tf === '1d' ? d.frames['1d'] : await this.source.frame(symbol, tf); if (req !== this.req || this.draft) return;
      if (JSON.stringify([d.price, d.fills.length, d.plan, d.thoughts.length]) === JSON.stringify([this.info.price, this.info.fills.length, this.info.plan.map(({id, ...p}) => p), this.info.thoughts.length])) return;
      const end = range.to >= this.frame.bars.length - 1; this.info = d; d.plan.forEach((p, k) => { p.id = `plan-${k}`; }); this.frames = {...d.frames, [tf]: frame}; this.frame = frame;
      this.setData(); this.renderHead(); this.renderBelow(); if (end) this.setRange(range.from, frame.bars.length - 1); this.sync(true);
    } catch { /* nächster Versuch in einer Minute */ }
  }

  /* Kerzennummer zu einem Ereignis. -1: vor dem Ausschnitt. n: nach der letzten Kerze */
  indexOf(e) {
    const b = this.frame.bars, n = b.length;
    if (this.tf === '1d') { if (e.day < b[0][0]) return -1; const i = b.findIndex(x => x[0] >= e.day); return i < 0 ? n : i; }
    if (e.at_close) { for (let i = n - 1; i >= 0; i--) if (this.days[i] === e.day) return i; return -1; }
    if (e.t < b[0][0]) return -1;
    let i = n - 1; while (i > 0 && b[i][0] > e.t) i--;
    return i === n - 1 && e.t > b[i][0] + 5400 ? n : i;
  }
  setData() {
    const b = this.frame.bars, z = this.frame.zones; this.days = this.tf === '1d' ? b.map(x => x[0]) : b.map(x => dayOf(x[0]));
    this.fills = this.info.fills.map(f => ({...f, i: this.indexOf(f)})).filter(f => f.i < b.length);
    this.candles.setData(b.map(([time, open, high, low, close]) => ({time, open, high, low, close}))); this.setVolume();
    const r = z.rsi, line = v => b.map((x, i) => v && v[i] !== null && v[i] !== undefined ? {time: x[0], value: v[i]} : {time: x[0]});
    this.rsi.setData(z.ok ? line(r.values) : []); this.rsi14.setData(z.ok && r.standard ? line(r.standard) : []);
    this.rsiLines.forEach(l => this.rsi.removePriceLine(l)); this.rsiLines = z.ok ? [r.low, r.high].map(price => this.rsi.createPriceLine({price, color: this.colors.mute, lineWidth: 1, lineStyle: 2, axisLabelVisible: false})) : [];
    this.applyLayers();
  }
  setVolume() {
    const hot = new Set((this.frame.zones.spikes || []).map(s => s.i)), c = this.colors, tint = (hex, a) => { const v = parseInt(hex.slice(1), 16); return `rgba(${v >> 16},${v >> 8 & 255},${v & 255},${a})`; };
    this.volume.setData(this.frame.bars.map((x, i) => ({time: x[0], value: x[5], color: tint(x[4] >= x[1] ? c.up : c.down, hot.has(i) ? .85 : .28)})));
  }
  applyLayers() {
    this.volume.applyOptions({visible: this.layers.volume}); const on = this.layers.rsi; this.rsi.applyOptions({visible: on}); this.rsi14.applyOptions({visible: on});
    this.chart.panes()[1]?.setStretchFactor(on ? 1 : .001); this.rsiBtn.hidden = !on; this.paint();
  }
  paint() { this.back?.update?.(); this.front?.update?.(); this.chart?.applyOptions({}); this.sync(true); }

  gutter() { return this.ai || this.plot.clientWidth < 620 ? 112 : 176; }
  setRange(from, to) { // rechts bleibt Platz für Beschriftungen und geplante Handlungen
    const w = this.plot.clientWidth - 60, bars = to - from, extra = to >= this.frame.bars.length - 1 ? bars * this.gutter() / Math.max(80, w - this.gutter()) : 0;
    this.chart.timeScale().setVisibleLogicalRange({from, to: to + extra});
  }
  initialRange() { const n = this.frame.bars.length, k = this.plot.clientWidth < 620 ? 60 : 120; this.setRange(Math.max(0, n - k), n - 1); }
  zoom(f) {
    if (!this.frame) return; const n = this.frame.bars.length; if (!f) { this.setRange(0, n - 1); return; }
    const r = this.chart.timeScale().getVisibleLogicalRange(), len = (r.to - r.from) * f, end = r.to > n - 1 ? 'fix' : (r.from + r.to) / 2;
    if (end === 'fix') this.setRange(Math.max(0, n - 1 - Math.max(8, (n - 1 - r.from) * f)), n - 1); else this.setRange(Math.max(0, end - len / 2), Math.min(n - 1, end + len / 2));
  }
  focus(id) {
    const f = this.fills.find(x => x.id === id); if (!f || f.i < 0) { this.initialRange(); return; }
    const n = this.frame.bars.length, k = this.tf === '1d' ? 14 : 60; this.picked = this.highlight = id; this.setRange(Math.max(0, f.i - k), Math.min(n - 1, f.i + k)); setTimeout(() => { if (this.highlight === id) { this.highlight = null; this.paint(); } }, 2500); this.paint();
  }
  /* Das angeklickte Geschäft: Kauf mit Stop und Ziel, dazu der Verkauf, falls es ihn schon gibt */
  deal() {
    const f = this.picked && this.fills.find(x => x.id === this.picked); if (!f) return null;
    const buy = f.side === 'kauf' ? f : this.fills.find(x => x.id === f.entry); if (!buy || buy.i < 0 || !buy.stop) return null;
    return {buy, sell: this.fills.find(x => x.entry === buy.id && x.i >= 0)};
  }
  wave() { const f = this.frame.zones.fibonacci; return f.waves[this.waveChoice === 'auto' ? f.chosen : this.waveChoice] || null; }

  /* ------------------------------------------------ Kopf und Listen */
  renderHead() {
    this.tfs.replaceChildren(); for (const [tf, name] of [['1d', '1 Tag'], ['1h', '1 Std.'], ['5m', '5 Min.']]) {
      const has = this.source.live || this.frames[tf]; if (!has) continue;
      const b = el('button', '', name); b.type = 'button'; b.title = `Eine Kerze steht für ${name}`; b.setAttribute('aria-pressed', tf === this.tf); b.onclick = () => this.show(tf); this.tfs.append(b);
    }
    this.tfs.hidden = this.tfs.children.length < 2;
    this.readout();
  }
  lastVisible() { const r = this.chart.timeScale().getVisibleLogicalRange(), n = this.frame.bars.length; return r ? clamp(Math.floor(r.to), 0, n - 1) : n - 1; }
  readout(at) { // ohne Zeiger: letzte sichtbare Kerze
    if (!this.frame) return; const i = at ?? this.lastVisible(), b = this.frame.bars[i]; if (!b) return;
    const q = this.frame.zones.rsi; if (q) { const v = k => k && k[i] !== null && k[i] !== undefined ? num(k[i], 1) : 'offen'; this.rsiBtn.replaceChildren(el('b', '', `RSI ${q.period}: ${v(q.values)}`)); if (q.custom) this.rsiBtn.append(this.plot.clientWidth < 620 ? ` statt 14: ${v(q.standard)}. ` : ` statt Standard 14 (gestrichelt: ${v(q.standard)}). `, el('u', '', 'Warum?')); } const d = this.tf === '1d' ? dayText(b[0]) : clock(b[0], {day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'});
    this.read.replaceChildren(el('b', '', d)); const reg = this.frame.regimes && REGIMES[this.frame.regimes[i]];
    this.read.append(this.plot.clientWidth < 620 ? `  Schluss ${num(b[4])}` : `  Eröffnung ${num(b[1])}  Hoch ${num(b[2])}  Tief ${num(b[3])}  Schluss ${num(b[4])}${reg && this.plot.clientWidth > 620 ? '  Marktlage ' + reg[0].toLowerCase() : ''}`);
  }
  renderBelow() {
    const z = this.frame.zones, all = this.info.fills, box = (id, title, start) => { const b = el('details', 'trb-box'); b.open = store.get('box.' + id, start); b.ontoggle = () => store.set('box.' + id, b.open); b.append(el('summary', '', title)); return b; };
    const trades = box('trades', `Trades (${all.length})`, true);
    if (!all.length) trades.append(el('p', '', 'Diese Aktie wurde noch nicht gehandelt.'));
    for (const f of [...all].reverse()) {
      const t = el('div', 'trb-trade'), top = el('div', 'top'), left = el('b'); left.append(key(f.side), ` ${f.side === 'kauf' ? 'Kauf' : 'Verkauf'} ${num(f.qty, f.qty % 1 ? 2 : 0)} Stück zu ${num(f.price)} $`);
      top.append(left, el('span', '', when(f))); t.append(top); if (f.bar) t.append(this.rangeBar(f));
      if (f.pnl !== undefined) t.append(el('div', f.pnl >= 0 ? 'pos' : 'neg', `${signed(f.pnl, 2)} $ nach Gebühren${f.pnl_pct !== null && f.pnl_pct !== undefined ? ` (${signed(f.pnl_pct, 2)} %)` : ''}${f.reached !== undefined ? `, erreicht ${num(f.reached, 1)} : 1` : ''}`));
      if (f.stop) t.append(el('div', 'trb-mute', `Stop ${num(f.stop)}${f.target ? `, Ziel ${num(f.target)}: ${num(f.ratio, 1)} : 1${f.assumed ? ' (Ziel pauschal aus der Risikostufe)' : ''}` : ''}${f.resistance_ratio ? `. Bis zum nächsten Widerstand bei ${num(f.resistance)} nur ${num(f.resistance_ratio, 1)} : 1` : ''}`));
      const links = el('div', 'trb-links'), go = (label, fn) => { const b = el('button', '', label); b.type = 'button'; b.onclick = fn; links.append(b); };
      go('Im Chart zeigen', () => { this.scrollUp(); this.fills.some(x => x.id === f.id && x.i >= 0) ? this.focus(f.id) : this.show('1d', f.id); });
      if (this.source.live || this.frames['5m']) go('Auf 5-Minuten-Kerzen zeigen', () => { this.scrollUp(); this.show('5m', f.id, this.source.live ? new Date(f.t * 1000).toISOString() : undefined); });
      t.append(links); trades.append(t);
    }
    const plans = box('strategien', 'Strategien je Marktlage', false); for (const q of this.info.strategies || []) {
      const [name, color] = REGIMES[{aufwaerts: 'a', abwaerts: 'b', seitwaerts: 's', volatil: 'v'}[q.regime]], d = el('div', 'trb-trade'), top = el('div', 'top'), dot = el('i', 'trb-dot'), b = el('b'); dot.style.background = `var(${color})`; b.append(dot, name, q.regime === this.info.regime ? ' (gilt jetzt)' : ''); top.append(b, el('span', q.test_pct > 0 ? 'pos' : q.test_pct < 0 ? 'neg' : '', q.test_pct === null || q.test_pct === undefined ? '' : `Test ${signed(q.test_pct)} %`));
      d.append(top, el('div', 'trb-mute', `Kauf: ${q.buy}. Verkauf: ${q.sell}. Widerlegt bei: ${q.refuted}.`)); plans.append(d);
    }
    if (!this.info.strategies?.length) plans.append(el('p', '', 'Für diese Aktie hat das Labor noch keine Strategie, die den Test besteht. Der Bot kauft sie nicht.'));
    const why = box('zonen', `Einzeichnungen${this.tf === '1d' ? '' : this.tf === '1h' ? ' (Stundenkerzen)' : ' (5-Minuten-Kerzen)'}`, false);
    if (z.ok) for (const [kind, id, title, text] of this.reasons()) {
      const r = el('button', 'trb-row'); r.type = 'button'; const d = el('div'); d.append(el('strong', '', title), el('p', '', text)); r.append(key(kind), d);
      r.onclick = () => { this.scrollUp(); this.flash(id); }; r.onmouseenter = () => { this.highlight = id; this.paint(); }; r.onmouseleave = () => { this.highlight = null; this.paint(); }; why.append(r);
    } else why.append(el('p', '', z.why));
    const f = z.ok && z.fibonacci; if (f && Object.keys(f.waves).length > 1) { // andere Welle von Hand wählen
      const p = el('div', 'trb-links'); p.append(el('span', '', 'Fibonacci an:')); for (const [k, name] of [['auto', `automatisch (${WAVES[f.chosen]})`], ...Object.keys(f.waves).filter(k => k !== f.chosen).map(k => [k, WAVES[k]])]) { const b = el('button', '', name); b.type = 'button'; b.style.fontWeight = this.waveChoice === k ? 600 : 400; b.onclick = () => { this.waveChoice = k; this.renderBelow(); this.paint(); }; p.append(b); } why.append(p);
    }
    this.below.replaceChildren(trades, plans, why);
  }
  /* Lage des Ausführungskurses in der Spanne der Tageskerze */
  rangeBar(f) {
    const [o, h, l, c] = f.bar, lo = Math.min(l, f.price), hi = Math.max(h, f.price), at = v => hi > lo ? (v - lo) / (hi - lo) * 100 : 50, d = el('div', 'trb-range');
    d.setAttribute('role', 'img'); d.setAttribute('aria-label', `Tief ${num(l)}, Hoch ${num(h)}, Schluss ${num(c)}, ausgeführt zu ${num(f.price)}`);
    const body = el('i', 'body'); body.style.left = at(Math.min(o, c)) + '%'; body.style.right = 100 - at(Math.max(o, c)) + '%'; const x = svg('svg', {viewBox: '0 0 16 16'}); x.style.left = at(f.price) + '%';
    for (const [w, col] of [[6, 'var(--card)'], [3, `var(--${f.side === 'kauf' ? 'buy' : 'sell'})`]]) x.append(svg('path', {d: 'M3 3L13 13M3 13L13 3', stroke: col, 'stroke-width': w, 'stroke-linecap': 'round'}));
    const a = el('span', '', `Tagestief ${num(l)}`), b = el('span', '', `Tageshoch ${num(h)}`); b.style.right = 0; d.append(el('i'), body, x, a, b); return d;
  }
  reasons() {
    const z = this.frame.zones, out = [], w = this.wave();
    for (const l of z.levels) out.push(['levels', l.id, `${l.name}: ${num(l.low)} bis ${num(l.high)}`, l.why]);
    if (w) out.push(['fib', w.id, `Fibonacci, ${WAVES[this.waveChoice === 'auto' ? z.fibonacci.chosen : this.waveChoice]}`, (this.waveChoice === 'auto' ? z.fibonacci.why : `Von dir gewählt: ${num(w.from.price)} bis ${num(w.to.price)}.`) + ` Retracement-Zone (50 bis 61,8 %): ${num(w.zone.low)} bis ${num(w.zone.high)}.`]);
    for (const d of z.danger) out.push(['danger', d.id, `Gefahrenzone: ${d.name}`, d.why]);
    for (const k of z.channels) out.push(['channel', k.id, k.name, k.why]); for (const q of z.contacts) out.push(['channel', q.id, `Kontakt bei ${num(q.price)}`, q.why]); if (!z.channels.length) out.push(['channel', 'trendkanal', 'Trendkanal', z.channel.why]); out.push(['waves', 'swing', 'Swings', z.structure + ' Geprüft an den letzten Wendepunkten.']); out.push(['waves', 'elliott', 'Elliott-Wellen', z.elliott.why]);
    out.push(['volume', 'volumen', 'Hohes Volumen', z.volume.why + (z.spikes.length ? ` ${z.spikes.length} Kerzen mit auffällig hohem Volumen sind kräftiger gefärbt.` : '')]);
    out.push(['rsi', 'rsi', `RSI ${z.rsi.period}${z.rsi.custom ? ' statt 14' : ''}`, this.rsiText()]); return out;
  }
  rsiText() { const p = this.frame.zones.rsi.points.filter(q => q.kind.startsWith('divergenz')).at(-1), n = this.frame.bars.length; return this.info.rsi_why + (p && n - p.i < 40 ? ` Zuletzt auffällig: ${p.text}.` : ''); }
  scrollUp() { const t = this.stage.getBoundingClientRect().top; if (t < 0 || t > innerHeight * .6) this.root.scrollIntoView({behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth'}); }
  flash(id) { this.highlight = id; this.paint(); clearTimeout(this.flashTimer); this.flashTimer = setTimeout(() => { this.highlight = null; this.paint(); }, 2500); }
  jump(id) { if (!this.ai) this.setAi(true); this.open.add(id); this.pinned = id; this.sync(true); }

  /* ------------------------------------------------ Zeigen und Klicken */
  near(point) { // nächstes Element unter dem Zeiger
    if (!point || !this.frame) return null; const ts = this.chart.timeScale(), y = p => this.candles.priceToCoordinate(p), z = this.frame.zones; let best = null;
    for (const f of this.fills) if (this.layers.trades && f.i >= 0) { const d = Math.hypot(ts.logicalToCoordinate(f.i) - point.x, y(f.price) - point.y); if (d < 16 && (!best || d < best.d)) best = {d, id: f.id, kind: 'trade', item: f}; }
    if (best || !z.ok) return best;
    const label = this.labelHits.find(l => point.x >= l.x0 && point.y >= l.y0 && point.y <= l.y1); if (label) return this.byId(label.id);
    for (const p of this.info.plan) if (this.layers.plan && p.trigger_price && Math.abs(y(p.trigger_price) - point.y) < 5 && point.x > ts.logicalToCoordinate(this.frame.bars.length - 1)) return this.byId(p.id);
    for (const l of z.levels) if (this.layers.levels && point.y >= y(l.high) - 2 && point.y <= y(l.low) + 2 && point.x >= ts.logicalToCoordinate(l.first)) return this.byId(l.id);
    const w = this.wave(); if (w && this.layers.fib && point.x >= ts.logicalToCoordinate(w.from.i)) { const l = w.levels.find(q => Math.abs(y(q.price) - point.y) < 4); if (l) return {id: w.id, kind: 'zone', item: {name: `Fibonacci ${num(l.f * 100, 1)} % bei ${num(l.price)}`, why: z.fibonacci.why}}; }
    for (const d of z.danger) if (this.layers.danger && point.y >= y(d.high) && point.y <= y(d.low) && point.x >= ts.logicalToCoordinate(d.from ?? this.frame.bars.length - 22)) return this.byId(d.id);
    return null;
  }
  byId(id) {
    const z = this.frame.zones, zone = [...z.levels, ...z.danger, ...(z.channels || [])].find(x => x.id === id); if (zone) return {id, kind: 'zone', item: zone};
    const p = this.info.plan.find(x => x.id === id); if (p) return {id, kind: 'plan', item: {...p, name: `${planName(p)} ${num(p.trigger_price)}`, why: p.reason + (p.blocked ? ` Gesperrt: ${p.blocked}` : '')}};
    const w = this.wave(); return w && w.id === id ? {id, kind: 'zone', item: {name: 'Fibonacci', why: z.fibonacci.why}} : null;
  }
  hover(p) {
    if (!this.frame) return; const n = this.frame.bars.length; this.pointer = p.logical !== undefined && p.logical >= 0 && p.logical < n ? p.logical : undefined; this.readout(this.pointer);
    const hit = p.point && (p.paneIndex ?? 0) === 0 ? this.near(p.point) : null; this.lc.style.cursor = hit || this.ai ? 'pointer' : ''; if (!hit) { this.tip.hidden = true; return; }
    this.tip.replaceChildren(); if (hit.kind === 'trade') { const f = hit.item; this.tip.append(el('b', '', `${f.side === 'kauf' ? 'Kauf' : 'Verkauf'} zu ${num(f.price)} $`), when(f), el('br'), `Kurs beim Auslösen ${num(f.trigger)} $, Slippage ${num(f.slippage)} $`); if (f.pnl !== undefined) this.tip.append(el('br'), `Ergebnis ${signed(f.pnl, 2)} $`); }
    else this.tip.append(el('b', '', hit.item.name), hit.item.why);
    this.tip.hidden = false; const w = this.tip.offsetWidth, h = this.tip.offsetHeight; this.tip.style.left = clamp(p.point.x + 18 + w > this.plot.clientWidth ? p.point.x - w - 18 : p.point.x + 18, 4, this.plot.clientWidth - w - 4) + 'px'; this.tip.style.top = clamp(p.point.y - h - 12, 4, this.plot.clientHeight - h - 4) + 'px';
  }
  click(p) {
    if (!p.point || !this.frame) return; const hit = (p.paneIndex ?? 0) === 0 ? this.near(p.point) : {id: 'rsi', kind: 'zone', item: {name: 'RSI', why: this.info.rsi_why}};
    if (hit?.kind === 'trade') { this.picked = hit.id; this.paint(); } else if (this.picked) { this.picked = null; this.paint(); }
    if (!this.ai) return;
    const i = clamp(Math.round(p.logical ?? this.chart.timeScale().coordinateToLogical(p.point.x)), 0, this.frame.bars.length), price = hit?.kind === 'trade' ? hit.item.price : (p.paneIndex ?? 0) === 0 ? this.candles.coordinateToPrice(p.point.y) : this.info.price;
    this.setDraft(hit?.kind === 'trade' ? hit.item.i : i, price, hit);
  }

  /* ------------------------------------------------ KI-Modus */
  setAi(on) {
    this.ai = on; store.set('ai', on); this.root.dataset.ai = on ? 'on' : 'off'; this.aiBtn.setAttribute('aria-pressed', on); this.side.hidden = !on; if (!on) { this.draft = null; this.lines.replaceChildren(); this.fieldKey = ''; }
    const r = this.frame && this.chart.timeScale().getVisibleLogicalRange(), n = this.frame?.bars.length;
    this.renderAsk(); if (r) setTimeout(() => { r.to >= n - 1 ? this.setRange(r.from, n - 1) : this.chart.timeScale().setVisibleLogicalRange(r); this.paint(); }, 60); // gleicher Ausschnitt trotz neuer Breite
  }
  pins() { const out = this.notes.map(q => ({i: this.indexOf(this.noteTime(q)), price: q.anchor?.price ?? this.info.price})).filter(q => q.i >= 0); if (this.draft) out.push({...this.draft, draft: true}); return out; }
  noteTime(q) { const s = q.anchor?.time || q.time; if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return {day: s, t: Date.parse(s + 'T20:59:00Z') / 1000}; const t = Date.parse(s) / 1000; return {t, day: dayOf(t)}; }

  /* Alle Felder. level: 1 immer, 2 ab mittlerem Zoom, 3 nur ganz nah */
  allFields() {
    const z = this.frame.zones, n = this.frame.bars.length, close = i => this.frame.bars[clamp(i, 0, n - 1)][4], out = [], add = f => out.push(f);
    for (const q of this.notes) add({id: 'notiz-' + q.id, color: 'ink', i: this.indexOf(this.noteTime(q)), price: q.anchor?.price ?? this.info.price, level: 0, title: 'Deine Notiz', sub: q.answers?.length ? 'beantwortet' : this.source.live ? 'wartet auf die Antwort der KI' : 'nur in diesem Browser', note: q});
    for (const f of this.fills) if (f.i >= 0) {
      const buy = f.side === 'kauf', rows = [['Ausführung', when(f)], ['Kurs beim Auslösen', num(f.trigger) + ' $'], ['Slippage und Gebühr', `${num(f.slippage)} $ je Stück, ${num(f.fees)} $`], ['Kurswert', num(f.amount) + ' $']];
      if (f.stop) rows.push(['Stop', `${num(f.stop)} $`]); if (f.target) rows.push(['Ziel', `${num(f.target)} $`], [f.assumed ? 'Gewinn zu Verlust, pauschal' : 'Gewinn zu Verlust', `${num(f.ratio, 1)} : 1`]); if (f.resistance_ratio) rows.push([`Nur bis zum Widerstand ${num(f.resistance)}`, `${num(f.resistance_ratio, 1)} : 1`]); if (f.reached !== undefined) rows.push(['Davon erreicht', `${num(f.reached, 1)} : 1`]);
      if (f.signal_since) rows.push(['Kaufsignal seit', dayText(f.signal_since)]); if (f.rsi !== undefined && f.rsi !== null) rows.push([`RSI ${f.rsi_period} am Kauftag`, num(f.rsi, 1)]); if (f.pnl !== undefined) rows.push(['Ergebnis', `${signed(f.pnl, 2)} $ (${signed(f.pnl_pct ?? 0, 2)} %)`]);
      const sell = this.info.strategy?.sell, changed = buy && this.info.position && sell && !f.reason.includes(sell) ? ` Seither hat das Labor die Einstellung geändert. Heute gilt: ${sell}.` : '';
      const late = f.signal_since && f.signal_since < f.day ? ` Das Signal war beim Kauf schon einige Tage alt.` : '';
      add({id: f.id, color: buy ? 'buy' : 'sell', i: f.i, price: f.price, level: 1, title: `${buy ? 'Gekauft' : 'Verkauft'} zu ${num(f.price)} $`, sub: when(f), text: f.reason + late + changed, rows});
    }
    this.info.plan.forEach(p => {
      if (p.now) add({id: p.id, color: 'ink', i: n - 1, price: close(n - 1), level: 1, title: `Jetzt: ${p.action === 'halten' && !this.info.position ? 'abwarten' : p.action}`, sub: p.regime ? this.info.regime_text.split(' (')[0] : '', text: p.reason, rows: [['Nächste Prüfung', p.next_check], ...(p.strategy ? [['Strategie', p.strategy]] : [])]});
      else if (inZone(p, this.info.price)) add({id: p.id, color: p.action === 'kaufen' ? 'buy' : 'sell', i: n + 1, price: this.info.price, level: 1, title: `${p.action === 'kaufen' ? 'Kaufzone' : 'Verkaufszone'} ${[p.trigger_price, p.until_price].sort((u, v) => u - v).map(q => num(q)).join(' bis ')} $`, sub: `Kurs liegt darin${p.blocked ? ', derzeit gesperrt' : ''}`, text: p.reason + (p.blocked ? `. Gesperrt: ${p.blocked}` : ''), rows: [['Nächste Prüfung', p.next_check]]});
      else add({id: p.id, color: p.action === 'kaufen' ? 'buy' : 'sell', i: n + 1, price: p.trigger_price, level: Math.abs(p.distance_pct) < 10 ? 1 : 2, title: `${planName(p)} ${num(p.trigger_price)} $`, sub: `${signed(p.distance_pct, 1)} % vom Kurs${p.blocked ? ', derzeit gesperrt' : ''}`, text: p.reason + (p.blocked ? ` Gesperrt: ${p.blocked}` : ''), rows: [['Nächste Prüfung', p.next_check], ...(p.strategy ? [['Strategie', p.strategy]] : [])]});
    });
    if (z.ok) {
      const w = this.wave(), first = z.levels.filter(l => Math.abs(l.distance_pct) < 12);
      add({id: 'rsi', color: 'buy', pane: 1, i: n - 1, price: z.rsi.now, level: z.rsi.custom ? 1 : 2, title: `RSI ${z.rsi.period}${z.rsi.custom ? ' statt 14, Einstellung geändert' : ''}`, sub: `steht bei ${num(z.rsi.now, 1)}`, text: this.rsiText()});
      if (w) add({id: w.id, color: 'fib', i: w.to.i, price: (w.zone.low + w.zone.high) / 2, level: 2, title: `Fibonacci an der ${WAVES[this.waveChoice === 'auto' ? z.fibonacci.chosen : this.waveChoice].replace(/^(\S+)e /, '$1en ')}`, sub: `Zone ${num(w.zone.low)} bis ${num(w.zone.high)}`, text: z.fibonacci.why});
      z.danger.forEach(d => add({id: d.id, color: 'danger', i: d.from ?? n - 1, price: d.high <= this.info.price ? d.high : Math.max(d.low, Math.min(d.high, this.info.price)), level: 2, title: `Gefahr: ${d.name}`, sub: `${num(d.low)} bis ${num(d.high)}`, text: d.why}));
      first.forEach(l => add({id: l.id, color: 'level', i: l.last, price: l.mid, level: l.name.endsWith('1') ? 2 : 3, title: `${l.name} bei ${num(l.mid)}`, sub: `${l.touches}-mal gedreht`, text: l.why}));
      for (const k of z.channels) add({id: k.id, color: k.running ? k.direction === 'aufwaerts' ? 'up' : 'down' : 'mute', i: k.to, price: k.running ? k.direction === 'aufwaerts' ? k.lower[1] : k.upper[1] : k.broken === 'unten' ? k.lower[1] : k.upper[1], level: k.main ? 1 : 2, title: k.name, sub: k.running ? `${num(k.lower[1])} bis ${num(k.upper[1])}` : `am ${dayText(this.days[clamp(k.to, 0, n - 1)]).slice(0, 6)}`, text: k.why});
      for (const q of z.contacts) add({id: q.id, color: 'ink', i: Math.min(n + 1, Math.round(q.i)), price: q.price, level: 2, title: `Kontakt der Kanäle bei ${num(q.price)}`, sub: `in etwa ${q.ahead} Kerzen`, text: q.why});
      for (const p of z.rsi.points.filter(q => q.kind.startsWith('divergenz')).slice(-3)) add({id: 'div-' + p.i, color: p.kind.endsWith('oben') ? 'sell' : 'buy', i: p.i, price: p.price, level: 3, title: p.kind.endsWith('oben') ? 'Bärische Divergenz' : 'Bullische Divergenz', sub: 'Kurs und RSI laufen auseinander', text: p.text});
      for (const p of z.signals) add({id: 'sig-' + p.i, color: 'mute', i: p.i, price: p.price, level: 2, title: p.kind === 'golden_cross' ? 'Golden Cross' : 'Death Cross', sub: '', text: p.text});
    }
    const days = new Map(); for (const t of this.info.thoughts) { const i = this.indexOf(t); if (i >= 0) days.has(i) ? days.get(i).push(t) : days.set(i, [t]); }
    for (const [i, list] of days) { // was die KI am selben Tag festgehalten hat, steht in einem Feld
      const one = list.length === 1, t = list[0], high = this.frame.bars[Math.min(i, n - 1)][2];
      add(one ? {id: t.id, color: 'ink', i, price: high, level: t.level, title: t.title, sub: dayText(t.day), text: t.text, lines: t.lines}
        : {id: 'tag-' + t.day, color: 'ink', i, price: high, level: Math.min(...list.map(q => q.level)), title: `Überlegungen vom ${dayText(t.day).slice(0, 6)}`, sub: list.map(q => q.title.split(':')[0]).filter((q, k, all) => all.indexOf(q) === k).join(', '), parts: list});
    }
    return out;
  }
  visibleFields() {
    const r = this.chart.timeScale().getVisibleLogicalRange(); if (!r) return [[], 0]; const seen = Math.min(r.to, this.frame.bars.length) - r.from, depth = seen > 170 ? 1 : seen > 45 ? 2 : 3;
    const inside = this.allFields().filter(f => f.i >= r.from - .5 && (f.i <= r.to + .5 || f.i >= this.frame.bars.length)), phone = this.phone();
    const list = inside.filter(f => f.level <= depth || this.open.has(f.id)); const room = phone ? 12 : Math.max(5, Math.floor((this.plot.clientHeight - (this.draft ? 120 : 160)) / 55));
    list.sort((a, b) => (this.open.has(b.id) - this.open.has(a.id)) || a.level - b.level || b.i - a.i); const shown = list.slice(0, room);
    return [shown, inside.length - shown.length];
  }
  phone() { return matchMedia('(max-width:820px)').matches; }
  anchor(f) { // Punkt im Bild, zu dem der Strich führt
    const ts = this.chart.timeScale(), w = this.plot.clientWidth - this.chart.priceScale('right').width(), h0 = this.chart.panes()[0].getHeight(); let x = ts.logicalToCoordinate(Math.min(f.i, this.frame.bars.length + 1)), y;
    const own = this.labelHits.filter(l => l.id === f.id); // hat eine Beschriftung am Rand: der Strich beginnt dort und läuft nicht durchs Bild
    if (own.length && !f.pane) { const l = own.sort((p, q) => Math.abs(p.price - f.price) - Math.abs(q.price - f.price))[0]; return [this.phone() ? l.x0 - 9 : w - 1, (l.y0 + l.y1) / 2]; }
    const t = this.tradeHits[f.id]; if (t && this.layers.trades) { // das X selbst bleibt frei
      if (this.phone()) return [t.bx - 10, t.by + t.th / 2]; const s = t.s + 5; return [t.x + s, t.y];
    }
    if (f.pane) y = h0 + 1 + (this.rsi.priceToCoordinate(f.price) ?? 0); else y = clamp(this.candles.priceToCoordinate(f.price) ?? 0, 6, h0 - 6);
    return [clamp(x ?? w, 4, w - 2), y];
  }
  sync(force) { if (force) this.dirty = true; if (!this.raf) this.raf = requestAnimationFrame(() => { this.raf = 0; const d = this.dirty; this.dirty = false; this.place(d); }); }
  place(force) {
    if (!this.frame || !this.chart.panes()[1]) return; if (this.pointer === undefined) this.readout(); this.rsiBtn.style.top = this.chart.panes()[0].getHeight() + 5 + 'px'; if (!this.ai) return;
    const [list, hidden] = this.visibleFields(), key = list.map(f => f.id + (this.open.has(f.id) ? '+' : '') + (f.note?.answers?.length ?? '')).join('|');
    if (force || key !== this.fieldKey) { this.fieldKey = key; this.renderFields(list); this.more.textContent = hidden > 0 ? `${hidden} weitere Felder in diesem Ausschnitt. Zoom näher heran, dann erscheinen sie.` : ''; }
    const phone = this.phone(), stage = this.stage.getBoundingClientRect(), top0 = this.fields.getBoundingClientRect().top - stage.top; const items = list.map((f, k) => ({f, a: this.anchor(f), node: this.nodes[f.id], k}));
    this.lines.replaceChildren();
    if (phone) { const set = []; for (const it of items) { const [x, y] = it.a; it.b = [x, y]; for (let k = 1; k < 14 && set.some(q => Math.hypot(q[0] - it.b[0], q[1] - it.b[1]) < 19); k++) it.b = [clamp(x - 20 * Math.ceil(k / 3), 10, 999), y + [0, -19, 19][k % 3]]; set.push(it.b); } }
    if (!phone) { // Felder nach Höhe des Ankers sortiert, damit sich die Striche nicht kreuzen
      items.sort((p, q) => p.a[1] - q.a[1]); let y = 8; for (const it of items) { it.h = it.node.offsetHeight; it.y = Math.max(y, it.a[1] - this.ask.offsetHeight - 17); y = it.y + it.h + 6; }
      const limit = Math.max(this.plot.clientHeight - this.ask.offsetHeight - this.more.offsetHeight - 4, 0); if (y > limit) { let max = limit; for (let k = items.length - 1; k >= 0; k--) { items[k].y = Math.min(items[k].y, max - items[k].h); max = items[k].y - 6; } y = 8; for (const it of items) { it.y = Math.max(it.y, y); y = it.y + it.h + 6; } }
      this.fields.style.height = Math.max(y, limit) + 'px'; for (const it of items) it.node.style.transform = `translateY(${it.y}px)`;
    }
    const left = this.plot.clientWidth + 14;
    for (const it of items) {
      const col = `var(--${it.f.color})`, on = this.open.has(it.f.id) || this.hot === it.f.id, [x, y] = it.a;
      if (!phone) { const fy = top0 + it.y + 17; if (fy < this.ask.offsetHeight + 6 || fy > this.plot.clientHeight - 4) continue; this.lines.append(svg('path', {d: `M${x} ${y}L${left - 14} ${fy}H${left}`, fill: 'none', stroke: col, 'stroke-width': on ? 2 : 1.1, opacity: on ? 1 : this.hot ? .2 : .5}), svg('circle', {cx: x, cy: y, r: this.tradeHits[it.f.id] ? 0 : on ? 4.5 : 3, fill: col, stroke: 'var(--card)', 'stroke-width': 1.5})); }
      else { const g = svg('g', {}), [u, v] = it.b; if (u !== x || v !== y) g.append(svg('path', {d: `M${x} ${y}L${u} ${v}`, stroke: col, 'stroke-width': 1.2})); g.append(svg('circle', {cx: u, cy: v, r: 9, fill: col, stroke: 'var(--card)', 'stroke-width': 1.5})); const t = svg('text', {x: u, y: v + 4, 'text-anchor': 'middle', 'font-size': 11, 'font-weight': 600, fill: 'var(--card)'}); t.textContent = it.k + 1; g.append(t); this.lines.append(g); }
    }
  }
  renderFields(list) {
    this.nodes = {}; const phone = this.phone(), focused = document.activeElement?.closest?.('.trb-field')?.dataset.id;
    this.fields.replaceChildren(...list.map((f, k) => {
      const d = el('div', 'trb-field'), b = el('button', '', (phone ? `${k + 1}. ` : '') + f.title), on = this.open.has(f.id); d.dataset.id = f.id; d.style.setProperty('--c', `var(--${f.color})`); b.type = 'button'; b.setAttribute('aria-expanded', on); if (f.sub) b.append(el('small', '', f.sub));
      b.onclick = () => { on ? this.open.delete(f.id) : this.open.add(f.id); this.sync(true); }; d.onmouseenter = () => { this.hot = f.id; this.sync(); }; d.onmouseleave = () => { this.hot = null; this.sync(); }; d.append(b); if (on) d.append(this.fieldBody(f)); this.nodes[f.id] = d; return d;
    }));
    if (focused) this.nodes[focused]?.querySelector('button').focus({preventScroll: true});
  }
  fieldBody(f) {
    const b = el('div', 'trb-body'); if (f.note) { b.append(el('blockquote', '', f.note.text)); for (const a of f.note.answers || []) b.append(el('p', '', `${a.by}: ${a.text}`)); return b; }
    for (const t of f.parts || []) { b.append(el('strong', '', t.title), el('p', '', t.text)); if (t.lines?.length) b.append(this.lineList(t.lines)); }
    if (f.text) b.append(el('p', '', f.text)); if (f.rows?.length) { const dl = el('dl'); for (const [k, v] of f.rows) dl.append(el('dt', '', k), el('dd', '', v)); b.append(dl); }
    if (f.lines?.length) b.append(this.lineList(f.lines));
    const ask = el('button', 'link', 'Dazu etwas fragen'); ask.type = 'button'; ask.onclick = () => this.setDraft(clamp(f.i, 0, this.frame.bars.length), f.pane ? this.info.price : f.price, {id: f.id, kind: f.color === 'buy' || f.color === 'sell' ? 'trade' : 'zone', item: {name: f.title, why: f.text}}); b.append(ask); return b;
  }

  lineList(lines) {
    const ul = el('ul'); for (const l of lines) { const li = el('li'); li.append(el('strong', '', l.head), ' ', el('span', '', [l.time, l.by].filter(Boolean).join(', ')), el('div', '', l.text)); if (l.source) li.append(el('span', '', `„${l.source}“`)); ul.append(li); } return ul;
  }

  /* ------------------------------------------------ Notizen */
  setDraft(i, price, hit) { this.draft = {i, price, hit}; this.renderAsk(true); this.paint(); }
  renderAsk(focus) {
    const a = this.ask; if (!this.ai) return; a.replaceChildren();
    if (!this.draft) { a.append(el('p', '', 'Klick in den Chart, um der KI genau an dieser Stelle eine Frage oder Notiz zu hinterlassen.')); const b = el('button', '', 'Notiz zum aktuellen Kurs'); b.type = 'button'; b.onclick = () => this.setDraft(this.frame.bars.length - 1, this.info.price, null); const act = el('div', 'trb-act'); act.append(b); a.append(act); return; }
    const d = this.draft, bar = this.frame.bars[Math.min(d.i, this.frame.bars.length - 1)], day = this.tf === '1d' ? dayText(bar[0]) : clock(bar[0], {day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'});
    const p = el('p'); p.append(el('strong', '', `${this.info.symbol}, ${day}, ${num(d.price)} $`)); if (d.hit) p.append(el('br'), `Bezieht sich auf: ${d.hit.item.name || (d.hit.item.side === 'kauf' ? 'Kauf' : 'Verkauf')}`);
    const t = el('textarea'); t.id = 'trb-note'; t.setAttribute('aria-label', 'Deine Notiz an die KI'); t.placeholder = 'Frage oder Notiz an die KI'; t.maxLength = 4000; t.value = d.text || ''; t.oninput = () => { d.text = t.value; };
    const q = el('div', 'trb-quick'); for (const s of QUICK) { const b = el('button', '', s); b.type = 'button'; b.onclick = () => { t.value = d.text = (t.value ? t.value.trimEnd() + ' ' : '') + s; t.focus(); }; q.append(b); }
    const act = el('div', 'trb-act'), go = el('button', 'go', 'Notiz senden'), no = el('button', '', 'Verwerfen'), err = el('p', 'trb-err'); go.type = no.type = 'button'; err.setAttribute('role', 'alert'); go.onclick = () => this.send(t.value, go, err); no.onclick = () => { this.draft = null; this.renderAsk(); this.paint(); }; act.append(go, no);
    if (this.canTranscribe) act.append(this.recorder(t, d, err)); t.onkeydown = e => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) go.click(); };
    a.append(p, t, q, act, err); if (!this.source.live) a.append(el('p', '', 'Diese Seite hat keine Verbindung zum Bot: Die Notiz bleibt nur in diesem Browser. Antworten gibt es in der App auf deinem Mac.')); if (focus) t.focus({preventScroll: !this.phone()});
  }
  recorder(t, d, err) {
    const b = el('button', 'rec', 'Sprechen'); b.type = 'button'; b.setAttribute('aria-pressed', false); let rec;
    b.onclick = async () => {
      if (rec) { rec.stop(); return; } err.textContent = ''; this.source.listenSoon();
      try {
        const stream = await navigator.mediaDevices.getUserMedia({audio: true}), parts = []; rec = new MediaRecorder(stream); rec.ondataavailable = e => parts.push(e.data);
        rec.onstop = async () => { stream.getTracks().forEach(x => x.stop()); const blob = new Blob(parts, {type: rec.mimeType}); rec = null; b.setAttribute('aria-pressed', false); b.textContent = 'Wird geschrieben …'; b.disabled = true; try { const r = await this.source.transcribe(blob); t.value = d.text = (t.value ? t.value.trimEnd() + ' ' : '') + r.text; } catch (e) { err.textContent = `Sprache nicht erkannt: ${e.message}`; } b.textContent = 'Sprechen'; b.disabled = false; };
        rec.start(); b.setAttribute('aria-pressed', true); b.textContent = 'Aufnahme beenden';
      } catch (e) { rec = null; err.textContent = `Mikrofon nicht verfügbar: ${e.message}`; }
    }; return b;
  }
  /* Was an dieser Stelle zu sehen war, damit die KI ohne Rückfrage antworten kann */
  context() {
    const d = this.draft, z = this.frame.zones, n = this.frame.bars.length, b = this.frame.bars[Math.min(d.i, n - 1)], kanaele = z.ok ? z.channels.map(k => ({name: k.name, unten: k.lower[1], oben: k.upper[1], warum: k.why})) : [], near = z.ok ? [...z.levels, ...z.danger].filter(l => d.price >= l.low - 1.5 * z.atr && d.price <= l.high + 1.5 * z.atr).map(l => ({name: l.name, von: l.low, bis: l.high, warum: l.why})) : [];
    const w = z.ok && this.wave(), day = this.days[Math.min(d.i, n - 1)], item = d.hit?.item;
    return {kerze: {zeit: this.tf === '1d' ? b[0] : new Date(b[0] * 1000).toISOString(), eroeffnung: b[1], hoch: b[2], tief: b[3], schluss: b[4], volumen: b[5]}, zeitrahmen: this.frame.name, marktlage: this.frame.regimes ? REGIMES[this.frame.regimes[Math.min(d.i, n - 1)]]?.[0] : this.info.regime,
      rsi: z.ok ? {periode: z.rsi.period, wert: z.rsi.values[Math.min(d.i, n - 1)], kauf_unter: z.rsi.low, verkauf_ueber: z.rsi.high} : null, bezug: item ? {name: item.name || item.side, text: item.why || item.reason} : null, zonen_in_der_naehe: near, trendkanaele: kanaele, kontakte: z.ok ? z.contacts.map(q => q.why) : [],
      fibonacci: w ? {von: w.from.price, bis: w.to.price, zone: [w.zone.low, w.zone.high]} : null, trades_am_tag: this.info.fills.filter(f => f.day === day).map(f => ({id: f.id, art: f.side, stueck: f.qty, kurs: f.price, grund: f.reason, ergebnis: f.pnl})),
      geplant: this.info.plan.map(p => ({handlung: p.action, ausloeser: p.trigger_price, seite: p.direction, grund: p.reason, gesperrt: p.blocked})), kurs_jetzt: this.info.price};
  }
  async send(text, button, err) {
    if (!text.trim()) { err.textContent = 'Schreib zuerst etwas in das Feld.'; return; } button.disabled = true; const d = this.draft, n = this.frame.bars.length, b = this.frame.bars[Math.min(d.i, n - 1)];
    const trade = this.info.fills.some(f => f.id === d.hit?.id), anchor = {time: this.tf === '1d' ? b[0] : new Date(b[0] * 1000).toISOString(), price: Math.round(d.price * 100) / 100, timeframe: this.tf, kind: trade ? 'trade' : d.hit ? 'decision' : 'point', ref: d.hit?.id ?? null};
    try { const note = await this.source.addNote({symbol: this.info.symbol, text, anchor, context: this.context()}); this.draft = null; this.open.add('notiz-' + note.id); await this.loadNotes(); this.renderAsk(); this.paint(); } catch (e) { button.disabled = false; err.textContent = `Nicht gespeichert: ${e.message}`; }
  }
  async loadNotes() { const s = this.info?.symbol; if (!s) return; try { const list = await this.source.notes(s); if (s !== this.info.symbol) return; const sig = JSON.stringify(list.map(q => [q.id, q.answers?.length])); if (sig !== this.noteSig) { this.noteSig = sig; this.notes = list; this.paint(); } } catch { /* nächster Versuch in fünf Sekunden */ } }
}

/* ---------------------------------------------------------------- Datenquellen */
function serverSource(call) {
  const p = o => '?' + new URLSearchParams(Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined)));
  return {live: true, symbol: symbol => call('/api/symbol' + p({symbol})), frame: (symbol, tf, around) => call('/api/frame' + p({symbol, tf, around})), notes: symbol => call('/api/notes' + p({symbol})),
    addNote: note => call('/api/notes', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(note)}), 
    listenSoon: () => call('/api/sprache/bereit', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'}).catch(() => {}), transcribe: async sound => call('/api/transcribe', {method: 'POST', headers: {'Content-Type': 'audio/wav'}, body: await wav(sound)})};
}
/* Seite ohne Server: alle Daten liegen in der Seite, Notizen bleiben im Browser */
function staticSource(data) {
  return {live: false, symbol: async s => data.symbols[s], frame: async () => { throw new Error('Dieser Zeitrahmen ist in dieser Seite nicht enthalten.'); },
    notes: async s => store.get('notes', []).filter(n => n.symbol === s), addNote: async note => { const row = {...note, id: Date.now().toString(36), time: new Date().toISOString(), answers: [], status: 'offen'}; store.set('notes', [...store.get('notes', []), row]); return row; }};
}
/* Aufnahme als WAV mit 16 kHz, mono, 16 Bit: Das liest Whisper ohne ffmpeg. sound ist ein Blob des Browsers oder {pcm: Float32Array, rate}. */
async function wav(sound) {
  const RATE = 16000, audio = (n = 1) => new OfflineAudioContext(1, n, RATE); let pcm;
  if (sound.pcm) {
    const ctx = audio(Math.ceil(sound.pcm.length * RATE / sound.rate)), from = ctx.createBufferSource(); from.buffer = ctx.createBuffer(1, sound.pcm.length, sound.rate); from.buffer.copyToChannel(sound.pcm, 0); from.connect(ctx.destination); from.start(); pcm = (await ctx.startRendering()).getChannelData(0);
  } else pcm = (await audio().decodeAudioData(await sound.arrayBuffer())).getChannelData(0);
  const v = new DataView(new ArrayBuffer(44 + pcm.length * 2)), put = (at, text) => [...text].forEach((ch, i) => v.setUint8(at + i, ch.charCodeAt(0)));
  put(0, 'RIFF'); v.setUint32(4, 36 + pcm.length * 2, true); put(8, 'WAVEfmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, RATE, true); v.setUint32(28, RATE * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); put(36, 'data'); v.setUint32(40, pcm.length * 2, true);
  pcm.forEach((x, i) => v.setInt16(44 + i * 2, Math.max(-1, Math.min(1, x)) * 32767, true)); return new Blob([v], {type: 'audio/wav'});
}

return {mount: (root, source, options) => new App(root, source, options), serverSource, staticSource, util: {num, signed, clamp, el, svg, store, clock, dayText, REGIMES}};
})();
