# Laborbericht 2026-12-21 11:48 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -2.9 | 0.75 / 0.11 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot sollte Trade-Aktionen starten, um Gewinne zu erzielen.
- Es muss eine positive PnL (Profit and Loss) erreicht werden, um den Wert des Bots zu steigern.

**Fehlende Informationen:**
- Es wurden keine wichtigen Makrodaten oder Quartalszahlen berücksichtigt, die das Handeln beeinflussen könnten.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Ursache: Keine Trade-Aktionen wurden ausgeführt, da keine zu handelnden Kursbewegungen identifiziert wurden.
- Aktie: Ursache: Fehlen von relevanten Nachrichten oder Daten, die die Trade-Strategie beeinflusst hätten.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.5 %, Rohöl Brent (BZ=F) +3.9 %, Weizen (ZW=F) +5.3 %, Gold (GC=F) -0.7 %, Erdgas (NG=F) -10.0 %, Volatilitätsindex VIX (^VIX) -28.0 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Die aktuellen Daten zeigen eine gemischte Reaktion auf die Aktie NVDA. Während der Aktienmarkt als günstig beziehungsweise stabil betrachtet wird, gibt es gleichzeitig auch einige Risiken und negative Indikationen, insbesondere im Bereich der Semikondukteurbranche und der Technologie-Marktallianzen. | AMD, MSFT, GOOGL, OIL, CL=F, Semikondukteurbranche, Technologie-Markt, Cloud-Dienste, Erdölpreise |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und den Nachbetrachtungen, können wir einige Schwächen identifizieren. Der Bot hat keine geschlossenen Trades, und es gibt keine signifikanten Gewinne. Dies deutet darauf hin, dass die Handelsstrategien möglicherweise zu sehr auf technische Indikatoren konzentriert sind und wichtige makroökonomische Faktoren übersehen. Um dies zu verbessern, können wir zusätzliche Faktoren in die Strategien integrieren, wie beispielsweise Quartalszahlen und Makrodaten.

- rsi_reversion(5, 30, 60): RSI-Reversion kann Kursruckungen identifizieren.
- trend_rsi(2, 15, 60, 100): Trend-Identifikation durch RSI kann langfristige Trends präziser erkennen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
