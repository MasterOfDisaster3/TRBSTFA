# Laborbericht 2026-12-21 20:45 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -18.9 | 0.28 / -0.98 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Bestehende Strategie bleibt besser |
| MSFT | abwaerts | behalten | trend_rsi(2, 10, 86, 75) | 11.0 | 27.1 | 1.46 / 1.10 | 0/1 im Plus (-0.9, –, –, –) | Bestehende Strategie bleibt besser |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 10, 56) | 11.2 | -10.3 | 1.43 / -0.60 | 2/3 im Plus (-0.5, –, +11.1, +0.1) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Kein besserer Kandidat gefunden |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Die Entscheidungen basieren zu stark auf unzureichenden oder irrelevanten Nachrichten, was zu fehlenden Handlungen führt.
- Fehlen relevante Marktindikatoren, die die Kursbewegungen prägen, wird es zu Missverständnissen und Fehlhandlungen kommen.
- Es ist schwierig, eine aktive Strategie durchzuführen, wenn die Nachrichten irrelevant sind oder unzugänglich sind.

**Fehlende Informationen:**
- Termine wie Quartalszahlen
- Makrodaten
- Sektortrends
- Konkurrenzinformationen

**Verpasste oder falsch gehandelte Bewegungen:**
- GOOGL: $1 Billion FTC Penalty (Should shareholders be worried?)
- MSFT: AI in Healthcare Market Forecast to Grow from $53.7 Billion (2026) to $510.3 Billion by 2033, Profiling Microsoft, NVIDIA, Siemens Healthineers & 7 Other Key Players

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.4 %, Rohöl Brent (BZ=F) +4.6 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.6 %, Erdgas (NG=F) -11.5 %, Volatilitätsindex VIX (^VIX) -31.0 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | positiv | Die Aktie MSFT profitiert von starkem wachsender AI- und Technologie-Markt, und die positiven Schlagzeilen vermitteln eine optimistische Sicht. Neben den ansteigenden Rohstoffkursen hat die Aktie MSFT in den letzten fünf Tagen erhebliche Gewinne erzielt, was auf eine positive Marktreaktion schließen lässt. | INTC, AMZN, GOOGL, CL=F, UNG, Semiconductor Industry, E-commerce Trends, Tech Mergers and Acquisitions, Oil Prices |

## Ideen des Sprachmodells

Basierend auf den bisherigen Ergebnissen und der Nachbetrachtung, müssen die Strategien angepasst werden, um langfristigen Trends und relevanteren Nachrichten besser zu folgen. Wir werden kritische Marktindikatoren und relevante Ereignisse integrieren.

- trend_rsi(2, 20, 60, 120): Langfristige Trends im Markt mit zusätzlicher Betonung auf makroökonomischen Indikatoren
- rsi_reversion(5, 30, 75): Reversion von RSI, um kurzfristige Kursbewegungen besser zu handhaben, ohne auf irrelevanten Nachrichten zu reagieren
- rsi_reversion(3, 20, 65): RSI-Regression mit zusätzlicher Betonung auf Nachrichten, die relevant für den Markt sind
- trend_rsi(3, 15, 70, 150): Langfristige Trends mit kurzfristigen RSI-Indikatoren, um Reaktion auf kritische Ereignisse zu verbessern
- rsi_reversion(4, 30, 70): Langfristige RSI-Regression mit zusätzlicher Betonung auf geographische und makroökonomische Faktoren

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
