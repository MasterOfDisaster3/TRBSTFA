"""Backtest auf Tageskerzen, netto nach Gebühren, Spread und Slippage.

Ausführung: Signal am Schluss von Kerze t wird zum Schlusskurs von Kerze t+1 gehandelt
(konservativ, kein Handel auf einem Kurs, der beim Signal schon bekannt sein müsste).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .fees import FeeModel


@dataclass(frozen=True)
class Result:
    net_return_pct: float
    buy_hold_pct: float
    max_drawdown_pct: float
    trades: int
    fees_paid: float
    sharpe: float
    exposure_pct: float
    win_rate_pct: float = 0.0
    max_losses_in_row: int = 0

    def as_dict(self) -> dict:
        return {k: round(v, 3) if isinstance(v, float) else v for k, v in self.__dict__.items()}


def _sharpe(daily: list[float], periods_per_year: int = 252) -> float:
    if len(daily) < 2:
        return 0.0
    mean = sum(daily) / len(daily)
    var = sum((d - mean) ** 2 for d in daily) / (len(daily) - 1)
    return 0.0 if var == 0 else mean / math.sqrt(var) * math.sqrt(periods_per_year)


def run(closes: list[float], positions: list[int], start: int, end: int,
        fees: FeeModel, capital: float = 10_000.0, periods_per_year: int = 252,
        fractional: bool = False, fills: dict[int, float] | None = None) -> Result:
    """fractional=True: Bruchstücke erlaubt (z. B. IBKR bei US-Aktien), sonst nur ganze Stücke."""
    """Simuliert Kerzen [start, end). positions[t] ist das Signal am Schluss von t.
    fills: Verkaufskurse von Stop- und Ziel-Orders je Kerze, sonst gilt der Schlusskurs."""
    cash, shares, equity_peak, max_dd = capital, 0.0, capital, 0.0
    trades, fees_paid, invested_days = 0, 0.0, 0
    daily, prev_equity = [], capital
    entry_value, wins, closed, streak, worst_streak = 0.0, 0, 0, 0, 0
    impact = (fees.spread_bps + fees.slippage_bps) / 10_000

    for t in range(start, end):
        price = closes[t]
        target = positions[t - 1] if t - 1 >= 0 else 0
        side = (shares > 0) - (shares < 0)
        if side != 0 and target != side:  # bestehende Position schließen (Verkauf bzw. Eindeckung)
            qty = abs(shares)
            out = fills.get(t, price) if fills else price
            cost = fees.commission(qty, out)
            if side > 0:
                proceeds = qty * out * (1 - impact) - cost
                cash += proceeds
                won = proceeds > entry_value
            else:
                outlay = qty * out * (1 + impact) + cost
                cash -= outlay
                won = outlay < entry_value
            fees_paid += cost + qty * out * impact
            closed, wins = closed + 1, wins + won
            streak = 0 if won else streak + 1
            worst_streak = max(worst_streak, streak)
            shares, trades, side = 0.0, trades + 1, 0
        if side == 0 and target in (1, -1):
            budget = cash - fees.commission(max(cash / price, 1e-9), price)
            raw_qty = budget / (price * (1 + impact))
            qty = math.floor(raw_qty * 10_000) / 10_000 if fractional else math.floor(raw_qty)
            if qty > 0:
                cost = fees.commission(qty, price)
                if target == 1:
                    cash -= qty * price * (1 + impact) + cost
                    entry_value = qty * price * (1 + impact) + cost
                    shares = qty
                else:  # Leerverkauf: Erlös gutgeschrieben, Rückkauf später
                    cash += qty * price * (1 - impact) - cost
                    entry_value = qty * price * (1 - impact) - cost
                    shares = -qty
                trades, fees_paid = trades + 1, fees_paid + cost + qty * price * impact
        equity = cash + shares * price
        invested_days += shares != 0
        daily.append(equity / prev_equity - 1)
        prev_equity = equity
        equity_peak = max(equity_peak, equity)
        max_dd = max(max_dd, (equity_peak - equity) / equity_peak)

    final = cash + shares * closes[end - 1]
    days = max(end - start, 1)
    return Result(
        net_return_pct=(final / capital - 1) * 100,
        buy_hold_pct=(closes[end - 1] / closes[start] - 1) * 100,
        max_drawdown_pct=max_dd * 100,
        trades=trades,
        fees_paid=fees_paid,
        sharpe=_sharpe(daily, periods_per_year),
        exposure_pct=invested_days / days * 100,
        win_rate_pct=wins / closed * 100 if closed else 0.0,
        max_losses_in_row=worst_streak,
    )


def buy_hold_sharpe(closes: list[float], start: int, end: int, periods_per_year: int = 252) -> float:
    return _sharpe([closes[t] / closes[t - 1] - 1 for t in range(max(start, 1), end)], periods_per_year)
