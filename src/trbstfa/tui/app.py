"""Ablauf der Oberfläche: Bereiche, Eingabezeile, Gespräch, Befehle.

Die Eingabezeile bleibt in jedem Bereich stehen. Wer im Markt auf eine Aktie schaut und fragt „warum steht hier ein
Kauf?“, muss nicht erklären, was „hier“ heißt: Der Denker erfährt, was gerade zu sehen ist.
"""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path

from rich.text import Text as Rich
from textual import events, on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.geometry import Size
from textual.message import Message
from textual.screen import ModalScreen
from textual.widget import Widget
from textual.widgets import Button, ContentSwitcher, Markdown, OptionList, Static, TextArea
from textual.widgets.option_list import Option

from .. import notes, settings, view
from ..assistant.home import Home
from ..assistant.providers import ChatConfig, create, read_config
from ..assistant.session import Done, Failure, ProposalReady, ProviderError, Session, Text, ToolFinished, ToolStarted
from ..assistant.tools import Toolbox, confirm, load_pending, save_pending
from ..zones import analyse
from . import pages
from .draw import change, day_name
from .theme import NIGHT, PALETTES, Palette, textual_theme

AREAS = (("talk", "Gespräch"), ("stand", "Stand"), ("journal", "Verlauf"), ("plan", "Plan"), ("market", "Markt"))
KEYS = {"talk": "↑ letzte Eingabe   / Befehle", "stand": "↑ ↓ blättern", "journal": "← → Auswahl   ↑ ↓ blättern",
        "plan": "↑ ↓ Aktie   Enter Kurse", "market": "← → Aktie   ↑ ↓ Zoom   Enter Browser"}
EXAMPLES = ("Ich habe 1.000 € und zwei Monate. Was ist drin, und was kann ich verlieren?",
            "Warum hat der Bot zuletzt gekauft oder verkauft, und stimmt die Idee dahinter noch?",
            "Wo verschenken wir gerade Rendite? Mach einen Vorschlag und teste ihn.")
COMMANDS = {"modell": "Sprachmodell wählen", "claude": "Claude Code mit unseren Werkzeugen öffnen", "codex": "Codex mit unseren Werkzeugen öffnen",
            "rundgang": "Den Denker jetzt alles prüfen lassen", "vorschlag": "Wartenden Vorschlag ansehen", "notizen": "Offene Notizen aus dem Chart beantworten",
            "chart": "Chart im Browser öffnen, z. B. /chart JPM", "neu": "Neues Gespräch", "thema": "Hell oder dunkel",
            "hilfe": "Alle Befehle und Tasten", "ende": "Beenden"}
SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"


class Paper(Widget):
    """Fläche, die ihre Zeilen aus einer Funktion (Breite, Farben) -> Zeilen bekommt."""

    def __init__(self, paint: Callable[[int, Palette], list[Rich]], **kwargs):
        super().__init__(**kwargs)
        self.paint, self._cache = paint, (None, [])

    def set(self, paint: Callable[[int, Palette], list[Rich]]) -> None:
        self.paint = paint
        self.repaint()

    def repaint(self) -> None:
        self._cache = (None, [])
        self.refresh(layout=True)

    def _lines(self, width: int) -> list[Rich]:
        key = (width, self.app.theme)
        if self._cache[0] != key:
            self._cache = (key, self.paint(max(20, width), self.app.palette))
        return self._cache[1]

    def get_content_height(self, container: Size, viewport: Size, width: int) -> int:
        return max(1, len(self._lines(width)))

    def render(self) -> Rich:
        return Rich("\n", no_wrap=True).join(self._lines(self.content_size.width))


class Sheet(Widget):
    """Fläche in Fenstergröße (Chart)."""

    def __init__(self, paint: Callable[[int, int, Palette], list[Rich]], **kwargs):
        super().__init__(**kwargs)
        self.paint = paint

    def render(self) -> Rich:
        return Rich("\n", no_wrap=True).join(self.paint(self.content_size.width, self.content_size.height, self.app.palette))


class Head(Widget):
    """Zeitungskopf mit Depotstand und den Bereichen."""

    def render(self) -> Rich:
        app, p, width = self.app, self.app.palette, self.content_size.width
        s, now = app.snapshot, datetime.now(view.VIENNA)
        left = Rich.assemble(("TRB-STFA", f"bold {p.accent}"), (f"   {day_name(now)} {now.year}, {now:%H:%M}" if width >= 90 else "", p.dim))
        right = Rich.assemble((f"{settings.number(s.total, 2)} $  ", f"bold {p.text}"), change(s.return_pct, p)) if s.exists else Rich("noch kein Depot", p.dim)
        first = Rich.assemble(left, " " * max(1, width - left.cell_len - right.cell_len), right)
        tabs = Rich()
        self.spots = []
        for key, name in AREAS:
            start = tabs.cell_len
            tabs.append(f" {name} ", f"bold {p.ground} on {p.accent}" if key == app.area else p.text)
            self.spots.append((start, tabs.cell_len, key))
            tabs.append(" ")
        state = ("", p.dim)
        if s.exists:
            state = ("Bot steht", p.loss) if s.stale else ("Bot läuft", p.gain)
        status = Rich.assemble(("Spielgeld   ", p.dim), state) if width >= 80 else Rich()
        second = Rich.assemble(tabs, " " * max(1, width - tabs.cell_len - status.cell_len), status)
        return Rich("\n", no_wrap=True).join([first, Rich("═" * width, p.rule), second, Rich("─" * width, p.rule)])

    def on_click(self, event: events.Click) -> None:
        x = event.x - self.styles.padding.left
        if event.y == 2:
            for start, end, key in self.spots:
                if start <= x < end:
                    self.app.show(key)


class Composer(TextArea):
    """Eingabezeile. Enter sendet, Umschalt+Enter macht eine neue Zeile. Leer steuern die Pfeiltasten den Bereich."""

    class Sent(Message):
        def __init__(self, text: str):
            super().__init__()
            self.text = text

    class Key(Message):
        def __init__(self, key: str):
            super().__init__()
            self.key = key

    async def _on_key(self, event: events.Key) -> None:
        if event.key == "enter":
            event.prevent_default().stop()
            text = self.text.strip()
            self.post_message(self.Sent(text) if text else self.Key("enter"))
            if text:
                self.clear()
        elif event.key in ("shift+enter", "ctrl+j", "alt+enter"):
            event.prevent_default().stop()
            self.insert("\n")
        elif not self.text and event.key in ("up", "down", "left", "right", "pageup", "pagedown", "home", "end"):
            event.prevent_default().stop()
            self.post_message(self.Key(event.key))
        elif event.key in ("pageup", "pagedown"):
            event.prevent_default().stop()
            self.post_message(self.Key(event.key))
        else:
            await super()._on_key(event)


class Example(Static):
    def __init__(self, text: str):
        super().__init__(Rich.assemble(("› ", "bold"), text), classes="example")
        self.text = text

    def on_click(self) -> None:
        self.app.submit(self.text)


class Steps(Static):
    """Was der Denker gerade nachsieht, eine Zeile je Schritt."""

    def __init__(self):
        super().__init__(classes="steps")
        self.rows: dict[str, tuple[str, str]] = {}

    def update_step(self, key: str, state: str, text: str) -> None:
        self.rows[key] = (state, text)
        p = self.app.palette
        mark = {"läuft": ("· ", p.accent), "gut": ("✓ ", p.gain), "schlecht": ("✗ ", p.loss)}
        self.update(Rich("\n").join(Rich.assemble(mark[s], (t, p.dim)) for s, t in self.rows.values()))


class Card(Vertical):
    """Vorschlag für neue Einstellungen. Wirkt erst, wenn der Mensch hier zustimmt."""

    BINDINGS = [Binding("left,right", "other"), Binding("up,escape", "back")]

    def __init__(self, proposal: settings.Proposal):
        super().__init__()
        self.proposal, self.step = proposal, 1

    def compose(self) -> ComposeResult:
        yield Paper(lambda w, p: pages.proposal_lines(self.proposal, w, p), id="content")
        with Horizontal(classes="buttons"):
            yield Button("Übernehmen", classes="yes", id="yes")
            yield Button("Verwerfen", id="no")

    @on(Button.Pressed)
    def pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id == "yes" and self.proposal.needs_risk_ack and self.step == 1:
            self.step = 2
            level = self.proposal.new.risk_level
            self.query_one(Paper).set(lambda w, p: [*pages.proposal_lines(self.proposal, w, p), Rich(), *pages.wrap(
                f"Stufe {level} heißt: Große Verluste bis zum Totalverlust sind möglich und nicht selten. Setz nur ein, was du ganz verlieren kannst.", w, f"bold {p.loss}")])
            event.button.label = "Verstanden, übernehmen"
            event.button.refresh(layout=True)
            return
        self.app.decide(self, event.button.id == "yes")

    def action_other(self) -> None:
        self.query_one("#no" if self.query_one("#yes").has_focus else "#yes").focus()

    def action_back(self) -> None:
        self.app.query_one(Composer).focus()

    def finish(self, text: str) -> None:
        self.query_one(".buttons").remove()
        self.query_one(Paper).set(lambda w, p: [*pages.proposal_lines(self.proposal, w, p), Rich(), Rich(text, f"bold {p.accent}")])


class Picker(ModalScreen):
    """Auswahlliste über der Seite."""

    BINDINGS = [Binding("escape", "dismiss(None)", "Abbrechen")]

    def __init__(self, title: str, help_text: str, options: list[tuple[str, str, str]]):
        super().__init__()
        self.head, self.help_text, self.options = title, help_text, options

    def compose(self) -> ComposeResult:
        p = self.app.palette
        with Vertical():
            yield Static(self.head, classes="title")
            yield OptionList(*[Option(Rich.assemble((name, f"bold {p.text}"), "\n", (text, p.dim)) if text else Rich(name), id=key)
                               for key, name, text in self.options])
            yield Static(self.help_text, classes="help")

    @on(OptionList.OptionSelected)
    def chosen(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option_id)


class TrbStfa(App):
    CSS_PATH = "style.tcss"
    TITLE = "TRB-STFA"
    ENABLE_COMMAND_PALETTE = False
    HORIZONTAL_BREAKPOINTS = [(0, "-narrow"), (100, "-medium"), (124, "-wide")]
    BINDINGS = [Binding("tab", "next_area(1)", priority=True), Binding("shift+tab", "next_area(-1)", priority=True),
                Binding("escape", "stop", priority=False), Binding("ctrl+c", "leave", priority=True), Binding("ctrl+q", "quit", priority=True)]

    def __init__(self, home: Home, bars: view.Bars | None = None, provider=None):
        super().__init__()
        self.home, self.bars = home, bars or view.Bars(home.state)
        self.snapshot, self.config = view.snapshot(home.state), self._read_settings()
        self.toolbox = Toolbox(home, self.bars)
        self.session: Session | None = None
        self._provider = provider           # nur für Tests vorgegeben
        self.area, self.busy, self.cancelled = "talk", False, False
        self.said: list[str] = []
        self.filter, self.symbol, self.zoom, self.row = 0, None, 3, 0
        self.plans: dict[str, tuple[float, list[dict]]] = {}
        self.markets: dict[str, tuple[list, dict]] = {}
        self.problems: dict[str, str] = {}
        self._tick, self._leaving = 0, 0.0
        self._known_notes = {n["id"] for n in notes.open_notes(home.notes)}  # ältere Notizen beantwortet /notizen
        for p in PALETTES.values():
            self.register_theme(textual_theme(p))
        saved = view.load(self._prefs, {}).get("thema")
        self.theme = saved if saved in PALETTES else NIGHT.name

    @property
    def palette(self) -> Palette:
        return PALETTES.get(self.theme, NIGHT)

    @property
    def _prefs(self) -> Path:
        return self.home.data / "oberflaeche.json"

    def _read_settings(self) -> settings.Settings:
        try:
            return settings.read(self.home.config)
        except (OSError, ValueError):
            return settings.Settings()

    @property
    def symbols(self) -> list[str]:
        held = [q.symbol for q in self.snapshot.positions]
        return held + [s for s in self.snapshot.watchlist if s not in held]

    # Aufbau

    def compose(self) -> ComposeResult:
        yield Head(id="head")
        with ContentSwitcher(initial="talk", id="body"):
            with Horizontal(id="talk"):
                yield VerticalScroll(id="log", can_focus=False)
                yield Paper(lambda w, p: pages.side(self.snapshot, self.config, w, p) if self.snapshot.exists else [], id="margin")
            with VerticalScroll(id="stand", classes="page", can_focus=False):
                yield Paper(lambda w, p: pages.stand(self.snapshot, self.config, self.home, min(w, 116), p))
            with VerticalScroll(id="journal", classes="page", can_focus=False):
                yield Paper(lambda w, p: pages.journal_lines(pages.journal(self.home, self.snapshot), pages.FILTERS[self.filter], min(w, 116), p))
            with Horizontal(id="plan"):
                with VerticalScroll(id="plan-list", classes="page", can_focus=False):
                    yield Paper(self._paint_plan)
                with VerticalScroll(id="plan-detail", classes="page", can_focus=False):
                    yield Paper(self._paint_plan_detail)
            with Horizontal(id="market"):
                yield Sheet(self._paint_market, id="market-chart")
                with VerticalScroll(id="market-notes", classes="page", can_focus=False):
                    yield Paper(self._paint_notes)
        with Vertical(id="foot"):
            with Horizontal(id="line"):
                yield Static("›", id="caret")
                yield Composer(placeholder="Sag mir, was du vorhast, oder frag mich etwas", compact=True, highlight_cursor_line=False)
            yield Static(id="hints")

    async def on_mount(self) -> None:
        await self._opening()
        self.query_one(Composer).focus()
        self.set_interval(20, self._reload)
        self.set_interval(5, self._new_notes)
        self.set_interval(0.1, self._spin)
        self._hints()
        self._load_plans()

    async def _opening(self) -> None:
        log = self.query_one("#log")
        await log.remove_children()
        await log.mount(Paper(lambda w, p: pages.opening(self.snapshot, pages.waiting_for_you(self.home, self.snapshot), w, p,
                                                             max(4, min(12, self.size.height - 28)), self.plans), id="opening"),
                        *[Example(text) for text in EXAMPLES])

    # Bereiche

    def show(self, area: str) -> None:
        self.area = area
        self.query_one("#body", ContentSwitcher).current = area
        self.query_one(Head).refresh()
        self.query_one(Composer).focus()
        self._hints()
        if area == "plan":
            self._load_plans()
        elif area == "market":
            self.symbol = self.symbol or next(iter(self.symbols), None)
            if self.symbol:
                self._load_market(self.symbol)

    def action_next_area(self, step: int) -> None:
        if isinstance(self.screen, Picker):
            return
        text = self.query_one(Composer).text
        if text.startswith("/") and step == 1:  # Tab ergänzt einen angefangenen Befehl
            found = [c for c in COMMANDS if c.startswith(text[1:].lower())]
            if found:
                self.query_one(Composer).load_text(f"/{found[0]} ")
                self.query_one(Composer).move_cursor((0, len(found[0]) + 2))
            return
        names = [k for k, _ in AREAS]
        self.show(names[(names.index(self.area) + step) % len(names)])

    def on_descendant_focus(self) -> None:
        self._hints()

    @on(Composer.Key)
    def area_key(self, event: Composer.Key) -> None:
        key = event.key
        scroll = {"talk": "#log", "stand": "#stand", "journal": "#journal", "plan": "#plan-detail", "market": "#market-notes"}[self.area]
        page = self.query_one(scroll, VerticalScroll)
        if key in ("pageup", "pagedown", "home", "end"):
            {"pageup": page.scroll_page_up, "pagedown": page.scroll_page_down, "home": page.scroll_home, "end": page.scroll_end}[key]()
        elif self.area == "talk" and key == "up" and self.said:
            box = self.query_one(Composer)
            box.load_text(self.said[-1])
            box.move_cursor(box.document.end)
        elif self.area == "talk" and key == "down" and self.query("Card #yes"):
            self.query("Card #yes").last().focus()
        elif self.area in ("stand", "journal") and key in ("up", "down"):
            page.scroll_relative(y=3 if key == "down" else -3, animate=False)
        elif self.area == "journal" and key in ("left", "right"):
            self.filter = (self.filter + (1 if key == "right" else -1)) % len(pages.FILTERS)
            self._repaint("#journal")
            page.scroll_home(animate=False)
        elif self.area == "plan" and self.plans:
            if key in ("up", "down"):
                self.row = max(0, min(len(self.plans) - 1, self.row + (1 if key == "down" else -1)))
                self._repaint("#plan-list", "#plan-detail")
                page.scroll_home(animate=False)
                self.query_one("#plan-list", VerticalScroll).scroll_to(y=max(0, self.row - 5), animate=False)
            elif key == "enter":
                self.symbol = pages.plan_rows(self.plans)[self.row][0]
                self.show("market")
        elif self.area == "market" and self.symbol:
            if key in ("left", "right"):
                names = self.symbols if self.symbol in self.symbols else [self.symbol, *self.symbols]
                self.symbol = names[(names.index(self.symbol) + (1 if key == "right" else -1)) % len(names)]
                self._load_market(self.symbol)
            elif key in ("up", "down"):
                self.zoom = max(0, min(len(pages.ZOOMS) - 1, self.zoom + (1 if key == "down" else -1)))
                self.query_one("#market-chart").refresh()
            elif key == "enter":
                self._open_chart(self.symbol)

    def _repaint(self, *where: str) -> None:
        for selector in where:
            for paper in self.query(f"{selector} Paper").results(Paper):
                paper.repaint()

    def _paint_plan(self, width: int, p: Palette) -> list[Rich]:
        lines = [pages.heading("Was der Bot als Nächstes tut", width, p), Rich()]
        if not self.plans:
            return lines + [Rich("Kurse werden geladen …" if self.symbols and not self.problems else "Keine Kursdaten.", p.dim)]
        held = {q.symbol for q in self.snapshot.positions}
        lines += [pages.plan_line(sym, price, row, sym in held, width, i == self.row, p) for i, (sym, price, row) in enumerate(pages.plan_rows(self.plans))]
        missing = [s for s in self.symbols if s not in self.plans]
        lines += [Rich(), Rich.assemble(("● ", p.gain), ("im Portfolio   ", p.dim), ("% bis zum Auslösekurs", p.dim))]
        if missing:
            lines += pages.wrap(f"Ohne Kursdaten: {', '.join(missing)}" if self.problems else f"Lädt noch: {', '.join(missing)}", width, p.dim)
        return lines

    def _paint_plan_detail(self, width: int, p: Palette) -> list[Rich]:
        rows = pages.plan_rows(self.plans)
        if not rows:
            return []
        symbol = rows[min(self.row, len(rows) - 1)][0]
        return pages.plan_detail(symbol, self.plans[symbol][1], view.strategies(self.home.state, symbol),
                                 any(q.symbol == symbol for q in self.snapshot.positions), width, p)

    def _paint_market(self, width: int, height: int, p: Palette) -> list[Rich]:
        if self.symbol in self.markets:
            bars, zones = self.markets[self.symbol]
            return pages.market_chart(self.symbol, bars, zones, self.snapshot, self.zoom, width, height, p)
        if self.symbol in self.problems:
            return [Rich(self.symbol, f"bold {p.text}"), Rich(), *pages.wrap(f"Keine Kursdaten: {self.problems[self.symbol]}", width, p.dim)]
        return [Rich(f"{self.symbol or 'Noch keine Aktie'} {'lädt …' if self.symbol else ''}", p.dim)]

    def _paint_notes(self, width: int, p: Palette) -> list[Rich]:
        return pages.market_notes(self.markets[self.symbol][1], width, p) if self.symbol in self.markets else []

    @work(thread=True, exclusive=True, group="plan")
    def _load_plans(self) -> None:
        for symbol in self.symbols:
            try:
                bars = self.bars.get(symbol)
                found = (bars[-1].close, view.next_actions(self.home.state, symbol, bars))
            except Exception as exc:  # noqa: BLE001  (Netzfehler einer Aktie soll die anderen nicht aufhalten)
                self.problems[symbol] = str(exc)[:200]
                self.call_from_thread(self._repaint, "#plan-list")
                continue
            self.problems.pop(symbol, None)
            self.call_from_thread(self._got_plan, symbol, found)

    def _got_plan(self, symbol: str, found: tuple[float, list[dict]]) -> None:
        self.plans = {**self.plans, symbol: found}
        self._repaint("#plan-list", "#plan-detail")
        for paper in self.query("#opening").results(Paper):
            paper.repaint()

    @work(thread=True, exclusive=True, group="market")
    def _load_market(self, symbol: str) -> None:
        try:
            bars = self.bars.get(symbol)
            found = (bars, analyse(bars))
        except Exception as exc:  # noqa: BLE001
            self.problems[symbol] = str(exc)[:200]
            found = None
        self.call_from_thread(self._got_market, symbol, found)

    def _got_market(self, symbol: str, found: tuple | None) -> None:
        if found:
            self.markets[symbol] = found
        self.query_one("#market-chart").refresh()
        self._repaint("#market-notes")

    @work(thread=True, exclusive=True, group="reload")
    def _reload(self) -> None:
        fresh, cfg = view.snapshot(self.home.state), self._read_settings()
        self.call_from_thread(self._got_snapshot, fresh, cfg)

    def _got_snapshot(self, fresh: view.Snapshot, cfg: settings.Settings) -> None:
        self.snapshot, self.config = fresh, cfg
        self.query_one(Head).refresh()
        for paper in self.query(Paper):
            if not isinstance(paper.parent, Card):
                paper.repaint()

    def _new_notes(self) -> None:
        """Eine Notiz, die gerade im Chart entsteht, geht gleich an den Denker. Seine Antwort steht dann dort und hier."""
        if self.busy or not (self.session or self._provider or self._chat_config().provider):
            return
        fresh = next((n for n in notes.open_notes(self.home.notes) if n["id"] not in self._known_notes), None)
        if fresh:
            self._known_notes.add(fresh["id"])
            about = f" zu {fresh['symbol']}" if fresh.get("symbol") else ""
            self.submit(fresh["text"], label=f"Notiz im Chart{about}: ", extra=f"Diese Nachricht ist eine Notiz, die der Anwender gerade im Chart{about} "
                        f"hinterlassen hat (id {fresh['id']}). Mit notizen_lesen siehst du, was dort zu sehen war. Antworte mit notiz_beantworten direkt "
                        "an der Notiz und hier in einem Satz.")

    # Fußzeile

    def _hints(self) -> None:
        p, width = self.palette, max(20, self.size.width - 4)
        text = self.query_one(Composer).text
        if self.busy:
            left = Rich.assemble((SPINNER[self._tick % len(SPINNER)], p.accent), " hält an …" if self.cancelled else " denkt nach   Esc bricht ab")
        elif text.startswith("/"):
            word = text[1:].split(" ")[0].lower()
            left = Rich("   ").join(Rich.assemble((f"/{c}", p.accent), f" {t}" if len(word) > 1 else "") for c, t in COMMANDS.items() if c.startswith(word))
        elif isinstance(self.focused, Button):
            left = Rich("← → wählen   Enter bestätigt   Esc zurück")
        elif self.area == "talk" and self.query("Card #yes"):
            left = Rich("Tab Bereich   ↓ Vorschlag beantworten   / Befehle")
        else:
            left = Rich(f"Tab Bereich   {KEYS[self.area]}")
        model = self._model_name()
        left.truncate(max(10, width - len(model) - 2), overflow="ellipsis")
        self.query_one("#hints", Static).update(Rich.assemble(left, " " * max(1, width - left.cell_len - len(model)), model))

    def _model_name(self) -> str:
        if self.session:
            return f"{self.session.provider.label}, {self.session.provider.billing}"
        cfg = self._chat_config()
        names = {"chatgpt": "ChatGPT-Abo", "anthropic": cfg.model or "Claude", "openai_compatible": cfg.model}
        return names.get(cfg.provider, "kein Modell gewählt: /modell")

    def _chat_config(self) -> ChatConfig:
        try:
            return read_config(self.home.config)
        except (OSError, ValueError):
            return ChatConfig("")

    def _spin(self) -> None:
        if self.busy:
            self._tick += 1
            self._hints()

    @on(TextArea.Changed)
    def typed(self) -> None:
        self._hints()

    def on_resize(self) -> None:
        self._hints()

    # Gespräch

    async def _say(self, *widgets: Widget) -> None:
        log = self.query_one("#log", VerticalScroll)
        for w in (*self.query("#opening"), *self.query(Example)):
            await w.remove()
        await log.mount(*widgets)
        log.scroll_end(animate=False)
        log.anchor()

    async def notice(self, text: str, hint: str = "", bad: bool = False) -> None:
        p = self.palette
        await self._say(Static(Rich.assemble(text, *([("\n" + hint, p.dim)] if hint else [])), classes=f"notice{' bad' if bad else ''}"))
        if self.area != "talk":
            self.show("talk")

    @on(Composer.Sent)
    def sent(self, event: Composer.Sent) -> None:
        self.submit(event.text)

    @work
    async def submit(self, text: str, label: str = "", extra: str = "") -> None:
        """`label` und `extra` gehören zu Notizen: Herkunft für die Anzeige und Hinweis für den Denker."""
        if text.startswith("/") and not label:
            await self._command(*text[1:].strip().partition(" ")[::2])
            return
        if self.busy:
            await self.notice("Ich bin noch bei der letzten Frage.", "Esc bricht sie ab.")
            return
        if not label:
            self.said.append(text)
        if not self.session and not await self._connect():
            if not label:
                self.query_one(Composer).load_text(text)
            return
        if seen := extra or self._what_is_visible():
            self.session.note(seen)
        await self._say(Static(Rich.assemble(("› ", "bold"), (label, self.palette.dim), text), classes="user"))
        if not label:
            self.show("talk")
        self.busy, self.cancelled = True, False
        self._answer(self.session, text)

    def _what_is_visible(self) -> str:
        if self.area == "market" and self.symbol:
            return f"Der Anwender sieht gerade den Chart von {self.symbol}, letzte {pages.ZOOMS[self.zoom]} Tage."
        if self.area == "plan" and self.plans:
            return f"Der Anwender sieht gerade den Plan des Bots, ausgewählt ist {pages.plan_rows(self.plans)[self.row][0]}."
        return {"stand": "Der Anwender sieht gerade den Stand des Depots.", "journal": "Der Anwender sieht gerade den Verlauf."}.get(self.area, "")

    @work(thread=True, exclusive=True, group="answer")
    def _answer(self, session: Session, text: str) -> None:
        """Holt die Antwort im Hintergrund. Alles, was die Oberfläche ändert, läuft über call_from_thread."""
        call = self.call_from_thread
        stream = steps = None
        run = session.send(text)
        try:
            for event in run:
                if self.cancelled:
                    run.close()
                    call(self.notice, "Abgebrochen.", "Die Frage und die halbe Antwort sind aus dem Gespräch gestrichen.")
                    break
                if isinstance(event, Text):
                    if stream is None:
                        steps = call(self._close_steps, steps)
                        stream = call(self._open_reply)
                    call(stream.write, event.text)
                    continue
                if stream is not None:
                    call(stream.stop)
                    stream = None
                if isinstance(event, (ToolStarted, ToolFinished)):
                    if steps is None:
                        steps = call(self._open_steps)
                    state = "läuft" if isinstance(event, ToolStarted) else "gut" if event.ok else "schlecht"
                    extra = pages.tool_summary(event.call.name, event.call.args)
                    if state == "schlecht":
                        extra = event.result[:140]
                    call(steps.update_step, event.call.id, state, event.label + (f": {extra}" if extra else ""))
                elif isinstance(event, ProposalReady):
                    save_pending(self.home, event.proposal)  # geht auch beim Schließen des Fensters nicht verloren
                    call(self._say, Card(event.proposal))
                    steps = None
                elif isinstance(event, Failure):
                    call(self.notice, f"{event.message}.", f"{event.hint}." if event.hint else "", True)
                elif isinstance(event, Done) and event.note:
                    call(self.notice, event.note)
        finally:
            if stream is not None:
                call(stream.stop)
            call(self._answered)

    async def _open_reply(self):
        reply = Markdown()
        await self._say(reply)
        return Markdown.get_stream(reply)

    async def _open_steps(self) -> Steps:
        steps = Steps()
        await self._say(steps)
        return steps

    def _close_steps(self, steps: Steps | None) -> None:
        if steps is not None:
            steps.add_class("gap")

    def _answered(self) -> None:
        self.busy = False
        self._hints()
        self._reload()

    def action_stop(self) -> None:
        if self.busy:
            self.cancelled = True
            self._hints()

    def action_leave(self) -> None:
        """Strg+C kopiert eine Markierung, leert die Eingabe und beendet erst beim zweiten Mal."""
        box, now = self.query_one(Composer), datetime.now(timezone.utc).timestamp()
        if selected := self.screen.get_selected_text() or box.selected_text:
            self.copy_to_clipboard(selected)
        elif box.text:
            box.clear()
        elif now - self._leaving < 2:
            self.exit()
        else:
            self._leaving = now
            self.query_one("#hints", Static).update("Noch einmal Strg+C zum Beenden")

    def decide(self, card: Card, accepted: bool) -> None:
        if accepted:
            try:
                confirm(self.home, card.proposal, risk_ack=card.step == 2)
            except (OSError, ValueError) as exc:
                card.finish(f"Nicht übernommen: {exc}")
                return
            card.finish("Übernommen. Gilt ab dem nächsten Durchlauf des Bots.")
        else:
            card.finish("Verworfen. Es bleibt alles, wie es war.")
        self.home.pending.unlink(missing_ok=True)
        if self.session:
            self.session.note(f"Der Anwender hat den Vorschlag {'bestätigt, er gilt jetzt' if accepted else 'verworfen, es hat sich nichts geändert'}.")
        self.query_one(Composer).focus()
        self._reload()

    # Sprachmodell

    async def _connect(self) -> bool:
        """Verbindet das gewählte Modell. Ohne Wahl öffnet sich die Auswahl."""
        try:
            provider = self._provider or (create(self._chat_config()) if self._chat_config().provider else None)
        except ProviderError as exc:
            await self.notice(f"{exc}.", f"{exc.hint}. Oder ein anderes Modell wählen: /modell" if exc.hint else "", True)
            return False
        if provider is None:
            return await self._choose_model()
        self.session = Session(provider, self.toolbox)
        self._hints()
        return True

    async def _choose_model(self) -> bool:
        local = await self.run_worker(_local_models, thread=True).wait()
        options = [("chatgpt", "ChatGPT-Abo", "Anmelden im Browser, kein API-Schlüssel. Zählt auf dein Kontingent"),
                   ("anthropic", "Claude über die API", "Opus 5.6, der stärkste Denker. Abgerechnet über dein API-Guthaben. Daten bleiben 30 Tage bei Anthropic"),
                   *[(f"local:{m}", f"{m} auf diesem Rechner", "Kostenlos und privat, denkt aber deutlich weniger weit") for m in local[:6]],
                   ("claude", "Claude Code öffnen", "Mit deinem Claude-Abo, im Programm von Anthropic. Zurück hierher mit /exit"),
                   ("codex", "Codex öffnen", "Mit deinem ChatGPT-Abo, im Programm von OpenAI. Zurück hierher mit /quit")]
        choice = await self.push_screen_wait(Picker("Womit soll der Denker denken?", "↑ ↓ wählen, Enter übernimmt, Esc schließt. Später ändern mit /modell", options))
        if choice in (None, "claude", "codex"):
            if choice:
                await self._outside(choice)
            return False
        if choice == "chatgpt" and not await self._chatgpt_login():
            return False
        provider, _, model = choice.partition(":")
        values = {"local": ("openai_compatible", model, LOCAL_URL)}.get(provider, (provider, "", ""))
        settings.set_values(self.home.config, [("chat", k, f'"{v}"') for k, v in zip(("provider", "model", "base_url"), values)])
        self.session = self._provider = None
        return await self._connect()

    async def _chatgpt_login(self) -> bool:
        from ..assistant.chatgpt_login import Login
        login = Login()
        if login.signed_in:
            return True
        await self.notice("Der Browser öffnet sich. Melde dich dort mit deinem ChatGPT-Konto an.", "Ich warte hier bis zu fünf Minuten.")

        def sign_in() -> str | ProviderError:
            try:
                return login.sign_in(show=lambda url: self.call_from_thread(self.copy_to_clipboard, url))
            except ProviderError as exc:
                return exc
        result = await self.run_worker(sign_in, thread=True).wait()
        if isinstance(result, ProviderError):
            await self.notice(f"{result}.", result.hint, True)
            return False
        await self.notice(f"Angemeldet{f' als {result}' if result else ''}.", "Den Verbrauch zeigt ChatGPT unter Einstellungen, Nutzung.")
        return True

    async def _outside(self, program: str) -> None:
        """Claude Code oder Codex im selben Terminal. Danach geht es hier weiter."""
        from ..assistant.launch import prepare
        try:
            args, folder = prepare(program, self.home, [])
        except ProviderError as exc:
            await self.notice(f"{exc}.", exc.hint, True)
            return
        with self.suspend():
            subprocess.run(args, cwd=folder, check=False)
        self._reload()

    # Befehle

    async def _command(self, name: str, rest: str) -> None:
        name, rest = name.lower(), rest.strip()
        areas = {label.lower(): key for key, label in AREAS}
        if name in areas:
            if name == "markt" and rest:
                self.symbol = rest.upper()
            self.show(areas[name])
        elif name in ("ende", "quit", "exit"):
            self.exit()
        elif name == "thema":
            self.theme = next(n for n in PALETTES if n != self.theme)
            self.home.data.mkdir(parents=True, exist_ok=True)
            self._prefs.write_text(pages.dump({"thema": self.theme}))
            self._got_snapshot(self.snapshot, self.config)
            self._hints()
        elif name == "neu":
            self.session = None
            await self._opening()
            self.show("talk")
        elif name == "modell":
            await self._choose_model()
        elif name in ("claude", "codex"):
            await self._outside(name)
        elif name == "chart":
            self._open_chart(rest.upper() or self.symbol)
        elif name == "vorschlag":
            waiting = load_pending(self.home)
            await (self._say(Card(waiting)) if waiting else self.notice("Es wartet kein Vorschlag."))
            self.show("talk")
        elif name == "notizen":
            self.submit("Lies meine offenen Notizen aus dem Chart, beantworte sie dort und fass mir hier kurz zusammen, was wichtig ist.")
        elif name == "rundgang":
            self.submit("Mach jetzt einen Rundgang: Sieh dir das ganze System an, prüfe, was funktioniert und was nicht, teste Ideen und stell um, was "
                        "sich lohnt. Sag mir am Ende kurz, was du gesehen, getan und bewusst gelassen hast.")
        else:
            rows = [f"/{c:<11}{t}" for c, t in COMMANDS.items()] + ["", "/stand, /verlauf, /plan, /markt JPM   springt in den Bereich",
                    "Tab wechselt den Bereich, Esc bricht eine Antwort ab, Umschalt+Enter macht eine neue Zeile."]
            await self.notice("Befehle" if name == "hilfe" else f"Den Befehl /{name} gibt es nicht.", "\n".join(rows))

    @work
    async def _open_chart(self, symbol: str | None) -> None:
        """Der ausführliche Chart läuft im Browser. Fehlt das Modul, öffnet sich das Dashboard."""
        try:
            chart = import_module("trbstfa.chart")
            address = await self.run_worker(lambda: chart.open_chart(self.home.state, symbol, watchlist=self.symbols), thread=True).wait()
        except ImportError:
            page = self.home.state / "dashboard.html"
            if not page.exists():
                await self.notice("Der Chart ist noch nicht da.", "Erzeugen mit: trbstfa dashboard")
                return
            self.open_url(page.as_uri())
            address = str(page)
        except Exception as exc:  # noqa: BLE001
            await self.notice("Der Chart ließ sich nicht öffnen.", str(exc)[:200], True)
            return
        self.query_one("#hints", Static).update(f"Im Browser geöffnet: {address}")


LOCAL_URL = "http://127.0.0.1:11434/v1"


def _local_models() -> list[str]:
    """Modelle, die Ollama auf diesem Rechner bereithält."""
    import json
    import urllib.request
    try:
        with urllib.request.urlopen(f"{LOCAL_URL}/models", timeout=2) as response:
            return [m["id"] for m in json.loads(response.read()).get("data", [])]
    except (OSError, ValueError, KeyError):
        return []


def run_app(home: Home) -> None:
    TrbStfa(home).run()
