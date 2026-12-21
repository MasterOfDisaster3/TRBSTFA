# Laborbericht 2026-12-21 05:24 UTC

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
- Der Bot hat keine Trades abgeschlossen, was einen nullen Gewinn-Nebenverlust-Betrag (PnL) erzeugt.
- Es gibt keine großen Kursbewegungen, die der Bot verpasst hat, da die Liste der verpassten Bewegungen leer ist.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.8 %, Rohöl Brent (BZ=F) +4.1 %, Weizen (ZW=F) +6.0 %, Gold (GC=F) -0.2 %, Erdgas (NG=F) -10.9 %, Volatilitätsindex VIX (^VIX) -25.2 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.9 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Die aktuellen Schlagzeilen weisen sowohl positive als auch negative Aspekte auf. Nvidia steht unter Druck, da es Fragen zu seinem Preis entlastet und ein negativer Kursentwicklungsbericht existiert. Aber es gibt auch positive Nachrichten wie die positive Einschätzung durch Bernstein. | AMD, MSFT, TSLA, INTC, CL=F, chipmktr, semiconductor, autonomous vehicles, AI |

## Ideen des Sprachmodells

Aufgrund der fehlenden geschlossenen Trades und der fehlenden Informationen über Quartalszahlen, Makrodaten und Sektortrend, ist es schwierig, konkrete Strategien zu entwickeln. Dennoch können wir einige Ideen vorstellen, die auf den vorhandenen Daten basieren und die Schwächen auffangen, die wir identifiziert haben.

- rsi_reversion(14, 30, 70): Die RSI-Reversion kann in schwankenden Märkten gut funktionieren, indem sie sich auf Überkaufs- oder Überverkaufsbereiche konzentriert.
- sma_cross(20, 100): Die SMA-Cross Strategie kann Kursänderungen besser erkennen, indem sie sich auf das Überschneiden der Schnell- und Langsamen SMA konzentriert.
- trend_rsi(2, 20, 50, 150): Trend RSI kann in volatilen Marktbedingungen gut funktionieren, indem es sich auf die RSI-Werte über einen längeren Zeitraum konzentriert.
- rsi_reversion(2, 10, 50): RSI Reversion kann in kurzfristigen Kursbewegungen gut funktionieren, indem sie sich auf die Rückkehr von Überkaufs- oder Überverkaufsbereichen konzentriert.
- trend_rsi(2, 20, 60, 100): Die Trend RSI Strategie kann in langfristigen Tendenzen gut funktionieren, indem sie sich auf das RSI über einen längeren Zeitraum konzentriert.
- sma_cross(10, 30): Die SMA Cross Strategie kann Kursänderungen in der Nähe von Kursrängen gut erkennen, indem sie sich auf die Schnell- und Langsamen SMA konzentriert.
- rsi_reversion(14, 30, 80): Die RSI Reversion kann in extrem schwankenden Märkten gut funktionieren, indem sie sich auf extreme Überkaufs- oder Überverkaufsbereiche konzentriert.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
