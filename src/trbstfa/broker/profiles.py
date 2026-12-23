"""Was jeder Broker kann und kostet. Feste Daten aus einer Recherche, ohne Netz.

Was die Recherche nicht ergeben hat, ist None oder steht in `offen`. Preise vor Live-Betrieb gegen die aktuelle Liste prüfen.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..fees import FeeModel
from ..risk_profile import INVERSE_ETFS

STAND = "2026-12-23"
# US-domizilierte ETFs ohne das in der EU vorgeschriebene Informationsblatt
_US_ETFS = frozenset(INVERSE_ETFS) | {"SPY"}
_STEUERINFO = "https://finanzinfo.at/trading/steuereinfach/"

# Annahmen des US-Beispiels aus der Recherche (0,60 € bei 1.000 €, 1,80 € bei 5.000 €): 150 USD je Aktie,
# 1,1548 USD je Euro. Der Umtausch mit 0,03 % des Werts ist so gewählt, dass beide Beispiele herauskommen.
_US_PRICE, _USD_PER_EUR, _IBKR_FX = 150.0, 1.1548, 0.0003


def _ibkr_cost(value_eur: float, us: bool) -> float:
    if not us:  # ohne die Börsengebühr, die noch dazukommt
        return FeeModel("ibkr_eu").commission(1, value_eur)
    quantity = value_eur * _USD_PER_EUR / _US_PRICE
    return FeeModel("ibkr_tiered").commission(quantity, _US_PRICE) / _USD_PER_EUR + _IBKR_FX * value_eur


def _line(value: float, at_1000: float, at_5000: float) -> float:
    """Gerade durch zwei Preispunkte, nie unter dem kleineren Preis."""
    return max(min(at_1000, at_5000), at_1000 + (at_5000 - at_1000) * (value - 1000.0) / 4000.0)


def _saxo_cost(value_eur: float, us: bool) -> float:
    return _line(value_eur, 3.37, 16.50) if us else _line(value_eur, 3.00, 4.00)


@dataclass(frozen=True)
class BrokerProfile:
    id: str
    name: str
    status: str                      # "bereit" (angebunden, wählbar) oder "geplant"
    schnittstelle: str               # "eingebaut", "lokal", "cli", "api", "keine"
    werte: frozenset[str]            # "aktien", "etf", "anleihen", "optionen", "optionsscheine"
    orders: frozenset[str]           # "stop", "ziel", "oco", "trailing"; leer = nicht geklärt
    papierkonto: bool | None         # None = nicht gefunden
    steuereinfach_at: bool
    laender: frozenset[str] | None   # None = keine Einschränkung bekannt
    hinweis: str
    offen: tuple[str, ...]
    stand: str
    quellen: tuple[str, ...]
    kosten: Callable[[float, bool], float] | None = None
    sichtbar: bool = True            # in der Auswahl der Plattformen
    vorbehalt: bool = False          # ungeklärt, ob der Bot dort vollautomatisch handeln kann
    nur_usd: bool = False            # nur Aktien in US-Dollar
    gebuehren: str = ""              # Modell in fees.py, mit dem Bot und Labor rechnen

    def order_cost(self, value_eur: float, us: bool) -> float | None:
        """Kosten eines Kaufs in Euro, None = unbekannt."""
        return None if self.kosten is None else self.kosten(value_eur, us)

    def refusal(self, symbol: str) -> str | None:
        """Warum es die Aktie dort nicht zu kaufen gibt. None = handelbar."""
        if self.id == "paper":
            return None
        symbol = symbol.upper()
        if symbol in _US_ETFS:
            return f"{symbol} dürfen Kleinanleger in der EU nicht kaufen, weil das vorgeschriebene Informationsblatt fehlt."
        if self.nur_usd and "." in symbol:
            return f"{symbol} geht über {self.name} vorerst nicht, möglich sind nur Aktien in US-Dollar."
        return None


def _profile(id: str, name: str, **data) -> BrokerProfile:
    base = {"status": "geplant", "orders": frozenset(), "papierkonto": None, "steuereinfach_at": False, "laender": None,
            "offen": (), "stand": STAND, "quellen": ()}
    return BrokerProfile(id=id, name=name, **{**base, **data})


def _set(words: str) -> frozenset[str]:
    return frozenset(words.split())


_ALL = (
    _profile("paper", "Paper-Trading", status="bereit", schnittstelle="eingebaut", werte=_set("aktien etf"),
             orders=_set("stop ziel oco trailing"), papierkonto=True,
             hinweis="Echte Kurse, Spielgeld. Kein Konto nötig."),
    _profile("ibkr", "Interactive Brokers", status="bereit", schnittstelle="lokal", werte=_set("aktien etf anleihen optionen"),
             orders=_set("stop ziel oco trailing"), papierkonto=True, kosten=_ibkr_cost, nur_usd=True, gebuehren="ibkr_tiered",
             hinweis="Nur das Papierkonto von Interactive Brokers, Handel mit echtem Geld ist gesperrt. "
                     "IB Gateway muss auf diesem Rechner laufen.",
             offen=("Die Schnittstelle setzt ein eröffnetes Konto mit Guthaben voraus.",
                    "Das Programm von Interactive Brokers muss dauernd laufen, die Anmeldung ist jede Woche neu nötig."),
             quellen=("https://www.interactivebrokers.ie/en/pricing/commissions-stocks.php?region=americas",
                      "https://www.interactivebrokers.ie/en/pricing/commissions-stocks-europe.php?re=europe",
                      "https://www.interactivebrokers.com/docs/tws-api/doc/tws-settings/daily-weekly-reauthentication.md")),
    _profile("scalable", "Scalable Capital", schnittstelle="cli", werte=_set("aktien etf optionsscheine"),
             orders=_set("stop ziel trailing"), steuereinfach_at=True, kosten=lambda value, us: 0.99, vorbehalt=True,
             hinweis="Braucht ein eigenes Konto. Handel mit echtem Geld ist noch gesperrt.",
             offen=("Ob ein Programm Orders ohne deine Bestätigung senden darf, ist ungeklärt.",
                    "Wie lange die Anmeldung gilt, ist ungeklärt."),
             quellen=("https://at.scalable.capital/agentic-investing", "https://at.scalable.capital/en/trading-costs", _STEUERINFO)),
    _profile("saxo", "Saxo Bank", schnittstelle="api", werte=_set("aktien etf anleihen optionen"), papierkonto=True,
             kosten=_saxo_cost, sichtbar=False,
             hinweis="Rund 10.000 € Mindesteinlage und Depotgebühr. Preise Stand April 2025.",
             offen=("Welche Orderarten es gibt, ist ungeklärt.",), quellen=("https://www.broker-test.at/depot/saxo-bank/",)),
    _profile("trading212", "Trading 212", schnittstelle="api", werte=_set("aktien etf"), papierkonto=True,
             kosten=lambda value, us: 0.0015 * value if us else 0.0, sichtbar=False,
             hinweis="Die Schnittstelle ist noch Beta. Orders gehen nur in der Kontowährung.",
             offen=("Welche Orderarten es gibt, ist ungeklärt.",), quellen=("https://docs.trading212.com/api.md",)),
    _profile("etoro", "eToro", schnittstelle="api", werte=_set("aktien etf optionen"), papierkonto=True,
             kosten=lambda value, us: 0.87 + (0.0075 * value if us else 0.0), sichtbar=False,
             hinweis="0,75 % Währungskosten bei US-Aktien. Die Gebühren sind Mindestwerte.",
             offen=("Welche Orderarten es gibt, ist ungeklärt.", "Ob Optionen über die Schnittstelle gehen, ist ungeklärt."),
             quellen=("https://www.etoro.com/de/trading/fees/",)),
    _profile("alpaca", "Alpaca", schnittstelle="api", werte=_set("aktien optionen"), papierkonto=True, sichtbar=False,
             vorbehalt=True, nur_usd=True, hinweis="Nur US-Aktien und US-Optionen.",
             offen=("Der Zugang aus Österreich ist nicht bestätigt.", "Die Kosten sind unbekannt.",
                    "Welche Orderarten es gibt, ist ungeklärt."),
             quellen=("https://alpaca.markets/learn/live-trading-account-non-us",)),
    _profile("flatex", "flatex", schnittstelle="keine", werte=_set("aktien etf"), steuereinfach_at=True, sichtbar=False,
             hinweis="Keine offizielle Handelsschnittstelle gefunden.", quellen=(_STEUERINFO,)),
    _profile("trade_republic", "Trade Republic", schnittstelle="keine", werte=_set("aktien etf"), steuereinfach_at=True,
             sichtbar=False, hinweis="Keine offizielle Handelsschnittstelle gefunden.", quellen=(_STEUERINFO,)),
)
PROFILES: dict[str, BrokerProfile] = {p.id: p for p in _ALL}


def get(id: str) -> BrokerProfile:
    if id not in PROFILES:
        raise ValueError(f"Unbekannter Broker: {id}. Bekannt sind: {', '.join(PROFILES)}.")
    return PROFILES[id]


def ready() -> list[str]:
    """Broker, die der Anwender heute auswählen kann."""
    return [p.id for p in _ALL if p.status == "bereit"]


def _tax_text(p: BrokerProfile) -> str:
    if p.id == "paper":
        return "Spielgeld, keine Steuer"
    return "In Österreich steuereinfach" if p.steuereinfach_at else "Gewinne selbst in der Steuererklärung angeben"


def platforms(active: str) -> list[dict]:
    """Die wählbaren und geplanten Plattformen für die Anzeige."""
    get(active)
    return [{"id": p.id, "name": p.name, "status": "aktiv" if p.id == active else p.status, "hinweis": p.hinweis,
             "steuer": _tax_text(p), "papierkonto": bool(p.papierkonto),
             "wechselbar": p.id != active and p.status == "bereit"} for p in _ALL if p.sichtbar]
