"""Steuerbericht für Österreich (Auslandsdepot, Beilage E1kv). Vorlage für den Steuerberater.

Umgesetzte Regeln (vor Verwendung mit dem Steuerberater abstimmen):
- Anschaffungskosten nach gleitendem Durchschnittspreis je Wertpapier.
- Gebühren und Spesen mindern den steuerlichen Gewinn nicht; sie werden nur ausgewiesen.
- Umrechnung in EUR: Kauf zum Kurs am Kauftag, Verkauf zum Kurs am Verkaufstag
  (Annahme, vom Steuerberater zu bestätigen).
- Verluste nur mit Gewinnen desselben Kalenderjahres; kein Verlustvortrag.
- Anrechenbare Quellensteuer höchstens 15 % der Bruttodividende.

E1kv-Kennzahlen (Stand der Recherche Dezember 2026, jährlich prüfen):
994 Kursgewinne Ausland, 892 Kursverluste Ausland, 863 Dividenden Ausland,
998 anrechenbare ausländische Quellensteuer.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .journal import Journal
from .models import Side

KEST_RATE = 0.275
MAX_CREDITABLE_WITHHOLDING = 0.15


@dataclass
class RealizedSale:
    date: str
    symbol: str
    quantity: float
    proceeds_eur: float
    cost_basis_eur: float
    fees_eur: float

    @property
    def gain_eur(self) -> float:
        return self.proceeds_eur - self.cost_basis_eur


@dataclass
class TaxReport:
    year: int
    sales: list[RealizedSale] = field(default_factory=list)
    dividends_gross_eur: float = 0.0
    withholding_creditable_eur: float = 0.0
    fees_total_eur: float = 0.0

    @property
    def kz994_gains(self) -> float:
        return round(sum(s.gain_eur for s in self.sales if s.gain_eur > 0), 2)

    @property
    def kz892_losses(self) -> float:
        return round(sum(-s.gain_eur for s in self.sales if s.gain_eur < 0), 2)

    @property
    def kz863_dividends(self) -> float:
        return round(self.dividends_gross_eur, 2)

    @property
    def kz998_withholding(self) -> float:
        return round(self.withholding_creditable_eur, 2)

    @property
    def estimated_tax_eur(self) -> float:
        base = max(self.kz994_gains - self.kz892_losses + self.kz863_dividends, 0.0)
        return round(max(base * KEST_RATE - self.kz998_withholding, 0.0), 2)

    def summary(self) -> dict[str, float]:
        return {
            "KZ 994 Kursgewinne Ausland (EUR)": self.kz994_gains,
            "KZ 892 Kursverluste Ausland (EUR)": self.kz892_losses,
            "KZ 863 Dividenden Ausland (EUR)": self.kz863_dividends,
            "KZ 998 anrechenbare Quellensteuer (EUR)": self.kz998_withholding,
            "Gebühren gesamt, nicht steuerwirksam (EUR)": round(self.fees_total_eur, 2),
            "Geschätzte KESt 27,5 % (EUR)": self.estimated_tax_eur,
        }

    def write_csv(self, path: str | Path) -> None:
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh, delimiter=";")
            writer.writerow([f"Steuerbericht {self.year} – Vorlage für den Steuerberater, keine Steuerberatung"])
            for key, value in self.summary().items():
                writer.writerow([key, f"{value:.2f}"])
            writer.writerow([])
            writer.writerow(["Datum", "Symbol", "Stück", "Erlös EUR", "Anschaffungskosten EUR (gl. Ø)",
                             "Gewinn/Verlust EUR", "Gebühren EUR (nicht abzugsfähig)"])
            for s in self.sales:
                writer.writerow([s.date, s.symbol, s.quantity, f"{s.proceeds_eur:.2f}",
                                 f"{s.cost_basis_eur:.2f}", f"{s.gain_eur:.2f}", f"{s.fees_eur:.2f}"])


def build_report(journal: Journal, year: int) -> TaxReport:
    report = TaxReport(year)
    holdings: dict[str, tuple[float, float]] = {}  # Symbol -> (Stück, Anschaffungskosten EUR gesamt)
    last: dict[str, datetime] = {}

    for fill in journal.fills(year):
        qty, cost = holdings.get(fill.symbol, (0.0, 0.0))
        if fill.symbol in last:  # ein Split ändert die Stückzahl, nicht die Anschaffungskosten
            qty *= journal.split_factor(fill.symbol, last[fill.symbol], fill.time)
        last[fill.symbol] = fill.time
        in_year = fill.time.year == year
        fees_eur = fill.fees * fill.fx_rate_to_eur
        if in_year:
            report.fees_total_eur += fees_eur

        if fill.side is Side.BUY:
            holdings[fill.symbol] = (qty + fill.quantity, cost + fill.quantity * fill.price * fill.fx_rate_to_eur)
            continue

        if fill.quantity > qty + 1e-9:
            raise ValueError(f"Verkauf von {fill.symbol} ohne ausreichenden Bestand im Journal")
        avg = cost / qty
        basis = avg * fill.quantity
        holdings[fill.symbol] = (qty - fill.quantity, cost - basis)
        if in_year:
            report.sales.append(
                RealizedSale(
                    date=fill.time.date().isoformat(),
                    symbol=fill.symbol,
                    quantity=fill.quantity,
                    proceeds_eur=fill.quantity * fill.price * fill.fx_rate_to_eur,
                    cost_basis_eur=basis,
                    fees_eur=fees_eur,
                )
            )

    for _time, _symbol, gross, withholding, _cur, fx in journal.dividends(year):
        gross_eur = gross * fx
        report.dividends_gross_eur += gross_eur
        report.withholding_creditable_eur += min(withholding * fx, gross_eur * MAX_CREDITABLE_WITHHOLDING)

    return report
