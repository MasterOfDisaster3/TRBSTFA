"""Gebührenmodell. Der Bot rechnet jeden Trade netto: Provision, Spread und Slippage.

Werte für Interactive Brokers (IBKR Pro, US-Aktien), Stand Dezember 2026:
- Fixed: 0,005 USD je Aktie, mind. 1,00 USD, max. 1 % des Handelswerts
- Tiered: 0,0005-0,0035 USD je Aktie, mind. 0,35 USD (plus durchgereichte Börsengebühren)
Quelle: https://www.interactivebrokers.ie/en/index.php?f=39753&p=stocks1
Vor Live-Betrieb gegen die aktuelle Preisliste prüfen.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FeeModel:
    model: str = "ibkr_tiered"
    spread_bps: float = 5.0
    slippage_bps: float = 5.0
    # Konservativ: höchste Tiered-Stufe plus Aufschlag für Börsen-/Clearinggebühren
    tiered_per_share: float = 0.0035 + 0.0005
    tiered_min: float = 0.35

    def commission(self, quantity: float, price: float) -> float:
        value = abs(quantity) * price
        if self.model == "ibkr_fixed":
            fee = max(0.005 * abs(quantity), 1.0)
            return min(fee, 0.01 * value)
        if self.model == "ibkr_eu":  # IBKR Xetra/europäische Börsen: 0,05 %, mind. 1,25, max. 29
            return min(max(0.0005 * value, 1.25), 29.0)
        if self.model == "flat_1":  # Vergleich: Pauschale 1,00 je Order (z. B. Neobroker)
            return 1.0
        if self.model == "ibkr_tiered":
            fee = max(self.tiered_per_share * abs(quantity), self.tiered_min)
            return min(fee, 0.01 * value)
        raise ValueError(f"Unbekanntes Gebührenmodell: {self.model}")

    def round_trip_cost(self, quantity: float, price: float) -> float:
        """Gesamtkosten für Kauf und späteren Verkauf (Schätzung)."""
        value = abs(quantity) * price
        market_impact = value * (self.spread_bps + self.slippage_bps) / 10_000
        return 2 * (self.commission(quantity, price) + market_impact)
