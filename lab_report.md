# Laborbericht 2026-12-21 11:58 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -2.9 | 0.75 / 0.11 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |
| AMZN | aufwaerts | behalten | trend_rsi(3, 20, 70, 200) | 17.7 | -19.4 | 0.95 / -0.55 | 3/3 im Plus (–, +12.8, +3.8, +0.5) | Bestehende Strategie bleibt besser |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine Transaktionen durchgeführt, was einen Gewinn von 0 USD ergibt.
- Es fehlen Handlungsmöglichkeiten, da keine großen Kursbewegungen erkannt wurden.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Keine Transaktionen, möglicherweise fehlen Handelsanregungen oder Kursbewegungen in den Daten.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.5 %, Rohöl Brent (BZ=F) +4.0 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -0.8 %, Erdgas (NG=F) -10.2 %, Volatilitätsindex VIX (^VIX) -28.4 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Die aktuelle Makrolage zeigt variierende Trends, insbesondere mit dem signifikanten Fall des Erdgaspreises. Die Schlagzeilen deuten sowohl auf positive als auch negative Aspekte hin, was eine neutrale Bilanz ergibt. | AMD, MSFT, INTC, CL=F, OIH, AMD, Semikondensatoren, Microchips, Geopolitik |
| AMZN | neutral | Die Schlagzeilen weisen auf positive Entwicklungsmöglichkeiten hin, insbesondere durch neue Partnereinrichtungen und Expansionen. Allerdings gibt es auch negative Indikatoren, wie fallende Erdgaspreise, die globale Wirtschaftszuordnungen und Klimapolitik. Die US-Wirtschaftsindikatoren sind gemischtsignaltrig. | AMZN.ZS, ADS.DE, AMZN.O, AAPL, GOOGL, CL=F, US-Wirtschaft, E-Commerce, Fachwarenhandel, Klimapolitik |

## Ideen des Sprachmodells

Die bisherigen Strategie-Parametervarianten haben gemischte Ergebnisse geliefert, bei einigen Aktien sind positive Ergebnisse zu beobachten, bei anderen nicht. Es gibt jedoch eine Menge Raum für Verbesserungen, insbesondere in der Anpassung der Strategien an die individuellen Marktverhältnisse der Aktien.

- rsi_reversion(5, 20, 70): Optimierung der RSI-Regression, um fehlerhafte Signale zu reduzieren.
- sma_cross(5, 50): Kürzere Kürzungs-Zeit窗口被意外关闭，正在显示JSON内容。继续生成JSON内容。
- trend_rsi(2, 10, 70, 125): Erhöhung der Trend-Identifikation, um schwache Trends zu erkennen und zu nutzen.
- rsi_reversion(2, 10, 60): Reduzierung der RSI-Perioden, um schnelle Kursbewegungen schneller zu erkennen und zu handeln.
- sma_cross(30, 100): Erweiterung der Zeitreihen, um langfristige Trends besser zu erkennen.
- rsi_reversion(14, 30, 65): Verbesserung der RSI-Regression, um fehlerhafte Signale zu reduzieren und gleichzeitig zu schnelleren Handlungen zu kommen.
- trend_rsi(3, 20, 70, 125): Kombination der RSI-Regression mit der Trend-Identifikation, um robustere Handelsanweisungen zu erhalten.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
