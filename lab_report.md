# Laborbericht 2026-12-21 11:34 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GOOGL | aufwaerts | behalten | rsi_reversion(14, 30, 62) | 15.2 | 29.5 | 1.71 / 0.90 | 1/1 im Plus (–, –, +7.3, –) | Bestehende Strategie bleibt besser |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 88) | 6.2 | -4.3 | 0.96 / -0.46 | 2/2 im Plus (+19.8, –, –, +14.5) | Bestehende Strategie bleibt besser |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | behalten | rsi_reversion(3, 20, 65) | 18.1 | -2.9 | 1.41 / -0.13 | 1/1 im Plus (–, –, –, +3.6) | Kein besserer Kandidat gefunden |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keinen Gewinn erzielt, was darauf schließen lässt, dass der aktuelle Handelstrategie fehlt ein entscheidendes Element, das die Gewinne erzeugt.

**Fehlende Informationen:**
- keine Informationen zur Handelsstrategie

**Verpasste oder falsch gehandelte Bewegungen:**
- {'Aktie': 'N/A', 'Ursache': 'Es wurden keine großen Kursbewegungen verpasst, da keine in der Datenbank vorhanden waren.'}

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.3 %, Rohöl Brent (BZ=F) +3.8 %, Weizen (ZW=F) +5.5 %, Gold (GC=F) -0.8 %, Erdgas (NG=F) -10.1 %, Volatilitätsindex VIX (^VIX) -27.9 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| GOOGL | neutral | Der aktuelle Makro-Background weist sowohl positiv als auch negativ auswirkende Faktoren auf. Einige Rohstoffpreissteigerungen könnten negativ wirken, während niedrigere Erdgaspreise positive Auswirkungen haben könnten. Die zukünftige AI-Kapitalexpansionsbilanz könnte sowohl für Google als auch für seine Konkurrenten in die Zukunft laufen. Schlagzeilen deuten auf eine leichte Stärkung hin, aber auch auf zukünftige Herausforderungen. | GOOGL, AMZN, FB, NFLX, INTC, MSFT, AWS, E-Commerce, Social Media, Streaming |

## Ideen des Sprachmodells

Die aktuellen Strategien haben alle in Test und Paper-Trading keine Gewinne erzielt, was auf ineffektive Handelslogik hindeutet. Es wird vorgeschlagen, neue Parametervarianten zu prüfen, um diese Situation zu verbessern.

- rsi_reversion(3, 10, 80): Eine kürzere Periode für RSI und ein höherer Verkaufs-Threshold sollten Kürzere Trendänderungen und -reaktionen ermöglichen.
- trend_rsi(2, 10, 40, 80): Ein kürzere Periode für RSI und ein niedrigerer Verkaufs-Threshold sollten Kürzere Trendänderungen und -reaktionen ermöglichen.
- rsi_reversion(10, 20, 80): Eine längere Periode für RSI sollte langanhaltende Trends besser identifizieren.
- trend_rsi(2, 10, 40, 100): Ein niedrigerer Verkaufs-Threshold sollte Kürzere Trends und -reaktionen einfangen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
