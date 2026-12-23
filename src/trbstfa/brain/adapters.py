"""KI-Adapter. Nur Standardbibliothek, damit der Bot ohne Anbieter-SDKs läuft."""

from __future__ import annotations

import json
import urllib.request

from .. import net, vault
from .base import Brain, BrainError


def _post_json(url: str, headers: dict[str, str], payload: dict, timeout: float = 60.0) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"content-type": "application/json", "user-agent": net.API, **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read())
    except Exception as exc:  # Netzwerk- oder HTTP-Fehler: kein Trade
        raise BrainError(f"KI-Anfrage fehlgeschlagen: {exc}") from exc


def _api_key(env_name: str) -> str:
    key = vault.lookup(env_name)
    if not key:
        raise BrainError(f"Der API-Schlüssel {env_name} fehlt")
    return key


class AnthropicBrain(Brain):
    """Claude über die Anthropic Messages API."""

    def __init__(self, model: str, api_key_env: str, base_url: str = "https://api.anthropic.com"):
        self.model = model
        self.api_key_env = api_key_env
        self.base_url = base_url.rstrip("/")

    def _complete(self, system: str, user: str) -> str:
        data = _post_json(
            f"{self.base_url}/v1/messages",
            {"x-api-key": _api_key(self.api_key_env), "anthropic-version": "2023-06-01"},
            {
                "model": self.model,
                "max_tokens": 1024,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
        )
        return "".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text")


class OpenAICompatibleBrain(Brain):
    """OpenAI und alle Anbieter mit OpenAI-kompatiblem Endpunkt (auch lokale Modelle, z. B. Ollama)."""

    def __init__(self, model: str, api_key_env: str, base_url: str = "https://api.openai.com/v1"):
        self.model = model
        self.api_key_env = api_key_env
        self.base_url = base_url.rstrip("/")

    def _complete(self, system: str, user: str) -> str:
        key = vault.lookup(self.api_key_env)  # lokale Modelle brauchen oft keinen Schlüssel
        headers = {"authorization": f"Bearer {key}"} if key else {}
        data = _post_json(
            f"{self.base_url}/chat/completions",
            headers,
            {
                "model": self.model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                # erzwingt gültiges JSON (OpenAI, Ollama); spürbar zuverlässiger bei kleinen lokalen Modellen
                "response_format": {"type": "json_object"},
                "max_tokens": 1500,
            },
            timeout=180.0,
        )
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise BrainError("Unerwartetes Antwortformat") from exc


class RuleBasedBrain(Brain):
    """Ohne KI: einfache Trendregel. Für Tests, Backtests und als Rückfallebene."""

    def __init__(self, timeframe: str = "1d", fast: int = 10, slow: int = 30):
        self.timeframe, self.fast, self.slow = timeframe, fast, slow

    def propose(self, snapshot, mode):  # type: ignore[override]
        from ..models import Proposal, Side

        bars = snapshot.bars.get(self.timeframe, [])
        if len(bars) < self.slow:
            return None
        closes = [b.close for b in bars]
        fast = sum(closes[-self.fast:]) / self.fast
        slow = sum(closes[-self.slow:]) / self.slow
        price = snapshot.price
        if fast > slow * 1.01:
            return Proposal(snapshot.symbol, Side.BUY, 0.7, price, price * 0.95, price * 1.12,
                            f"SMA{self.fast} über SMA{self.slow}")
        if fast < slow * 0.99:
            return Proposal(snapshot.symbol, Side.SELL, 0.7, price, None, None,
                            f"SMA{self.fast} unter SMA{self.slow}")
        return None

    def _complete(self, system: str, user: str) -> str:  # pragma: no cover
        raise NotImplementedError


def create_brain(provider: str, model: str = "", api_key_env: str = "", base_url: str | None = None) -> Brain:
    if provider == "anthropic":
        return AnthropicBrain(model, api_key_env, base_url or "https://api.anthropic.com")
    if provider == "openai_compatible":
        return OpenAICompatibleBrain(model, api_key_env, base_url or "https://api.openai.com/v1")
    if provider == "rule_based":
        return RuleBasedBrain()
    raise ValueError(f"Unbekannter KI-Anbieter: {provider}")
