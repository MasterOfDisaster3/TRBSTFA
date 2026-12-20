"""Schnittstelle zum KI-Gehirn. Jeder Anbieter (Claude, OpenAI, lokal) ist ein Adapter.

Die KI liefert nur Vorschläge in einem festen JSON-Format. Ausgeführt wird
ausschließlich vom Bot, nach der Risikoprüfung.
"""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod

from ..models import MarketSnapshot, Mode, Proposal, Side

SYSTEM_PROMPT = """Du bist das Analyse-Gehirn eines Aktien-Trading-Bots.
Du entscheidest nicht über Ausführung; ein deterministisches Risikomodul prüft jeden Vorschlag.
Berücksichtige Kurse in mehreren Timeframes, aktuelle Nachrichten und wie die Aktie historisch
auf ähnliche Nachrichten reagiert hat. Gebühren werden vom Bot geprüft; schlage nur Trades vor,
deren erwartete Bewegung die Kosten deutlich übersteigt.
Antworte ausschließlich mit einem JSON-Objekt:
{"action": "buy" | "sell" | "hold", "confidence": 0.0-1.0, "entry_price": Zahl,
 "stop_loss": Zahl oder null, "take_profit": Zahl oder null, "reasoning": "kurze Begründung"}"""


class BrainError(RuntimeError):
    pass


class Brain(ABC):
    """Basisklasse aller KI-Adapter."""

    @abstractmethod
    def _complete(self, system: str, user: str) -> str:
        """Schickt den Prompt an das Modell und gibt den Antworttext zurück."""

    def propose(self, snapshot: MarketSnapshot, mode: Mode) -> Proposal | None:
        raw = self._complete(SYSTEM_PROMPT, build_user_prompt(snapshot, mode))
        return parse_proposal(raw, snapshot.symbol)


def build_user_prompt(snapshot: MarketSnapshot, mode: Mode) -> str:
    lines = [f"Modus: {mode.value}", f"Aktie: {snapshot.symbol} ({snapshot.currency})", f"Kurs: {snapshot.price}"]
    for timeframe, bars in snapshot.bars.items():
        closes = ", ".join(f"{b.close:.2f}" for b in bars[-20:])
        lines.append(f"Schlusskurse {timeframe} (letzte 20): {closes}")
    for item in snapshot.news[-10:]:
        lines.append(f"News {item.time:%Y-%m-%d} [{item.event_type or 'allgemein'}]: {item.headline}")
    for summary in snapshot.news_history[-5:]:
        lines.append(f"Historische Reaktion: {summary}")
    return "\n".join(lines)


def parse_proposal(raw: str, symbol: str) -> Proposal | None:
    """Liest die KI-Antwort streng ein. Ungültige Antworten werden verworfen, nicht geraten."""
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise BrainError("Antwort enthält kein JSON")
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise BrainError(f"Ungültiges JSON: {exc}") from exc

    action = str(data.get("action", "")).lower()
    if action == "hold":
        return None
    if action not in ("buy", "sell"):
        raise BrainError(f"Unbekannte Aktion: {action!r}")

    def num(key: str) -> float | None:
        value = data.get(key)
        if value is None:
            return None
        value = float(value)
        if value <= 0:
            raise BrainError(f"{key} muss positiv sein")
        return value

    confidence = float(data.get("confidence", 0))
    if not 0 <= confidence <= 1:
        raise BrainError("confidence außerhalb 0..1")
    entry = num("entry_price")
    if entry is None:
        raise BrainError("entry_price fehlt")

    return Proposal(
        symbol=symbol,
        side=Side(action),
        confidence=confidence,
        entry_price=entry,
        stop_loss=num("stop_loss"),
        take_profit=num("take_profit"),
        reasoning=str(data.get("reasoning", ""))[:2000],
    )
