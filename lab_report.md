# Laborbericht 2026-12-21 18:10 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| JPM | aufwaerts | verbessert | rsi_reversion(2, 19, 60) | 8.3 | -14.2 | 0.74 / -0.53 | 2/4 im Plus (+8.2, -13.5, +1.0, -13.8) | Ersetzt rsi_reversion(5, 20, 70) |
| JPM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | seitwaerts | behalten | rsi_reversion(5, 10, 70) | 5.3 | 10.2 | 1.41 / 0.82 | 2/2 im Plus (–, +4.6, –, +0.4) | Weiterhin bester Kandidat |
| JPM | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat sich auf negative Marktreaktionen wie bei ANT reagiert, was vermutlich auf eine schnelle Handlung hindeutet.
- Die laufenden Strategien haben keine Kursbewegungen im großen Maßstab verpasst, was zeigt, dass sie stabil sind.
- Es gibt keine klaren Kursbewegungen, die den Bot veranlasst hätten, seine Handlungsstrategien zu ändern, was einen Fokus auf schnellere Reaktionen nötig macht.

**Fehlende Informationen:**
- Termine wie Quartalszahlen oder Makrodaten, die direkt die Werte der Aktien beeinflussen, fehlen.

**Verpasste oder falsch gehandelte Bewegungen:**
- GOOGL: Die positiven Nachrichten über den positiven Entwicklungshorizont könnten zu einer Handlung führen, da sie den Kurs beeinflussen könnten.
- AAPL: Der positive Trend für AI-Technologien sollte in Betracht gezogen werden, da es potenzielle Anreize für die Aktie gibt.
- MSFT: Die Nachrichten über Anthropic könnten den Markt beeinflussen, obwohl sie MSFT direkt nicht betreffen, könnten sie den technologischen Sektor insgesamt verändern.
- NVDA: Obwohl Anthropic und AMD nicht direkt auf Nvidia einwirken, könnten sie den technologischen Sektor beeinflussen, was die Strategie anpassen lassen könnte.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.8 %, Rohöl Brent (BZ=F) +3.9 %, Weizen (ZW=F) +5.5 %, Gold (GC=F) -1.4 %, Erdgas (NG=F) -11.0 %, Volatilitätsindex VIX (^VIX) -29.5 %, US-Zinsen 10 Jahre (^TNX) +3.2 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| JPM | positiv | JPMorgan hat positive Nachrichten veröffentlicht, die auf Steigerung der Aktie hindeuten. Die Marktzahlen sind in der Regel positiv, da sie auf die Wachstumsprognosen der Bank hindeuten. Allerdings gibt es auch einige Risiken, da die Zinssprüche steigen, was das Kostenvorhaben der Banken beeinträchtigen kann. | JPM, US-Wirtschaft, Bundesreserverekozahlung, Bankenregulierung |

## Ideen des Sprachmodells

Basierend auf den Testergebnissen und der Nachbetrachtung, sind einige Schwachstellen identifiziert. Insbesondere die fehlenden Marktreaktionen auf wichtige Ereignisse, wie Quartalszahlen oder Makrodaten, und die langsame Reaktion auf negative Marktreaktionen bedürfen einer Überprüfung. Wir schlagen neue Strategien vor, um diese Defizite zu überwinden.

- rsi_reversion(2, 15, 60): Höhere Sensibilität für kurzfristige Marktrüttelung
- trend_rsi(2, 10, 65, 75): Bessere Reaktion auf negative Marktreaktionen
- sma_cross(5, 100): Schnellere Kursbewegungen in Bezug auf langfristige Trends

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
