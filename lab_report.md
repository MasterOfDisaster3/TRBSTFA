# Laborbericht 2026-12-21 16:55 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -3.2 | 0.75 / 0.10 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Kein besserer Kandidat gefunden |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.3 | 0.13 / -0.63 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Keine Kursbewegungen wurden verpasst, da alle Entscheidungen 'unverändert' blieben, aber eine Neuauswertung der Positionen für ANT und JPM wurde vorgeschlagen, was zeigt, dass zusätzliche Informationen für diese Aktien nützlich gewesen wären.
- Die Schlagzeilen und Nachrichten haben keine direkten Einflüsse auf die Handelsentscheidungen der Bots, was zeigt, dass die aktuelle Strategie möglicherweise zu vage ist und eine stärkere Fokussierung auf relevante Informationen notwendig ist.

**Fehlende Informationen:**
- Termine wie Quartalszahlen, Makrodaten, Sektortrend
- Spezifische Firmen- und Branchen-News, die direkt auf die Aktien der genannten Unternehmen einwirken.

**Verpasste oder falsch gehandelte Bewegungen:**
- ANT: Die Nachrichten beziehen sich auf Anthropic und könnten potenzielle Veränderungen in der Industrie und die Position von ANT beeinflussen.
- JPM: Innovations- und Growth-Chancen im Bereich AI und Wealth Management könnten die strategische Richtung des Unternehmens beeinflussen.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.9 %, Rohöl Brent (BZ=F) +3.8 %, Weizen (ZW=F) +5.7 %, Gold (GC=F) -1.2 %, Erdgas (NG=F) -11.6 %, Volatilitätsindex VIX (^VIX) -28.6 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | positiv | Die Aktie NVDA zeigte in den letzten fünf Tagen einen starken Anstieg von 14.43%, was ein positives Signal darstellt. Die Schlagzeilen weisen auf mögliche Anschaffungen und Wachstumsmöglichkeiten hin. Der Halbleitersektor, in dem NVDA operiert, bleibt auch im Makromarkt stabil, da die Rohölpreise nur geringfügig gestiegen sind, während die Zinssätze steigen. Obwohl Erdgaspreise stark fielen, hat dies einen geringen Einfluss auf die Halbleiterbranche. | AMD, MSFT, GOOGL, CL=F, Semikonduktor-Branche, Technologie-Markt, Koreanische Gelee-Konflikt, Ölpreise |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und den nachgesehenen Lehren, ist die Strategie für einigen Aktien zu allgemein und profitiert möglicherweise nicht genügend von spezifischen Nachrichten und Ereignissen. Diese Schwächen können durch die Einführung von spezifischeren Indikatoren und die Berücksichtigung von relevanter Nachrichtenanalyse ausgeschlossen werden.


Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
