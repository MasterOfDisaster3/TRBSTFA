# Laborbericht 2026-12-21 10:47 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -17.9 | 0.28 / -0.93 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Bestehende Strategie bleibt besser |
| MSFT | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | seitwaerts | behalten | rsi_reversion(5, 30, 40) | 6.8 | -11.5 | 0.84 / -0.69 | 3/3 im Plus (+0.2, –, +9.7, +2.0) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |
| META | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | behalten | rsi_reversion(2, 20, 40) | 21.9 | 24.4 | 1.12 / 0.77 | 1/1 im Plus (+21.4, –, –, –) | Bestehende Strategie bleibt besser |
| META | seitwaerts | neu | rsi_reversion(2, 30, 50) | 6.6 | 8.2 | 0.48 / 0.39 | 1/2 im Plus (+14.2, –, –, -0.6) | Neu ins Repertoire aufgenommen |
| META | volatil | behalten | trend_rsi(2, 30, 70, 100) | 0.3 | -0.4 | 0.66 / -0.01 | 1/1 im Plus (–, +1.4, –, –) | Kein besserer Kandidat gefunden |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine Gewinne erzielt, was darauf hindeutet, dass er möglicherweise nicht effektiv genug handelt. Es wäre nützlich, seine Handelslogik zu überprüfen, um zu sehen, ob sie angemessen auf die aktuellen Marktbedingungen abgestimmt ist.
- Es gibt keine Informationen über große Kursbewegungen, was andeutet, dass der Bot möglicherweise nicht in der Lage ist, starke Marktbewegungen zu identifizieren oder zu nutze.

**Fehlende Informationen:**
- Termine wie Quartalszahlen und Makrodaten könnten wichtige Einflussfaktoren für den Markt sein und wurden nicht berücksichtigt.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Ursache: Einvernehmliche Fusion, der Bot hat die Signale für Verkauf oder Kauf nicht wahrgenommen oder die Dynamik der Marktkonditionen falsch eingeschätzt.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.2 %, Rohöl Brent (BZ=F) +3.6 %, Weizen (ZW=F) +5.8 %, Gold (GC=F) -0.8 %, Erdgas (NG=F) -10.7 %, Volatilitätsindex VIX (^VIX) -28.0 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | neutral | Die neuesten Schlagzeilen und Trends sind eher neutral und konzentrieren sich auf technologische Entwicklungen und Trends in den Sozialen Medien. Es gibt keine klaren signifikanten positive oder negativen Indikatoren. | INTC, AMD, GOOGL, FB, CL=F, Semikundenschäler, Suchmaschinenmärkte, Social Media Trends, Energiemarkt |
| META | neutral | Die aktuelle Entwicklung zeigt eine stabilere Situation mit wenigen negativen Makroindikatoren. Die Schlagzeilen deuten eher positiv, da sie von starker AI-Kapazität und positiven Aktienbewegungen sprechen. Allerdings gibt es einige Risiken, insbesondere in der Form von Zulieferungsproblemen und Konkurrenzschwierigkeiten. | FB, AMZN, GOOGL, INTC, CL=F, Zulieferer, Großkunden, Konkurrenten, Rohstoff |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und den Nachbetrachtungen, sind einige Schwächen zu identifizieren. Der Bot handelt nicht, was die Gewinnchancen limitiert. Es fehlen Kursbewegungen, um die Effektivität der Strategien prüfen zu können. Hier sind neue Strategie-Ideen, die mögliche Fehlernährungen und Verbesserungen zur Umsetzung in der Praxis beinhalten.

- rsi_reversion(2, 15, 80): Erhöht das RSI-Intervall, um potenziell seltene, aber wichtige Marktbewegungen zu erkennen.
- sma_cross(15, 120): Ermöglicht die Abwägung lang- und kurzfristiger Trends.
- trend_rsi(3, 10, 70, 150): Erweitert das RSI-Trend-Intervall, um längere Markttrends zu berücksichtigen.
- rsi_reversion(5, 20, 75): Verlängert das RSI-Signal-Intervall, um eine bessere Reaktion auf Marktbewegungen zu ermöglichen.
- trend_rsi(2, 8, 50, 120): Kurzfristige Trends besser berücksichtigen.
- sma_cross(20, 200): Bessere Anpassung an langfristige Trends.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
