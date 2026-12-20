# TRBSTFA – Trading-Bot für Aktien

TRBSTFA ist ein automatisierter Aktien-Trading-Bot für Einzelanwender. Jeder lädt
ihn selbst herunter und betreibt ihn mit eigenem Broker-Konto und eigener KI.

> **Risikohinweis:** Handel mit Wertpapieren kann zum Totalverlust führen. Dieser
> Bot verspricht keine Gewinne. Er ist keine Anlageberatung. Nutzung auf eigene
> Verantwortung. Der aktuelle Stand unterstützt nur Backtest und Paper-Trading.

## Grundprinzip: KI denkt, Bot handelt

```
Marktdaten + News ──> KI-Gehirn (Claude, OpenAI, lokal …) ──> Vorschlag (JSON)
                                                                  │
                     Journal <── Ausführung (Broker) <── Risikoprüfung (feste Regeln)
                        │
                        └──> Steuerbericht Österreich (E1kv)
```

- **KI-Gehirn** (`src/trbstfa/brain/`): austauschbar über Adapter. Die KI liefert
  nur Vorschläge in einem festen Format und hat nie Zugriff auf das Konto.
- **Risikoprüfung** (`risk.py`): Positionsgröße, Pflicht-Stop-Loss,
  Tagesverlustgrenze, Mindestzuversicht und Gebührenregel (erwarteter Gewinn
  muss ein Vielfaches der Gesamtkosten sein).
- **Ausführung** (`broker/`): Paper-Broker mit Gebühren und Slippage. Der
  Interactive-Brokers-Adapter folgt.
- **Journal** (`journal.py`): jede Ausführung mit Gebühren und EUR-Tageskurs.
- **Steuerbericht** (`tax_at.py`): gleitender Durchschnittspreis, Gebühren nicht
  steuerwirksam, Summen für E1kv-Kennzahlen 994, 892, 863, 998. Vorlage für den
  Steuerberater, keine Steuerberatung.

## Betriebsmodi

| Modus | Ziel |
| --- | --- |
| `single_stock` | Einzelaktien-Trading, kurzfristig |
| `portfolio` | Langfristiger Portfolioaufbau |
| `fund` | Fondsmodus im Hedgefonds-Stil mit eigenem Geld (folgt) |

## Schnellstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
cp config.example.toml config.toml        # config.toml wird nie eingecheckt
export TRBSTFA_BRAIN_API_KEY="..."        # API-Schlüssel nur als Umgebungsvariable
trbstfa check-config
python -m unittest discover -s tests
```

Für den KI-Anbieter braucht der Bot einen **API-Schlüssel**. Ein Chat-Abo
(z. B. Claude Pro, ChatGPT Plus) reicht nicht.

## Fahrplan

1. Grundgerüst: Konfiguration, KI-Adapter, Risiko, Paper-Broker, Journal, Steuerbericht ✔
2. Marktdaten und News (mehrere Timeframes, Event-Datenbank für historische News-Reaktionen)
3. Backtest-Engine mit netto gerechneten Ergebnissen
4. Interactive-Brokers-Adapter (zuerst Paper-Konto)
5. Strategie-Labor: Strategien automatisch erzeugen, im Backtest und Paper-Trading prüfen
6. Fondsmodus

Hintergrund und Recherche: siehe `docs/`.

## Sicherheit

- Keine Zugangsdaten im Repository. `config.toml`, `.env`, Journale und Berichte
  stehen in `.gitignore`.
- Live-Handel ist in dieser Version gesperrt (`trading_stage = "live"` wird abgelehnt).

## Lizenz

**PolyForm Noncommercial License 1.0.0** – siehe [LICENSE](LICENSE) und [NOTICE](NOTICE).
Nicht kommerzielle Nutzung ist mit Namensnennung erlaubt. Für kommerzielle
Nutzung braucht es die schriftliche Erlaubnis der Urheber.

Urheber: Fabian ([MasterOfDisaster3](https://github.com/MasterOfDisaster3)) und
Stanislaus ([Teydra](https://github.com/Teydra)).
