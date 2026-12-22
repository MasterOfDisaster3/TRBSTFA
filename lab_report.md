# Laborbericht 2026-12-22 02:05 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GOOGL | aufwaerts | behalten | rsi_reversion(14, 30, 65) | 22.4 | 29.4 | 2.18 / 0.89 | 2/2 im Plus (–, –, +5.2, +0.5) | Bestehende Strategie bleibt besser |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 88) | 6.2 | -4.3 | 0.96 / -0.46 | 2/2 im Plus (+16.7, –, –, +14.5) | Bestehende Strategie bleibt besser |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | behalten | rsi_reversion(3, 20, 65) | 18.1 | -2.9 | 1.41 / -0.13 | 1/1 im Plus (–, –, –, +3.6) | Kein besserer Kandidat gefunden |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-22: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine abgeschlossenen Transaktionen (closed_trades) und ein PnL von 0, was eine negative Performance zeigt. Dies deutet darauf hin, dass der Algorithmus möglicherweise fehlerhaft oder ineffektiv ist.
- Es wurden keine großen Kursbewegungen (big_moves) identifiziert, was bedeutet, dass der Bot möglicherweise nicht in der Lage war, auf signifikante Markteinflüsse zu reagieren.
- Es wurden keine Gebühren (fees_paid) gezahlt, was positiv ist, da es keine Transaktionen gab.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Ursache: Keine abgeschlossenen Transaktionen - der Algorithmus scheint keine handelwürdigen Kursbewegungen identifiziert oder ausgenutzt zu haben.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.9 %, Rohöl Brent (BZ=F) +4.1 %, Weizen (ZW=F) +5.2 %, Gold (GC=F) -1.6 %, Erdgas (NG=F) -11.1 %, Volatilitätsindex VIX (^VIX) -30.9 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.5 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| GOOGL | neutral | Die aktuellen Indikatoren zeichnen sich durch ein gemischtes Bild aus. Positive Aspekte sind die Stärkung der Google-Aktie und die positiven Schlagzeilen. Hingegen dehnt sich ein wachsendes AI- und Cloud-Bewusstsein aus, was gleichzeitig Chancen und Risiken mit sich bringt. | GOOGL, AMZN, FB, NFLX, AAPL, INTC, Cloud-Dienste, E-Commerce, Social Media, Streaming |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und der Analysen der Strategie-Bausteine, sind einige schwache Punkte zu identifizieren. Die Strategien scheinen insbesondere in der Handhabung von kurzen Datenperioden, fehlenden spezifischen Nachrichten und dem Fehlen von Makroökonomischen Indikatoren zu leiden. Daher werden wir einige neue Parametervarianten vorschlagen, die diese Defizite adressieren.

- rsi_reversion(2, 20, 60): Erhöht die Reaktionsfähigkeit auf kurze Perioden und verbessert die Fähigkeit, spezifische Nachrichten zu berücksichtigen.
- sma_cross(5, 50): Verbessert die Reaktion auf termine wie Quartalszahlen und spezifische Unternehmenskommunikation.
- trend_rsi(2, 8, 60, 90): Optimiert die Sensitivität für kurze Trends und verbessert die Reaktion auf relevante Nachrichten.
- rsi_reversion(2, 10, 55): Verbessert die Reaktionsfähigkeit auf kurze Trends und optimiert die Handelssignale bei fehlenden spezifischen Nachrichten.
- trend_rsi(2, 15, 85, 120): Optimiert die Sensitivität für langfristige Trends und verbessert die Handelssignale.
- sma_cross(10, 200): Verbessert die Reaktion auf langfristige Trends und termine wie Quartalszahlen.
- trend_rsi(2, 25, 60, 100): Optimiert die Sensitivität für langfristige Trends und verbessert die Handelssignale.
- rsi_reversion(2, 30, 50): Verbessert die Reaktionsfähigkeit auf kurze Trends und optimiert die Handelssignale.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
