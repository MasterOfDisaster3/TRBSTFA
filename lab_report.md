# Laborbericht 2026-12-21 13:03 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMZN | aufwaerts | behalten | trend_rsi(3, 20, 70, 200) | 17.7 | -19.4 | 0.95 / -0.55 | 3/3 im Plus (–, +12.8, +3.8, +0.5) | Bestehende Strategie bleibt besser |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine geschlossenen Trades, sodass keine direkten Ergebnisse geliefert wurden.
- Die gesamte Bilanz ist null, was darauf hindeutet, dass weder Gewinne noch Verluste aufgetreten sind.
- Es gibt keine großen Kursbewegungen oder Nachrichten, die der Bot hätte berücksichtigen sollen.
- Es wurden keine Gebühren verpflichtet, sodass das Budget unberührt blieb.

**Fehlende Informationen:**
- Termine wie Quartalszahlen oder Makrodaten, die eventuell Auswirkungen hätten.
- Sektortrends, die eventuell Kursbewegungen verursacht hätten.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Der Bot hat keine spezifischen Aktionen erledigt, daher konnte keine Kursbewegung verpasst oder falsch gehandelt werden.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.8 %, Rohöl Brent (BZ=F) +4.1 %, Weizen (ZW=F) +5.7 %, Gold (GC=F) -1.0 %, Erdgas (NG=F) -11.3 %, Volatilitätsindex VIX (^VIX) -29.4 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AMZN | neutral | Die Makro-Marktindikatoren weisen keine klare Tendenz auf, wobei einige negative Faktoren wie die Erdgas-Kursreduzierung vorhanden sind. Die Aktienentwicklung und die Schlagzeilen sind gemischt, wobei Amazon in positiven Nachrichten erwähnt ist, aber auch in einem Markt, der von fallenden Rohstoffpreisen beeinflusst wird. | AMZN, NFLX, GOOGL, CL=F, OIH, Cloud Services, E-Commerce Trends, Online Retail Competition, Energy Prices |

## Ideen des Sprachmodells

Basis der neuen Vorschläge ist die Verbesserung der Sensitivität, um größere Kursbewegungen zu nutzten, und die Integration von Termindaten, Makroökonomie und Sektortrends.

- trend_rsi(2, 8, 65, 120): Verbessertes Sensitivitätsniveau für größere Bewegungen
- trend_rsi(2, 15, 70, 200): Verringertes Verkaufs-Trigger, um Kurskaskaden besser zu handeln
- rsi_reversion(3, 30, 70): Reduziertes Kauf-Trigger für eine reifere RSI-Reversion
- sma_cross(6, 50): Geringere Sensitivität, um den Markt besser zu folgen
- rsi_reversion(2, 20, 75): Verbesserte Sensitivität für RSI-Reversion
- rsi_reversion(14, 30, 68): Verbesserte Sensitivität für RSI-Reversion mit hoher Genauigkeit
- sma_cross(15, 150): Verbesserte Sensitivität für den Schnitt zwischen Lang- und Kurzfrist-SMA
- rsi_reversion(2, 25, 60): Verbesserte Sensitivität für RSI-Reversion mit hoher Genauigkeit

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
