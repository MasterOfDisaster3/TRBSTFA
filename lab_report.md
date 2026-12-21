# Laborbericht 2026-12-21 07:32 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | verbessert | trend_rsi(2, 8, 50, 100) | 2.3 | -17.9 | 0.28 / -0.93 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Ersetzt rsi_reversion(2, 8, 50) |
| MSFT | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | seitwaerts | verbessert | rsi_reversion(5, 30, 40) | 6.8 | -11.5 | 0.84 / -0.69 | 3/3 im Plus (+0.2, –, +9.7, +2.0) | Ersetzt trend_rsi(2, 30, 56, 250) |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Kein besserer Kandidat gefunden |
| GOOGL | aufwaerts | behalten | rsi_reversion(14, 30, 62) | 15.2 | 29.5 | 1.71 / 0.90 | 1/1 im Plus (–, –, +7.3, –) | Kein besserer Kandidat gefunden |
| GOOGL | abwaerts | verbessert | rsi_reversion(2, 10, 88) | 6.2 | -4.3 | 0.96 / -0.46 | 2/2 im Plus (+19.8, –, –, +14.5) | Ersetzt rsi_reversion(2, 10, 50) |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | verbessert | rsi_reversion(2, 15, 80) | 11.9 | -2.9 | 0.91 / -0.13 | 1/1 im Plus (–, –, –, +6.3) | Ersetzt rsi_reversion(14, 30, 70) |
| XOM | aufwaerts | verbessert | rsi_reversion(2, 15, 80) | 30.9 | 33.7 | 1.75 / 1.05 | 1/3 im Plus (-9.3, -6.2, +8.4, –) | Ersetzt sma_cross(6, 50) |
| XOM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | seitwaerts | behalten | rsi_reversion(5, 10, 50) | 4.9 | -1.2 | 1.24 / -0.14 | 1/2 im Plus (+4.2, –, -1.3, –) | Bestehende Strategie bleibt besser |
| XOM | volatil | behalten | rsi_reversion(2, 10, 70) | 1.7 | 0.1 | 1.44 / 0.08 | 1/1 im Plus (–, –, –, +4.9) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Ohne abgeschlossene Handelstransaktionen kann keine Leistung beurteilt werden. Der Bot sollte mindestens einen Handel abschließen, um sein Leistungspotenzial zu bewerten.
- Ein PnL von 0 deutet darauf hin, dass der Bot möglicherweise nicht effektiv genug investiert hat. Es könnte sich hierbei um ein Fehlen von Strategiefehlern handeln.
- Es wurden keine großen Kursbewegungen identifiziert, daher kann der Bot möglicherweise nicht gut auf schnelle Kursänderungen reagiert haben. Dies könnte auf eine fehlende oder ineffektive Strategie hinweisen.
- Es wurden keine Gebühren gemeldet. Dies könnte bedeuten, dass der Bot in der Phase ohne Gebühren arbeitet, oder dass sie nicht berücksichtigt wurden. In jedem Fall sollte die Verwendung von Gebühren in der Bewertung der Leistung berücksichtigt werden.

**Fehlende Informationen:**
- Möglicherweise fehlen wichtige Marktinfo, wie z.B. Quartalszahlen, Makrodaten, Sektortrends, die den Handelsentscheidungen des Bots helfen könnten.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Keine Kursbewegungen wurden verpasst, da keine abgeschlossenen Handelstransaktionen vorliegen.
- Ursache: Da keine Handelstransaktionen erfolgt sind, kann keine Ursache für den Verpassen von Kursbewegungen identifiziert werden.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +3.9 %, Rohöl Brent (BZ=F) +3.3 %, Weizen (ZW=F) +5.7 %, Gold (GC=F) -0.7 %, Erdgas (NG=F) -11.5 %, Volatilitätsindex VIX (^VIX) -25.2 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.9 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | neutral | Die Schlagzeilen zeigen eine Mischung von positiven und negativen Aspekten, was einen neutrale Auswirkung auf die Aktie hat. Die makroökonomischen Indikatoren weisen eine Mischung von positiven und negativen Bewegungen auf, die sich insgesamt auf neutral auswirken. | INTC, AMZN, GOOGL, APPL, CL=F, Semikonduktorteilnahmen, E-Commerce, Wettbewerbsentwicklung, iOS-Integration |
| GOOGL | neutral | Die aktuellen Makroindikatoren weisen nur kleine Wechselschwankungen auf, während die aktienbezogenen Indikatoren in verschiedenen Richtungen weisen. Die positiven Schlagzeilen wie die Aussagen von Elon Musk über Grok 4.9 und die steigenden Futures-Frakturen des Nasdaq und S&P 500 deuten auf eine positive Stimmung hin, die jedoch von negativen Faktoren wie den sinkenden Erdgaspreisen und den wachsenden Sorgen um die KI-Gewichtung gemildert wird. | GOOGL, FB, AMZN, AAPL, NFLX, Digitalisierung, Social Media, Online-Streaming, Wirtschaftswachstum |
| XOM | neutral | Die Aktienbewegungen der Unternehmen sind gemischt, wobei ExxonMobil ein positiveres Ergebnis zeigte. Schlagzeilen beziehen sich auf geopolitische Entwicklungen in Iraq, die sowohl Chancen als auch Risiken mit sich bringen. Die Klimapolitik bleibt eine potenzielle Unsicherheit, ohne direkte Auswirkungen auf die Aktie. | CVX, BP, SNP, Kohlenwasserstoffpreise, Klimapolitik, OPEC+ |

## Ideen des Sprachmodells

Basierend auf den bereitgestellten Informationen sind einige Schwächen der aktuellen Strategie zu identifizieren. Es fehlen Gebühren, abgeschlossene Trades und signifikante Kursbewegungen, um die Leistung der Strategien zu bewerten. Deshalb werden neue Parametervarianten vorgeschlagen, um diese Lücken zu schließen und die Strategie zu verbessern.

- rsi_reversion(2, 15, 80): Zur Verbesserung der RSI-Regression bei geringen RSI-Werten
- rsi_reversion(2, 10, 70): Zu kurze RSI-Zeitreihen für hohe RSI-Werte
- trend_rsi(2, 30, 50, 200): Zu hohe RSI-Werte für Verkaufszeichen
- trend_rsi(2, 30, 40, 100): Zu niedrige RSI-Werte für Kaufsignale

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
