"""Welcher Broker passt? Reine Rechnung aus den Profilen, ohne Netz und ohne KI."""

from __future__ import annotations

from dataclasses import dataclass

from .profiles import PROFILES, BrokerProfile

TAX_BONUS_EUR = 50.0  # so viel darf ein steuereinfacher Broker im Jahr mehr kosten und steht trotzdem vorn
_PRIME_MONTH_EUR, _PRIME_FROM_EUR = 4.99, 250.0


@dataclass(frozen=True)
class Need:
    risk_level: int = 5
    orders_per_year: int = 100
    order_value_eur: float = 1000.0
    us_share: float = 1.0          # Anteil US-Aktien an den Orders
    land: str = "AT"
    absicherung: bool = False      # Puts zur Absicherung gewünscht


@dataclass(frozen=True)
class Suggestion:
    profile: BrokerProfile
    passt: bool
    kosten_jahr: float | None
    gruende: tuple[str, ...]


def suggest(need: Need) -> list[Suggestion]:
    """Passende zuerst, Broker mit Vorbehalt dahinter, Aussortierte mit ihrem Grund am Ende."""
    found = [_judge(p, need) for p in PROFILES.values() if p.id != "paper"]
    return sorted(found, key=lambda s: _rank(s, need))


def _rank(s: Suggestion, need: Need) -> tuple:
    easy = need.land == "AT" and s.profile.steuereinfach_at
    cost = float("inf") if s.kosten_jahr is None else s.kosten_jahr - (TAX_BONUS_EUR if easy else 0.0)
    return not s.passt, s.profile.vorbehalt, cost, not easy


def _judge(p: BrokerProfile, need: Need) -> Suggestion:
    against = _exclusions(p, need)
    cost = _yearly_cost(p, need)
    reasons = against or _in_favour(p, need, cost)
    return Suggestion(p, not against, cost, tuple(reasons + _caveats(p)))


def _exclusions(p: BrokerProfile, need: Need) -> list[str]:
    out = []
    if p.schnittstelle == "keine":
        out.append("Keine Schnittstelle, der Bot kann dort nicht handeln.")
    if "aktien" not in p.werte:
        out.append("Dort gibt es keine Aktien.")
    if need.absicherung and not p.werte & {"optionen", "optionsscheine"}:
        out.append("Zur Absicherung fehlen Optionen und Optionsscheine.")
    if p.id == "alpaca" and need.us_share < 1:
        out.append("Dort gibt es nur US-Aktien.")
    if p.laender is not None and need.land not in p.laender:
        out.append("In deinem Land nicht verfügbar.")
    if p.schnittstelle != "keine" and "stop" not in p.orders:
        out.append("Ob der Stop beim Broker liegen kann, ist nicht geklärt." if not p.orders else "Kein Stop beim Broker möglich.")
    return out


def _yearly_cost(p: BrokerProfile, need: Need) -> float | None:
    us, home = p.order_cost(need.order_value_eur, True), p.order_cost(need.order_value_eur, False)
    if us is None or home is None:
        return None
    cost = need.orders_per_year * (need.us_share * us + (1 - need.us_share) * home)
    return min(cost, _prime_cost(need)) if p.id == "scalable" else cost


def _prime_cost(need: Need) -> float:
    """PRIME+ von Scalable: Monatsgebühr statt Ordergebühr, gerechnet nur für Orders ab 250 €."""
    return 12 * _PRIME_MONTH_EUR if need.order_value_eur >= _PRIME_FROM_EUR else float("inf")


def _euro(value: float) -> str:
    return f"{value:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".") + " €"


def _in_favour(p: BrokerProfile, need: Need, cost: float | None) -> list[str]:
    out = ["Die Kosten sind unbekannt." if cost is None else f"Gebühren etwa {_euro(cost)} im Jahr."]
    if p.id == "scalable" and cost is not None and cost == _prime_cost(need):
        out.append(f"Gerechnet mit dem Tarif PRIME+ für {_euro(_PRIME_MONTH_EUR)} im Monat.")
    out.append("Stop liegt beim Broker." if "oco" in p.orders else "Stop liegt beim Broker, aber nicht mit dem Ziel verbunden (kein OCO).")
    if p.papierkonto:
        out.append("Papierkonto zum Üben vorhanden.")
    return out + _tax(p, need)


def _tax(p: BrokerProfile, need: Need) -> list[str]:
    if need.land != "AT":
        return []
    out = []
    if p.steuereinfach_at:
        out.append("In Österreich steuereinfach.")
    elif need.us_share > 0:
        out.append("Gewinne musst du selbst in der Steuererklärung angeben, der Bot schreibt dafür den Bericht.")
    if need.absicherung and "optionen" in p.werte and "optionsscheine" not in p.werte:
        out.append("Optionen werden mit dem Einkommensteuertarif bis 55 % besteuert, Optionsscheine mit 27,5 %.")
    return out


def _caveats(p: BrokerProfile) -> list[str]:
    word = "Vorbehalt" if p.vorbehalt else "Offen"
    return [f"{word}: {text}" for text in p.offen]
