# Laborbericht 2026-12-21 03:53 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 20, 70, 150) | 8.9 | -2.9 | 0.44 / 0.11 | 4/4 im Plus (+23.5, +24.3, +36.5, +22.3) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot benötigt einen Mindestgewinn, der den Gebühren und Risiken entspricht.
- Es muss eine Strategie geben, um Kursbewegungen zu erkennen und zu profitieren.

**Fehlende Informationen:**
- Keine Informationen über Quartalszahlen oder Makrodaten zur Verfügung.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Ursache - Es wurden keine Kursbewegungen beobachtet, um Handlungen zu ergreifen.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.6 %, Rohöl Brent (BZ=F) +3.9 %, Weizen (ZW=F) +5.8 %, Gold (GC=F) -0.6 %, Erdgas (NG=F) -10.9 %, Volatilitätsindex VIX (^VIX) -25.2 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.9 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | positiv | Die Aktie NVDA hat einen starken Anstieg von 10.73% in den letzten 5 Tagen. Die positiven Schlagzeilen deuten auf eine mögliche wachsende Nachfrage hin. Neben der Verbundenheit mit AMD, die ebenfalls stark anstieg, bleibt das Makroumfeld im Wesentlichen neutral zu positiv, was das Potenzial für weitere Anstiege unterstützt. | AMD, MSFT, GOOGL, CL=F, chipmkt, semiconductors, tech, oilprices |

## Ideen des Sprachmodells

Die fehlenden geschlossenen Trades und Kursbewegungen deuten darauf hin, dass die Strategie möglicherweise nicht optimal eingerichtet ist. Insbesondere die fehlenden Kursbewegungen könnten darauf hindeuten, dass die Trade-Regeln nicht ausreichend sensibel eingestellt sind.

- rsi_reversion(2, 10, 60): Die RSI-Regression könnte mit einem kleineren RSI-Wert und einer niedrigeren Verkaufsbedingung effektiver sein, um kleinere Kursbewegungen zu erkennen.
- sma_cross(3, 200): Ein kleineres Schnell-SMA könnte schneller auf Kursbewegungen reagieren und somit die Handelschancen verbessern.
- rsi_reversion(14, 30, 70): Ein langerer RSI-Wert könnte besser auf langfristige Trends reagieren und somit Kursbewegungen erkennen.
- trend_rsi(2, 20, 60, 100): Ein kleineres RSI-Wert und ein längeres Trend-Beobachtungszeitfenster könnten effektiver sein, um kurzfristige Trends zu erkennen.
- sma_cross(8, 150): Ein kleineres Schnell-SMA könnte schneller auf Kursbewegungen reagieren und somit die Handelschancen verbessern.
- rsi_reversion(2, 20, 60): Die RSI-Regression könnte mit einem kleineren RSI-Wert und einer niedrigeren Verkaufsbedingung effektiver sein, um kleinere Kursbewegungen zu erkennen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
