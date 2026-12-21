# Laborbericht 2026-12-21 11:08 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 10, 56, 160) | 14.4 | -2.9 | 0.71 / 0.11 | 4/4 im Plus (+14.0, +27.5, +10.1, +7.3) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine Gewinne erzielt, was darauf hindeutet, dass die Handelssignale möglicherweise fehlerhaft oder ineffektiv waren.

**Verpasste oder falsch gehandelte Bewegungen:**
- {'Aktie': 'UNKannt', 'Ursache': 'Es fehlen relevante Nachrichten oder Daten, die den Handel beeinflusst haben könnten.'}

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.3 %, Rohöl Brent (BZ=F) +3.9 %, Weizen (ZW=F) +5.3 %, Gold (GC=F) -0.8 %, Erdgas (NG=F) -10.7 %, Volatilitätsindex VIX (^VIX) -28.0 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Die Schlagzeilen weisen sowohl positive als auch negative Aspekte auf, was einen neutralen Standpunkt unterstützt. Der aktuelle Trend der Aktie NVDA ist stark ansteigend, was im positiven Bereich liegt, trotz einiger Warnsignale in den Schlagzeilen. | AMD, MSFT, AAPL, INTC, Semikonductoren, Technologie, Chipmobilität, Inflation |

## Ideen des Sprachmodells

Die Strategie-Berater beobachtet, dass der Bot keine geschlossenen Trades und ein Gesamtgewinnvermögen von 0 hatte. Es wurde vermutet, dass dies darauf hindeutet, dass seine Strategien ineffektiv waren oder dass keine Kursbewegungen stattfanden, um den Bot in Aktion zu bringen. Darüber hinaus wurden wichtige Marktdaten wie Quartalszahlen und Makrodaten nicht berücksichtigt.

- rsi_reversion(3, 15, 80): Eine kürzere RSI-Periode mit einem niedrigeren Verkaufs-Umkehrs-Umfang könnte frühere Kursbewegungen nutzen.
- sma_cross(10, 200): Eine schnellere Schnell-SMA mit einer langsameren Langsam-SMA könnte Kursbewegungen schneller erkennen.
- trend_rsi(2, 15, 55, 150): Ein leicht gekürztes RSI-Trend-Modell könnte Marktbewegungen schneller identifizieren.
- trend_rsi(4, 15, 60, 200): Ein leicht gekürztes RSI-Trend-Modell könnte Kursbewegungen schneller erkennen.
- sma_cross(8, 200): Ein schnelleres Schnell-SMA könnte Kursbewegungen schneller erkennen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
