# Laborbericht 2026-12-21 14:13 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -17.9 | 0.28 / -0.93 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Bestehende Strategie bleibt besser |
| MSFT | abwaerts | behalten | trend_rsi(2, 10, 60, 75) | 8.5 | 27.1 | 1.24 / 1.10 | 0/1 im Plus (-1.3, –, –, –) | Kein besserer Kandidat gefunden |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 20, 62) | 6.9 | -11.5 | 0.79 / -0.69 | 2/3 im Plus (-2.5, –, +11.3, +2.0) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot sollte eine Initialisierung der Positionen einschließen, um Gewinne zu fixieren.
- Es ist wichtig, Stop-Loss-Order zu integrieren, um Verluste zu begrenzen.

**Fehlende Informationen:**
- Keine Informationen über die Geschäftszeiten, die das System in Betrieb war.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Ursache: Der Bot hat keine Kursbewegungen verpasst, da keine trades abgeschlossen wurden.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.5 %, Rohöl Brent (BZ=F) +4.5 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.3 %, Erdgas (NG=F) -10.1 %, Volatilitätsindex VIX (^VIX) -29.2 %, US-Zinsen 10 Jahre (^TNX) +3.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | neutral | Derzeit gibt es weder klar negative noch positive Indikatoren. Der Markt reagiert auf die Vorkommnisse, insbesondere auf die AI-Entwicklung, die sowohl Chancen als auch Risiken mit sich bringt. | INTC, GOOGL, AMZN, NVDA, FB, Zulieferer Entwicklung, Großkunden Trends, Technologie Branchenentwicklung, Forschung und Entwicklung |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und den bisherigen Problemen, sollten wir Strategien optimieren, die Stop-Loss- und Stop-Gewinn-Ordernpriorisieren, sowie Initialisierung von Positionen. Zudem sollten wir mehr auf Trends und RSI-Veränderungen konzentrieren, da diese in den Tests oft erfolgreich waren.

- rsi_reversion(2, 20, 70): RSI-Verwerfung ist in verschiedenen Marktphasen erfolgreich.
- trend_rsi(2, 10, 50, 100): Trend-Abmessung mit RSI kann präzise Trenderkennung ermöglichen.
- sma_cross(5, 50): Kreuzung von SMA kann sinnvolle Einstiegshäuser identifizieren.
- rsi_reversion(14, 30, 62): RSI-Verwerfung in volatilen Marktphasen wirkt sich positiv aus.
- trend_rsi(3, 20, 70, 200): Trend-Abmessung mit längeren Zeiträumen kann langfristige Trends erkennen.
- rsi_reversion(5, 10, 40): RSI-Verwerfung in abwärtigen Marktphasen ist sinnvoll.
- rsi_reversion(5, 30, 50): RSI-Verwerfung in aufwärtigen Marktphasen ist sinnvoll.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
