"""Deterministische Risikoprüfung. Kein KI-Vorschlag umgeht diese Regeln."""

from __future__ import annotations

from dataclasses import dataclass

from .fees import FeeModel
from .models import Order, Proposal, Side


@dataclass(frozen=True)
class RiskConfig:
    max_position_pct: float = 10.0
    max_daily_loss_pct: float = 2.0
    max_open_positions: int = 10
    min_reward_to_cost_ratio: float = 3.0
    min_reward_to_risk: float = 2.0  # Gewinnziel mindestens das Doppelte des möglichen Verlusts (Grundregel)
    min_reward_to_risk_net: float = 1.5  # dasselbe nach Gebühren: unterste Grenze
    require_stop_loss: bool = True
    min_confidence: float = 0.6
    min_cash_reserve_pct: float = 0.0  # dieser Anteil des Depots bleibt immer als Liquidität
    allow_short: bool = False  # Leerverkauf erst ab hoher Risikostufe


@dataclass(frozen=True)
class AccountState:
    equity: float
    cash: float
    open_positions: dict[str, float]  # Symbol -> Stückzahl
    day_start_equity: float


@dataclass(frozen=True)
class RiskDecision:
    approved: bool
    reason: str
    order: Order | None = None


class RiskManager:
    def __init__(self, config: RiskConfig, fees: FeeModel):
        self.config = config
        self.fees = fees

    def evaluate(self, proposal: Proposal, account: AccountState) -> RiskDecision:
        c = self.config

        if account.day_start_equity > 0:
            day_loss_pct = (account.day_start_equity - account.equity) / account.day_start_equity * 100
            if day_loss_pct >= c.max_daily_loss_pct:
                return RiskDecision(False, f"Tagesverlustgrenze erreicht ({day_loss_pct:.2f} %)")

        if proposal.confidence < c.min_confidence:
            return RiskDecision(False, f"Zuversicht {proposal.confidence:.2f} unter {c.min_confidence}")

        held_now = account.open_positions.get(proposal.symbol, 0.0)
        if proposal.side is Side.BUY and held_now < 0:  # Short eindecken: immer erlaubt
            return RiskDecision(True, "Short eindecken",
                                Order(proposal.symbol, Side.BUY, -held_now, None, None, None, proposal.reasoning))
        if proposal.side is Side.SELL and held_now <= 0 and c.allow_short:
            if held_now < 0:
                return RiskDecision(False, "Short-Position besteht bereits")
            if proposal.stop_loss is None or proposal.stop_loss <= proposal.entry_price:
                return RiskDecision(False, "Leerverkauf ohne Stop-Loss über dem Einstiegskurs")
            budget = min(account.equity * c.max_position_pct / 100,
                         account.cash - account.equity * c.min_cash_reserve_pct / 100)
            quantity = float(int(budget // proposal.entry_price))
            if quantity <= 0:
                return RiskDecision(False, "Budget reicht nicht für einen Leerverkauf")
            cost = self.fees.round_trip_cost(quantity, proposal.entry_price)
            if proposal.take_profit is None or (proposal.entry_price - proposal.take_profit) * quantity < c.min_reward_to_cost_ratio * cost:
                return RiskDecision(False, "Erwarteter Gewinn deckt die Kosten des Leerverkaufs nicht")
            return RiskDecision(True, "Leerverkauf freigegeben", Order(proposal.symbol, Side.SELL, quantity, None,
                                                                        proposal.stop_loss, proposal.take_profit,
                                                                        proposal.reasoning))
        if proposal.side is Side.SELL:
            held = account.open_positions.get(proposal.symbol, 0.0)
            if held <= 0:
                # Leerverkäufe erst im Fondsmodus mit Margin-Konto vorgesehen
                return RiskDecision(False, "Keine Position zum Verkaufen (Leerverkauf nicht aktiviert)")
            order = Order(proposal.symbol, Side.SELL, held, None, None, None, proposal.reasoning)
            return RiskDecision(True, "Verkauf bestehender Position", order)

        if c.require_stop_loss and (proposal.stop_loss is None or proposal.stop_loss >= proposal.entry_price):
            return RiskDecision(False, "Kauf ohne gültigen Stop-Loss unter dem Einstiegskurs")

        if proposal.symbol not in account.open_positions and len(account.open_positions) >= c.max_open_positions:
            return RiskDecision(False, "Maximale Anzahl offener Positionen erreicht")

        held_value = account.open_positions.get(proposal.symbol, 0.0) * proposal.entry_price
        room = account.equity * c.max_position_pct / 100 - held_value
        if room < proposal.entry_price:
            return RiskDecision(False, "Positionsgrenze für diese Aktie bereits ausgeschöpft")
        budget = min(room, account.cash - account.equity * c.min_cash_reserve_pct / 100)
        quantity = float(int(budget // proposal.entry_price))
        if quantity <= 0:
            return RiskDecision(False, "Budget reicht nicht für eine Aktie")

        cost = self.fees.round_trip_cost(quantity, proposal.entry_price)
        if proposal.take_profit is None or proposal.take_profit <= proposal.entry_price:
            return RiskDecision(False, "Kein Kursziel über dem Einstieg, Gewinn nach Gebühren nicht prüfbar")
        expected_gain = (proposal.take_profit - proposal.entry_price) * quantity
        if expected_gain < c.min_reward_to_cost_ratio * cost:
            return RiskDecision(
                False,
                f"Erwarteter Gewinn {expected_gain:.2f} deckt Kosten {cost:.2f} nicht "
                f"{c.min_reward_to_cost_ratio}-fach",
            )

        risk = (proposal.entry_price - proposal.stop_loss) * quantity
        if expected_gain < c.min_reward_to_risk * risk * (1 - 1e-9):
            return RiskDecision(False, f"Gewinnziel nur {expected_gain / risk:.1f}:1 zum möglichen Verlust, nötig sind {c.min_reward_to_risk:g}:1")
        net = (expected_gain - cost) / (risk + cost)
        if net < c.min_reward_to_risk_net:
            return RiskDecision(False, f"Nach Gebühren nur {net:.1f}:1 zum möglichen Verlust, nötig sind {c.min_reward_to_risk_net:g}:1")

        order = Order(
            proposal.symbol,
            Side.BUY,
            quantity,
            proposal.entry_price,
            proposal.stop_loss,
            proposal.take_profit,
            proposal.reasoning,
        )
        return RiskDecision(True, "Freigegeben", order)
