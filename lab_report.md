# Laborbericht 2026-12-21 08:41 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GOOGL | aufwaerts | behalten | rsi_reversion(14, 30, 62) | 15.2 | 29.5 | 1.71 / 0.90 | 1/1 im Plus (–, –, +7.3, –) | Bestehende Strategie bleibt besser |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 88) | 6.2 | -4.3 | 0.96 / -0.46 | 2/2 im Plus (+19.8, –, –, +14.5) | Bestehende Strategie bleibt besser |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | verbessert | rsi_reversion(3, 20, 65) | 18.1 | -2.9 | 1.41 / -0.13 | 1/1 im Plus (–, –, –, +3.6) | Ersetzt rsi_reversion(2, 15, 80) |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot sollte mindestens eine Transaktion durchgeführt haben, um seine Leistung bewerten zu können.
- Der PnL (Profit and Loss) Total bei 0 deutet darauf hin, dass weder Gewinne noch Verluste erzielt wurden.
- Es wurden keine großen Kursbewegungen (big_moves) verzeichnet, was bedeutet, dass der Bot möglicherweise keine effektiven Handlungen durchgeführt hat.

**Fehlende Informationen:**
- Termine wie Quartalszahlen oder Makrodaten, die die Handelsdecisions beeinflussen könnten.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Der Bot hat keine Transaktionen durchgeführt, und es wurden keine großen Kursbewegungen verpasst, da keine existieren. Ursache: Es fehlen Informationen, die die Handelsdecisions beeinflussen.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +3.8 %, Rohöl Brent (BZ=F) +3.2 %, Weizen (ZW=F) +5.7 %, Gold (GC=F) -0.8 %, Erdgas (NG=F) -10.8 %, Volatilitätsindex VIX (^VIX) -27.8 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -1.0 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| GOOGL | neutral | Die Werte sind gemischten Art, wobei einige positive Indikatoren wie die Steigerung von Google-Aktien und die Wachstumsthemen wie Digitalisierung und Wirtschaftswachstum vorhanden sind. Allerdings fallen auch negative Indikatoren wie die fallenden Erdgaspreise und die Zinsen ins Gewicht. Die Schlagzeilen deuten weder eindeutig positiv noch negativ, was eine neutrale Bewertung rechtfertigt. | GOOGL, GOOG, AMZN, AAPL, FB, Wirtschaftswachstum, Digitalisierung, Handelskonflikte, Digitalregulierung |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und Nachbetrachtungen, sind die Strategien im Moment noch nicht ausreichend erprobt. Es fehlen aktive Handelsstrategien und relevantes Handelspotential. Wir sollten fokussieren, Strategien zu identifizieren, die sowohl bei Kursbewegungen als auch bei stabilen Marktlagen Leistungen erbringen.

- rsi_reversion(3, 20, 65): RSI-Verkehr in der Mitte der Zahlen kann Kursänderungen ankündigen.
- trend_rsi(2, 5, 50, 100): RSI-Gefälle können Trends in den frühen Phasen erkennen.
- rsi_reversion(10, 30, 75): Langfristig verkehrter RSI kann langfristig in Kursstiegen münden.
- rsi_reversion(5, 20, 70): Kurzfristige RSI-Verkehrstrend kann schnell in Kursbewegungen münden.
- trend_rsi(3, 10, 60, 100): RSI-Gefälle in Kombination mit Trenderkennung kann langfristige Kurssteigerungen ankündigen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
