# Laborbericht 2026-12-21 17:05 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| META | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | behalten | rsi_reversion(2, 20, 40) | 21.9 | 24.4 | 1.12 / 0.77 | 1/1 im Plus (+14.2, –, –, –) | Weiterhin bester Kandidat |
| META | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | volatil | behalten | trend_rsi(2, 30, 70, 100) | 0.3 | -0.4 | 0.66 / -0.01 | 1/1 im Plus (–, +1.4, –, –) | Kein besserer Kandidat gefunden |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Aktien wie NVDA und GOOGL sollten sorgfältiger überwacht werden, da die Nachrichten und Makroindikatoren signifikante Strategiefälle veranlassen könnten.
- Strategien für Anteile mit strukturellen Änderungen (z.B. ANT) sollten dynamisch angepasst werden, da neue Informationen den Markt beeinflussen können.

**Fehlende Informationen:**
- Termine wie Quartalszahlen und Makrodaten fehlen, die die Markterwartungen und Kursbewegungen prägen.

**Verpasste oder falsch gehandelte Bewegungen:**
- NVDA: Unklare makroökonomische Indikatoren und angekündigte Schwierigkeiten im kommenden Jahr haben zu einem Missstand geführt.
- GOOGL: Potenzielle Veränderungen durch Entwicklungen in der Cloud-Industrie und Konkurrenz aus OpenAI und Nvidia wurden nicht genutzt.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.1 %, Rohöl Brent (BZ=F) +4.0 %, Weizen (ZW=F) +5.9 %, Gold (GC=F) -1.2 %, Erdgas (NG=F) -11.1 %, Volatilitätsindex VIX (^VIX) -28.2 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| META | neutral | Die Aktienmärkte scheinen sich stabil zu halten, was positiv für Meta ist. Allerdings gibt es auch einige Risiken, insbesondere in Bezug auf die Wachstumsprognosen und die Wettbewerbslage. | FB, NFLX, AMZN, GOOGL, INTC, 5G-Technologie, Wolke-Dienste, Privacypolitiken, Marktanteile im Social Media-Bereich |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und der Nachbetrachtung, erkennt man, dass die aktuelle Strategie inkompetent oder ineffektiv war, da keine Handelserfolge gemessen wurden. Es wird vorgeschlagen, die Strategien aufzuarbeiten, indem wichtige Makroindikatoren und relevante Nachrichten integriert werden.

- rsi_reversion(2, 10, 60): Kurze Periode zur schnelleren Reaktion auf Marktdynamiken.
- trend_rsi(2, 8, 50, 100): Standard-Trend-Strategie mit den besten früheren Ergebnissen für MSFT.
- sma_cross(10, 200): Langfristiger SMA-Crossover zur Stabilität.
- rsi_reversion(3, 15, 70): Mittlere RSI-Periode zur Balance zwischen Kurz- und Langfristigem.
- trend_rsi(2, 10, 70, 150): Erweiterter Trend-Periode für höhere Genauigkeit.
- sma_cross(20, 200): Mittlere SMA-Crossover zur Reduzierung von Fehlhandlungen.
- rsi_reversion(10, 20, 50): Längere RSI-Periode zur Vermeidung von Fehlalarmen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
