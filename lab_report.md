# Laborbericht 2026-12-22 07:05 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -3.2 | 0.75 / 0.10 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.3 | 0.13 / -0.63 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-22: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Ohne abgeschlossene Handelstransaktionen ist es schwierig, Konsequenzen zu ziehen. Der Bot sollte mindestens einen vollständigen Handel durchführen, um einen PNL (Profit and Loss) zu erzeugen.
- Es ist wichtig, dass der Bot sich auf große Kursbewegungen einstellen kann, um Gewinne zu erzielen. Die Fehlen von großen Bewegungen ist ein Indikator, dass der Algo möglicherweise nicht die richtigen Trigger erfasst hat.

**Fehlende Informationen:**
- Termine wie Quartalszahlen und Makrodaten sind wichtige Faktoren, die der Bot berücksichtigen sollte, um sinnvolle Handlungen zu ergreifen.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Ursache: Es fehlen Informationen, um vorhersagbare Handlungen zu ergreifen, insbesondere keine Kursbewegungen, auf die der Bot reagieren könnte.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +7.3 %, Rohöl Brent (BZ=F) +6.4 %, Weizen (ZW=F) -1.0 %, Gold (GC=F) -3.5 %, Erdgas (NG=F) -6.2 %, Volatilitätsindex VIX (^VIX) -30.9 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.5 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | aktuelle Entwicklung zeigt eine gemischte Dynamik mit wachsenden Chancen durch positive Schlagzeilen zu technologischen Anleihen, aber auch erheblichen Risiken wie geopolitische Spannungen und potenzielle Abhangigkeiten von Konkurrenten. | AMD, MSFT, GOOGL, CL=F, 半導体行业动态, 科技行业并购, 地缘政治紧张局势, 能源价格波动 |

## Ideen des Sprachmodells

Die aktuellen Strategien haben Schwachstellen, insbesondere in der Fähigkeit, Kursbewegungen zu erkennen und handelbaren Handelsmöglichkeiten zu identifizieren. Es fehlen jedoch nocheinige Parametervarianten, die die Sensibilität der Regeln verbessern könnten.

- trend_rsi(2, 20, 50, 120): Verringert die Sensibilität der Trenderkennung, um größere Kursbewegungen besser zu erkennen.
- rsi_reversion(3, 15, 55): Vergrößert die Sensibilität der RSI-Reversion, um kürzere Kursbewegungen besser zu erkennen.
- sma_cross(5, 200): Erhöht die Sensibilität der SMA-Cross-Strategie, um langfristige Tendenzänderungen besser zu erkennen.
- trend_rsi(2, 10, 45, 95): Verringert die Sensibilität der Trenderkennung, um geringere Kursbewegungen besser zu erkennen.
- rsi_reversion(3, 20, 70): Vergrößert die Sensibilität der RSI-Reversion, um längere Kursbewegungen besser zu erkennen.
- sma_cross(10, 200): Erhöht die Sensibilität der SMA-Cross-Strategie, um langfristige Tendenzänderungen besser zu erkennen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
