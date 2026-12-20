# Laborbericht 2026-12-20 21:41 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | verbessert | trend_rsi(2, 20, 70, 150) | 8.9 | -2.9 | 0.44 / 0.11 | 4/4 im Plus (+23.5, +24.3, +36.5, +22.3) | Ersetzt trend_rsi(5, 30, 60, 200) |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-20: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Keine Gewinne trotz fehlender closed_trades deuten auf eine Mangelhaftigkeit in der Strategie hin.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Unbekannte Ursache, da keine Kursbewegungen und Nachrichten analysiert wurden.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.5 %, Rohöl Brent (BZ=F) +3.6 %, Weizen (ZW=F) +3.0 %, Gold (GC=F) -1.8 %, Erdgas (NG=F) -10.1 %, Volatilitätsindex VIX (^VIX) -25.2 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -1.1 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Die Makro-Indikatoren weisen gemischte Tendenzen auf, mit erhöhten Rohöl- und Weizenpreisen sowie einem Rückgang des Erdgaspreises. Die Aktie NVDA hat einen starken Anstieg in den letzten Tagen, was positiv erscheint. Die Schlagzeilen deuten auf aktive politische Maßnahmen und optimistische Prognosen hin, was ebenfalls positiv ist. Allerdings gibt es auch einige Risiken, wie etwa die US-Chinashandelsbeziehungen und die semikundiererkrise, die negativ beeinflussen können. | AMD, MSFT, AAPL, INTC, semiconductor shortage, chipmaker performance, technology sector outlook, US-China trade relations |

## Ideen des Sprachmodells

Die aktuellen Strategien haben keine zufriedenstellenden Ergebnisse erzielt, da sie keine Trades abgeschlossen haben und keine Kursbewegungen verpasst oder falsch gehandelt wurden. Wir müssen neue Strategien entwickeln, die den Handel aktivieren und gleichzeitig den Profit erzielen können.

- rsi_reversion(2, 10, 80): RSI-Folgerücksetzungen mit kürzerer Periode für schnelleres Handeln
- trend_rsi(2, 20, 70, 150): RSI-Trenderkennung mit erweitertem Trenddauerwert für längere Positionen
- rsi_reversion(14, 30, 80): RSI-Folgerücksetzungen mit erweiterten Käufereingriffswerten für längere Positionen
- trend_rsi(2, 30, 80, 200): RSI-Trenderkennung mit erweiterten Käufereingriffswerten für längere Positionen

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
