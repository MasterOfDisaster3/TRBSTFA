# Laborbericht 2026-12-21 04:53 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | verbessert | trend_rsi(2, 10, 56, 160) | 14.4 | -2.9 | 0.71 / 0.11 | 4/4 im Plus (+14.0, +27.5, +10.1, +7.3) | Ersetzt trend_rsi(2, 20, 70, 150) |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Derzeit gibt es keine Lektionen basierend auf dem vorhandenen Datenpunkt, da keine geschlossenen Trade-Transactions oder Gewinn-Verlust (PnL) Informationen vorliegen.

**Fehlende Informationen:**
- Termine wie Quartalszahlen, Makrodaten, Sektortrend

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Ursache: Keine Trade-Transactions vorliegen, sodass keine Kursbewegungen, an denen der Bot verpasst oder falsch gehandelt hat, identifiziert werden können.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.9 %, Rohöl Brent (BZ=F) +4.2 %, Weizen (ZW=F) +5.9 %, Gold (GC=F) -0.2 %, Erdgas (NG=F) -10.8 %, Volatilitätsindex VIX (^VIX) -25.2 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.9 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Der Aktienpreis von NVDA hat sich in den letzten 5 Tagen signifikant erhöht, während andere technische Aktien wie AMD und Intel ebenfalls positive Trends zeigen. Allerdings gibt es auch kritische Stimmen und Warnsignale, insbesondere in Bezug auf den Wert der Aktie. Die geopolitischen Spannungen und die wirtschaftlichen Herausforderungen könnten sowohl positive als auch negative Auswirkungen haben. | AMD, MSFT, GOOGL, INTC, CL=F, 半导体行业动态, 科技巨头动向, 全球经济复苏, 地缘政治紧张 |

## Ideen des Sprachmodells

Basisstrategien für verschiedene Aktien und Marktlagen wurden getestet. Allerdings fehlen geschlossene Trades und detaillierte Handelsgeschichte, was die Bewertung der Strategien schwierig macht. Ohne diese Informationen ist es schwer, detaillierte Konklusionen zu ziehen. Dennoch werden kritische Punkte und neue Strategien vorgeschlagen.

- rsi_reversion(2, 5, 75): Kürzere Periode und niedrigere Kaufgrenze, um schnelle Reaktionen auf Kursbewegungen zu erzielen.
- trend_rsi(2, 10, 70, 200): Kürzere Periode und längere Ausstiegsperiode, um schnellere Tendenzänderungen zu erkennen.
- sma_cross(5, 100): Kürzere schnelle SMA, um schneller zu handeln, bei langsame SMA, um langfristige Tendenz zu erkennen.
- rsi_reversion(10, 30, 60): Mittlere Periode und Anpassung der Käufereingrenze, um Abwärtstrend Reaktionen zu optimieren.
- trend_rsi(5, 20, 70, 150): Kürzere Periode und längere Ausstiegsperiode, um Kursbewegungen zu erkennen.
- sma_cross(8, 200): Kürzere schnelle SMA, um schneller Handlungen auszuführen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
