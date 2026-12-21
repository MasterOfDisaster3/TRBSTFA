# Laborbericht 2026-12-21 04:23 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMZN | aufwaerts | neu | rsi_reversion(2, 10, 75) | 8.9 | -19.4 | 0.58 / -0.55 | 1/3 im Plus (–, -4.1, -5.3, +3.9) | Neu ins Repertoire aufgenommen |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Ohne abgeschlossene Trades gibt es keine Bewertungsmöglichkeiten, sodass hier keine konkreten Lehren gezogen werden können.

**Fehlende Informationen:**
- Termine wie Quartalszahlen, Makrodaten, Sektortrend

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Unbekannt, da keine abgeschlossenen Trades vorhanden sind

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.9 %, Rohöl Brent (BZ=F) +4.2 %, Weizen (ZW=F) +5.9 %, Gold (GC=F) -0.5 %, Erdgas (NG=F) -10.7 %, Volatilitätsindex VIX (^VIX) -25.2 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.9 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AMZN | neutral | Die aktuellen Schlagzeilen und Makroindikatoren sind gemischt. Während es positive Nachrichten gibt, wie z.B. die starke Leistung von Amazon in den AI-Sektor, gibt es auch Risiken wie die Zunahme der Regulierungsrisiken. Der Makromarkt hat insgesamt eine leichte positive Tendenz, aber es gibt auch einige negative Aspekte wie das Sinken der Erdgaspreise, das könnte negativ auf Amazon’s Cloud-Dienste reagieren. | AMZN, AMZN.DE, ADBE, NFLX, CL=F, Cloud-Dienste, E-Commerce, Quantencomputing, Regulierungsrisiken |

## Ideen des Sprachmodells

Basierend auf den Testergebnissen, zeigt der Bot insgesamt eine Mangelhaftigkeit bei der Handelsaktivität. Ohne geschlossene Trades und Kursbewegungen sind detaillierte Strategie-Lehren schwer zu ziehen. Dennoch, einige Schwachstellen sind erkennbar, insbesondere bei der Mangelhaftigkeit der Handelsaktivität und der fehlenden Nutzung von Makrodaten und Quartalszahlen.

- rsi_reversion(2, 8, 75): Ein kürzerer Einstieg in die RSI-Regression kann den Bot möglicherweise schneller in Position bringen, wenn sich der Trend ändert.
- trend_rsi(2, 20, 80, 150): Ein erweitertes Anpassungszeitfenster und ein höherer Verkaufs-Signal-Schwellenwert könnten den Bot in sicheren Trends behalten, ohne unnötige Verkaufs-Signale zu generieren.
- sma_cross(2, 50): Ein kürzerer Kürzeparameter könnte den Bot ermöglichen, schneller auf Änderungen in den Trends zu reagieren, ohne unnötige Handlungen zu generieren.
- trend_rsi(2, 30, 70, 100): Ein kleineres Anpassungszeitfenster und ein niedrigerer Verkaufs-Signal-Schwellenwert könnten den Bot in sicheren Trends behalten, ohne unnötige Verkaufs-Signale zu generieren.
- rsi_reversion(2, 10, 70): Ein kürzerer Einstieg in die RSI-Regression könnte den Bot möglicherweise schneller in Position bringen, wenn sich der Trend ändert.
- sma_cross(10, 100): Ein kürzerer Kürzeparameter könnte den Bot ermöglichen, schneller auf Änderungen in den Trends zu reagieren, ohne unnötige Handlungen zu generieren.
- trend_rsi(2, 25, 70, 100): Ein kleineres Anpassungszeitfenster und ein niedrigerer Verkaufs-Signal-Schwellenwert könnten den Bot in sicheren Trends behalten, ohne unnötige Verkaufs-Signale zu generieren.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
