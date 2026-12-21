# Laborbericht 2026-12-21 17:55 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GOOGL | aufwaerts | behalten | rsi_reversion(14, 30, 65) | 22.4 | 29.4 | 2.17 / 0.89 | 2/2 im Plus (–, –, +5.2, +0.5) | Kein besserer Kandidat gefunden |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 88) | 6.2 | -1.6 | 0.96 / -0.13 | 2/2 im Plus (+17.3, –, –, +14.5) | Bestehende Strategie bleibt besser |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | behalten | rsi_reversion(3, 20, 65) | 18.1 | -2.9 | 1.41 / -0.13 | 1/1 im Plus (–, –, –, +3.6) | Bestehende Strategie bleibt besser |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Die Nachrichtenanalyse muss feingestrickter sein, um relevante Informationen für die Aktienstrategie zu identifizieren.
- Fehlende Kursbewegungen deuten darauf hin, dass die Analyse der Nachrichten fehlinterpretiert wurde oder nicht genügend Kursrelevanz erkannt wurde.

**Fehlende Informationen:**
- Termine wie Quartalszahlen oder Makrodaten, die die Kursbewegungen beeinflussen könnten.

**Verpasste oder falsch gehandelte Bewegungen:**
- NVDA: Die Nachrichten beziehen sich nicht direkt auf Nvidia. Es könnte Vorteile für den Markt oder spezifische Trends geben, die nicht erfasst wurden.
- AMZN: Die Nachrichten beziehen sich auf andere Unternehmen und weisen keinen klaren Einfluss auf Amazon, obwohl das Unternehmen in den Nachrichten erwähnt wird.
- GOOGL: Strategische Entwicklungen und Marktreaktionen könnten Kursbewegungen verursachen, die nicht erkannt wurden.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.9 %, Rohöl Brent (BZ=F) +3.9 %, Weizen (ZW=F) +5.8 %, Gold (GC=F) -1.3 %, Erdgas (NG=F) -11.1 %, Volatilitätsindex VIX (^VIX) -28.9 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| GOOGL | neutral | Derzeit gibt es weder stark positive noch negative Indikatoren, die die Aktie klar in eine bestimmte Richtung drücken. Die makroökonomischen Faktoren weisen auf ein gemischtes Bild hin, mit wachsenden Energiekosten, aber einer allgemeinen Rückreifes der Börsen. Die Themen wie Konzernkonkurrenz, Digitalisierung und Wirtschaftswachstum haben ein eher neutral bis positiv ausgesehen, obwohl sie sich über verschiedene Unternehmensgruppen verteilen. | GOOGL, AMZN, MSFT, FB, NFLX, AAPL, Konzernkonkurrenz, Digitalisierung, Wirtschaftswachstum, Energiepreise |

## Ideen des Sprachmodells

Basierend auf den bisherigen Ergebnissen und der Nachbetrachtung, sind die folgenden neuen Parametervarianten sinnvoll, um die Flexibilität der Strategie zu erhöhen und die Reaktion auf geänderte Marktbedingungen zu verbessern.

- rsi_reversion(2, 15, 60): Eine flexiblere Version von rsi_reversion, die schnellere Reaktionen auf Kursbewegungen ermöglicht.
- trend_rsi(2, 10, 55, 80): Eine Kombination von rsi_reversion und trend_rsi, um eine bessere Reaktion auf geänderte Trends zu ermöglichen.
- rsi_reversion(4, 30, 75): Eine längere RSI-Periode, um tiefsitzende Trends besser zu erkennen und zu handhaben.
- trend_rsi(3, 15, 50, 100): Ein kürzerer RSI-Zeitraum, um schneller auf Trends zu reagieren, während die Verkaufsbedingungen geändert werden.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
