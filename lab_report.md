# Laborbericht 2026-12-21 10:07 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMZN | aufwaerts | verbessert | trend_rsi(3, 20, 70, 200) | 17.7 | -19.4 | 0.95 / -0.55 | 3/3 im Plus (–, +12.8, +3.8, +0.5) | Ersetzt rsi_reversion(2, 10, 75) |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot konnte keine trades abschließen, was einen PnL von 0 ergeben hat.
- Es gibt keine großen Kursbewegungen, die der Bot verpasst haben könnte, da die Liste leer ist.
- Es wurden keine Gebühren gezahlt, was einen möglichen Indikator für geringe Aktivität oder schlechten Handelshinweis sein könnte.

**Fehlende Informationen:**
- Keine Kursbewegungen wurden verpasst, daher fehlt wahrscheinlich nicht relevante Informationen zum Handeln.

**Verpasste oder falsch gehandelte Bewegungen:**
- Keine Aktien wurden verpasst, da die Liste leer ist.
- Es ist unwahrscheinlich, dass der Bot wichtige Informationen verpasst hat, da die Liste leer ist.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +3.7 %, Rohöl Brent (BZ=F) +3.1 %, Weizen (ZW=F) +5.6 %, Gold (GC=F) -0.6 %, Erdgas (NG=F) -10.6 %, Volatilitätsindex VIX (^VIX) -27.6 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AMZN | neutral | Die aktuellen Makrodaten und die Aktienbewegungen sind gemischt, aber die Schlagzeilen deuten auf mögliche positive Entwicklungen hin, insbesondere im Bereich Cloud-Dienste und E-Commerce. Gleichzeitig sind jedoch Risiken zu beachten, insbesondere in den Globalen Handelsbereichen. | AMZN.S, GOOGL, NFLX, BABA, CL=F, Cloud-Dienste, E-Commerce, Globaler Handel, Digitalisierung |

## Ideen des Sprachmodells

Betrachtet die Ergebnisse der bisherigen Strategien, sind die meisten mit PnL = 0 oder 0 Trades, was den Schluss zulässt, dass die Strategien noch nicht optimal abgestimmt sind oder nicht in der Lage sind, handelbare Kursbewegungen zu erkennen.

- rsi_reversion(3, 15, 85): Mittlere RSI-Werte könnten bei mittlere Kursbewegungen besser funktionsfähig sein als extrem tief oder hoch.
- trend_rsi(3, 10, 55, 150): Kürzere RSI-Periode und kürzerer Trend-Verfolgungs-Zeitraum könnten bei schnelleren Marktbewegungen effektiver sein.
- rsi_reversion(14, 30, 75): Hohe RSI-Werte könnten bei stark ansteigenden Markten besser reagieren.
- trend_rsi(4, 20, 70, 200): Kurze RSI-Periode und lange Trend-Verfolgungs-Zeitraum könnten bei langsamerer Marktbewegung effektiver sein.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
