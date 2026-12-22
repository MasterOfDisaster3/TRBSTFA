# Laborbericht 2026-12-22 06:05 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMZN | aufwaerts | verbessert | rsi_reversion(3, 20, 75) | 23.9 | -18.6 | 1.18 / -0.52 | 3/3 im Plus (–, +14.3, +5.2, +9.2) | Ersetzt rsi_reversion(4, 25, 70) |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-22: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine geschlossenen Trades, was darauf hindeutet, dass er möglicherweise inaktiv war oder keine handelbaren Bedingungen fand. Dies deutet auf eine mögliche Problemstelle hin, wie z.B. zu geringe Sensibilität der Regeln oder Mangel an passenden Handelsmöglichkeiten.

**Fehlende Informationen:**
- Termine wie Quartalszahlen, Makrodaten, Sektortrends

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Keine spezifischen Aktien verpasst, aber fehlende Regeln, die Kursbewegungen erkennen und handeln können, wurden nicht berücksichtigt.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +6.9 %, Rohöl Brent (BZ=F) +6.1 %, Weizen (ZW=F) -0.9 %, Gold (GC=F) -3.2 %, Erdgas (NG=F) -8.3 %, Volatilitätsindex VIX (^VIX) -30.9 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.5 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AMZN | neutral | Die aktuellen Makroindikatoren und Schlagzeilen weisen beide positiv und negativ ausgerichtete Meldungen auf. Amazon profitiert von neueren Vertragsnachrichten, was zu kurzfristigen Preissenkungen bei Amazon-Äquivalenten führen kann. Allerdings gibt es auch Risse in der Marktlage, insbesondere mit den Zinsen, die langfristig eine Herausforderung darstellen könnten. | AMZN, AMZN.DE, ADS.DE, CL=F, GC=F, Coronavirus, E-Commerce, Cloud Services, Retail Trade |

## Ideen des Sprachmodells

Die aktuellen Strategien zeigten in den Tests gute Ergebnisse, jedoch fehlen geschlossene Trades. Dies deutet auf mögliche Defizite im Algorithmus oder in der Handelsumgebung hin. Es gibt eine Menge Raum für Verbesserungen durch kritische Bewertung der Parameter und die Entwicklung neuer Strategien.

- trend_rsi(2, 15, 50, 100): Kompromiss zwischen sensibleren RSI-Regeln und stärkerem Trendsignalen.
- rsi_reversion(3, 20, 60): Fokussiert sich auf eine optimale Reversionssignalspanne.
- sma_cross(8, 200): Einfaches Schnittesignal für langes Zeithorizont.
- trend_rsi(5, 25, 60, 120): Erweitertes Trendsignal mit hoher Sensibilität.
- rsi_reversion(2, 12, 70): Kompromiss zwischen Reversionssignalen und Sensibilität.
- sma_cross(10, 250): Langfristiges Schnittesignal für robuste Handelschancen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
