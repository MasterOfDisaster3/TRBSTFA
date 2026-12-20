"""Ein Entscheidungsschritt: Daten -> KI-Gehirn -> Risikoprüfung -> Ausführung -> Journal."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from .brain import Brain, BrainError
from .broker import PaperBroker
from .journal import Journal
from .models import Fill, MarketSnapshot, Mode
from .risk import AccountState, RiskManager

log = logging.getLogger("trbstfa")


@dataclass
class StepResult:
    symbol: str
    action: str  # "hold", "rejected", "executed", "error"
    detail: str
    fill: Fill | None = None


class Engine:
    def __init__(self, brain: Brain, risk: RiskManager, broker: PaperBroker, journal: Journal, mode: Mode):
        self.brain, self.risk, self.broker, self.journal, self.mode = brain, risk, broker, journal, mode
        self.day_start_equity = broker.equity()

    def start_new_day(self) -> None:
        self.day_start_equity = self.broker.equity()

    def step(self, snapshot: MarketSnapshot) -> StepResult:
        for fill in self.broker.update_price(snapshot.symbol, snapshot.price, snapshot.time):
            self.journal.record_fill(fill)
            log.info("%s ausgelöst für %s", fill.order_reason, fill.symbol)

        try:
            proposal = self.brain.propose(snapshot, self.mode)
        except BrainError as exc:
            log.warning("KI-Antwort verworfen: %s", exc)
            return StepResult(snapshot.symbol, "error", str(exc))
        if proposal is None:
            return StepResult(snapshot.symbol, "hold", "Kein Signal")

        account = AccountState(
            equity=self.broker.equity(),
            cash=self.broker.cash,
            open_positions=self.broker.open_positions(),
            day_start_equity=self.day_start_equity,
        )
        decision = self.risk.evaluate(proposal, account)
        if not decision.approved or decision.order is None:
            return StepResult(snapshot.symbol, "rejected", decision.reason)

        try:
            fill = self.broker.place_order(decision.order)
        except ValueError as exc:
            return StepResult(snapshot.symbol, "error", str(exc))
        self.journal.record_fill(fill)
        return StepResult(snapshot.symbol, "executed", proposal.reasoning, fill)
