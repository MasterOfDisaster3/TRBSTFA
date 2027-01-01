"""Dauerbetrieb auf einem eigenen Rechner (z. B. Laptop): `trbstfa watch`.

Takt (Wiener Zeit):
- Mo–Fr 08:00–22:00: alle `interval` Sekunden aktueller Kurs, Stop-Loss/Take-Profit, neue Nachrichten;
  alle `decide_minutes` Minuten zusätzlich Strategie-Entscheidung mit dem aktuellen Kurs.
- Mo–Fr ab 22:15: einmal Tagesabschluss mit offiziellem Schlusskurs, danach Strategie-Labor
  (Backtest-Gegenprüfung des ganzen Repertoires, Ideen des Sprachmodells falls angebunden).
- Sonst alle 30 Minuten Nachrichten prüfen.
- Aktien mit strukturellen Nachrichten werden beim nächsten Durchlauf im Labor neu geprüft.

Gehandelt wird beim Broker aus config.toml. Sein Konto liegt in state (Paper Trading) oder in data/konten/<Broker>, siehe broker/accounts.py.
Liegt der Zustandsordner in einem Git-Worktree des Branches paper-state, wird nach jedem Durchlauf
committet und gepusht. GitHub Actions springt nur ein, wenn der Rechner länger als 30 Minuten schweigt.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import betrieb, notify, testbetrieb, twelve, universe
from .broker import accounts
from .config import Config
from .data import fetch_bars, fetch_events, fetch_intraday, fetch_live
from .news import fetch_news
from .paper_runner import Report, _load, _save, run_lab, run_paper_step
from .paths import account_dir, broker_of, data_dir
from .risk_profile import watchlist_for
from .schedule import next_evaluation

VIENNA = ZoneInfo("Europe/Vienna")
LAPTOP, LAPTOP_SILENT = "trbstfa-laptop", 1800
RETRY, RETRIES = 30, 4  # Sekunden und Versuche ohne Kurse. Nach dem Einschalten ist der Bot oft schneller als das WLAN.
NO_PRICES = "ohne Kurse, Tagesabschluss folgt"


def brain_from_config(path: str | Path | None):
    """Sprachmodell aus config.toml (z. B. lokal über Ollama). Ohne Datei oder bei rule_based: None."""
    if not path or not Path(path).exists():
        return None
    from .brain.adapters import create_brain
    from .config import load_config
    cfg = load_config(path)
    if cfg.brain.provider == "rule_based":
        return None
    return create_brain(cfg.brain.provider, cfg.brain.model, cfg.brain.api_key_env, cfg.brain.base_url)


def _git(state: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(state), *args], capture_output=True, text=True, timeout=120)


def sync_down(state: Path) -> None:
    """Hat GitHub in der Zwischenzeit übernommen, dessen Stand übernehmen."""
    if not (state / ".git").exists():
        return
    _git(state, "fetch", "--quiet", "origin", "paper-state:refs/remotes/origin/paper-state")
    if _git(state, "merge-base", "--is-ancestor", "refs/remotes/origin/paper-state", "HEAD").returncode != 0:
        _git(state, "reset", "--quiet", "--hard", "refs/remotes/origin/paper-state")


def without_headlines(runner: dict) -> dict:
    """Schlagzeilen gehören den Medien und dürfen nicht in den öffentlichen Branch. Einschätzung und Begründung bleiben."""
    return {**runner, "news_log": [{**n, "headlines": []} for n in runner.get("news_log", [])]}


def public_texts(state: Path) -> dict[str, str]:
    """Dateien, die anders hochgeladen werden, als sie auf dem Rechner liegen. Das Sprachmodell zitiert Schlagzeilen manchmal in
    seiner Begründung, und die steht auch in Berichten. Deshalb fallen bekannte Titel überall weg."""
    runner = _load(state / "runner.json", {})
    titles = {h.get("title", "") for n in runner.get("news_log", []) for h in n.get("headlines", [])}
    titles = sorted((t for t in titles if len(t) >= 15), key=len, reverse=True)  # kurze Titel könnten gewöhnliche Wörter sein
    out = {}
    for path in sorted([*state.glob("*.json"), *state.glob("*.md")]):
        before = path.read_text(encoding="utf-8")
        after = json.dumps(without_headlines(runner), indent=2, ensure_ascii=False) if path.name == "runner.json" else before
        for title in titles:
            for written in (title, json.dumps(title, ensure_ascii=False)[1:-1], json.dumps(title)[1:-1]):
                after = after.replace(written, "…")
        if after != before:
            out[path.name] = after
    return out


def _stage(state: Path) -> bool:
    """Merkt alles zum Hochladen vor, ohne Schlagzeilen. Auf dem Rechner bleiben die Dateien vollständig."""
    _git(state, "add", "-A")
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in public_texts(state).items():
            public = Path(tmp) / name
            public.write_text(text, encoding="utf-8")
            blob = _git(state, "hash-object", "-w", str(public)).stdout.strip()
            if not blob or _git(state, "update-index", "--cacheinfo", f"100644,{blob},{name}").returncode != 0:
                return False
    return True


def sync_up(state: Path, label: str, who: str = LAPTOP) -> None:
    if not (state / ".git").exists():
        return
    if not _stage(state):
        print("Zustand nicht hochgeladen: Schlagzeilen ließen sich nicht entfernen", flush=True)
        return
    stamp = datetime.now(VIENNA).strftime("%Y-%m-%d %H:%M")
    if _git(state, "-c", f"user.name={who}", "-c", f"user.email={who}@users.noreply.github.com", "commit", "--quiet", "-m",
            f"{'Laptop' if who == LAPTOP else 'GitHub'} {label} {stamp}").returncode == 0:
        _git(state, "push", "--quiet", "origin", "HEAD:paper-state")  # abgelehnt, wenn der andere schneller war: dessen Stand gilt


def trading(now: datetime) -> bool:
    local = now.astimezone(VIENNA)
    return local.weekday() < 5 and 8 <= local.hour < 22


def pause(local: datetime, usual: float) -> float:
    """Sekunden bis zum nächsten Durchlauf. Läge der Tagesabschluss dazwischen, wacht der Bot pünktlich dafür auf."""
    return min(usual, (next_evaluation(local) - local).total_seconds() + 5)


def got_prices(account: Path, since: float) -> bool:
    """Hat der Durchlauf, der um since begann, Kurse für das ganze Portfolio bekommen?"""
    checked = (_load(account / "runner.json", {}).get("checked") or {}).get("time")
    return bool(checked) and datetime.fromisoformat(checked).timestamp() >= int(since)


def _reachable() -> bool:
    try:
        return bool(fetch_bars("SPY"))
    except Exception:
        return False


def _wait(seconds: float) -> None:
    """Wartet nach der Uhrzeit. Bei zugeklapptem Mac steht time.sleep still, der Bot würde die restliche Pause sonst nach dem Aufklappen nachholen."""
    end = time.time() + seconds
    while (rest := end - time.time()) > 0:
        time.sleep(min(rest, 10))


def last_close(now: datetime) -> str:
    """Der letzte Börsentag, dessen Tagesabschluss (ab 22:15 Wien) fällig ist. So holt ein Rechner, der abends schlief, ihn nach."""
    day = now.astimezone(VIENNA) - timedelta(hours=22, minutes=15)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day.date().isoformat()


def laptop_active(state: Path) -> bool:
    who, _, when = _git(state, "log", "-1", "--format=%cn|%ct", "refs/remotes/origin/paper-state").stdout.strip().partition("|")
    return who == LAPTOP and time.time() - int(when) < LAPTOP_SILENT


def stand_in(state: Path, base: list[str], minutes: int = 320, every: int = 900, decide_minutes: int = 60) -> bool:
    """Vertretung auf GitHub, solange der Rechner schweigt. Meldet er sich, pausiert sie. Sie endet erst, wenn er eine Stunde lang
    durchgehend arbeitet: Ein zugeklappter Laptop wacht zwischendurch für einen einzelnen Lauf auf. Sie endet auch bei
    Handelsschluss oder wenn die Zeit um ist. True: Es wird noch vertreten, ein neuer Lauf soll übernehmen."""
    from dataclasses import replace
    ends, last_decision, back_since = time.time() + minutes * 60, 0.0, None
    while True:
        started, now = time.time(), datetime.now(timezone.utc)
        sync_down(state)
        active = laptop_active(state)
        back_since = (back_since or started) if active else None
        local = now.astimezone(VIENNA)
        closing = local.weekday() < 5 and local.hour >= 22 and not active  # Tagesabschluss gehört noch zur Vertretung
        if closing and local.minute < 15 and local.hour == 22:
            time.sleep((15 - local.minute) * 60)
            continue
        if not (trading(now) or closing) or (active and started - back_since >= 3600):
            print("Vertretung beendet: " + ("Der Rechner arbeitet wieder" if trading(now) else "Handelsschluss"), flush=True)
            return False
        if started >= ends:
            return True
        if active:
            time.sleep(300)
            continue
        runner = _load(state / "runner.json", {})
        if runner.get("auslauf") and not _held(state):
            print("Vertretung beendet: Der Rechner handelt bei einem anderen Broker", flush=True)
            return False
        settings = settings_from_config("config.toml")
        settings = replace(settings, risk_level=runner.get("risk_level", settings.risk_level))  # config.toml liegt nur auf dem Rechner
        saved = universe.stored(state)
        symbols = with_holdings(state, with_marked(state, saved["aktien"] or base, saved["gesperrt"]))
        decide = started - last_decision >= decide_minutes * 60 - 5
        try:
            kind = cycle(state, symbols, None, decide, now, settings, auswahl={"ausgeschlossen": saved["gesperrt"], "aussteigen": []}
                         if saved["aktien"] else None)
            if decide:
                last_decision = started
            sync_up(state, kind, "trbstfa-bot")
            print(f"{now:%H:%M} UTC {kind}", flush=True)
        except Exception:
            traceback.print_exc()
        if closing:
            print("Vertretung beendet: Handelsschluss", flush=True)
            return False
        time.sleep(max(10, every - (time.time() - started)))


def settings_from_config(path: str | Path | None):
    """Risikostufe, Anlagehorizont, Verlustgrenze und Startkapital des Anwenders."""
    from .settings import Settings, read
    return read(path) if path else Settings()


def step_options(settings) -> dict:
    """Die Einstellungen als Argumente für `run_paper_step`."""
    return {"risk_level": settings.risk_level, "horizon_days": settings.horizon_days,
            "horizon_start": settings.horizon_start, "max_loss_pct": settings.max_loss_pct,
            "starting_cash": settings.starting_cash}


def _held(state: Path) -> list[str]:
    """Aktien im Portfolio und solche, zu denen beim Broker noch eine Order läuft."""
    book = _load(state / "broker.json", {})
    return list(dict.fromkeys([*book.get("positions", {}), *(o["symbol"] for o in book.get("auftraege", []))]))


def with_marked(state: Path, watchlist: list[str], excluded=()) -> list[str]:
    """Dazu die Versuchsaktien, die beim letzten Tagesabschluss ein Kaufsignal hatten."""
    return watchlist + [s for s in testbetrieb.marked(state) if s not in watchlist and s not in excluded]


def with_holdings(state: Path, watchlist: list[str]) -> list[str]:
    """Gehaltene Titel bleiben unter Beobachtung, auch wenn die neue Risikostufe sie nicht mehr vorsieht."""
    return watchlist + [s for s in _held(state) if s not in watchlist]


def broker_options(state: Path, cfg: Config | None) -> dict:
    """Gebühren und Anschluss des Brokers, dem der Ordner gehört."""
    cfg = cfg or Config()
    return {"fees": accounts.fees_for(broker_of(state), cfg), "port": cfg.broker_port}


def wind_down(state: Path, active: str, brain, decide: bool, settings, cfg: Config | None) -> bool:
    """Nach einem Brokerwechsel: Was im alten Konto noch liegt, läuft bis zum Verkauf weiter. Gekauft wird dort nichts.
    True, wenn jedes solche Konto einen vollständigen Durchlauf hatte."""
    complete = True
    for folder in accounts.winding_down(state, active):
        held = _held(folder)
        report = run_paper_step(folder, held, live_price=_live(folder, decide), news_fetch=fetch_news, news_brain=brain, decide=decide,
                                no_buy=held, notify=notify.fuer(folder), **step_options(settings), **broker_options(folder, cfg))
        complete = getattr(report, "complete", False) is True and complete
    return complete


def _live(state: Path, decide: bool):
    """Aktuelle Kurse. Bei knappem Kontingent zuerst für Aktien im Portfolio, für die übrigen nur, wenn gekauft werden kann."""
    held = _held(state)

    def price(symbol: str):
        if symbol in held:
            return fetch_live(symbol, twelve.held_every(len(held)), urgent=True)
        return fetch_live(symbol, twelve.RECENT if decide else twelve.IDLE)
    return price


def cycle(state: Path, watchlist: list[str], brain, decide: bool, now: datetime, settings=None,
          recorder=None, think=None, auswahl: dict | None = None, cfg: Config | None = None) -> str:
    """Ein Durchlauf; gibt die Art des Laufs zurück. `think` läuft einmal am Tag vor dem Labor (Rundgang des Denkers).
    `auswahl`: was der Denker an der Aktienliste geändert hat (universe.current), None ohne Änderungen."""
    options = step_options(settings or settings_from_config(None)) | broker_options(state, cfg) | {"notify": notify.fuer(state)}
    runner = _load(state / "runner.json", {})
    waiting = set(runner.get("relab", []))  # widerlegt oder neuer Broker: erst neu rechnen, dann entscheiden
    options["no_buy"] = waiting | set(auswahl["ausgeschlossen"] if auswahl else ())
    decide = decide and not waiting
    # Die Vertretung merkt sich ihren Abschluss getrennt: Nur der Rechner schreibt Trainingsdaten und lässt den Denker laufen.
    done = "daily_done" if recorder is not None else "daily_stand_in"
    if trading(now):
        done_step = run_paper_step(state, watchlist, live_price=_live(state, decide), news_fetch=fetch_news, news_brain=brain, decide=decide,
                                   **options, recorder=recorder, sell_excluded=auswahl["aussteigen"] if auswahl else ())
        kind = "handel"
    elif runner.get(done, "") < last_close(now):
        if not _reachable():  # sonst gälte der Abschluss als erledigt, obwohl nichts gerechnet wurde
            return NO_PRICES
        done_step = run_paper_step(state, watchlist, **options, recorder=recorder)
        if think is not None:
            think()
        run_lab(state, watchlist, fees=options["fees"], brain=brain, recorder=recorder)
        runner = _load(state / "runner.json", {})
        runner[done] = last_close(now)
        runner["relab"] = [s for s in runner.get("relab", []) if s not in watchlist]  # eben mitgerechnet
        _save(state / "runner.json", runner)
        if recorder is not None:
            recorder.end_of_day(watchlist, fetch_bars, lambda s: fetch_intraday(s, "1m"), fetch_events)
        kind = "tagesabschluss"
    else:
        done_step = run_paper_step(state, watchlist, live_price=_live(state, False), news_fetch=fetch_news, news_brain=brain, decide=False,
                                   **options, recorder=recorder)
        kind = "nachrichten"
    runner = _load(state / "runner.json", {})
    relab = runner.pop("relab", [])
    if relab:
        _save(state / "runner.json", runner)
        # sofort nur nach einer Widerlegung oder einem Brokerwechsel
        run_lab(state, relab, fees=options["fees"], brain=brain, clear_pending=False, recorder=recorder)
        kind += "+labor"
    _remember_selection(state, watchlist, auswahl)
    from .dashboard import build_dashboard
    build_dashboard(state, watchlist, fetch_bars)
    result = Report(kind)
    result.complete = getattr(done_step, "complete", False) is True
    return result


def _remember_selection(state: Path, watchlist: list[str], auswahl: dict | None) -> None:
    """Nur Kürzel in den öffentlichen state-Ordner: Der Sicherungslauf auf GitHub hat den privaten Ordner nicht.
    Als gesperrt steht dort nur, was noch im Portfolio liegt. Die ganze Ausschlussliste verriete Vorlieben des Anwenders."""
    runner = _load(state / "runner.json", {})
    if not runner:
        return
    entry = {"aktien": watchlist, "gesperrt": sorted(set(watchlist) & set(auswahl["ausgeschlossen"]))} if auswahl else None
    if runner.get("auswahl") != entry:
        runner.pop("auswahl", None)
        if entry:
            runner["auswahl"] = entry
        _save(state / "runner.json", runner)


def selected(state: Path, base: list[str], level: int) -> tuple[list[str], dict | None]:
    """Die zu überwachenden Aktien, bei jedem Durchlauf frisch gelesen."""
    path = universe.default_path(state)
    auswahl = universe.current(path) if universe.history(path) else None
    symbols = universe.watched(base, level, auswahl) if auswahl else watchlist_for(base, level)
    symbols = with_marked(state, symbols, auswahl["ausgeschlossen"] if auswahl else ())
    return with_holdings(state, symbols), auswahl


def watch(state: Path, watchlist: list[str], interval: int = 300, decide_minutes: int = 60,
          config: str | None = "config.toml", once: bool = False) -> None:
    if not once and betrieb.begin(data_dir(state), state) is None:
        print("Für diesen Ordner läuft schon ein Dauerbetrieb. Ein zweiter würde dasselbe Depot führen, deshalb endet dieser hier.", flush=True)
        return
    brain = brain_from_config(config)
    from .record import Recorder, RecordingBrain, default_dir
    recorder = None
    try:
        recorder = Recorder(default_dir(state), state)
        brain = RecordingBrain(brain, recorder) if brain else None
        print(f"Trainingsdaten: {recorder.dir}", flush=True)
    except (OSError, ValueError) as exc:
        print(f"Trainingsdaten werden nicht gespeichert: {exc}", flush=True)
    if brain:  # außen, damit die Trainingsdaten die vollständige Anfrage samt Anweisung enthalten
        from .tuning import BriefedBrain, default_path
        brain = BriefedBrain(brain, default_path(state))
    from .assistant.thinker import daily
    from .risk_profile import DISCLAIMER
    from .settings import horizon_text, loss_text
    settings, cfg, shown = settings_from_config(config), accounts.config(config), None
    print(f"TRBSTFA Dauerbetrieb: Takt {interval} s, Strategie-Entscheidung alle {decide_minutes} Min., "
          f"Sprachmodell: {'ja' if brain else 'nein (Stichwortregel)'}", flush=True)
    last_decision, missed = 0.0, 0  # missed: Durchläufe in Folge ohne Kurse
    while True:
        with betrieb.passing(data_dir(state)):  # solange der Einspieldienst sie hält, steht der Bot vor dem nächsten Durchlauf
            started, missed = time.time(), missed + 1
            now = datetime.now(timezone.utc)
            local = now.astimezone(VIENNA)
            trading = local.weekday() < 5 and 8 <= local.hour < 22
            decide = started - last_decision >= decide_minutes * 60 - 5
            try:
                settings, cfg = settings_from_config(config), accounts.config(config)  # Änderungen gelten ab dem nächsten Durchlauf
            except (OSError, ValueError) as exc:
                print(f"config.toml nicht lesbar, bisherige Einstellungen gelten weiter: {exc}", flush=True)
            if settings != shown:
                print(f"Risikostufe {settings.risk_level}/10, Anlagehorizont {horizon_text(settings)}, "
                      f"Verlustgrenze {loss_text(settings)}. {DISCLAIMER}", flush=True)
                shown = settings
            try:
                sync_down(state)
                accounts.follow(state, cfg)
                account = account_dir(state, cfg.broker)
                symbols, auswahl = selected(account, watchlist, settings.risk_level)
                kind = cycle(account, symbols, brain, decide, now, settings, recorder, lambda: daily(config, account), auswahl, cfg)
                if kind.startswith("tagesabschluss") or got_prices(account, started):
                    missed = 0
                if kind.startswith("handel") and decide and not 0 < missed <= RETRIES:
                    last_decision = started
                complete = wind_down(state, cfg.broker, brain, decide, settings, cfg) and getattr(kind, "complete", False)
                sync_up(state, kind)
                from .shadow import step
                if judged := step(account, recorder):
                    kind += f", Entscheider im Schatten: {judged}"
                from .world import step as world_step
                if important := world_step(account, recorder):
                    kind += f", wichtige Weltnachrichten: {important}"
                # Nachweis für den Einspieldienst: nur die eigenen Buchungsläufe, und erst wenn der ganze Durchlauf gelang
                if complete:
                    betrieb.proof(data_dir(state))
                print(f"{local:%Y-%m-%d %H:%M:%S} {kind}", flush=True)
            except Exception:
                traceback.print_exc()
        if once:
            return
        usual = RETRY if 0 < missed <= RETRIES else interval if trading else 1800
        _wait(max(10, pause(local, usual) - (time.time() - started)))
