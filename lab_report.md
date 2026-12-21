# Laborbericht 2026-12-21 12:34 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | aufwaerts | behalten | rsi_reversion(5, 20, 70) | 8.7 | 7.4 | 0.65 / 0.37 | 3/3 im Plus (–, +8.6, +12.8, +1.9) | Weiterhin bester Kandidat |
| AAPL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -2.9 | 0.75 / 0.11 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat sich bei der großen Kursbewegung in AAPL nicht bewährt, da er die Bewegung nicht profitabel nutzte.
- Es könnte Vorteile bringen, eine stärker reagierende Strategie zu implementieren, um größere Kursbewegungen zu nutzen.

**Verpasste oder falsch gehandelte Bewegungen:**
- {'Aktie': 'AAPL', 'Ursache': 'Die Strategie des Bots vermutlich zu langsam reagiert, um eine kürzere, aber starke Kursbewegung zu nutzen.'}

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.7 %, Rohöl Brent (BZ=F) +4.0 %, Weizen (ZW=F) +5.7 %, Gold (GC=F) -0.9 %, Erdgas (NG=F) -11.4 %, Volatilitätsindex VIX (^VIX) -28.6 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AAPL | neutral | Apple's stock performance is currently showing a slight negative trend, but positive market sentiment and ongoing developments in the semiconductor industry provide potential opportunities. However, geopolitical tensions and trade issues could pose risks. | TSLA, GOOGL, AMZN, MSFT, TGT, Semiconductors Index, Chip Shortages, US Inflation, Trade Wars |
| NVDA | neutral | Die aktuellen Entwicklungslinien sind gemischt, weder stark positiv noch negativ. Die technischen Indikatoren und die Schlagzeilen zeigen gemischte Tendenzen, die sowohl Vorteile als auch Risiken mit sich bringen. | AMD, MSFT, AAPL, INTC, Chipmärkte, Technologie-Großkonzernen, 半导体供应链, 全球经济状况 |

## Ideen des Sprachmodells

Betrachtung der erzielten Ergebnisse und Fehlende Handlungsmöglichkeiten in den Test- und Paper-Tradingphasen, um neue Strategie-Parametervarianten zu identifizieren.

- rsi_reversion(2, 10, 90): Erhöhung der RSI-Periode um 5 Tage, um größere Trends zu erkennen und zu profi-tieren, ohne sich übermäßig auf kurzfristige Schwankungen auszusetzen.
- trend_rsi(2, 5, 70, 150): Verkürzung des 'trend_tage' um 100 Tage, um schneller auf Kursbewegungen zu reagieren und höhere Sharpe-Ratios zu erzielen.
- trend_rsi(2, 15, 65, 120): Erhöhung der 'trend_tage' um 80 Tage, um Kursbewegungen in längeren Zeiträumen zu erkennen und langfristige Trends zu profitieren.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
