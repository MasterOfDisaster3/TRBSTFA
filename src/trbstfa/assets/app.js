/* Die App von TRB-STFA: Übersicht, Portfolio, Chart, Verlauf, Strategie, KI und Profil in einem Fenster.
 *
 * Gerechnet wird in Python (app.py, view.py, trades.py, plan.py, strategien.py), hier wird nur dargestellt. Der Chart kommt aus chart.js.
 * Texte aus Daten kommen nur per textContent in die Seite, nie als HTML.
 */
const TRBApp = (() => {
'use strict';
const LC = window.LightweightCharts, {num, signed, clamp, el, svg, store, clock, dayText, REGIMES} = TRBChart.util;
const AREAS = [['home', 'Übersicht'], ['portfolio', 'Portfolio'], ['chart', 'Chart'], ['history', 'Verlauf'], ['plan', 'Strategie'], ['chat', 'KI'], ['profile', 'Profil']];
const VIEWS = [...AREAS, ['meldungen', 'Mitteilungen']]; // ohne Platz in der Navigation, erreichbar über die Glocke
const ICONS = {
  home: 'M4 4h7v9H4zM13 4h7v5h-7zM13 11h7v9h-7zM4 15h7v5H4z', portfolio: 'M11 4a8.5 8.5 0 1 0 9 9h-9zM15 3.6A8.5 8.5 0 0 1 20.4 9H15z',
  chart: 'M7 3v4M7 15v5M4.5 7h5v8h-5zM17 4v5M17 17v4M14.5 9h5v8h-5z', history: 'M4 12a8 8 0 1 0 2.5-5.8M4 4v4h4M12 8v4.2l3 1.8',
  plan: 'M12 5a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM12 2.5V7M12 17v4.5M2.5 12H7M17 12h4.5M12 11.9v.2', chat: 'M20 11.5a8 7.5 0 0 1-11.4 6.8L4 20l1.4-4.2A7.2 7.2 0 0 1 4 11.5a8 7.5 0 0 1 16 0zM12 8.2l.9 2.4 2.4.9-2.4.9-.9 2.4-.9-2.4-2.4-.9 2.4-.9z',
  flag: 'M5.5 21V4M5.5 4.5H18l-2.5 4 2.5 4H5.5', wallet: 'M17 8V5H6.5a2.5 2.5 0 0 0 0 5M4 7.5V17a2 2 0 0 0 2 2h14V8H6.5M16.5 13.5h.1', layers: 'M12 4l8.5 4.5L12 13 3.5 8.5zM3.5 13l8.5 4.5 8.5-4.5',
  drop: 'M3 6.5l6 6 4-4 8 8M21 11v5.5h-5.5', today: 'M4.5 6h15v14h-15zM4.5 10.5h15M8.5 3.5V8M15.5 3.5V8', kauf: 'M12 4v11M7 10.5l5 5 5-5M5 20h14', verkauf: 'M12 15.5V4.5M7 9l5-5 5 5M5 20h14',
  stop: 'M12 3l7.5 3v5.5c0 4.5-3 7.8-7.5 9.5-4.5-1.7-7.5-5-7.5-9.5V6z', goal: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 8.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z', scale: 'M12 4v16M7.5 20h9M4.5 7h15M5.5 7L3 13.5h5zM18.5 7L16 13.5h5z',
  lock: 'M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3', up: 'M6 14.5l6-6 6 6', back: 'M14.5 5.5L8 12l6.5 6.5', next: 'M9.5 5.5L16 12l-6.5 6.5', down: 'M6 9.5l6 6 6-6', news: 'M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M7.5 9h6M7.5 12.5h6M7.5 16h3.5',
  labor: 'M10 3.5V9.5L4.8 18a2 2 0 0 0 1.7 3h11a2 2 0 0 0 1.7-3L14 9.5V3.5M8.5 3.5h7M7.5 15.5h9', bell: 'M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 1.5h-15zM10 21h4', trades: 'M7.5 4v15M4 15.5L7.5 19l3.5-3.5M16.5 20V5M13 8.5L16.5 5 20 8.5',
  send: 'M20.5 3.5L10 14M20.5 3.5L14 20.5 10 14 3.5 10z', halt: 'M7.5 7.5h9v9h-9z', mic: 'M12 3.5A2.5 2.5 0 0 0 9.5 6v5.5a2.5 2.5 0 0 0 5 0V6A2.5 2.5 0 0 0 12 3.5zM6 11.5a6 6 0 0 0 12 0M12 17.5v3', wave: 'M4 10v4M8 7v10M12 4v16M16 7v10M20 10v4', plus: 'M12 5v14M5 12h14', check: 'M5 12.5l4.5 4.5L19 7.5', close: 'M6.5 6.5l11 11M17.5 6.5l-11 11',
  sliders: 'M4 7.5h9M18 7.5h2M4 16.5h2M11 16.5h9M15.5 5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM8.5 14a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z', clock: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 7.5V12l3 2', sum: 'M5 12.5l4.5 4.5L19 7.5', trophy: 'M8 4h8v6a4 4 0 0 1-8 0zM8 6H4.5a3.5 3.5 0 0 0 3.8 4M16 6h3.5a3.5 3.5 0 0 1-3.8 4M12 14v4M8.5 20h7',
  coins: 'M12 5c4 0 7 1.2 7 2.8s-3 2.8-7 2.8-7-1.2-7-2.8S8 5 12 5zM5 7.8v8.4C5 17.8 8 19 12 19s7-1.2 7-2.8V7.8M5 12c0 1.6 3 2.8 7 2.8s7-1.2 7-2.8', a: 'M4 16.5l5.5-5.5 3 3L20 6.5M14.5 6.5H20V12', b: 'M4 7.5L9.5 13l3-3 7.5 7.5M20 12v5.5h-5.5', s: 'M4 12h15M15 8l4 4-4 4', v: 'M3 12h2.5L8 5.5l4 13 4-13 2.5 6.5H21',
  profile: 'M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM4.5 20c.7-3.8 3.7-5.5 7.5-5.5s6.8 1.7 7.5 5.5', key: 'M8 11a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM11.3 12.4L19.5 4M15.5 8l3 3M8 15.4v.2', link: 'M9.5 14.5l5-5M11 7l2.5-2.5a4.2 4.2 0 0 1 6 6L17 13M13 17l-2.5 2.5a4.2 4.2 0 0 1-6-6L7 11', trash: 'M5 7h14M9.5 7V4.5h5V7M7 7l.8 13h8.4L17 7M10.3 10.5v6M13.7 10.5v6', pen: 'M4.5 19.5l1-4L16 5l3 3L8.5 18.5z', out: 'M14 5h5v5M19 5l-8 8M17 14v5H5V7h5', note: 'M6 4h12v16l-6-4-6 4z',
  bulb: 'M9 17.5c0-2-3-3.3-3-7.3a6 6 0 0 1 12 0c0 4-3 5.3-3 7.3zM9.5 20.5h5', spark: 'M12 4l1.9 5.6L19.5 11.5l-5.6 1.9L12 19l-1.9-5.6L4.5 11.5l5.6-1.9z', warn: 'M12 4.5l8.5 15h-17zM12 10v4.5M12 17v.1', eye: 'M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12zM12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z'};
const REGIME_CODE = {aufwaerts: 'a', abwaerts: 'b', seitwaerts: 's', volatil: 'v'};

/* Merkt sich etwas nur für dieses Fenster: Es übersteht das Neuladen, etwa nach einem Update, aber nicht das Schließen. */
const tab = {
  get(k) { try { return JSON.parse(sessionStorage.getItem('trbstfa.' + k)); } catch { return null; } },
  set(k, v) { try { sessionStorage.setItem('trbstfa.' + k, JSON.stringify(v)); } catch { /* ohne Speicher geht es auch */ } },
};

/* ---------------------------------------------------------------- Bausteine */
const real = kids => kids.flat(2).filter(k => k !== null && k !== undefined && k !== false && k !== ''); // Bedingte Teile dürfen fehlen
const h = (tag, cls, ...kids) => { const e = el(tag, cls); e.append(...real(kids)); return e; };
const fill = (e, ...kids) => { e.replaceChildren(...real(kids)); return e; };
const icon = (name, cls = '') => { const s = svg('svg', {viewBox: '0 0 24 24', class: `ico ${cls}`, 'aria-hidden': 'true'}); s.append(svg('path', {d: ICONS[name]})); return s; };
const btn = (cls, label, onclick, ...kids) => { const b = h('button', cls, ...kids); b.type = 'button'; if (label) { b.setAttribute('aria-label', label); b.title = label; } b.onclick = onclick; return b; };
const money = v => `${num(v)} $`, tone = v => v > 0.004 ? 'pos' : v < -0.004 ? 'neg' : '', gain = (v, d = 2) => (Math.abs(v) < 0.5 / 10 ** d ? '±' + num(0, d) : signed(v, d));
const versus = v => `${num(Math.abs(v))} % ${v < 0 ? 'schlechter' : 'besser'}`; // wie versus() in strategien.py
const ratioText = r => `${num(Math.abs(r) < .05 ? 0 : r, 1)} : 1`, qty = v => num(v, v % 1 ? 2 : 0), hm = t => clock(t, {hour: '2-digit', minute: '2-digit'});
const viennaDay = t => new Intl.DateTimeFormat('en-CA', {timeZone: 'Europe/Vienna'}).format(new Date(t * 1000));
const dayHead = d => new Intl.DateTimeFormat('de-AT', {weekday: 'long', day: 'numeric', month: 'long'}).format(new Date(d + 'T12:00:00'));
const tag = (label, ico) => { const s = h('span', 'tagico', icon(ico)); s.title = label; s.setAttribute('role', 'img'); s.setAttribute('aria-label', label); return s; };

function sparkline(values) {
  const s = svg('svg', {viewBox: '0 0 96 32', class: 'spark', preserveAspectRatio: 'none', 'aria-hidden': 'true'}); if (!values || values.length < 2) return s;
  const lo = Math.min(...values), span = Math.max(...values) - lo || 1, y = v => 29 - (v - lo) / span * 26, x = i => 2 + i / (values.length - 1) * 92;
  s.append(svg('polyline', {points: values.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(' '), class: values.at(-1) >= values[0] ? 'up' : 'down'})); return s;
}
/* Kleiner Text mit einfacher Auszeichnung (Absätze, Listen, Fett, Code, Tabellen), aufgebaut aus DOM-Elementen */
function markdown(text) {
  const out = h('div', 'md'), lines = text.replace(/\r/g, '').split('\n');
  const inline = (node, s) => { for (const part of s.split(/(\*\*[^*]+\*\*|`[^`]+`)/)) if (part.startsWith('**') && part.length > 4) node.append(el('strong', '', part.slice(2, -2))); else if (part.startsWith('`') && part.length > 2) node.append(el('code', '', part.slice(1, -1))); else if (part) node.append(part); return node; };
  const cells = l => l.trim().replace(/^\||\|$/g, '').split('|').map(c => c.trim());
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i]; if (!l.trim()) continue;
    if (l.startsWith('```')) { const code = []; while (++i < lines.length && !lines[i].startsWith('```')) code.push(lines[i]); out.append(h('pre', '', el('code', '', code.join('\n')))); continue; }
    if (/^#{1,6} /.test(l)) { out.append(inline(el('h4'), l.replace(/^#+ /, ''))); continue; }
    if (l.trim().startsWith('|') && /^[\s|:-]+$/.test(lines[i + 1] || '')) { const t = el('table'), head = el('tr'); cells(l).forEach(c => head.append(inline(el('th'), c))); t.append(head); i++; while ((lines[i + 1] || '').trim().startsWith('|')) { const r = el('tr'); cells(lines[++i]).forEach(c => r.append(inline(el('td'), c))); t.append(r); } out.append(h('div', 'scroll', t)); continue; }
    const item = /^\s*(?:[-*•]|(\d+)[.)]) (.*)/.exec(l); if (item) { const list = el(item[1] ? 'ol' : 'ul'); i--; for (let m; i + 1 < lines.length && (m = /^\s*(?:[-*•]|\d+[.)]) (.*)/.exec(lines[i + 1])); i++) list.append(inline(el('li'), m[1])); out.append(list); continue; }
    let para = l; while (i + 1 < lines.length && lines[i + 1].trim() && !/^(\s*([-*•]|\d+[.)]) |#|```|\|)/.test(lines[i + 1])) para += '\n' + lines[++i]; out.append(inline(el('p'), para));
  }
  return out;
}

/* ---------------------------------------------------------------- Rahmen: Leiste, Kontozeile, Bereiche */
class Shell {
  constructor(root, source) {
    Object.assign(this, {root, source, account: null, market: null, plans: null, opened: new Set(), depth: 0, tab: 'trades', eq: {range: 'max', unit: '$', spy: store.get('spy', false)}});
    root.replaceChildren(); this.nav = h('nav', 'nav'); this.nav.setAttribute('aria-label', 'Bereiche'); this.links = {};
    for (const [id, name] of AREAS) { const b = btn(id === 'profile' ? 'last' : '', '', () => this.go(id), icon(id), el('span', '', name)); this.links[id] = b; this.nav.append(b); }
    this.top = h('header', 'top'); this.main = el('main'); this.views = {}; this.alert = h('div', 'alert'); this.alert.hidden = true; this.alert.setAttribute('role', 'status'); this.main.append(this.alert);
    for (const [id, name] of VIEWS) { const s = h('section', `view v-${id}`); s.setAttribute('aria-label', name); s.hidden = true; this.views[id] = s; this.main.append(s); }
    root.append(this.nav, this.top, this.main);
    addEventListener('popstate', e => { this.depth = Math.max(0, this.depth - 1); this.show(e.state?.trb || {area: 'home'}); });
    addEventListener('keydown', e => { if (e.key === 'Escape') this.pop?.remove(); });
    document.addEventListener('click', e => { if (this.pop && !this.pop.contains(e.target) && !this.status.contains(e.target)) this.pop.remove(); });
    const again = () => { if (this.eq.chart) this.styleEquity(); }; matchMedia('(prefers-color-scheme:dark)').addEventListener('change', again); new MutationObserver(again).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
    this.start();
  }
  async start() {
    const said = tab.get('said'); if (said) { tab.set('said', null); this.toast(said); }
    const asked = this.source.want || {}, want = !asked.area && this.source.live && tab.get('ort') || asked; // eine Stelle in der Adresse geht vor
    this.route = {area: VIEWS.some(([id]) => id === want.area) ? want.area : 'home', symbol: want.symbol || store.get('symbol', null), focus: want.focus, part: want.part, t: want.t};
    try { history.replaceState({trb: this.route}, '', this.source.live ? this.hash(this.route) : undefined); } catch { /* eingebettet ohne Verlauf */ }
    await this.loadAccount(); this.show(this.route); this.loadMarket();
    if (this.source.live) { setInterval(() => document.hidden || this.loadAccount(true), 20000); setInterval(() => document.hidden || this.loadMarket(), 60000); document.addEventListener('visibilitychange', () => { if (!document.hidden) { this.loadAccount(true); this.loadMarket(); } }); }
  }
  hash(r) { return '#' + new URLSearchParams(Object.entries({area: r.area, symbol: r.area === 'chart' ? r.symbol : '', part: r.part || '', t: r.area === 'meldungen' && r.t || ''}).filter(([, v]) => v)); }
  /* Hinweise über jedem Bereich. Je Anlass (topic) einer, damit eine Meldung keine andere verdrängt. */
  note(topic, text, urgent) {
    const now = JSON.stringify([text, urgent]); this.notes ??= {}; if (this.notes[topic]?.now === now || (!text && !this.notes[topic])) return; if (text) this.notes[topic] = {now, text, urgent}; else delete this.notes[topic];
    const list = Object.values(this.notes).sort((a, b) => !!b.urgent - !!a.urgent); this.alert.hidden = !list.length; fill(this.alert, list.map(n => h('p', n.urgent ? 'urgent' : '', icon('warn'), el('span', '', n.text))));
  }
  async loadAccount(quiet) {
    try {
      const a = await this.source.account(), check = this.source.live && a.pruefung, sig = JSON.stringify({...a, pruefung: check?.warnung && check.zuletzt}); this.note('app', ''); if (this.lost) this.lost = this.accountSig = null; // die Minuten allein sollen nicht alles neu zeichnen
      this.note('halt', a.halt ? `Verlustgrenze erreicht. Der Bot kauft nichts mehr${a.halt.limit_pct ? ` (Grenze ${num(a.halt.limit_pct, 0)} %)` : ''}.` : ''); this.note('check', check?.warnung ? check.text : '', true); this.note('bots', a.betrieb?.bots ? 'Hier läuft mehr als ein Bot. Welche, steht oben rechts unter „Bot läuft“.' : ''); this.account = a; if (a.betrieb?.fassung && a.betrieb.aktuell === null && !this.asked) { this.asked = true; setTimeout(() => this.loadAccount(true), 3000); } /* die neueste Fassung wird beim ersten Mal erst geholt */ if (sig === this.accountSig) return; this.accountSig = sig; this.renderTop(); if (quiet) this.render(); if (quiet && this.route.area === 'plan' && this.route.part) this.loadStrategies();
    } catch (e) { this.note('app', e.message, true); this.note('check', ''); if (this.account && !this.lost) { this.lost = true; this.renderTop(); } }
  }
  async loadMarket() {
    try { this.market = await this.source.market(); this.bySymbol = Object.fromEntries(this.market.watch.map(w => [w.symbol, w])); this.note('market', ''); if (!['chat', 'profile'].includes(this.route.area)) this.render(); } catch (e) { this.note('market', `Kurse nicht erreichbar: ${e.message}`); }
    try { this.plans = await this.source.plans(); if (['home', 'plan'].includes(this.route.area)) this.render(); } catch { /* Übersicht und Plan zeigen dann einen Hinweis */ }
  }
  name(s) { return this.bySymbol?.[s]?.name || this.account?.names[s] || s; }

  go(area, more = {}) {
    const r = {area, symbol: more.symbol || this.route.symbol, focus: more.focus, tf: more.tf, t: more.t, part: more.part}; if (r.area === this.route.area && r.symbol === this.route.symbol && r.part === this.route.part && !r.focus && !r.t) { scrollTo({top: 0, behavior: 'smooth'}); return; }
    this.depth++; try { history.pushState({trb: r}, '', this.source.live ? this.hash(r) : undefined); } catch { /* eingebettet ohne Verlauf */ } this.show(r);
  }
  back() { if (this.depth > 0) history.back(); else this.go('home'); }
  show(r) {
    this.route = r; this.root.dataset.area = r.area; this.pop?.remove(); if (r.symbol) store.set('symbol', r.symbol); if (this.source.live) tab.set('ort', {area: r.area, symbol: r.symbol, part: r.part});
    for (const [id] of VIEWS) { const on = id === r.area, link = id === 'meldungen' ? this.bell : this.links[id]; this.views[id].hidden = !on; on ? link?.setAttribute('aria-current', 'page') : link?.removeAttribute('aria-current'); }
    scrollTo(0, 0); this.render(true);
  }
  render(fresh) {
    if (!this.account) return; const v = this.views[this.route.area];
    if (!this.account.exists && !['chat', 'profile', 'meldungen'].includes(this.route.area)) { fill(v, h('div', 'empty', icon('clock'), el('p', '', 'Der Bot hat noch keinen Lauf gemacht. Sobald er startet, stehen hier Depotwert, Trades und Charts.')), ['home', 'portfolio'].includes(this.route.area) && this.winding()); return; }
    ({home: () => this.home(v), portfolio: () => this.portfolio(v), chart: () => this.chartView(v, fresh), history: () => this.history(v), plan: () => this.strategy(v, fresh), chat: () => this.chat(v, fresh), profile: () => this.profile(v, fresh), meldungen: () => this.notices(v, fresh)})[this.route.area]();
  }

  renderTop() {
    const a = this.account, open = this.pop?.isConnected, m = (label, ico, area, value, cls, more) => btn('metric', '', () => this.go(area), h('small', '', icon(ico), label), h('b', cls, value, more && el('i', '', more)));
    const late = this.source.live && a.pruefung?.warnung, live = this.source.live && !late && (a.betrieb?.ort || !a.stale), at = this.checked(); this.status = btn(late || this.lost ? 'status late' : 'status', 'Zustand des Bots', () => this.settings(), h('i', live && !this.lost ? 'dot on' : 'dot'), el('span', '', this.lost ? 'Keine Verbindung' : late ? `Steht${at ? ` seit ${at}` : ''}` : live ? ['Bot läuft', a.betrieb?.ort].filter(Boolean).join(' · ') : a.updated ? `Stand ${clock(a.updated, {day: '2-digit', month: '2-digit'})} ${hm(a.updated)}` : 'Kein Lauf'), icon('sliders'));
    this.bell = btn('round bell', 'Mitteilungen', () => this.go('meldungen'), icon('bell')); if (this.route.area === 'meldungen') this.bell.setAttribute('aria-current', 'page'); this.unread();
    fill(this.top, ...(a.exists ? [m('Depotwert', 'layers', 'home', money(a.total)), m('Rendite', 'a', 'home', `${gain(a.return_pct)} %`, tone(a.pnl), `${gain(a.pnl)} $`), m('Frei', 'wallet', 'portfolio', money(a.cash))] : []), el('div', 'space'), this.talk?.voice?.pill, this.bell, this.status); if (open) this.openPop(); // bleibt offen und zeigt den neuen Stand
  }
  /* Punkt an der Glocke, solange es eine Mitteilung gibt, die hier noch niemand gesehen hat */
  unread() { this.bell.classList.toggle('new', (this.account.mitteilungen?.liste[0]?.t || 0) > store.get('gelesen', 0)); }
  /* Wann zuletzt jemand die Kurse geprüft hat, mit Datum, wenn es nicht heute war */
  checked() { const t = Date.parse(this.account.pruefung?.zuletzt) / 1000; return t ? `${viennaDay(t) === viennaDay(Date.now() / 1000) ? '' : clock(t, {day: '2-digit', month: '2-digit'}) + ' '}${hm(t)}` : ''; }
  rules() {
    const a = this.account, s = a.settings, row = (ico, k, v) => h('div', 'kv', icon(ico), el('span', '', k), el('b', '', v)), at = this.checked();
    return [row('sliders', 'Risikostufe', `${s.level} von 10`), row('scale', 'Gewinn zu Verlust', `mind. ${num(a.rule.min, 0)} : 1`), row('stop', 'Stop unter Kurs', `höchstens ${num(s.stop_pct, 0)} %`), row('portfolio', 'Je Aktie', `höchstens ${num(s.position_pct, 0)} %`), row('wallet', 'Reserve', `${num(s.reserve_pct, 0)} %`),
      row('flag', 'Anlage bis', s.horizon_end ? dayText(s.horizon_end) : 'unbefristet'), at && row('eye', 'Kurse geprüft', [at, a.pruefung.wer].filter(Boolean).join(' · ')), row('clock', 'Nächste Prüfung', a.next_check), row('coins', 'Konto', 'Paper-Trading')];
  }
  /* Wo der Bot läuft, seit wann, in welcher Fassung und ob es nur einer ist. Weiß nur die App am eigenen Rechner. */
  running() {
    const b = this.account.betrieb, row = (ico, k, v) => h('div', 'kv', icon(ico), el('span', '', k), el('b', '', v)), at = iso => { const t = Date.parse(iso) / 1000; return `${viennaDay(t) === viennaDay(Date.now() / 1000) ? 'heute' : clock(t, {day: '2-digit', month: '2-digit'})}, ${hm(t)}`; }; if (!b) return null;
    return h('div', 'running', row('home', 'Bot läuft auf', b.wo || 'niemand meldet sich'), b.seit && row('clock', 'Läuft seit', at(b.seit)), b.fassung && row('layers', 'Fassung', [at(b.fassung.zeit), b.aktuell === true ? 'aktuell' : b.aktuell === false && 'neuere verfügbar'].filter(Boolean).join(' · ')),
      b.bots !== null && row(b.bots ? 'warn' : 'check', 'Weitere Bots', b.bots ? String(b.bots) : 'keine'), b.hinweise.map(t => el('p', 'quiet', t)));
  }
  settings() {
    if (this.pop?.isConnected) this.pop.remove(); else this.openPop();
  }
  openPop() {
    this.pop = h('div', 'pop', this.running(), this.rules(), btn('ghost', '', () => this.go('profile'), icon('sliders'), 'Einstellungen')); this.top.append(this.pop);
  }
  /* Jede Änderung antwortet mit {ok, text, hinweis}. Die Meldung steht unten im Bild, bis die nächste kommt oder zehn Sekunden um sind. */
  toast(r) {
    if (!this.said) { this.said = h('div', 'said'); this.said.setAttribute('role', 'status'); this.root.append(this.said); }
    this.said.hidden = false; this.said.className = 'said ' + (r.ok ? 'ok' : 'bad'); fill(this.said, icon(r.ok ? 'check' : 'warn'), h('span', '', el('b', '', r.text), r.hinweis && el('small', '', r.hinweis))); clearTimeout(this.saidTimer); this.saidTimer = setTimeout(() => { this.said.hidden = true; }, 10000);
  }
  head(title, ico, area, extra) { const more = area && btn('more', `${title} öffnen`, () => this.go(area), icon('next')); return h('div', 'head', h('h2', '', icon(ico), title), extra, more); }

  /* ------------------------------------------------ Übersicht */
  home(v) {
    const a = this.account, share = x => `${num(x / a.total * 100, 0)} %`;
    if (!this.hero) this.buildHero();
    const fact = (ico, label, value, sub, cls, go) => { const kids = [h('small', '', icon(ico), label), el('b', cls || '', value), el('span', '', sub)]; return go ? btn('fact', '', go, ...kids) : h('div', 'fact', ...kids); };
    const day = a.day_change ?? 0, before = a.total - day;
    const facts = h('div', 'facts', fact('flag', 'Start', money(a.start), a.start_date ? `am ${dayText(a.start_date)}` : ''), fact('wallet', 'Frei', money(a.cash), share(a.cash), '', () => this.go('portfolio')), fact('layers', 'Investiert', money(a.invested), share(a.invested), '', () => this.go('portfolio')),
      fact('today', 'Heute', `${gain(day)} $`, `${gain(before ? day / before * 100 : 0)} %`, tone(day)), fact('drop', 'Tiefster Stand', `−${num(a.drawdown_pct)} %`, 'unter dem Höchststand'));
    const held = h('section', 'card', this.head('Portfolio', 'portfolio', 'portfolio'), this.allocation(), a.positions.length ? a.positions.map(p => this.assetRow(p)) : el('p', 'quiet', 'Zurzeit hält der Bot keine Aktie.'));
    const last = h('section', 'card', this.head('Letzte Trades', 'trades', 'history'), a.trades.length ? a.trades.slice(0, 5).map(t => this.tradeRow(t, true)) : el('p', 'quiet', 'Noch kein Trade.'));
    const near = this.nearest().filter(x => !x.p.blocked).slice(0, 4), next = h('section', 'card', this.head('Als Nächstes', 'plan', 'plan'), this.plans ? near.length ? near.map(x => this.triggerRow(x)) : el('p', 'quiet', 'Zurzeit ist kein Kauf oder Verkauf in Reichweite.') : el('p', 'quiet', 'Wird berechnet …'));
    fill(v, this.hero, facts, h('div', 'cols', h('div', '', held), h('div', '', last, next))); this.drawEquity();
  }
  allocation() {
    const a = this.account, bar = h('div', 'alloc'), seg = (cls, label, value, go) => { const b = btn(`seg ${cls}`, `${label}: ${money(value)}, ${num(value / a.total * 100, 1)} %`, go, value / a.total > .08 && el('span', '', label)); b.style.flexGrow = value / a.total; return b; };
    bar.append(...a.positions.map(p => seg('held', p.symbol, p.value, () => this.go('chart', {symbol: p.symbol}))), seg('cash', 'Frei', a.cash, () => this.go('portfolio'))); return bar;
  }
  badge(s) { return el('span', 'badge', s.replace(/\..*/, '').slice(0, 5)); }
  assetRow(p) {
    const w = this.bySymbol?.[p.symbol]; return btn('row asset', '', () => this.go('chart', {symbol: p.symbol}), this.badge(p.symbol), h('span', 'who', el('b', '', this.name(p.symbol)), el('small', '', `${qty(p.qty)} × ${money(p.price)}`)), sparkline(w?.spark), h('span', 'end', el('b', '', money(p.value)), el('small', tone(p.pnl), `${gain(p.pnl)} $ · ${gain(p.pnl_pct)} %`)));
  }
  buildHero() {
    const e = this.eq; this.hero = h('section', 'hero'); e.label = el('div', 'hero-label'); e.value = el('div', 'hero-value'); e.pill = el('div', 'hero-pill'); e.box = h('div', 'hero-chart'); e.box.setAttribute('role', 'img');
    const seg = (items, now, pick) => { const g = h('div', 'segs', items.map(([id, text]) => { const b = btn('', '', () => { pick(id); [...g.children].forEach(c => c.setAttribute('aria-pressed', c === b)); this.drawEquity(true); }, text); b.setAttribute('aria-pressed', id === now); return b; })); return g; };
    const spy = btn('toggle', 'Mit dem S&P 500 vergleichen', () => { e.spy = !e.spy; store.set('spy', e.spy); spy.setAttribute('aria-pressed', e.spy); this.drawEquity(); }, h('i', 'swatch'), 'S&P 500'); spy.setAttribute('aria-pressed', e.spy); e.change = el('span', 'hero-change');
    this.hero.append(h('div', 'hero-top', h('div', '', e.label, e.value, e.pill), h('div', 'hero-tools', spy, seg([['$', '$'], ['%', '%']], e.unit, u => { e.unit = u; }))), e.box, h('div', 'hero-foot', seg([['1t', '1 T'], ['1w', '1 W'], ['1m', '1 M'], ['max', 'Max']], e.range, r => { e.range = r; }), e.change));
  }
  styleEquity() {
    const e = this.eq, s = getComputedStyle(this.root), c = k => s.getPropertyValue('--' + k).trim(), pct = e.unit === '%';
    e.chart.applyOptions({layout: {background: {color: 'transparent'}, textColor: c('mute'), attributionLogo: true, fontSize: 12}, grid: {vertLines: {visible: false}, horzLines: {color: c('grid')}}, rightPriceScale: {borderVisible: false, scaleMargins: {top: .12, bottom: .1}}, timeScale: {borderVisible: false, timeVisible: true, fixLeftEdge: true, fixRightEdge: true, lockVisibleTimeRangeOnResize: true, tickMarkFormatter: (t, type) => type >= 3 ? hm(t) : clock(t, {day: '2-digit', month: '2-digit'})},
      localization: {locale: 'de-DE', timeFormatter: t => `${clock(t, {day: '2-digit', month: '2-digit'})} ${hm(t)}`, priceFormatter: v => pct ? `${gain(v)} %` : num(v, 0)}, crosshair: {horzLine: {visible: false, labelVisible: false}, vertLine: {color: c('mute'), width: 1, style: 0, labelVisible: false}}, handleScroll: false, handleScale: false, autoSize: true});
    const base = pct ? 0 : this.account.start, fade = (k, x) => c(k) + x;
    e.line.applyOptions({baseValue: {type: 'price', price: base}, topLineColor: c('up'), bottomLineColor: c('down'), topFillColor1: fade('up', '30'), topFillColor2: fade('up', '05'), bottomFillColor1: fade('down', '05'), bottomFillColor2: fade('down', '30'), lineWidth: 2, priceLineVisible: false, lastValueVisible: false, crosshairMarkerRadius: 5});
    e.other.applyOptions({color: c('mute'), lineWidth: 2, lineStyle: 2, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false, visible: e.spy});
    if (e.mark) e.line.removePriceLine(e.mark); e.mark = e.line.createPriceLine({price: base, color: c('mute'), lineWidth: 1, lineStyle: 1, axisLabelVisible: true, title: ''});
  }
  drawEquity() {
    const e = this.eq, a = this.account, all = a.curve; if (!e.chart) { e.chart = LC.createChart(e.box, {}); e.line = e.chart.addSeries(LC.BaselineSeries); e.other = e.chart.addSeries(LC.LineSeries); e.chart.subscribeCrosshairMove(p => this.readEquity(p.time ? p.seriesData.get(e.line)?.value : null, p.time, p.seriesData.get(e.other)?.value)); }
    const end = all.at(-1)?.[0] ?? 0, from = {'1t': end - 86400, '1w': end - 604800, '1m': end - 2592000, max: 0}[e.range], part = all.filter(p => p[0] >= from), span = end - (part[0]?.[0] ?? end), step = Math.max(300, Math.ceil(span / 260 / 300) * 300), buckets = new Map();
    for (const [t, v] of part) buckets.set(Math.floor(t / step), [t, v]); const points = [...buckets.values()], spy = this.market?.spy || [], show = v => e.unit === '%' ? (v / a.start - 1) * 100 : v; let k = -1;
    e.data = points; e.line.setData(points.map(([t, v]) => ({time: t, value: show(v)}))); e.other.setData(spy.length ? points.map(([t]) => { while (k + 1 < spy.length && spy[k + 1][0] <= t) k++; return {time: t, value: show(k < 0 ? a.start : spy[k][1])}; }) : []);
    this.styleEquity(); e.chart.timeScale().fitContent(); this.readEquity(null); const first = points[0]?.[1] ?? a.total;
    e.change.textContent = e.range === 'max' || !points.length ? '' : `${{'1t': '24 Stunden', '1w': '7 Tage', '1m': '30 Tage'}[e.range]}: ${gain((a.total / first - 1) * 100)} %`; e.box.setAttribute('aria-label', `Depotwert seit ${a.start_date ? dayText(a.start_date) : 'Start'}: von ${money(a.start)} auf ${money(a.total)}`);
  }
  readEquity(shown, time, spy) { // Zeiger auf der Kurve: Wert dieses Zeitpunkts, sonst der aktuelle
    const e = this.eq, a = this.account, back = v => e.unit === '%' ? a.start * (1 + v / 100) : v, v = shown === null || shown === undefined ? a.total : back(shown), d = v - a.start;
    e.label.textContent = shown === null || shown === undefined ? 'Depotwert' : `${clock(time, {day: '2-digit', month: '2-digit'})}, ${hm(time)}`; fill(e.value, num(v), el('i', '', '$')); e.pill.className = 'hero-pill ' + tone(d);
    fill(e.pill, icon(d < -.004 ? 'b' : d > .004 ? 'a' : 's'), el('b', '', `${gain(d / a.start * 100)} %`), el('span', '', `${gain(d)} $`), el('small', '', e.spy && spy !== undefined && shown !== null ? `S&P 500 ${gain((back(spy) / a.start - 1) * 100)} %` : `seit ${a.start_date ? dayText(a.start_date) : 'Start'}`));
  }

  /* ------------------------------------------------ Portfolio */
  portfolio(v) {
    const a = this.account, held = new Set(a.positions.map(p => p.symbol)), open = a.positions.reduce((s, p) => s + p.pnl, 0), watch = (this.market?.watch || []).filter(w => !held.has(w.symbol));
    const list = h('section', 'card', h('div', 'sumline', h('div', '', el('small', '', 'Investiert'), el('b', '', money(a.invested)), el('span', tone(open), `${gain(open)} $`)), h('div', '', el('small', '', 'Frei'), el('b', '', money(a.cash)), el('span', '', `${num(a.cash / a.total * 100, 0)} %`))), this.allocation(),
      a.positions.map(p => this.posRow(p)),
      !a.positions.length && el('p', 'quiet', 'Zurzeit hält der Bot keine Aktie.'));
    fill(v, list, this.winding(), h('section', 'card', this.head('Beobachtet', 'eye'), watch.length ? h('div', 'watch', watch.map(w => this.watchRow(w))) : el('p', 'quiet', this.market ? 'Keine weiteren Aktien.' : 'Kurse werden geladen …')));
  }
  posRow(p, old) {
    const w = this.bySymbol?.[p.symbol]; return btn('row pos-row', '', () => this.go('chart', {symbol: p.symbol}), this.badge(p.symbol), h('span', 'who', el('b', '', p.name || this.name(p.symbol)), el('small', '', `${qty(p.qty)} Stück, Einstand ${money(p.avg)}${p.versuch ? " · Versuch" : ""}`)), sparkline(w?.spark), this.track(p, old), h('span', 'end', el('b', '', money(p.value)), el('small', tone(p.pnl), `${gain(p.pnl)} $ · ${gain(p.pnl_pct)} %`)));
  }
  /* Nach einem Brokerwechsel: was beim früheren Broker noch liegt. Zählt nicht zum Depotwert des neuen Kontos. */
  winding() {
    return (this.account.auslauf || []).filter(x => x.positionen.length).map(x => h('section', 'card', this.head(`Noch bei ${x.broker}`, 'link', null, h('span', 'chip', icon(x.verkaufen ? 'verkauf' : 'stop'), x.verkaufen ? 'wird verkauft, sobald die Börse offen ist' : 'bis Stop oder Ziel')), x.positionen.map(p => this.posRow(p, true))));
  }
  /* Stop, Einstand, Kurs und Ziel auf einer Linie */
  track(p, old) {
    if (!p.stop || !p.target) return el('span', 'track'); const bought = !old && this.account.trades.find(t => t.symbol === p.symbol && t.side === 'kauf'), r = bought && this.ratioOf(bought), at = v => clamp((v - p.stop) / (p.target - p.stop) * 100, 0, 100), t = h('span', 'track'), line = h('i', 'line'), pos = (cls, v) => { const i = el('i', cls); i.style.left = at(v) + '%'; return i; };
    line.style.setProperty('--at', at(p.avg) + '%'); t.append(line, pos('entry', p.avg), pos('now ' + (p.pnl >= 0 ? 'up' : 'down'), p.price), h('small', '', h('span', '', icon('stop'), num(p.stop)), r && Object.assign(h('span', 'mid', icon('scale'), ratioText(r.value)), {title: r.wall ? `Gerechnet bis zum nächsten Widerstand bei ${money(r.wall)}` : 'Möglicher Gewinn zu möglichem Verlust'}), h('span', '', icon('goal'), num(p.target))));
    t.title = `Stop ${money(p.stop)}, Einstand ${money(p.avg)}, Kurs ${money(p.price)}, Ziel ${money(p.target)}`; return t;
  }
  watchRow(w) {
    const code = REGIME_CODE[w.regime]; return btn('row watch-row', '', () => this.go('chart', {symbol: w.symbol}), this.badge(w.symbol), h('span', 'who', el('b', '', w.name), h('small', '', w.price === null ? 'keine Kurse' : code ? [icon(code, 'reg-' + code), REGIMES[code][0]] : 'neu an der Börse')), sparkline(w.spark), h('span', 'end', el('b', '', w.price === null ? '–' : money(w.price)), w.day_pct !== null && w.day_pct !== undefined && el('small', tone(w.day_pct), `${gain(w.day_pct)} %`)));
  }

  /* ------------------------------------------------ Trades und Verlauf */
  /* Verhältnis, das zählt: früher war das Ziel pauschal, dann gilt der Weg bis zum nächsten Widerstand */
  ratioOf(t) { const wall = this.market?.walls?.[`${t.symbol}/${t.id}`]; return t.assumed && wall ? {value: wall.ratio, wall: wall.price} : t.ratio ? {value: t.ratio} : null; }
  ratioChip(r) { const {min, tolerance} = this.account.rule, c = h('span', 'chip ' + (r.value >= min ? 'ok' : r.value >= tolerance ? 'mid' : 'low'), icon('scale'), ratioText(r.value)); c.title = `Möglicher Gewinn zu möglichem Verlust${r.wall ? `, gerechnet bis zum nächsten Widerstand bei ${money(r.wall)}` : ''}. Regel: mindestens ${num(min, 0)} : 1`; return c; }
  /* Kauf aus dem Testbetrieb, nicht aus dem Repertoire */
  trialChip(x) { return x.versuch && h('span', 'chip', icon('labor'), 'Versuch'); }
  tradeRow(t, brief) {
    const id = `${t.symbol}/${t.id}`, sell = t.side === 'verkauf', r = !sell && this.ratioOf(t), when = `${qty(t.qty)} × ${money(t.price)}`, box = h('div', 'item');
    const main = btn('row trade', '', () => this.go('chart', {symbol: t.symbol, focus: t.id}), h('span', `side ${t.side}`, icon(t.side)), h('span', 'who', el('b', '', this.name(t.symbol)), el('small', '', `${sell ? 'Verkauf' : 'Kauf'} · ${brief ? dayText(t.day).slice(0, 6) : t.at_close ? 'Tagesschluss' : hm(t.t)} · ${when}`)), !brief && h('span', 'mid', this.trialChip(t), r && this.ratioChip(r)),
      h('span', 'end', sell && t.pnl !== undefined ? [el('b', tone(t.pnl), `${gain(t.pnl)} $`), h('small', '', `${gain(t.pnl_pct ?? 0)} %`, !brief && t.reached !== undefined && el('span', 'wide', `, erreicht ${ratioText(t.reached)}`))] : [el('b', '', money(t.amount)), brief && r ? h('small', '', ratioText(r.value)) : el('small', '', `Gebühr ${num(t.fees)} $`)]));
    box.append(main); if (brief) return box;
    const more = h('div', 'detail'), wall = this.market?.walls?.[id], kv = (ico, k, val) => h('div', 'kv', icon(ico), el('span', '', k), el('b', '', val)); more.hidden = !this.opened.has(id);
    more.append(el('p', '', t.reason), h('div', 'kvs', t.stop && kv('stop', 'Stop', `${money(t.stop)} (${gain((t.stop / t.price - 1) * 100, 1)} %)`), t.target && kv('goal', 'Ziel', `${money(t.target)} (${gain((t.target / t.price - 1) * 100, 1)} %)`), t.ratio && kv('scale', t.assumed ? 'Pauschal gerechnet' : 'Gewinn zu Verlust', ratioText(t.ratio)), wall && kv('chart', `Bis zum Widerstand bei ${num(wall.price)}`, ratioText(wall.ratio)), t.reached !== undefined && kv('trophy', 'Erreicht', ratioText(t.reached)), kv('coins', 'Gebühr', money(t.fees))));
    const open = btn('chev', 'Begründung, Stop und Ziel', () => { more.hidden = !more.hidden; open.setAttribute('aria-expanded', !more.hidden); more.hidden ? this.opened.delete(id) : this.opened.add(id); }, icon('down')); open.setAttribute('aria-expanded', !more.hidden); box.classList.add('open-able'); box.append(open, more); return box;
  }
  history(v) {
    const a = this.account, tabs = [['trades', 'Trades', 'trades'], ['nachricht', 'Nachrichten', 'news'], ['labor', 'Labor', 'labor'], ...(a.feed.some(f => f.kind === 'ki') ? [['ki', 'KI', 'spark']] : [])], s = a.stats, stat = (ico, k, val, cls) => h('div', 'fact', h('small', '', icon(ico), k), el('b', cls || '', val));
    const seg = h('div', 'segs big', tabs.map(([id, name, ico]) => { const b = btn('', '', () => { this.tab = id; this.history(v); }, icon(ico), name); b.setAttribute('aria-pressed', this.tab === id); return b; })), days = new Map(), put = (t, node) => { const d = viennaDay(t); (days.get(d) ?? days.set(d, []).get(d)).push(node); };
    if (this.tab === 'trades') a.trades.forEach(t => put(t.at_close ? Date.parse(t.day + 'T12:00:00Z') / 1000 : t.t, this.tradeRow(t))); else a.feed.filter(f => ({labor: ['labor', 'widerlegung'], ki: ['ki']}[this.tab] || ['nachricht']).includes(f.kind)).forEach(f => put(f.t, this.feedRow(f)));
    const top = this.tab === 'trades' && s.closed > 0 && h('div', 'facts', stat('coins', 'Realisiert', `${gain(s.realized)} $`, tone(s.realized)), stat('trophy', 'Gewinner', `${s.wins} von ${s.closed}`), s.avg_reached !== null && stat('scale', 'Im Schnitt erreicht', ratioText(s.avg_reached)), stat('wallet', 'Gebühren', money(s.fees)));
    fill(v, seg, ...(top ? [top] : []), ...(days.size ? [...days].map(([d, rows]) => h('section', 'card', el('h3', 'day', dayHead(d)), rows)) : [el('p', 'quiet', 'Hier ist noch nichts passiert.')]));
  }
  /* Alles, was der Bot verschickt hat. t kommt vom Klick auf eine Mitteilung am Mac und führt genau dorthin. */
  notices(v, fresh) {
    const {liste, regel} = this.account.mitteilungen, want = +this.route.t || 0, hit = want && liste.find(n => Math.abs(n.t - want) < 5), days = new Map(); liste.forEach(n => { const d = viennaDay(n.t); (days.get(d) ?? days.set(d, []).get(d)).push(n); });
    if (liste.length) { store.set('gelesen', liste[0].t); this.unread(); }
    if (want && !hit && fresh) this.loadAccount(true); // gerade erst verschickt
    fill(v, want > 0 && !hit && Date.now() / 1000 - want < 900 && el('p', 'quiet', 'Diese Mitteilung ist noch nicht eingetragen. Sie steht hier, sobald der Bot seinen Lauf beendet hat.'),
      ...[...days].map(([d, list]) => h('section', 'card', el('h3', 'day', dayHead(d)), list.map(n => this.noticeRow(n, n === hit)))),
      h('section', 'card about', this.head(liste.length ? 'Wann sich der Bot meldet' : 'Noch keine Mitteilung', 'bell'), el('p', 'quiet', regel), el('p', 'quiet', 'Jede Mitteilung bleibt hier stehen. Was hier fehlt, kam nicht von diesem Bot.')));
    if (hit && fresh) v.querySelector('.notice.hit').scrollIntoView({block: 'center'});
  }
  noticeRow(n, hit) {
    const look = {gewinn: ['trophy', 'pos'], verlust: ['drop', 'neg'], broker: ['link', '']}[n.art] || ['bell', ''];
    return h('div', `notice${hit ? ' hit' : ''}`, h('span', `side ${look[1]}`, icon(look[0])), h('div', 'who', h('div', 'notice-head', el('b', '', n.titel), el('small', 'time', [hm(n.t), n.wohin].filter(Boolean).join(' · '))), el('p', '', n.text),
      n.wert !== null && h('div', 'notice-value', icon('layers'), el('span', '', 'Depotwert damals'), el('b', '', money(n.wert)), n.rendite_pct !== null && el('b', tone(n.rendite_pct), `${gain(n.rendite_pct)} %`))));
  }
  feedRow(f) {
    const id = `${f.kind}${f.t}${f.symbol}`, box = h('details', 'item feed'), ico = {nachricht: 'news', widerlegung: 'warn', labor: 'labor', ki: 'spark'}[f.kind], code = REGIME_CODE[f.regime]; box.open = this.opened.has(id); box.ontoggle = () => box.open ? this.opened.add(id) : this.opened.delete(id);
    box.append(h('summary', 'row', h('span', 'side' + (f.acted ? ' on' : ''), icon(ico)), h('span', 'who', h('b', '', f.symbol ? this.name(f.symbol) : f.kind === 'ki' ? 'KI' : 'Bot'), h('small', '', f.title, code && [' · ', REGIMES[code][0]])), el('span', 'mid line', f.source || f.text), el('small', 'time', hm(f.t))), h('div', 'detail', f.source && el('p', 'src', f.source), f.text && el('p', '', f.text), h('div', 'acts', f.code && el('code', '', f.code), f.by && el('small', '', f.by), f.symbol && this.bySymbol?.[f.symbol] && btn('ghost', '', () => this.go('chart', {symbol: f.symbol}), icon('chart'), 'Chart')))); return box;
  }

  /* ------------------------------------------------ Plan */
  nearest() { // je Aktie der nächste Auslöser, der dem Kurs am nächsten ist
    const out = []; for (const [symbol, rows] of Object.entries(this.plans || {})) { const list = rows.filter(p => p.trigger_price).sort((p, q) => !!p.blocked - !!q.blocked || Math.abs(p.distance_pct) - Math.abs(q.distance_pct)); if (list.length) out.push({symbol, p: list[0], rows}); }
    return out.sort((x, y) => !!x.p.blocked - !!y.p.blocked || Math.abs(x.p.distance_pct) - Math.abs(y.p.distance_pct));
  }
  inside(p, price) { return !!p.until_price && (price - p.trigger_price) * (price - p.until_price) <= 0; }
  triggerText(p, price) { return this.inside(p, price) ? 'Kurs liegt in der Zone' : `${p.direction === 'unter' ? 'unter' : 'ab'} ${money(p.trigger_price)}`; }
  triggerRow({symbol, p}) {
    const side = p.action === 'kaufen' ? 'kauf' : 'verkauf', price = this.bySymbol?.[symbol]?.price ?? p.trigger_price; return btn('row trade', '', () => this.go('chart', {symbol}), h('span', `side ${side}`, icon(p.source === 'order' ? p.direction === 'unter' ? 'stop' : 'goal' : side)), h('span', 'who', el('b', '', this.name(symbol)), el('small', '', `${side === 'kauf' ? 'Kauf' : 'Verkauf'} ${this.triggerText(p, price)}`)), h('span', 'end', el('b', '', `${gain(p.distance_pct, 1)} %`), el('small', '', 'vom Kurs')));
  }
  /* ------------------------------------------------ Strategie: Plan, Strategien, Gelerntes */
  strategy(v, fresh) {
    const parts = [['plan', 'Plan', 'plan'], ['strategien', 'Strategien', 'layers'], ['gelernt', 'Gelernt', 'bulb']], part = this.source.strategies && parts.some(([id]) => id === this.route.part) ? this.route.part : 'plan';
    const seg = this.source.strategies && h('div', 'segs big', parts.map(([id, name, ico]) => { const b = btn('', '', () => this.go('plan', {part: id === 'plan' ? undefined : id}), icon(ico), name); b.setAttribute('aria-pressed', id === part); return b; }));
    if (part !== 'plan' && fresh) this.loadStrategies(); if (part === 'plan') return this.plan(v, seg);
    if (!this.lab) { fill(v, seg, el('p', 'quiet', this.labError || 'Strategien werden geladen …')); return; }
    fill(v, seg, ...(part === 'gelernt' ? this.learned(this.lab) : this.strategies(this.lab)));
  }
  async loadStrategies() {
    try { const d = await this.source.strategies(), sig = JSON.stringify(d); this.labError = ''; if (sig === this.labSig) return; this.labSig = sig; this.lab = d; } catch (e) { this.labError = e.message; }
    if (this.route.area === 'plan' && this.route.part) this.render();
  }
  fact(ico, k, val, cls, more) { return h('div', 'fact', h('small', '', icon(ico), k), el('b', cls || '', val), more && el('span', '', more)); }
  regimeOf(symbol) { return this.bySymbol?.[symbol]?.regime; }
  strategies(d) {
    const day = t => clock(t, {day: '2-digit', month: '2-digit'}), use = d.aktiv.filter(s => s.stand !== 'pausiert'), now = use.filter(s => this.regimeOf(s.symbol) === s.marktlage), known = !!this.market?.watch.some(w => w.regime), idle = use.filter(s => !now.includes(s));
    const trials = d.testbetrieb.filter(t => t.stand !== 'verworfen'), why = d.gelernt.find(g => g.id === 'ueberblick'), none = Object.keys(d.ohne).filter(s => d.ohne[s].includes(this.regimeOf(s))), card = (name, ico, rows, note, unit) => rows.length > 0 && h('section', 'card', this.head(name, ico, null, unit && el('small', '', 'Test nach Gebühren')), note && el('p', 'quiet', note), rows);
    return [
      h('div', 'facts', this.fact('layers', 'Im Einsatz', num(use.length, 0), '', known && use.length ? `${now.length} passen zur heutigen Marktlage` : ''), trials.length > 0 && this.fact('labor', 'Versuche', num(trials.length, 0), '', `${num(trials.reduce((n, t) => n + t.kaeufe, 0), 0)} Käufe im Paper-Trading`), this.fact('eye', 'Wird geprüft', num(d.pruefung.length, 0), '', d.zuletzt ? `zuletzt getestet ${day(d.zuletzt)} ${hm(d.zuletzt)}` : ''), this.fact('trash', 'Verworfen', num(d.verworfen.length, 0), '', d.seit ? `seit ${day(d.seit)}` : ''), d.ideen.geprueft > 0 && this.fact('spark', 'Ideen der KI', `${num(d.ideen.uebernommen, 0)} von ${num(d.ideen.geprueft, 0)}`, '', 'haben den Test bestanden')),
      this.trialsCard(trials), !use.length && !trials.length && (d.aktiv.length > 0 || d.verworfen.length > 0) && this.idleCard(d),
      ...(known ? [card('Passt zur heutigen Marktlage', 'check', now.map(s => this.stratRow(s)), '', true), card('Wartet auf eine andere Marktlage', 'clock', idle.map(s => this.stratRow(s)), '', true)] : [card('Im Einsatz', 'layers', use.map(s => this.stratRow(s)), '', true)]),
      card('Pausiert', 'lock', d.aktiv.filter(s => s.stand === 'pausiert').map(s => this.stratRow(s)), 'Über viele Aktien nachgerechnet waren sie schlechter als der Markt. Der Bot beobachtet sie weiter, kauft damit aber nicht.', true),
      none.length > 0 && use.length > 0 && !trials.length && h('section', 'card', this.head('Heute ohne Strategie', 'eye'), el('p', 'quiet', `Für die heutige Marktlage besteht hier nichts den Test. Der Bot kauft diese Aktien nicht.${why ? ` ${why.text}` : ''}`), h('div', 'chips', none.map(s => btn('pill', this.name(s), () => this.go('chart', {symbol: s}), s)))),
      card('Wird geprüft', 'eye', d.pruefung.map(p => this.testRow(p)), 'Das Labor testet diese Aktien und Ideen nach dem nächsten Tagesabschluss neu.'),
      this.trialsGone(d.testbetrieb.filter(t => t.stand === 'verworfen')), this.goneCard(d.verworfen), !d.testbetrieb.length && !d.aktiv.length && !d.verworfen.length && el('p', 'quiet', 'Das Labor hat noch keine Strategie getestet.')].filter(Boolean);
  }
  /* Warum der Bot gerade nichts kauft: Er handelt nur, was sich im Test bewährt */
  idleCard(d) {
    const why = d.gelernt.find(g => g.id === 'ueberblick'), own = d.eigene_regeln.map(s => this.name(s));
    return h('section', 'card', this.head('Keine Strategie im Einsatz', 'lock'), el('p', 'say', `Zurzeit ist keine Strategie bewährt. Nach dem nächsten Tagesabschluss probiert der Bot im Paper-Trading verschiedene Versuche aus.${own.length ? ` Ausnahme: Für ${own.join(', ')} gilt die eigene Regel für Börsenneulinge.` : ''}`), why && h('p', 'quiet', `${why.text} (${why.beleg})`), h('div', 'acts', btn('ghost', '', () => this.go('plan', {part: 'gelernt'}), icon('bulb'), 'Was er gelernt hat'), this.develop()));
  }
  /* Testbetrieb: Solange nichts bewährt ist, probiert der Bot mit Spielgeld aus, je Marktlage etwas anderes. Die Lagen von heute stehen oben. */
  trialsCard(list) {
    const today = r => this.market?.watch.filter(w => w.regime === r).length || 0, proven = list.some(t => t.stand === 'bewaehrt');
    const groups = [...Object.keys(REGIME_CODE), null].map(r => [r, list.filter(t => t.marktlage === r)]).filter(([, rows]) => rows.length).sort((a, b) => today(b[0]) - today(a[0]));
    return list.length > 0 && h('section', 'card', this.head('Laufende Versuche', 'labor', null, el('small', '', 'je Trade, verglichen mit dem Markt')), el('p', 'quiet', `${proven ? '' : 'Noch ist keine Strategie bewiesen. '}Der Bot kauft im Paper-Trading reihum nach diesen Versuchen und ersetzt die schwachen. Ein gutes Ergebnis aus wenigen Trades beweist noch nichts.`),
      groups.map(([r, rows]) => h('div', 'group', h('div', 'grouphead', r ? this.regimeText(r) : 'Alle Marktlagen', el('small', '', [`${num(rows.length, 0)} ${rows.length === 1 ? 'Versuch' : 'Versuche'}`, today(r) > 0 && `heute ${today(r)} ${today(r) === 1 ? 'Aktie' : 'Aktien'}`].filter(Boolean).join(' · '))), this.short(`trials/${r}`, rows, t => this.trialRow(t), 5))), h('div', 'acts', this.develop()));
  }
  trialRow(t) {
    const pct = v => `${gain(v, 2)} %`, kv = (ico, k, val, cls) => h('div', 'kv', icon(ico), el('span', '', k), el('b', cls || '', val)), done = t.trades > 0 && t.vorsprung_pct !== null, gone = t.stand === 'verworfen', sure = t.trades >= 10;
    return this.foldRow(`trial/${t.id}`, 'strat plain', [h('span', 'side', icon(gone ? 'close' : t.ki ? 'spark' : 'labor')), h('span', 'who', el('b', '', t.titel), h('small', '', gone && t.marktlage && [this.regimeText(t.marktlage), ' · '].flat(), [t.herkunft, t.variante].filter(Boolean).join(' · '))), h('span', 'mid', t.stand === 'bewaehrt' && h('span', 'chip ok', icon('check'), 'Bewährt'), t.kaeufe > 0 && h('span', 'chip', icon('wallet'), `${num(t.kaeufe, 0)} gekauft`), t.stand === 'wartet' ? el('span', 'chip', 'Startet bald') : t.trades > 0 && el('span', 'chip', `${num(t.trades, 0)} ${t.trades === 1 ? 'Trade' : 'Trades'}`)), h('span', 'end', el('b', done && sure ? tone(t.vorsprung_pct) : '', done ? pct(t.vorsprung_pct) : '–'), el('small', '', done ? `Ergebnis ${pct(t.netto_pct)}` : 'noch kein Trade'))],
      t.stand === 'wartet' && el('p', '', 'Startet nach dem nächsten Tagesabschluss.'), t.grund && h('p', '', el('b', '', 'Verworfen: '), t.grund), t.warum && h('p', '', el('b', '', 'Idee: '), t.warum), t.kaufen && h('p', '', el('b', '', 'Kauft: '), t.kaufen), h('p', '', el('b', '', 'Verkauft: '), t.verkaufen), t.genau && h('p', 'exact', el('b', '', 'Genaue Regel: '), t.genau, t.wieder && `. Neues Kaufsignal erst nach: ${t.wieder}`), t.aus && h('p', 'exact', el('b', '', 'Abgewandelt aus: '), t.aus),
      done && !sure && h('p', 'doubt', icon('warn'), `Erst ${num(t.trades, 0)} ${t.trades === 1 ? 'Trade' : 'Trades'}. Das kann Zufall sein.`), h('div', 'kvs', kv('eye', 'Ohne Kauf mitgerechnet', `${num(t.trades, 0)} Trades${t.laufend ? `, ${num(t.laufend, 0)} laufen` : ''}`), kv('wallet', 'Käufe im Paper-Depot', num(t.kaeufe, 0)), done && kv('coins', 'Nach Gebühren je Trade', pct(t.netto_pct), tone(t.netto_pct)), done && kv('scale', 'Je Trade, verglichen mit dem Markt', versus(t.vorsprung_pct), tone(t.vorsprung_pct)), t.seit && kv('history', 'Seit', clock(t.seit, {day: '2-digit', month: '2-digit', year: '2-digit'}))));
  }
  trialsGone(list) { return list.length > 0 && h('section', 'card', this.head('Verworfene Versuche', 'trash', null, el('small', '', 'je Trade, verglichen mit dem Markt')), this.short('trials/gone', list, t => this.trialRow(t), 5)); }
  /* Auftrag an die KI: selbst eine Strategie suchen und prüfen */
  develop() {
    return this.source.chat && btn('ghost', '', async () => { this.go('chat'); await this.talk.load(); const job = this.talk.state?.verbunden && this.talk.state.befehle.find(b => b.id === 'forschen'); if (!job) return; if (this.talk.busy) this.toast({ok: false, text: 'Die KI arbeitet gerade.', hinweis: 'Warte, bis sie fertig ist.'}); else this.talk.say(job.id, job.name); }, icon('spark'), 'Strategie entwickeln');
  }
  /* Lange Listen beginnen kurz */
  short(id, list, row, start = 8) { const all = this.opened.has(id); return [(all ? list : list.slice(0, start)).flatMap(row), list.length > start && btn('ghost rest', '', () => { all ? this.opened.delete(id) : this.opened.add(id); this.render(); }, icon(all ? 'up' : 'down'), all ? 'Weniger zeigen' : `Alle ${list.length} zeigen`)]; }
  /* Aufklappbare Zeile. Was offen ist, bleibt beim Neuzeichnen offen. */
  foldRow(id, cls, summary, ...detail) { const box = h('details', 'item feed ' + cls, h('summary', 'row', ...summary), h('div', 'detail', ...detail)); box.open = this.opened.has(id); box.ontoggle = () => box.open ? this.opened.add(id) : this.opened.delete(id); return box; }
  regimeText(code) { const c = REGIME_CODE[code]; return c ? [icon(c, 'reg-' + c), REGIMES[c][0]] : [code]; }
  toChart(symbol) { return symbol && this.bySymbol?.[symbol] && btn('ghost', '', () => this.go('chart', {symbol}), icon('chart'), 'Chart'); }
  stratRow(s) {
    const t = s.test, pct = (v, d = 1) => `${gain(v, d)} %`, kv = (ico, k, val, cls) => h('div', 'kv', icon(ico), el('span', '', k), el('b', cls || '', val)), w = s.beobachtet;
    const state = s.stand === 'bewaehrt' && h('span', 'chip ok', icon('check'), s.stand_text), doubt = s.zweifel && Object.assign(h('span', 'chip', icon('warn'), `${num(t.trades, 0)} Trades`), {title: s.zweifel}), paper = s.paper && Object.assign(h('span', 'chip ' + (s.paper.netto >= 0 ? 'ok' : 'low'), icon('trades'), `${gain(s.paper.netto)} $`), {title: `Bisher gehandelt: ${s.paper.trades}`});
    return this.foldRow(`strat/${s.symbol}/${s.marktlage}`, 'strat', [this.badge(s.symbol), h('span', 'who', el('b', '', this.name(s.symbol)), h('small', '', this.regimeText(s.marktlage), ` · ${s.art}`)), h('span', 'mid', state, paper, doubt), h('span', 'end', el('b', tone(t.netto_pct), pct(t.netto_pct)), el('small', '', `Halten ${pct(t.halten_pct)}`))],
      h('p', '', el('b', '', 'Kauft: '), s.kaufen), h('p', '', el('b', '', 'Verkauft: '), s.verkaufen), s.genau && h('p', 'exact', el('b', '', 'Genaue Regel: '), s.genau), h('p', '', el('b', '', 'Gilt als widerlegt: '), s.widerlegt_wenn), s.pausiert_weil && h('p', '', el('b', '', 'Pausiert: '), s.pausiert_weil), s.zweifel && h('p', 'doubt', icon('warn'), s.zweifel),
      h('div', 'kvs', kv('labor', 'Test nach Gebühren', pct(t.netto_pct), tone(t.netto_pct)), kv('scale', 'Einfach halten, in dieser Marktlage', pct(t.halten_pct), tone(t.halten_pct)), kv('chart', 'Einfach halten, durchgehend', pct(t.durchgehend_pct), tone(t.durchgehend_pct)), kv('trophy', 'Gewinner im Test', `${num(t.treffer_pct, 0)} % von ${num(t.trades, 0)}`), kv('drop', 'Größter Rückgang', `${num(-t.rueckgang_pct, 1)} %`), s.frueher.von > 0 && kv('history', 'Frühere Zeiträume im Plus', `${s.frueher.plus} von ${s.frueher.von}`),
        kv('trades', 'Im Paper-Trading', s.paper ? `${gain(s.paper.netto)} $ in ${s.paper.trades} ${s.paper.trades === 1 ? 'Trade' : 'Trades'}` : 'noch kein Trade', s.paper ? tone(s.paper.netto) : ''), w && kv('eye', 'Ohne Kauf mitgerechnet', w.trades ? `${num(w.trades, 0)} Trades, je ${pct(w.netto_pct, 2)}` : 'noch kein Trade', w.trades ? tone(w.netto_pct) : ''), w?.trades > 0 && kv('a', 'Je Trade, verglichen mit dem Markt', versus(w.vorsprung_pct), tone(w.vorsprung_pct)), kv('clock', 'Ausgewählt am', s.seit ? dayText(viennaDay(s.seit)) : 'unbekannt')),
      h('div', 'acts', el('code', '', s.kennung), el('small', '', s.von), el('small', '', s.stand_text), this.toChart(s.symbol)));
  }
  testRow(p) {
    return this.foldRow(`test/${p.was}/${p.symbol || p.titel}/${p.seit}`, '', [h('span', 'side', icon(p.was === 'idee' ? 'spark' : 'labor')), h('span', 'who', el('b', '', p.symbol ? this.name(p.symbol) : p.titel), el('small', '', p.was === 'idee' ? 'Idee aus dem Gespräch' : p.strategien ? `${p.strategien} ${p.strategien === 1 ? 'Strategie' : 'Strategien'} im Einsatz` : 'ohne Strategie')), el('span', 'mid line', p.grund), el('small', 'time', p.seit ? clock(p.seit, {day: '2-digit', month: '2-digit'}) : 'jetzt')], el('p', '', p.grund), (p.versuche > 1 || p.glueck) && h('div', 'kvs', this.figure('Könnte es bloß Glück sein?', p.glueck?.[0] ?? '–', [p.glueck?.[1], p.versuche > 1 && `Die KI hat bisher ${num(p.versuche, 0)} Vermutungen und Varianten gerechnet. Je mehr sie probiert, desto leichter ist ein Glückstreffer dabei.`].filter(Boolean).join(' '))), h('div', 'acts', this.toChart(p.symbol)));
  }
  /* Kennzahl. Was man ohne Vorwissen nicht deuten kann, bringt seine Erklärung mit. */
  figure(name, value, why) { return h('div', why ? 'kv why' : 'kv', icon(why ? 'eye' : 'labor'), el('span', '', name), el('b', '', value), why && el('p', '', why)); }
  goneCard(list) {
    return list.length > 0 && h('section', 'card', this.head('Verworfen', 'trash'), this.short('gone', list, g => this.foldRow(`gone/${g.t}/${g.symbol}/${g.marktlage}`, '', [h('span', 'side', icon(g.ersetzt ? 'trades' : 'close')), h('span', 'who', el('b', '', this.name(g.symbol)), h('small', '', this.regimeText(g.marktlage), ` · ${g.art}`)), el('span', 'mid line', g.grund), el('small', 'time', clock(g.t, {day: '2-digit', month: '2-digit'}))],
      el('p', '', `${g.grund}.${g.ersetzt ? ` Jetzt: ${g.ersetzt.art}.` : ''}${g.tage !== null ? ` War ${num(g.tage, g.tage < 10 ? 1 : 0)} Tage im Einsatz.` : ''}`), g.kaufen && h('p', '', el('b', '', 'Kaufte: '), g.kaufen), g.genau && h('p', 'exact', el('b', '', 'Genaue Regel: '), g.genau), h('div', 'acts', el('code', '', g.kennung), g.ersetzt && [icon('next'), el('code', '', g.ersetzt.kennung)], this.toChart(g.symbol)))));
  }
  learned(d) {
    const s = this.account.stats, main = d.gelernt.find(g => g.id === 'ueberblick'), rest = d.gelernt.filter(g => g !== main);
    return [s.closed > 0 && h('div', 'facts', this.fact('trades', 'Abgeschlossen', `${num(s.closed, 0)} ${s.closed === 1 ? 'Trade' : 'Trades'}`), this.fact('trophy', 'Gewinner', `${s.wins} von ${s.closed}`), this.fact('coins', 'Realisiert', `${gain(s.realized)} $`, tone(s.realized)), this.fact('wallet', 'Gebühren', money(s.fees))),
      main && h('section', 'card', this.head('Das Wichtigste', 'bulb'), el('p', 'say', main.text), h('p', 'quiet', main.beleg, main.folge && ` · ${main.folge}`)), this.triesCard(d.versuche),
      this.lessonCard('Daraus geändert', 'check', rest.filter(g => g.folge)), this.lessonCard('Beobachtet', 'eye', rest.filter(g => !g.folge), 'Daraus hat der Bot bisher nichts geändert.'), !d.gelernt.length && !d.versuche?.gruppen.length && h('div', 'empty', icon('bulb'), el('p', '', `Aus ${s.closed ? `erst ${num(s.closed, 0)} abgeschlossenen ${s.closed === 1 ? 'Trade' : 'Trades'}` : 'den bisherigen Tests'} lässt sich noch nichts ablesen. Sobald es genug Fälle gibt, steht hier, was der Bot daraus gelernt und geändert hat.`))].filter(Boolean);
  }
  /* Versuchsbuch der KI: Vermutung, Fazit und Lehre, geordnet nach dem, was der Bot damit macht. Die Zahlen stehen hinter einem Klick. */
  triesCard(b) {
    if (!b) return null; const start = this.develop(); if (!b.gruppen.length) return start && h('section', 'card', this.head('Forschung der KI', 'spark'), el('p', 'quiet', 'Die KI hat noch nichts selbst erforscht. Auf deinen Auftrag stellt sie eine Vermutung auf und misst sie an alten Kursen nach.'), h('div', 'acts', start));
    return h('section', 'card', this.head('Forschung der KI', 'spark'), el('p', 'say', b.fazit), b.gruppen.map(g => h('div', 'group', h('div', 'grouphead', g.name, el('small', '', `${num(g.zeilen.length, 0)} · ${g.folge}`)), this.short(`tries/${g.stand}`, g.zeilen, v => this.tryRow(v), g.stand === 'durchgefallen' ? 4 : 8))), start && h('div', 'acts', start));
  }
  tryRow(v) {
    const [mark, ico, cls] = {probiert: ['Probiert er aus', 'labor', 'ok'], offen: ['Idee noch offen', 'clock', 'mid']}[v.stand] || ['Idee funktioniert nicht', 'close', 'low'], id = `try/${v.id}`, line = (name, text, i) => text && h('p', '', icon(i), h('span', '', el('b', '', `${name}: `), text));
    const box = h('details', 'item lesson-fold', h('summary', 'lesson', h('span', 'side ' + cls, icon(ico)), h('div', 'who', h('b', '', v.vermutung && el('span', 'told', 'Gelernt: '), v.titel), line('Fazit', v.fazit, 'scale'), !v.vermutung && line('Gelernt', v.lehre, 'bulb'), line('Verwendet', v.einsatz, 'labor')), h('div', 'end', h('span', 'chip ' + cls, mark), el('small', '', clock(v.t, {day: '2-digit', month: '2-digit'})))),
      h('div', 'detail', v.vermutung && h('p', '', el('b', '', 'Vermutung: '), v.vermutung), h('p', '', el('b', '', 'Geprüft: '), v.was), v.marktlage && h('p', '', this.regimeText(v.marktlage)), h('p', '', el('b', '', 'Urteil der KI: '), v.urteil), v.vermutung && v.lehre && h('p', '', el('b', '', 'Lehre für ihre nächsten Ideen: '), v.lehre), h('div', 'kvs', v.zahlen.map(z => this.figure(...z))))); box.open = this.opened.has(id); box.ontoggle = () => box.open ? this.opened.add(id) : this.opened.delete(id); return box;
  }
  /* Gleiche Folgen stehen einmal über ihren Zeilen */
  lessonCard(name, ico, list, note) {
    const same = f => list.filter(g => g.folge === f), rows = [...new Set(list.map(g => g.folge))].flatMap(same), shared = g => !!g.folge && same(g.folge).length > 1; let last;
    return list.length > 0 && h('section', 'card', this.head(name, ico), note && el('p', 'quiet', note), this.short(name, rows, g => { const top = shared(g) && g.folge !== last && el('p', 'quiet', g.folge); last = g.folge; return [top, this.lessonRow(g, shared(g))]; }));
  }
  lessonRow(g, shared) {
    const [say, cls] = g.einsatz ? [g.einsatz, {'Verwendet er': ' ok', 'Verwendet er nicht mehr': ' low'}[g.einsatz] || ' mid'] : {belegt: ['Belegt', ' ok'], hinweis: ['Hinweis', ' mid']}[g.sicher] || ['Zu wenig Daten', ''], ico = {trade: 'trades', test: 'labor', verpasst: 'eye', gebuehren: 'coins', daten: 'news'}[g.art] || 'bulb', t = Date.parse(g.zeit) / 1000;
    return h('div', 'lesson', h('span', 'side', icon(ico)), h('div', 'who', el('b', '', g.text), g.beleg && el('small', '', g.varianten > 1 ? `${g.beleg}. Gilt für ${num(g.varianten, 0)} Varianten` : g.beleg), g.folge && !shared && h('p', '', icon('next'), el('span', '', g.folge)), g.symbole?.length > 0 && h('div', 'chips', g.symbole.map(s => btn('pill', this.name(s), () => this.go('chart', {symbol: s}), s)))), h('div', 'end', h('span', 'chip' + cls, say), el('small', '', [t && clock(t, {day: '2-digit', month: '2-digit'}), g.von === 'Sprachmodell' && 'KI'].filter(Boolean).join(' · '))));
  }

  plan(v, seg) {
    const a = this.account, chip = h('div', 'nextcheck', icon('clock'), el('span', '', 'Nächste Prüfung'), el('b', '', a.next_check)); if (!this.plans) { fill(v, seg, chip, el('p', 'quiet', 'Der Bot rechnet durch, ab welchen Kursen er handeln würde …')); return; }
    const near = this.nearest(), rest = Object.keys(this.plans).filter(s => !near.some(n => n.symbol === s)), held = new Set(a.positions.map(p => p.symbol)), groups = [['Gehalten', 'portfolio', near.filter(n => held.has(n.symbol))], ['Kauf möglich', 'kauf', near.filter(n => !held.has(n.symbol) && !n.p.blocked)], ['Gesperrt', 'lock', near.filter(n => !held.has(n.symbol) && n.p.blocked)]];
    fill(v, seg, chip, ...groups.filter(([, , l]) => l.length).map(([name, ico, list]) => h('section', 'card', this.head(name, ico), list.map(x => this.planRow(x)))), ...(rest.length ? [h('section', 'card', this.head('Kein Auslöser in Reichweite', 'eye'), h('div', 'chips', rest.map(s => btn('pill', this.name(s), () => this.go('chart', {symbol: s}), s))))] : []));
  }
  planRow({symbol, p, rows}) {
    const id = 'plan/' + symbol, price = this.bySymbol?.[symbol]?.price ?? p.trigger_price / (1 + p.distance_pct / 100), side = p.action === 'kaufen' ? 'kauf' : 'verkauf', box = h('div', 'item open-able');
    const main = btn('row plan-row', '', () => this.go('chart', {symbol}), this.badge(symbol), h('span', 'who', el('b', '', this.name(symbol)), el('small', '', money(price))), this.ladder(rows, price), h('span', 'end', h('b', p.blocked ? 'shut' : side, p.blocked && icon('lock'), `${side === 'kauf' ? 'Kauf' : 'Verkauf'} ${!this.inside(p, price) ? num(p.trigger_price) : p.blocked ? 'gesperrt' : 'jetzt'}`), h('small', '', this.inside(p, price) ? 'Kurs in der Zone' : `${gain(p.distance_pct, 1)} %`, p.ratio && ` · ${ratioText(p.ratio)}`)));
    const more = h('div', 'detail', rows.map(q => h('p', '', el('b', '', q.trigger_price ? `${q.source === 'order' ? q.direction === 'unter' ? 'Stop-Order' : 'Take-Profit' : q.action === 'kaufen' ? 'Kauf' : 'Verkauf'} ${this.triggerText(q, price)}. ` : 'Jetzt: '), q.reason, q.blocked ? ` Gesperrt: ${q.blocked}` : ''))); more.hidden = !this.opened.has(id);
    const open = btn('chev', 'Begründung', () => { more.hidden = !more.hidden; open.setAttribute('aria-expanded', !more.hidden); more.hidden ? this.opened.delete(id) : this.opened.add(id); }, icon('down')); open.setAttribute('aria-expanded', !more.hidden); box.append(main, open, more); return box;
  }
  /* Auslöser rund um den Kurs, Mitte = Kurs, Rand = 10 % */
  ladder(rows, price) {
    const l = h('span', 'ladder', h('i', 'line'), h('i', 'mid')), reach = 10; for (const p of rows.filter(q => q.trigger_price)) {
      const d = (p.trigger_price / price - 1) * 100, far = Math.abs(d) > reach, m = h('i', `mark ${p.action === 'kaufen' ? 'kauf' : 'verkauf'}${p.blocked ? ' blocked' : ''}`, p.source === 'order' ? icon(p.direction === 'unter' ? 'stop' : 'goal') : icon(p.action === 'kaufen' ? 'kauf' : 'verkauf')); m.style.left = 50 + clamp(d, -reach, reach) / reach * 47 + '%'; if (far) m.classList.add('far');
      m.title = `${p.action === 'kaufen' ? 'Kauf' : 'Verkauf'} ${this.triggerText(p, price)} (${gain(d, 1)} %)${p.blocked ? ', gesperrt' : ''}`; l.append(m); } return l;
  }

  /* ------------------------------------------------ Chart */
  chartView(v, fresh) {
    const all = this.source.symbols(this) || [], symbol = all.includes(this.route.symbol) ? this.route.symbol : all[0]; if (!symbol) { fill(v, el('p', 'quiet', this.market ? 'Für keine Aktie gibt es Kurse.' : 'Kurse werden geladen …')); return; }
    this.route.symbol = symbol;
    if (!this.chart) { this.side = h('aside', 'list'); this.side.setAttribute('aria-label', 'Aktien'); this.titleBar = h('div', 'asset-head'); const holder = h('div', 'trb'); fill(v, this.side, h('div', 'stage', this.titleBar, holder)); this.chart = TRBChart.mount(holder, this.source.chart, {ask: this.source.chat ? s => this.go('chat', {symbol: s}) : null}); }
    if (fresh || this.chart.info?.symbol !== symbol) { if (this.chart.info?.symbol !== symbol || !this.chart.frame) this.chart.load(symbol, this.route.focus); else if (this.route.focus) this.chart.show('1d', this.route.focus); else this.chart.paint(); store.set('symbol', symbol); }
    const w = this.bySymbol?.[symbol], p = this.account.positions.find(q => q.symbol === symbol), price = w?.price ?? p?.price, code = REGIME_CODE[w?.regime];
    fill(this.titleBar, btn('round', 'Zurück', () => this.back(), icon('back')), h('div', 'who', el('h1', '', this.name(symbol)), h('small', '', symbol, code && [icon(code, 'reg-' + code), REGIMES[code][0]])), h('div', 'end', el('b', '', price ? money(price) : '–'), w?.day_pct !== null && w?.day_pct !== undefined && el('small', tone(w.day_pct), `${gain(w.day_pct)} %`)),
      p && btn('own', 'Im Portfolio ansehen', () => this.go('portfolio'), icon('portfolio'), h('span', '', el('b', tone(p.pnl), `${gain(p.pnl)} $`), el('small', '', `${qty(p.qty)} Stück`))));
    const strip = all.map(s => { const x = this.bySymbol?.[s], b = btn('row watch-row', '', () => this.go('chart', {symbol: s}), this.badge(s), h('span', 'who', el('b', '', this.name(s)), this.account.positions.some(q => q.symbol === s) ? h('small', '', tag('Im Portfolio', 'portfolio'), s) : el('small', '', s)), sparkline(x?.spark), h('span', 'end', el('b', '', x?.price ? num(x.price) : '–'), x?.day_pct !== null && x?.day_pct !== undefined && el('small', tone(x.day_pct), `${gain(x.day_pct)} %`))); if (s === symbol) b.setAttribute('aria-current', 'true'); return b; });
    const at = this.side.scrollLeft; fill(this.side, ...strip); this.side.scrollLeft = at; if (fresh) { const b = this.side.querySelector('[aria-current]'); if (b) this.side.scrollLeft = b.offsetLeft - 60; }
  }

  /* ------------------------------------------------ Gespräch mit der KI */
  chat(v, fresh) {
    const {chat, engines} = this.source;
    if (!chat && !engines) { fill(v, h('div', 'empty', icon('chat'), el('p', '', this.source.live ? 'Das Gespräch ist hier nicht verfügbar.' : 'Das Gespräch mit der KI läuft in der App auf deinem Mac. Gib dafür im Terminal ein:'), !this.source.live && el('code', 'cmd', 'trading-bot'))); return; }
    if (!this.desk) { this.desk = {seg: h('div', 'segs big'), talk: h('div'), engines: h('div')}; fill(v, chat && engines && this.desk.seg, this.desk.talk, this.desk.engines); v.classList.toggle('split', !!(chat && engines)); }
    const part = engines && (!chat || this.route.part === 'anbieter') ? 'engines' : 'talk', parts = [['talk', 'Gespräch', 'chat'], ['engines', 'Anbieter', 'sliders']];
    fill(this.desk.seg, parts.map(([id, name, ico]) => { const b = btn('', '', () => this.go('chat', {part: id === 'engines' ? 'anbieter' : undefined}), icon(ico), name); b.setAttribute('aria-pressed', id === part); return b; }));
    for (const [id] of parts) this.desk[id].hidden = id !== part;
    if (part === 'engines') { if (!this.engines) this.engines = new Engines(this.desk.engines, this); if (fresh) this.engines.load(); return; }
    if (!this.talk) this.talk = new Talk(this.desk.talk, this); if (fresh) this.talk.load();
  }
  /* Zur Auswahl der KI, von überall her */
  pickModel() { if (this.source.engines) this.go('chat', {part: 'anbieter'}); else { this.go('chat'); this.talk?.pick(); } }
  /* Zur Eingabe eines Schlüssels im Profil */
  openAccess(id) { this.go('profile'); this.person?.show(id); }
  /* ------------------------------------------------ Profil und Einstellungen */
  profile(v, fresh) {
    if (!this.source.profile) { fill(v, h('section', 'card', this.head('Einstellungen', 'sliders'), this.rules()), h('div', 'empty', icon('profile'), el('p', '', 'Ändern kannst du alles in der App TRB-STFA auf deinem Mac.'))); return; }
    if (!this.person) this.person = new Profile(v, this); if (fresh) this.person.load();
  }
  /* Was der Mensch zuletzt offen hatte, damit die KI Fragen wie „warum hier?“ versteht */
  seen() { const c = this.chart, s = this.route.symbol; return [s ? `Aktie ${s} (${this.name(s)})` : '', c?.frame && c.info?.symbol === s ? `Chart mit Kerzen zu ${c.frame.name}` : ''].filter(Boolean).join(', '); }
}

/* ---------------------------------------------------------------- Chat */
class Talk {
  constructor(root, app) {
    Object.assign(this, {root, app, src: app.source.chat, busy: false}); this.bar = h('div', 'talk-bar'); this.log = h('div', 'talk-log'); this.log.setAttribute('role', 'log'); this.log.setAttribute('aria-live', 'polite'); this.card = el('div'); this.jobs = h('div', 'chips');
    this.input = el('textarea'); this.input.id = 'talk-text'; this.input.rows = 1; this.input.placeholder = 'Frage oder Auftrag an die KI'; this.input.setAttribute('aria-label', 'Nachricht an die KI'); this.input.oninput = () => this.grow(); this.input.onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); this.say(this.input.value); } };
    this.sendBtn = btn('go', 'Senden', () => this.busy ? this.src.stop() : this.say(this.input.value), icon('send')); this.ctx = h('div', 'ctx');
    this.form = h('div', 'talk-form', this.jobs, this.ctx, h('div', 'talk-input', this.input, app.account?.transcribe && navigator.mediaDevices && window.MediaRecorder ? this.mic() : null, this.voiceBtn = h('span'), this.sendBtn)); fill(root, h('div', 'talk', this.bar, this.log, this.card, this.form)); this.input.value = tab.get('entwurf') || ''; this.grow();
    setInterval(() => { if (!this.busy && !document.hidden && app.route.area === 'chat') this.load(true); }, 8000); this.offerVoice();
  }
  /* Sprechen geht nur, wenn der Rechner zuhören kann. Fehlt etwas, sagt der Knopf, was. */
  async offerVoice() {
    const s = await this.src.speech().catch(() => null); if (!s || !navigator.mediaDevices || !window.AudioContext) return;
    fill(this.voiceBtn, btn('round', 'Mit dem Bot sprechen', () => s.hoeren ? this.toggleVoice() : this.app.toast({ok: false, text: 'Zuhören geht hier noch nicht.', hinweis: s.text}), icon('wave')));
  }
  async toggleVoice() {
    if (this.voice) { this.voice.stop(); return; } this.voice = new Voice(this); try { await this.voice.start(); } catch (e) { this.voice?.stop(); this.app.toast({ok: false, text: 'Das Mikrofon ist nicht verfügbar.', hinweis: e.name === 'NotAllowedError' ? 'Erlaube es im Browser und in den Systemeinstellungen unter Datenschutz.' : e.message}); }
  }
  grow() { this.input.style.height = 'auto'; this.input.style.height = Math.min(180, this.input.scrollHeight) + 'px'; tab.set('entwurf', this.input.value); }
  async load(quiet) {
    try { const s = await this.src.state(), sig = JSON.stringify(s); if (quiet && sig === this.sig) return; this.sig = sig; this.state = s; } catch (e) { this.fail(e.message); return; } if (this.busy) return;
    const s = this.state; this.renderBar(); fill(this.jobs, ...(s.verbunden ? s.befehle.map(b => btn('pill', '', () => this.say(b.id, b.name), b.id === 'notizen' && s.notizen_offen > 0 ? `${b.name} (${s.notizen_offen})` : b.name)) : [])); const seen = this.app.seen(); fill(this.ctx, ...(seen && s.verbunden ? [icon('eye'), el('span', '', seen)] : []));
    fill(this.log, ...(s.verbunden ? s.verlauf.length ? s.verlauf.map(m => this.bubble(m)) : [h('div', 'empty', icon('chat'), el('p', '', 'Frag nach einem Trade, einer Aktie oder deinem Ziel. Änderungen am Bot schlägt die KI vor, übernommen wird erst nach deinem Ja.'))] : [this.app.source.engines ? h('div', 'empty', icon('chat'), el('p', '', 'Noch ist keine KI bereit. Wähle, welche antworten soll. Es geht auch gratis auf deinem Mac.'), btn('primary', '', () => this.app.pickModel(), 'KI auswählen')) : this.choices()])); this.form.hidden = !s.verbunden; this.proposal(s.vorschlag); if (!quiet) this.bottom(true); if (this.picking) { this.picking = false; fill(this.log, this.choices()); this.log.scrollTop = 0; }
  }
  renderBar() {
    const s = this.state; fill(this.bar, btn('model', 'Modell wechseln', () => { if (this.app.source.engines) { this.app.pickModel(); return; } fill(this.log, this.choices()); this.log.scrollTop = 0; }, h('i', s.verbunden ? 'dot on' : 'dot'), h('span', '', el('b', '', s.modell || 'KI wählen'), s.abrechnung && el('small', '', s.abrechnung)), icon('down')), el('div', 'space'), s.verlauf.length > 0 && btn('round', 'Neues Gespräch', async () => { await this.src.reset(); this.load(); }, icon('plus')));
  }
  /* Aus dem Profil: gleich die Auswahl zeigen, auch wenn der Zustand erst geladen wird */
  pick() { this.picking = true; if (this.state) this.load(); }
  choices() {
    const box = h('div', 'choices', el('h2', '', 'Welche KI soll antworten?')), out = el('p', 'quiet'); out.setAttribute('role', 'status');
    for (const c of this.state.auswahl) { const b = btn('choice', '', async () => { [...box.querySelectorAll('button')].forEach(x => { x.disabled = true; }); out.textContent = c.id === 'chatgpt' ? 'Bitte im Browser anmelden. Ich warte bis zu fünf Minuten.' : 'Einen Moment …'; let r; try { r = await this.src.choose(c.id); } catch (e) { r = {ok: false, text: e.message, hinweis: ''}; } [...box.querySelectorAll('button')].forEach(x => { x.disabled = false; }); out.textContent = `${r.text} ${r.hinweis || ''}`.trim(); if (r.ok && !['claude', 'codex'].includes(c.id)) this.load(); }, h('span', '', el('b', '', c.name), el('small', '', c.hinweis)), icon('next')); box.append(b); }
    box.append(out); return box;
  }
  bubble(m) {
    if (m.von === 'hinweis') return h('p', 'msg note', m.text); if (m.von === 'du') return h('div', 'msg me', m.text);
    const b = h('div', 'msg ki'); b.append(...m.schritte.map(s => this.step(s)), markdown(m.text || '')); if (m.fehler) b.append(h('p', 'fail', icon('warn'), m.fehler)); if (m.hinweis) b.append(el('p', 'quiet', m.hinweis)); return b;
  }
  step(s) { return h('div', 'step' + (s.ok === false ? ' bad' : ''), s.ok === null ? el('i', 'spin') : icon(s.ok ? 'check' : 'close'), el('span', '', s.label)); }
  bottom(force) { const l = this.log; if (force || l.scrollHeight - l.scrollTop - l.clientHeight < 160) l.scrollTop = l.scrollHeight; }
  fail(text) { this.log.append(h('p', 'fail', icon('warn'), text)); this.bottom(true); }
  setBusy(on) { this.busy = on; fill(this.sendBtn, icon(on ? 'halt' : 'send')); this.sendBtn.setAttribute('aria-label', on ? 'Antwort abbrechen' : 'Senden'); this.sendBtn.title = on ? 'Antwort abbrechen' : 'Senden'; }
  async say(text, shown, spoken) {
    if (this.busy || !text.trim()) return; if (!this.state?.verlauf.length) this.log.replaceChildren(); this.input.value = ''; this.grow(); this.setBusy(true); this.log.append(h('div', 'msg me', shown || text.trim()));
    const box = h('div', 'msg ki'), steps = el('div'), body = el('div'), wait = h('div', 'step', el('i', 'spin'), el('span', '', 'denkt nach')), open = {}; box.append(steps, body, wait); this.log.append(box); this.bottom(true); let full = '', done = '';
    try {
      for await (const e of this.src.send(text, this.app.seen(), spoken)) {
        if (e.art === 'text') { full += e.text; if (spoken) this.voice?.read(full); fill(body, markdown(full)); wait.hidden = true; }
        else if (e.art === 'schritt') { if (full && e.ok === null && !/\n$/.test(full)) full += '\n\n'; const n = this.step(e); open[e.id] ? open[e.id].replaceWith(n) : steps.append(n); open[e.id] = n; wait.hidden = e.ok === null; }
        else if (e.art === 'vorschlag') { this.proposal(e); if (spoken) this.voice?.tell('Das bestätigst du bitte am Bildschirm.'); } else if (e.art === 'fehler') { if (spoken) this.voice?.tell(e.text); box.append(h('p', 'fail', icon('warn'), `${e.text} ${e.hinweis || ''}`.trim())); } else if (e.art === 'fertig') done = e.hinweis; this.bottom();
      }
    } catch (e) {
      box.append(h('p', 'fail', icon('warn'), `Verbindung unterbrochen: ${e.message}`));
      if (!shown && !spoken && !steps.firstChild && !full && !this.input.value) { this.input.value = text; this.grow(); } // kam nicht an, also nicht verlieren
    }
    wait.remove(); if (spoken) this.voice?.read(full, true); if (done) box.append(el('p', 'quiet', done)); this.setBusy(false); this.sig = ''; this.bottom(); if (this.state) this.state.verlauf.push({}); this.app.loadAccount(true); try { this.state = await this.src.state(); this.renderBar(); } catch { /* beim nächsten Abgleich */ }
  }
  /* Vorschlag der KI: nichts gilt, bevor der Mensch bestätigt. Hohe Risikostufen brauchen ein zweites Ja. */
  proposal(p) {
    if (!p) { this.card.replaceChildren(); return; } const box = h('section', 'proposal', h('h2', '', icon('sliders'), 'Vorschlag der KI')), out = h('p', 'fail'); out.hidden = true; out.setAttribute('role', 'alert');
    box.append(h('div', 'changes', p.aenderungen.map(([name, before, after]) => h('div', '', el('span', '', name), h('b', '', el('s', '', String(before)), icon('next'), String(after))))), p.grund && el('p', '', p.grund)); for (const w of p.warnungen || []) box.append(h('p', 'fail', icon('warn'), w));
    if (p.chancen) box.append(h('div', 'odds', el('b', '', p.chancen.frage), p.chancen.zeilen.map(z => { const bar = h('i', `fill ${z.ton}`); bar.style.width = clamp(z.prozent, 0, 100) + '%'; return h('div', 'odd', el('span', '', z.name), h('span', 'rail', bar), el('b', '', z.text)); }), el('small', '', p.chancen.fussnote)));
    const decide = async (yes, sure) => { let r; try { r = await this.src.decide(yes, sure, p.id); } catch (e) { r = {ok: false, text: e.message, hinweis: ''}; } if (r.ok) { fill(this.card, h('p', 'done', icon(yes ? 'check' : 'close'), `${r.text} ${r.hinweis || ''}`.trim())); this.app.loadAccount(true); } else { out.hidden = false; out.textContent = `${r.text} ${r.hinweis || ''}`.trim(); if (!sure) this.load(true); } };
    const act = h('div', 'acts'), ask = () => fill(act, btn('primary', '', () => p.doppelt ? second() : decide(true, false), 'Übernehmen'), btn('ghost', '', () => decide(false, false), 'Verwerfen')), second = () => fill(act, h('p', 'fail', icon('warn'), p.warnung), btn('primary danger', '', () => decide(true, true), 'Ich kann das verlieren, übernehmen'), btn('ghost', '', ask, 'Zurück')); ask(); box.append(out, act); fill(this.card, box);
  }
  mic() {
    let rec; const b = btn('round', 'Sprechen', async () => {
      if (rec) { rec.stop(); return; } this.app.source.chart.listenSoon();
      try {
        const stream = await navigator.mediaDevices.getUserMedia({audio: true}), parts = []; rec = new MediaRecorder(stream); rec.ondataavailable = e => parts.push(e.data);
        rec.onstop = async () => { stream.getTracks().forEach(t => t.stop()); const blob = new Blob(parts, {type: rec.mimeType}); rec = null; b.classList.remove('rec'); b.disabled = true; try { const r = await this.app.source.chart.transcribe(blob); this.input.value = `${this.input.value} ${r.text}`.trim(); this.grow(); this.input.focus(); } catch (e) { this.fail(`Sprache nicht erkannt: ${e.message}`); } b.disabled = false; };
        rec.start(); b.classList.add('rec');
      } catch (e) { rec = null; this.fail(`Mikrofon nicht verfügbar: ${e.message}`); }
    }, icon('mic')); return b;
  }
}

/* ---------------------------------------------------------------- Sprechen: zuhören, vorlesen, dazwischenreden */
const words = t => t.toLowerCase().match(/[\p{L}\p{N}]+/gu) || [], QUIET = /^(stop+|halt|ruhe|pause|warte|genug|danke|aufhören)$/;
/* Text zum Vorlesen: ohne Auszeichnung, Tabellen und Code */
const speakable = t => t.replace(/```[\s\S]*?(```|$)/g, '\n').replace(/^\s*\|.*$/gm, '').replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/^\s*(#+|[-*•]|\d+[.)])\s+/gm, '').replace(/[*_`#]/g, '');
class Voice {
  constructor(talk) {
    Object.assign(this, {talk, app: talk.app, before: [], heard: [], floor: .004, loud: 0, still: 0, queue: [], said: [], done: 0}); this.orb = el('i', 'orb'); this.label = el('span'); this.pill = h('div', 'voice', this.orb, this.label, btn('round', 'Sprechen beenden', () => this.stop(), icon('close'))); this.pill.setAttribute('role', 'status');
  }
  async start() {
    this.app.renderTop(); this.show('startet'); this.app.source.chart.listenSoon(); // "all" nimmt auch die Vorlesestimme des Rechners aus der Aufnahme, ältere Browser lesen es als true
    const stream = await navigator.mediaDevices.getUserMedia({audio: {echoCancellation: {ideal: 'all'}, noiseSuppression: true, autoGainControl: true}}); if (this.ended) { stream.getTracks().forEach(t => t.stop()); return; } this.stream = stream;
    this.ctx = new AudioContext(); const node = this.ctx.createScriptProcessor(2048, 1, 1), mute = this.ctx.createGain(); mute.gain.value = 0; // läuft anders als Timer auch im verdeckten Fenster gleichmäßig weiter
    node.onaudioprocess = e => this.hear(new Float32Array(e.inputBuffer.getChannelData(0))); this.node = node; this.ctx.createMediaStreamSource(stream).connect(node).connect(mute).connect(this.ctx.destination); await this.ctx.resume(); this.frame = 2048 / this.ctx.sampleRate; this.active = this.ctx.currentTime; this.talk.voiceBtn.firstChild?.setAttribute('aria-pressed', 'true'); this.show();
  }
  stop() { this.ended = true; speechSynthesis.cancel(); this.stream?.getTracks().forEach(t => t.stop()); if (this.node) this.node.onaudioprocess = null; this.ctx?.close(); this.talk.voice = null; this.talk.voiceBtn.firstChild?.removeAttribute('aria-pressed'); this.app.renderTop(); }
  get speaking() { return this.queue.length > 0; }
  show(text) { this.label.textContent = text || (this.recording ? 'hört dir zu' : this.busy ? 'versteht' : this.speaking ? 'spricht' : this.talk.busy ? 'denkt nach' : 'hört zu'); }

  /* Ein Stück Ton: Wird es deutlich lauter als das Grundrauschen, beginnt ein Satz. Nach einer Sekunde Stille ist er zu Ende. */
  hear(pcm) {
    const level = Math.sqrt(pcm.reduce((s, v) => s + v * v, 0) / pcm.length), limit = Math.max(.012, this.floor * 3) * (this.speaking && !this.recording ? 1.8 : 1), loud = level > (this.recording ? limit * .7 : limit); this.orb.style.setProperty('--level', clamp(level * 9, 0, 1).toFixed(2));
    if (!this.recording) {
      this.floor += (level - this.floor) * (level < this.floor ? .3 : .01); this.before.push(pcm); if (this.before.length > 10) this.before.shift(); this.loud = loud ? this.loud + 1 : 0;
      if (this.loud * this.frame >= (this.speaking ? .25 : .12)) { this.recording = true; this.heard = this.before; this.before = []; this.voiced = this.loud; this.loud = this.still = 0; if (this.speaking) speechSynthesis.pause(); this.show(); }
      else if (this.speaking || this.talk.busy || this.busy) this.active = this.ctx.currentTime; else if (this.ctx.currentTime - this.active > 180) { this.stop(); this.app.toast({ok: true, text: 'Mikrofon aus.', hinweis: 'Drei Minuten lang hat niemand gesprochen.'}); }
      return;
    }
    this.heard.push(pcm); if (loud) { this.voiced++; this.still = 0; } else this.still += this.frame;
    if (this.still >= 1 || this.heard.length * this.frame > 60) { const clip = this.heard, enough = this.voiced * this.frame > .25; this.recording = false; this.heard = []; this.active = this.ctx.currentTime; if (enough) this.understand(clip); else this.resume(); }
  }
  resume() { speechSynthesis.resume(); this.show(); }
  join(clip) { const out = new Float32Array(clip.reduce((n, c) => n + c.length, 0)); let at = 0; for (const c of clip) { out.set(c, at); at += c.length; } return out; }
  async understand(clip) {
    this.busy = true; this.show(); let text = ''; try { text = (await this.app.source.chart.transcribe({pcm: this.join(clip), rate: this.ctx.sampleRate})).text.trim(); } catch (e) { this.app.toast({ok: false, text: 'Ich habe dich nicht verstanden.', hinweis: e.message}); } this.busy = false; if (this.ended) return;
    const own = new Set(words(this.said.slice(-4).join(' '))), said = words(text), quiet = said.length === 1 && QUIET.test(said[0]);
    if (!said.length || (!quiet && this.speaking && said.filter(w => own.has(w)).length / said.length >= .6)) { this.resume(); return; } // nichts verstanden oder sich selbst gehört
    this.hush(); if (this.talk.busy) { await this.talk.src.stop(); for (let i = 0; i < 100 && this.talk.busy; i++) await new Promise(r => setTimeout(r, 100)); } if (quiet) { this.show(); return; }
    this.done = 0; const answer = this.talk.say(text, '', true); this.show(); await answer; this.show();
  }

  /* Vorlesen, Satz für Satz, während die Antwort noch entsteht */
  read(full, end) {
    const text = speakable(full).slice(this.done), cut = end ? text.length : Math.max(...[...text.matchAll(/[.!?](?=\s)|\n/g)].map(m => m.index + 1), 0); if (!cut) return; this.done += cut;
    let part = ''; for (const p of text.slice(0, cut).split(/(?<=[.!?])\s+|\n+/)) { part = `${part} ${p}`.trim(); if (part.length > 24) { this.tell(part); part = ''; } } if (part) this.tell(part); // kurze Stücke wie „z. B.“ bleiben beim nächsten Satz
  }
  /* Nur Stimmen, die auf dem Rechner liegen: Andere schicken den Text an einen Dienst im Internet. */
  static pick() { const list = speechSynthesis.getVoices().filter(v => v.localService && /^de/i.test(v.lang)), rank = v => (/premium|enhanced|erweitert|siri/i.test(v.name) ? 0 : 2) + (v.default ? 0 : 1); return list.sort((a, b) => rank(a) - rank(b))[0]; }
  tell(text) {
    const voice = Voice.pick(); if (this.ended || !voice || !/[\p{L}\p{N}]/u.test(text)) return; const u = Object.assign(new SpeechSynthesisUtterance(text), {voice, lang: voice.lang, rate: 1.05}); // die Liste hält das Objekt fest, sonst bleibt onend manchmal aus
    u.onstart = () => { this.said.push(text); this.show(); }; u.onend = u.onerror = () => { this.queue = this.queue.filter(x => x !== u); this.show(); }; this.queue.push(u); speechSynthesis.speak(u);
  }
  hush() { this.queue = []; speechSynthesis.cancel(); speechSynthesis.resume(); }
}

/* ---------------------------------------------------------------- Anbieter: welche KI welche Aufgabe übernimmt */
const ROLE_ICON = {gespraech: 'chat', entscheider: 'spark', diktat: 'mic'}, ENGINE_ACTION = {installieren: ['Installieren', 'kauf'], anmelden: ['Anmelden', 'profile'], aktualisieren: ['Aktualisieren', 'history'], abbrechen: ['Abbrechen', 'close'], oeffnen: ['Öffnen', 'out']};
class Engines {
  constructor(root, app) { Object.assign(this, {root, app, src: app.source.engines}); }
  get visible() { return this.app.route.area === 'chat' && !this.root.hidden && !document.hidden; }
  async load() {
    clearTimeout(this.timer); try { this.data = await this.src.load(); this.render(); } catch (e) { fill(this.root, h('p', 'fail', icon('warn'), e.message)); return; }
    const wait = this.data.anbieter.some(a => a.zustand === 'arbeitet') ? 2000 : 30000; this.timer = setTimeout(() => this.visible && this.load(), wait); // Installieren dauert, sonst reicht ein seltener Blick
  }
  async change(action, body, tell, now) { // now: was sofort zu sehen ist, die Antwort des Servers gilt danach
    if (this.busy) return; this.busy = true; if (now) { now(); this.render(); } let r; try { r = await this.src.change(action, body); } catch (e) { r = {ok: false, text: e.message, hinweis: ''}; } this.busy = false;
    if (tell || !r.ok) this.app.toast(r); await this.load(); if (this.app.talk) this.app.talk.sig = '';
  }
  render() {
    const {rollen, anbieter} = this.data, byId = Object.fromEntries(anbieter.map(a => [a.id, a])), held = document.activeElement?.dataset.k;
    fill(this.root, h('div', 'engines', el('p', 'quiet', 'Es arbeitet immer der oberste Anbieter, der an und bereit ist. Ist er aufgebraucht, übernimmt der nächste.'), rollen.map(r => this.role(r, [...new Set([...r.reihenfolge, ...anbieter.filter(a => a.rollen.includes(r.id)).map(a => a.id)])].map(id => byId[id]).filter(Boolean)))));
    if (held) { const again = this.root.querySelector(`[data-k="${CSS.escape(held)}"]`); (again?.disabled ? again.parentNode.querySelector('button:enabled') : again)?.focus(); }
  }
  role(r, list) {
    const now = list.find(a => a.an && a.zustand === 'bereit'), ids = list.map(a => a.id);
    return h('section', 'card', this.app.head(r.name, ROLE_ICON[r.id] || 'chat'), !now && (list.some(a => a.an) ? h('p', 'fail', icon('warn'), 'Gerade ist hier kein Anbieter bereit.') : el('p', 'quiet', 'Ausgeschaltet')), list.map((a, i) => this.row(r, a, i, ids, a === now)));
  }
  row(r, a, i, ids, now) {
    const key = (node, name) => { node.dataset.k = `${r.id}/${a.id}/${name}`; return node; }, move = (to, label, ico) => { const b = key(btn('', `${a.name}: ${label}`, () => { const next = [...ids]; next.splice(to, 0, next.splice(i, 1)[0]); this.change('reihenfolge', {rolle: r.id, ids: next}, false, () => { r.reihenfolge = next; }); }, icon(ico)), ico); b.disabled = to < 0 || to >= ids.length; return b; };
    const sw = key(btn('switch', `${a.name} verwenden`, () => this.change('anbieter', {id: a.id, an: !a.an}, false, () => { a.an = !a.an; }), h('i')), 'an'); sw.setAttribute('role', 'switch'); sw.setAttribute('aria-checked', a.an);
    const pick = a.modelle?.length > 1 && key(el('select'), 'modell'); if (pick) { for (const [id, name] of a.modelle) { const o = el('option', '', name); o.value = id; pick.append(o); } pick.value = a.modell; pick.setAttribute('aria-label', `Modell von ${a.name}`); pick.onchange = () => this.change('modell', {id: a.id, modell: pick.value}); }
    const meta = [a.abrechnung, a.version && `Version ${a.version}`, a.modelle?.length === 1 && a.modelle[0][1]].filter(Boolean).join(' · ');
    return h('div', 'engine' + (a.an ? '' : ' off'), h('span', 'badge' + (now ? ' now' : ''), String(i + 1)), h('span', 'who', h('b', '', a.name, a.an && this.state(a, now)), a.text && !(a.zustand === 'aufgebraucht' && a.wieder_ab) && el('small', '', a.text), meta && el('small', '', meta)), h('span', 'engine-do', pick, this.action(a, key)), sw, h('span', 'order', move(i - 1, 'nach oben', 'up'), move(i + 1, 'nach unten', 'down')));
  }
  state(a, now) {
    if (now) return h('span', 'chip ok', icon('check'), 'aktiv'); if (a.zustand === 'bereit') return h('span', 'chip', 'bereit'); if (a.zustand === 'fehler') return h('span', 'chip low', icon('warn'), 'Fehler');
    if (a.zustand !== 'aufgebraucht') return null; const t = a.wieder_ab && Date.parse(a.wieder_ab) / 1000, today = t && viennaDay(t) === viennaDay(Date.now() / 1000);
    return h('span', 'chip mid', icon('clock'), t ? `wieder ab ${today ? '' : clock(t, {day: '2-digit', month: '2-digit'}) + ' '}${hm(t)}` : 'aufgebraucht');
  }
  action(a, key) {
    const wait = a.zustand === 'arbeitet' && el('i', 'spin'); if (a.zugang && a.zustand === 'anmelden') return key(btn('ghost', '', () => this.app.openAccess(a.zugang), icon('key'), 'Schlüssel eintragen'), 'tun');
    if (!a.aktion) return wait; const [name, ico] = ENGINE_ACTION[a.aktion] || [a.aktion[0].toUpperCase() + a.aktion.slice(1), 'next']; return [wait, key(btn('ghost', '', () => this.change('aktion', {id: a.id, aktion: a.aktion}, true), icon(ico), name), 'tun')];
  }
}

/* ---------------------------------------------------------------- Profil: Mensch, Handel, KI, Zugänge, Plattformen */
class Profile {
  constructor(root, app) {
    Object.assign(this, {root, app, src: app.source.profile, open: null, level: null});
  }
  async load() { try { this.data = await this.src.load(); this.render(); } catch (e) { fill(this.root, h('p', 'fail', icon('warn'), e.message)); } }
  async show(id) { this.open = id; await this.load(); this.root.querySelector('.access-edit input')?.focus(); }
  async change(action, body) {
    let r; try { r = await this.src.change(action, body); } catch (e) { r = {ok: false, text: e.message, hinweis: ''}; }
    if (!r.warnung) this.app.toast(r); if (r.ok) { this.open = null; await this.load(); this.app.loadAccount(true); } return r;
  }
  render() {
    const d = this.data; fill(this.root, this.who(d.profil), h('div', 'cols even', h('div', '', this.trade(d.handel), this.platforms(d.plattformen)), h('div', '', this.access(d.zugaenge), this.thinker(d.denker), this.memory(d.gedaechtnis))));
  }
  card(title, ico, ...kids) { return h('section', 'card', this.app.head(title, ico), ...kids); }
  field(label, value, attrs, save, unit) { // Eingabe, die mit der Eingabetaste oder dem Haken gilt
    const i = el('input'), ok = btn('round', 'Speichern', () => save(i.value), icon('check')); Object.assign(i, {value, autocomplete: 'off', ...attrs}); i.setAttribute('aria-label', label); i.onkeydown = e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); save(i.value); } }; ok.hidden = !attrs.always; i.oninput = () => { ok.hidden = !attrs.always && i.value === String(value); };
    return h('span', 'field', i, unit && el('small', '', unit), ok);
  }
  who(p) {
    const letter = p.name.trim().slice(0, 1).toUpperCase(), avatar = h('span', 'avatar', letter || icon('profile'));
    return h('section', 'card person', avatar, h('div', 'who', this.field('Dein Name', p.name, {placeholder: 'Dein Name', maxLength: 60}, name => this.change('name', {name})), p.seit && el('small', '', `dabei seit ${dayText(p.seit)}`)));
  }

  /* Handel: Risiko, Zeithorizont, Verlustgrenze, Startkapital */
  trade(t) {
    const shown = this.level ?? t.risikostufe, now = t.stufen[shown - 1], bars = h('div', 'levels'); bars.setAttribute('role', 'group'); bars.setAttribute('aria-label', 'Risikostufe');
    for (const s of t.stufen) { const b = btn(`${s.stufe <= shown ? 'on' : ''}${s.stufe >= t.warnung_ab ? ' hot' : ''}`, `Stufe ${s.stufe}: ${s.name}`, () => { this.level = s.stufe === t.risikostufe ? null : s.stufe; this.sure = null; this.render(); this.root.querySelector(`.levels button:nth-child(${s.stufe})`).focus(); }, h('i'), el('span', '', String(s.stufe))); b.setAttribute('aria-pressed', s.stufe === shown); b.firstChild.style.height = 12 + s.stufe * 4 + 'px'; bars.append(b); }
    const set = sure => this.change('handel', {werte: {risikostufe: shown}, risiko: sure}).then(r => { if (r.ok) { this.level = this.sure = null; this.render(); } else if (r.warnung) { this.sure = r.warnung; this.render(); } });
    const act = this.level && (this.sure ? h('div', 'acts', h('p', 'fail', icon('warn'), this.sure), btn('primary danger', '', () => set(true), 'Ich kann das verlieren, übernehmen'), btn('ghost', '', () => { this.level = this.sure = null; this.render(); }, 'Zurück')) : h('div', 'acts', btn('primary', '', () => set(false), `Stufe ${shown} übernehmen`), btn('ghost', '', () => { this.level = null; this.render(); }, 'Zurück')));
    const pick = (label, ico, key, items, unit, sub) => { const value = t[key], known = items.some(([v]) => v === value); return h('div', 'pick', h('small', '', icon(ico), label), h('div', 'chips', items.map(([v, text]) => { const b = btn('pill', '', () => v === value || this.change('handel', {werte: {[key]: v}}), text); b.setAttribute('aria-pressed', v === value); return b; }), this.field(label, known ? '' : String(value).replace('.', ','), {inputMode: 'numeric', placeholder: 'eigene', size: 5}, v => v.trim() && this.change('handel', {werte: {[key]: v}}), unit)), sub && el('small', '', sub)); };
    return this.card('Handel', 'sliders', h('div', 'risk', h('div', 'risk-now', el('b', '', `Risiko ${shown}`), el('span', '', now.name)), bars, el('p', 'quiet', now.text), act),
      pick('Zeithorizont', 'flag', 'horizont_tage', [[30, '1 Monat'], [90, '3 Monate'], [365, '1 Jahr'], [0, 'unbefristet']], 'Tage', t.horizont_ende && `bis ${dayText(t.horizont_ende)}`),
      pick('Verlustgrenze für das ganze Depot', 'stop', 'verlustgrenze_pct', [[5, '5 %'], [10, '10 %'], [20, '20 %'], [0, 'keine']], '%', t.verlustgrenze_pct ? 'Ist sie erreicht, kauft der Bot nichts mehr.' : ''),
      h('div', 'pick', h('small', '', icon('coins'), 'Startkapital'), t.startkapital_fest ? h('span', 'fixed', el('b', '', money(t.startkapital)), tag('Steht fest, seit das Depot eröffnet ist', 'lock')) : this.field('Startkapital', String(t.startkapital), {inputMode: 'decimal', size: 9}, v => this.change('handel', {werte: {startkapital: v}}), '$')));
  }
  platforms(list) { // Status: aktiv, bereit (angebunden, nicht ausgewählt) oder geplant. Steuer, Papierkonto und Kosten können fehlen.
    const look = {aktiv: [' ok', 'check'], bereit: ['', 'link']};
    return this.card('Handelsplattformen', 'link', list.map(p => { const [cls, ico] = look[p.status] || ['', 'clock'], more = [p.steuer, p.papierkonto && 'Papierkonto möglich', typeof p.kosten_jahr === 'number' && `etwa ${num(p.kosten_jahr, 0)} € Orderkosten im Jahr`].filter(Boolean).join(' · '), can = p.status === 'bereit' && p.wechselbar;
      return h('div', 'platform', h('div', 'line-row' + (look[p.status] ? '' : ' off'), h('span', 'badge', icon(p.id === 'paper' ? 'coins' : 'link')), h('span', 'who', el('b', '', p.name), el('small', '', p.hinweis), more && el('small', '', more)), this.asking === p.id ? h('span', 'step', el('i', 'spin'), el('span', '', 'einen Moment')) : can ? btn('ghost', `Zu ${p.name} wechseln`, () => this.askMove(p.id, false), 'Wechseln') : h('span', 'chip' + cls, icon(ico), p.status)), can && this.moving?.id === p.id && this.confirmMove(p)); }));
  }
  /* Brokerwechsel: Der Server beschreibt erst die Folgen (warnung). Gewechselt wird nur mit bestaetigt, danach lädt die Seite neu, weil Konto, Verlauf und Gespräch andere sind. */
  async askMove(id, sell, sure = false) {
    if (this.asking) return; this.asking = id; this.render(); let r; // die Verbindung zu prüfen dauert bis zu zehn Sekunden
    try { r = await this.src.change('broker', {id, verkaufen: sell, bestaetigt: sure}); } catch (e) { r = {ok: false, text: e.message, hinweis: ''}; } this.asking = null;
    if (r.ok) { this.src.restart(r); return; } this.moving = r.warnung ? {id, sell, warning: r.warnung} : r.paket_fehlt ? {id, missing: `${r.text} ${r.hinweis}`.trim()} : null; if (!this.moving) this.app.toast(r); this.render(); this.root.querySelector(r.paket_fehlt ? '.platform-ask .primary' : r.warnung ? '.platform-ask [aria-pressed=true]' : '.platform .ghost')?.focus();
  }
  async addPackage(id) { // die Anfrage kommt erst zurück, wenn das Paket da ist
    this.asking = id; this.moving = null; this.render(); let r; try { r = await this.src.change('broker-paket', {id}); } catch (e) { r = {ok: false, text: e.message, hinweis: ''}; } this.asking = null; this.app.toast(r); if (r.ok) await this.askMove(id, false); else this.render();
  }
  confirmMove(p) {
    if (this.moving.missing) return h('div', 'platform-ask pick', el('p', '', this.moving.missing), h('div', 'acts', btn('primary', '', () => this.addPackage(p.id), 'Installieren'), btn('ghost', '', () => { this.moving = null; this.render(); }, 'Zurück')));
    const {sell, warning} = this.moving, pill = (value, text) => { const b = btn('pill', '', () => value === sell || this.askMove(p.id, value), text); b.setAttribute('aria-pressed', value === sell); return b; };
    return h('div', 'platform-ask pick', h('small', '', icon('portfolio'), 'Dein bisheriges Portfolio'), h('div', 'chips', pill(false, 'bis Stop oder Ziel halten'), pill(true, 'verkaufen')), h('p', 'fail', icon('warn'), warning),
      h('div', 'acts', btn('primary', '', () => this.askMove(p.id, sell, true), `Zu ${p.name} wechseln`), btn('ghost', '', () => { this.moving = null; this.render(); }, 'Zurück')));
  }

  /* Zugänge: Ein Schlüssel geht nur hinein. Angezeigt werden höchstens die letzten vier Zeichen. */
  access(list) {
    return this.card('Zugänge', 'key', list.map(z => {
      const box = h('div', 'access'), open = this.open === z.id, end = z.gesetzt ? h('span', 'chip ok', icon('check'), z.ende ? `…${z.ende}` : 'aktiv') : null, edit = btn('round', `${z.gesetzt ? 'Ändern' : 'Eintragen'}: ${z.name}`, () => { this.open = open ? null : z.id; this.render(); this.root.querySelector('.access input')?.focus(); }, icon(open ? 'close' : z.gesetzt ? 'pen' : 'plus')); edit.setAttribute('aria-expanded', open);
      box.append(h('div', 'line-row', h('span', 'badge', icon('key')), h('span', 'who', el('b', '', z.name), el('small', '', z.wofuer)), end, edit)); if (!open) return box;
      const i = el('input'), out = h('p', 'quiet'); Object.assign(i, {type: 'password', autocomplete: 'off', spellcheck: false, placeholder: z.pruefbar ? 'Schlüssel einfügen' : 'Themenname'}); i.setAttribute('aria-label', `${z.pruefbar ? 'Schlüssel' : 'Themenname'} für ${z.name}`); i.dataset['1pIgnore'] = i.dataset.lpignore = 'true';
      const run = async (action, body, wait) => { const all = [...box.querySelectorAll('button,input')]; all.forEach(x => { x.disabled = true; }); out.textContent = wait; const r = await this.change(action, body); if (!r.ok) { all.forEach(x => { x.disabled = false; }); out.textContent = ''; } }, save = () => { const wert = i.value; i.value = ''; if (wert.trim()) run('schluessel', {id: z.id, wert}, z.pruefbar ? `Frage bei ${z.name} nach …` : 'Speichere …'); };
      i.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); save(); } }; const link = h('a', 'ghost', icon('out'), z.pruefbar ? 'Schlüssel anlegen' : 'ntfy öffnen'); Object.assign(link, {href: z.link, target: '_blank', rel: 'noopener noreferrer'});
      const drop = btn('ghost', '', () => { if (drop.dataset.sure) run('schluessel-loeschen', {id: z.id}, 'Lösche …'); else { drop.dataset.sure = '1'; drop.classList.add('danger'); fill(drop, icon('trash'), 'Wirklich löschen'); } }, icon('trash'), 'Löschen');
      box.append(h('div', 'access-edit', h('div', 'talk-input', i, btn('go', 'Prüfen und speichern', save, icon('check'))), h('div', 'acts', link, z.gesetzt && btn('ghost', '', () => run('schluessel-pruefen', {id: z.id}, 'Einen Moment …'), icon(z.pruefbar ? 'check' : 'bell'), z.pruefbar ? 'Prüfen' : 'Probe senden'), z.gesetzt && drop), out, z.quelle && el('small', '', `Liegt hier: ${z.quelle}`), z.hinweis && el('small', '', z.hinweis))); return box;
    }));
  }

  /* KI: Modell, täglicher Rundgang, Gedächtnis */
  thinker(t) {
    const sw = btn('switch', 'Täglicher Rundgang', () => this.change('denker', {taeglich: !t.taeglich}), h('i')); sw.setAttribute('role', 'switch'); sw.setAttribute('aria-checked', t.taeglich);
    const last = t.letzter && h('details', 'report', h('summary', '', icon('news'), `Bericht vom ${dayText(t.letzter.zeit.slice(0, 10))}`), markdown(t.letzter.bericht));
    return this.card('KI', 'chat', h('div', 'line-row', h('span', 'badge', icon('spark')), h('span', 'who', el('b', '', t.modell || 'Noch keine KI gewählt'), el('small', '', 'antwortet im Gespräch')), btn('ghost', '', () => this.app.pickModel(), t.modell ? 'Wechseln' : 'Wählen')), h('div', 'line-row', h('span', 'badge', icon('clock')), h('span', 'who', el('b', '', 'Täglicher Rundgang'), el('small', '', t.hinweis)), sw), last);
  }
  memory(list) {
    return this.card('Das merkt sich die KI', 'note', list.map(m => h('div', 'line-row memo', h('span', 'who', el('span', '', m.text), el('small', '', dayText(m.zeit.slice(0, 10)))), btn('round', 'Vergessen', () => this.change('vergessen', {id: m.id}), icon('trash')))), this.field('Neuer Wunsch an die KI', '', {placeholder: 'Zum Beispiel: Keine Rüstungsaktien', always: true, maxLength: 400}, text => text.trim() && this.change('merken', {text})));
  }
}

/* ---------------------------------------------------------------- Datenquellen */
function serverSource() {
  const q = new URLSearchParams(location.hash.slice(1)); let token = q.get('token'); // steht nur beim Öffnen in der Adresse, danach im Speicher dieses Fensters
  try { if (token) sessionStorage.setItem('trbstfa.token', token); else token = sessionStorage.getItem('trbstfa.token'); } catch { /* ohne Speicher gilt das Token bis zum Neuladen */ }
  const renew = () => window.webkit?.messageHandlers?.trbstfa?.postMessage('neu'); // das Fenster der Mac-App holt sich dann selbst den neuen Server
  const headers = {'X-TRB-Token': token || ''}, request = async (path, init = {}) => {
    let r; try { r = await fetch(path, {...init, headers: {...headers, ...init.headers}}); } catch { renew(); throw new Error('Die App läuft nicht mehr. Schließ das Fenster und öffne TRB-STFA neu.'); }
    if (r.status === 403) { renew(); throw new Error('Die App wurde neu gestartet. Schließ das Fenster und öffne TRB-STFA neu.'); } return r;
  };
  const call = async (path, init) => { const r = await request(path, init), body = await r.json().catch(() => ({})); if (!r.ok) throw new Error(body.error || `Fehler ${r.status}`); return body; };
  const restart = said => { tab.set('said', said); location.hash = new URLSearchParams({token, area: 'profile'}); location.reload(); };
  const post = (path, body) => call(path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)}), source = {live: true, want: {area: q.get('area') || undefined, symbol: q.get('symbol') || undefined, focus: q.get('focus') || undefined, part: q.get('part') || undefined, t: q.get('t') || undefined}};
  return Object.assign(source, {
    account: async () => { const a = await call('/api/account'); source.chart.transcribes = a.transcribe; if (!a.chat) source.chat = null; if (!a.ki) source.engines = null; return a; }, market: () => call('/api/market'), plans: () => call('/api/plans'), strategies: () => call('/api/strategien'), symbols: app => app.market?.watch.filter(w => w.price !== null).map(w => w.symbol) ?? null, chart: TRBChart.serverSource(call),
    engines: {load: () => call('/api/ki'), change: (action, body) => post(`/api/ki/${action}`, body)}, profile: {load: () => call('/api/profile'), change: (action, body) => post(`/api/profile/${action}`, body), restart},
    chat: {state: () => call('/api/chat'), speech: () => call('/api/sprache'), stop: () => post('/api/chat/stop', {}), reset: () => post('/api/chat/neu', {}), choose: id => post('/api/chat/modell', {id}), decide: (ja, risiko, id) => post('/api/chat/entscheide', {ja, risiko, id}),
      async *send(text, sichtbar, gesprochen) { const r = await request('/api/chat/send', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({text, sichtbar, gesprochen: !!gesprochen})}); if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || `Fehler ${r.status}`); const reader = r.body.getReader(), dec = new TextDecoder(); let rest = '';
        for (;;) { const {done, value} = await reader.read(); rest += done ? dec.decode() : dec.decode(value, {stream: true}); const lines = rest.split('\n'); rest = lines.pop(); for (const l of lines) if (l.trim()) yield JSON.parse(l); if (done) return; } }}});
}
/* Seite ohne Server: alle Daten liegen in der Seite */
function staticSource(data) {
  const {charts} = data, preview = async () => ({ok: false, text: 'Das hier ist nur eine Vorschau.', hinweis: 'Ändern geht in der App auf deinem Mac.'}); return {live: false, account: async () => data.account, market: async () => { if (data.error) throw new Error(data.error); return data.market; }, strategies: data.strategien ? async () => data.strategien : null, plans: async () => Object.fromEntries(Object.entries(charts.symbols).map(([s, d]) => [s, d.plan])), symbols: () => charts.overview.map(r => r.symbol), chart: TRBChart.staticSource(charts), chat: null,
    profile: data.profile ? {load: async () => data.profile, change: preview} : null, engines: data.ki ? {load: async () => data.ki, change: preview} : null};
}
/* Für das Fenster der Mac-App: springt an eine Stelle, ohne die Seite neu zu laden, damit nichts Angefangenes verloren geht. */
const mount = (root, source) => { const app = new Shell(root, source); window.trbstfaZeigen = (area, mehr = {}) => { if (!VIEWS.some(([id]) => id === area)) return false; app.go(area, mehr); return true; }; return app; };
return {mount, serverSource, staticSource};
})();
