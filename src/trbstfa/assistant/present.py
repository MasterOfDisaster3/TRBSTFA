"""Texte, die Terminal und App gleich anzeigen: Strategien, Arbeitsschritte, Vorschläge, Aufträge, Modellauswahl."""

from __future__ import annotations

import json
import time
import urllib.request

from .. import settings
from ..odds import chance_text, odds
from ..settings import money
from .home import Home
from .providers import ChatConfig, read_config

STRATEGY = {"rsi_reversion": "Rücksetzer", "trend_rsi": "Rücksetzer im Trend", "sma_cross": "Trendfolge", "breakout": "Ausbruch"}
JOBS = {
    "rundgang": ("Rundgang", "Mach jetzt einen Rundgang: Sieh dir das ganze System an, prüfe, was funktioniert und was nicht, teste Ideen und "
                 "stell um, was sich lohnt. Sag mir am Ende kurz, was du gesehen, getan und bewusst gelassen hast."),
    "notizen": ("Notizen beantworten", "Lies meine offenen Notizen aus dem Chart, beantworte sie dort und fass mir hier kurz zusammen, was wichtig ist."),
}
LOCAL_URL = "http://127.0.0.1:11434/v1"


def strategy_name(label: str | None) -> str:
    """trend_rsi(5, 20, 50, 80) -> Rücksetzer im Trend 5/20/50/80"""
    if not label or "(" not in label:
        return label or "keine Strategie"
    family, _, rest = label.partition("(")
    return f"{STRATEGY.get(family, family)} {'/'.join(x.strip() for x in rest.rstrip(')').split(',') if x.strip())}"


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
                found = [m["id"] for m in json.loads(response.read()).get("data") or []]
        except (OSError, ValueError, KeyError):
            found = []
        _local = (time.monotonic(), found)
    return _local[1]


def model_choices() -> list[tuple[str, str, str]]:
    """(Kennung, Name, Hinweis) für die Auswahl. "claude" und "codex" öffnen ein eigenes Programm."""
    return [("chatgpt", "ChatGPT-Abo", "Anmelden im Browser, kein API-Schlüssel. Zählt auf dein Kontingent"),
            ("anthropic", "Claude über die API", "Opus 5.6, der stärkste Denker. Abgerechnet über dein API-Guthaben. Daten bleiben 30 Tage bei Anthropic"),
            *[(f"local:{m}", f"{m} auf diesem Rechner", "Kostenlos und privat, denkt aber deutlich weniger weit") for m in local_models()[:6]],
            ("claude", "Claude Code öffnen", "Mit deinem Claude-Abo, im Programm von Anthropic"),
            ("codex", "Codex öffnen", "Mit deinem ChatGPT-Abo, im Programm von OpenAI")]


def chosen(choice: str) -> ChatConfig:
    provider, _, model = choice.partition(":")
    if provider == "local" and model:
        return ChatConfig("openai_compatible", model, LOCAL_URL)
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
