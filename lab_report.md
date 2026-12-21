# Laborbericht 2026-12-21 15:45 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMZN | aufwaerts | behalten | trend_rsi(3, 20, 70, 200) | 16.9 | -19.0 | 0.91 / -0.54 | 2/3 im Plus (–, +12.8, +5.6, -1.9) | Bestehende Strategie bleibt besser |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Die Strategie muss flexibler sein, um auf wichtige Marktänderungen und Nachrichten zu reagieren.
- Die Analyse von Unternehmen wie Anthropic und NVIDIA sollte detaillierter sein, um Risiken und Chancen vollständig zu erfassen.
- Eine präzisere Anpassung der Handlungsanweisungen basierend auf Makrodaten und spezifischen Nachrichten ist notwendig.
- Die Regulierung und technologische Entwicklung von AI sollten stärker in die Strategie integriert werden.

**Fehlende Informationen:**
- Quartalszahlen für Anthropic
- Makrodaten für den AI- und Tech-Bereich
- Sektortrends für AI-Technologien

**Verpasste oder falsch gehandelte Bewegungen:**
- AAPL: Neglect der spezifischen Erdöhränder und deren Auswirkungen auf Apple
- NVDA: Ignorierung von AI-Projektunsicherheiten und geopolitischen Spannungen
- GOOGL: Unterbewertung der positiven Entwicklungen im Cloud-Business
- ANT: Fehlen wichtiger Nachrichten zur AI-Infrastruktur und Verbrauch

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.3 %, Rohöl Brent (BZ=F) +4.4 %, Weizen (ZW=F) +5.9 %, Gold (GC=F) -1.4 %, Erdgas (NG=F) -11.6 %, Volatilitätsindex VIX (^VIX) -29.4 %, US-Zinsen 10 Jahre (^TNX) +3.4 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AMZN | neutral | Die Makroindikatoren zeigen gemischte Trends, wobei einige Ressourcenpreise steigen, während andere fallen. Amazon selbst zeigte in den letzten Tagen ein positives Performance-Spektrum, was jedoch durch schlagzeilenträchtige Berichte verdeckt wird. Die Abhängigkeiten von anderen Technologie-Unternehmen deuten positiv, aber auch negative Aspekte sind zu berücksichtigen, insbesondere bezüglich AI und der Halbleiterkrise. | AMZN.SUPP, AMZN.CUST, AAPL, GOOGL, CL=F, Semiconductor Shortage, E-commerce Trends, Cloud Services Competition |

## Ideen des Sprachmodells

Es ist deutlich, dass spezifische Marktreaktionen und politische Ereignisse, wie auch Sektortrends und spezifische Konkurrenzinformationen, eine wichtige Rolle spielen. Die Strategie sollte flexibler sein, um auf wichtige Marktänderungen und Nachrichten zu reagieren.

- rsi_reversion(2, 10, 85): Um die RSI-Regression bei volatiler Marktaktivität zu optimieren, bei der eine frühere Version nicht profitabel war.
- trend_rsi(2, 10, 70, 120): Um den Trends im Tech-Sektor besser zu folgen, insbesondere bei Unternehmen wie Anthropic und NVIDIA.
- rsi_reversion(14, 30, 62): Um den RSI-Regression-Effect in abweichenden Marktphasen genauer zu nutzen, wie bei GOOGL.
- trend_rsi(2, 15, 60, 72): Um den RSI-Regression-Effect bei seitweisen Marktphänomenen optimierter zu nutzen, wie bei NVDA.
- rsi_reversion(2, 10, 88): Um den RSI-Regression-Effect bei abweichenden Marktphasen genauer zu nutzen, wie bei GOOGL.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
