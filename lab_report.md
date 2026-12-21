# Laborbericht 2026-12-21 13:58 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GOOGL | aufwaerts | behalten | rsi_reversion(14, 30, 62) | 15.2 | 29.5 | 1.71 / 0.90 | 1/1 im Plus (–, –, +7.3, –) | Kein besserer Kandidat gefunden |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 88) | 6.2 | -4.3 | 0.96 / -0.46 | 2/2 im Plus (+19.8, –, –, +14.5) | Bestehende Strategie bleibt besser |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | behalten | rsi_reversion(3, 20, 65) | 18.1 | -2.9 | 1.41 / -0.13 | 1/1 im Plus (–, –, –, +3.6) | Kein besserer Kandidat gefunden |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Derzeit gibt es keine geöffneten oder abgeschlossenen Trades, was uns keine direkten Bewertungsmöglichkeiten bietet. Allerdings ist es wichtig, die Gebührenstruktur zu überprüfen, um sicherzustellen, dass sie im Verhältnis zum Gewinn akzeptabel sind.
- Es gibt bisher keine signifikanten Kursbewegungen oder große Handelschancen, was den Bot keinen Handel ermöglicht hat. Dies könnte darauf hindeuten, dass die genutzten Algorithmen nicht in der Lage waren, die Markttrends zu erkennen oder zu prognostizieren.
- Die Gebühren betragen 0, was in diesem Fall positiv ist, da sie sich im Verhältnis zum aktuellen Ergebnis nicht als ein Faktor herausstellen.

**Fehlende Informationen:**
- Termine wie Quartalszahlen, Makrodaten, Sektortrend

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Die fehlende Fähigkeit, Markttrends zu erkennen, vermutlich auf die fehlende oder unzureichende Information zurückzuführen, die der Bot zurzeit erhält. 

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.5 %, Rohöl Brent (BZ=F) +4.6 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.3 %, Erdgas (NG=F) -10.4 %, Volatilitätsindex VIX (^VIX) -29.5 %, US-Zinsen 10 Jahre (^TNX) +3.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| GOOGL | neutral | Die Makroökonomie zeigt gemischte Indikatoren, mit einer allgemeinen Stabilisierung des VIX und steigenden Rohölpreisen, die Google möglicherweise positiv beeinflussen könnten. Die Schlagzeilen sind vor allem positiv für Google und zeigen potenzielle wachsende Verwendungen des Cloud-Business. Allerdings ist es wichtig zu beachten, dass andere Tech-Unternehmen ähnliche Entwicklungen erleben, was die Konkurrenz auf dem Markt stärken könnte. | GOOGL, AMZN, FB, AAPL, NFLX, MSFT, Wirtschaftswachstum, Cloud-Dienstleistungen, Online-Handel, Digitalisierung |

## Ideen des Sprachmodells

Es gibt eine Mischung von strategischen Erfolgen und Fehlern. Die Strategien arbeiten in unterschiedlichen Kursbewegungen und Marklagen, aber es fehlen wichtige Informationen über große Kursbewegungen und eventuelle Markttrends. Ohne diese Informationen ist die Bewertung der Strategien begrenzt.


Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
