# Laborbericht 2026-12-21 03:23 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | behalten | rsi_reversion(2, 8, 50) | 2.7 | -17.9 | 0.26 / -0.93 | 3/4 im Plus (+13.1, +4.4, +3.2, -0.5) | Weiterhin bester Kandidat |
| MSFT | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | seitwaerts | behalten | trend_rsi(2, 30, 56, 250) | 3.1 | -11.5 | 0.66 / -0.69 | 2/3 im Plus (-2.2, –, +6.2, +1.0) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Kein besserer Kandidat gefunden |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine Gewinne erzielt, was darauf hindeutet, dass der Algorithmus möglicherweise ineffektiv war oder dass die Marktmovements nicht vorausgesagt wurden.

**Verpasste oder falsch gehandelte Bewegungen:**
- {'Aktie': 'Fehlen Marktdepressionsperioden', 'Ursache': 'Der Bot hat keine Kursbewegungen verpasst, da keine geschlossenen Trades aufgeführt sind. Dies könnte darauf hindeuten, dass der Bot in Ruhephasen nicht handelt.'}

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.5 %, Rohöl Brent (BZ=F) +3.8 %, Weizen (ZW=F) +5.9 %, Gold (GC=F) -0.6 %, Erdgas (NG=F) -10.8 %, Volatilitätsindex VIX (^VIX) -25.2 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.9 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | neutral | Die aktuelle Entwicklung der Microsoft-Aktie ist auf neutral geprägt. Obwohl es positive Schlagzeilen gibt, die auf ein starker Wachstum potenziell hindeuten, gibt es auch keinen klaren Negativdruck. Die Zusammenhänge mit anderen Unternehmen und Märkten sind gemischt, und es gibt keine überwiegend positive oder negative Trends, die die Aktie massiv beeinflussen würden. | INTC, AMZN, GOOGL, CL=F, OIL, Semikundenzulieferer, Online-Handel, Suchmaschinen, Energiepreise |

## Ideen des Sprachmodells

Die Strategie-Bot-Resultate zeigen, dass derzeit keine geschlossenen Trades vorhanden sind, was zu nullem PnL und Sharpe-Verhältnis führt. Es sind keine eindeutigen Lektionen abzuleiten, da der Bot keine Handelsgeschehnisse hatte. Basierend auf den Ergebnissen wird eine Optimierung der Parameter vorgeschlagen, um Gewinne zu erzielen.

- rsi_reversion(5, 25, 80): Erweiterung der Kupferperiode, um Reversionsmechanismen besser zu nutzen.
- trend_rsi(2, 20, 70, 200): Erhöhung der Trendtage, um längere Trends besser zu erkennen.
- rsi_reversion(10, 35, 70): Verkürzung der Kupferperiode, um aktuelleren Reversionsmechanismen zu folgen.
- trend_rsi(2, 25, 75, 250): Erhöhung der Periode und der Trendtage, um längere Trends besser zu erkennen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
