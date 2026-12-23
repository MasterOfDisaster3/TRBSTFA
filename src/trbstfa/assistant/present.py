"""Texte, die Terminal und App gleich anzeigen: Strategien, Arbeitsschritte, Vorschläge, Aufträge, Modellauswahl."""

from __future__ import annotations

import json
import re
import time
import urllib.request
from datetime import datetime, timezone

from .. import net, settings, tuning, vault, view
from ..odds import chance_text, odds
from ..settings import money, number
from . import memory
from .home import Home
from .providers import ChatConfig, read_config

STRATEGY = {"rsi_reversion": "Rücksetzer", "trend_rsi": "Rücksetzer im Trend", "sma_cross": "Trendfolge", "breakout": "Ausbruch"}
JOBS = {
    "rundgang": ("Rundgang", "Mach jetzt einen Rundgang: Sieh dir das ganze System an, prüfe, was funktioniert und was nicht, teste Ideen und "
                 "stell um, was sich lohnt. Sag mir am Ende kurz, was du gesehen, getan und bewusst gelassen hast."),
    "notizen": ("Notizen beantworten", "Lies meine offenen Notizen aus dem Chart, beantworte sie dort und fass mir hier kurz zusammen, was wichtig ist."),
}
LOCAL_URL = "http://127.0.0.1:11434/v1"
_GENERAL = re.compile(r"gpt-\d+(?:\.\d+)?(?:-(?!pro|chat|audio|image|realtime|search|codex|transcribe|tts)[a-z]+)?")


def strategy_name(label: str | None) -> str:
    """trend_rsi(5, 20, 50, 80) -> Rücksetzer im Trend 5/20/50/80"""
    if not label or "(" not in label:
        return label or "keine Strategie"
    family, _, rest = label.partition("(")
    return f"{STRATEGY.get(family, family)} {'/'.join(x.strip() for x in rest.rstrip(')').split(',') if x.strip())}"


KNOB = {"mathe.gewicht": "Positionsgröße", "mathe.stop_faktor": "Stop-Abstand",
        "anweisung.nachrichten": "Anweisung für Nachrichten", "anweisung.widerlegung": "Anweisung für die Widerlegung",
        "anweisung.lagebild": "Anweisung fürs Lagebild", "anweisung.ideen": "Anweisung für Strategie-Ideen",
        "anweisung.nachbetrachtung": "Anweisung für die Nachbetrachtung", "anweisung.entscheider": "Anweisung fürs Entscheidungsmodell"}


def _knob_text(row: dict) -> str:
    show = lambda v: number(v, 2) if isinstance(v, float) else f"„{v}“" if isinstance(v, str) else str(v)
    value = row.get("value")
    return ("zurück auf Standard" if value is None else show(value) if isinstance(value, str) else f"{show(row.get('before'))} → {show(value)}")


def interventions(home: Home) -> list[dict]:
    """Was der Denker selbst geändert hat, samt Grund: Stellschrauben, Aktienauswahl, Rundgänge. Privat, nie in den state-Ordner."""
    out = [{"time": _when(r["time"]), "title": KNOB.get(r["key"], r["key"]), "symbol": r.get("symbol") or "", "text": f"{_knob_text(r)}\n{r.get('reason', '')}"}
           for r in tuning.history(tuning.default_path(home.state))]
    out += [{"time": _when(r["time"]), "title": "Rundgang", "symbol": "", "text": r["bericht"] or r.get("fehler", "")}
            for r in memory.reports(home.thinker_log)]
    return sorted(out + view.selection_history(home.state), key=lambda e: e["time"], reverse=True)


def _when(value: str) -> datetime:
    moment = datetime.fromisoformat(value)
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def tool_summary(name: str, args: object) -> str:
    """Kurzer Zusatz zum Werkzeugnamen, etwa die Aktie."""
    if not isinstance(args, dict):
        return ""
    if name == "stellschraube_setzen":
        return f"{args.get('name', '')}{' für ' + args['symbol'] if args.get('symbol') else ''}"
    if name in ("strategie_testen", "strategie_vormerken"):
        return strategy_name(f"{args.get('baustein', '')}({', '.join(f'{x:g}' if isinstance(x, (int, float)) else str(x) for x in args.get('parameter', []) or [])})")
    return str(args.get("symbol") or "")


def risk_warning(level: int) -> str:
    return (f"Stufe {level} heißt: Große Verluste bis zum Totalverlust sind möglich und nicht selten. "
            "Setz nur ein, was du ganz verlieren kannst.")


def chances(q: settings.Proposal) -> dict | None:
    """Wie wahrscheinlich das Ziel ist. None, wenn Betrag, Ziel oder Frist fehlen."""
    if not (q.target and q.capital and q.new.horizon_days):
        return None
    o = odds(q.new.risk_level, q.capital, q.target, q.new.horizon_days, q.new.max_loss_pct)
    rows = [("Ziel erreicht", o.target_pct, "gut"), *([("Verlustgrenze erreicht", o.loss_pct, "schlecht")] if q.new.max_loss_pct else []),
            ("weder noch", o.between_pct, "neutral")]
    return {"frage": f"Aus {money(q.capital)} werden {money(q.target)} in {q.new.horizon_days} Tagen?",
            "zeilen": [{"name": name, "prozent": pct, "text": chance_text(pct), "ton": tone} for name, pct, tone in rows],
            "fussnote": f"In einem von zehn Fällen bleiben weniger als {money(o.low)}. Ohne Vorsprung durch die Strategien gerechnet, große "
                        "Einbrüche sind in echt häufiger."}


_local: tuple[float, list[str]] = (0.0, [])


def local_models() -> list[str]:
    """Modelle, die Ollama auf diesem Rechner bereithält. Merkt sich die Antwort eine halbe Minute."""
    global _local
    if not _local[0] or time.monotonic() - _local[0] > 30:
        try:
            with urllib.request.urlopen(f"{LOCAL_URL}/models", timeout=2) as response:
                found = [m["id"] for m in json.loads(response.read()).get("data") or [] if not m["id"].endswith("cloud")]  # die laufen nicht hier
        except (OSError, ValueError, KeyError):
            found = []
        _local = (time.monotonic(), found)
    return _local[1]


def model_choices() -> list[tuple[str, str, str]]:
    """(Kennung, Name, Hinweis) für die Auswahl. "claude" und "codex" öffnen ein eigenes Programm."""
    return [("chatgpt", "ChatGPT-Abo", "Anmelden im Browser, kein API-Schlüssel. Zählt auf dein Kontingent"),
            ("anthropic", "Claude über die API", "Opus 5.6, der stärkste Denker. Abgerechnet über dein API-Guthaben. Daten bleiben 30 Tage bei Anthropic"),
            *[(f"local:{m}", f"{m} auf diesem Rechner", "Kostenlos und privat, denkt aber deutlich weniger weit") for m in local_models()[:6]],
            *[(f"openai:{m}", f"{m} über die API", "Abgerechnet über dein Guthaben bei OpenAI") for m in openai_models()],
            ("claude", "Claude Code öffnen", "Mit deinem Claude-Abo, im Programm von Anthropic"),
            ("codex", "Codex öffnen", "Mit deinem ChatGPT-Abo, im Programm von OpenAI")]


_openai: tuple[float, str, list[str]] = (0.0, "", [])


def openai_models() -> list[str]:
    """Die neuesten allgemeinen Modelle, die der hinterlegte Schlüssel erlaubt. Ohne Schlüssel leer."""
    global _openai
    key = vault.lookup("OPENAI_API_KEY")
    if not key:
        return []
    if key != _openai[1] or time.monotonic() - _openai[0] > 600:
        request = urllib.request.Request("https://api.openai.com/v1/models", headers={"authorization": f"Bearer {key}", "user-agent": net.API})
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                rows = json.loads(response.read()).get("data") or []
            found = [m["id"] for m in sorted(rows, key=lambda m: -m.get("created", 0)) if _GENERAL.fullmatch(m["id"])]
        except (OSError, ValueError, KeyError, TypeError):
            found = []
        _openai = (time.monotonic(), key, found[:4])
    return _openai[2]


def model_name(cfg: ChatConfig) -> str:
    """So heißt das gewählte Modell in der Oberfläche. Leer, wenn noch keines gewählt ist."""
    names = {"chatgpt": "ChatGPT", "anthropic": "Claude Opus 5.6", "openai": "OpenAI", "openai_compatible": "dem lokalen Modell"}
    return cfg.model or names.get(cfg.provider, "")


def billing(cfg: ChatConfig) -> str:
    if cfg.provider == "openai_compatible" and any(h in (cfg.base_url or LOCAL_URL) for h in ("127.0.0.1", "localhost", "[::1]")):
        return "Kostenlos auf deinem Rechner."
    return {"chatgpt": "Zählt auf das Kontingent deines ChatGPT-Abos.", "anthropic": "Kostet API-Guthaben bei Anthropic.",
            "openai": "Kostet API-Guthaben bei OpenAI.", "openai_compatible": "Abgerechnet beim Anbieter."}.get(cfg.provider, "")


def chosen(choice: str) -> ChatConfig:
    provider, _, model = choice.partition(":")
    if provider == "local" and model:
        return ChatConfig("openai_compatible", model, LOCAL_URL)
    if provider == "openai" and model:
        return ChatConfig("openai", model)
    if provider not in ("chatgpt", "anthropic"):
        raise ValueError(f"Unbekannte Auswahl: {choice}")
    return ChatConfig(provider)


def save_choice(home: Home, cfg: ChatConfig) -> None:
    settings.set_values(home.config, [("chat", k, json.dumps(v, ensure_ascii=False)) for k, v in
                                      (("provider", cfg.provider), ("model", cfg.model), ("base_url", cfg.base_url))])


def chat_config(home: Home) -> ChatConfig:
    """Wie read_config, aber eine fehlerhafte Datei gilt als „noch nichts gewählt“."""
    try:
        return read_config(home.config)
    except (OSError, ValueError):
        return ChatConfig("")
