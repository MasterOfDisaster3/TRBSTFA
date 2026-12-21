# Laborbericht 2026-12-21 15:36 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | aufwaerts | behalten | rsi_reversion(5, 20, 70) | 9.7 | 9.2 | 0.72 / 0.43 | 3/3 im Plus (–, +8.6, +12.8, +1.9) | Weiterhin bester Kandidat |
| AAPL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | volatil | behalten | rsi_reversion(2, 15, 60) | 9.2 | 19.6 | 2.02 / 1.78 | 2/2 im Plus (–, –, +2.6, +0.5) | Kein besserer Kandidat gefunden |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -18.9 | 0.28 / -0.98 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Kein besserer Kandidat gefunden |
| MSFT | abwaerts | behalten | trend_rsi(2, 10, 86, 75) | 11.0 | 27.1 | 1.46 / 1.10 | 0/1 im Plus (-0.9, –, –, –) | Kein besserer Kandidat gefunden |
| MSFT | seitwaerts | verbessert | rsi_reversion(2, 10, 56) | 11.2 | -9.3 | 1.43 / -0.53 | 2/3 im Plus (-0.5, –, +11.1, +0.1) | Ersetzt rsi_reversion(2, 20, 62) |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |
| JPM | aufwaerts | neu | rsi_reversion(5, 20, 70) | 0.6 | -14.2 | 0.12 / -0.53 | 4/4 im Plus (+3.9, +2.3, +5.5, +1.0) | Neu ins Repertoire aufgenommen |
| JPM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | seitwaerts | behalten | rsi_reversion(5, 10, 70) | 4.9 | 9.8 | 1.34 / 0.80 | 2/2 im Plus (–, +4.6, –, +0.4) | Bestehende Strategie bleibt besser |
| JPM | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | aufwaerts | behalten | rsi_reversion(2, 15, 80) | 30.9 | 33.7 | 1.75 / 1.05 | 1/3 im Plus (-9.3, -6.3, +8.4, –) | Bestehende Strategie bleibt besser |
| XOM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | seitwaerts | behalten | rsi_reversion(5, 10, 50) | 5.5 | -1.9 | 1.37 / -0.24 | 1/2 im Plus (+4.2, –, -1.3, –) | Weiterhin bester Kandidat |
| XOM | volatil | behalten | rsi_reversion(2, 10, 70) | 1.7 | 0.1 | 1.44 / 0.08 | 1/1 im Plus (–, –, –, +4.9) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Die Nachrichten wurden zu sehr auf spezifische Unternehmen konzentriert, was die Handelsstrategie für die anderen Aktien wie AAPL, MSFT, JPM und XOM nicht beeinflusst.
- Es wurde keine Anpassung der Strategie unternommen, obwohl es Anzeichen für potenzielle Veränderungen in der Marktgestaltung und Technologiebranche gab (z.B. AI-Integration bei JPM und XOM).
- Die strategische Leitung sollte mehr auf den makroökonomischen Kontext und die allgemeine Marktstimmung abzielen, um Kursbewegungen zu erkennen.

**Fehlende Informationen:**
- Termine wie Quartalszahlen oder Makrodaten, die die allgemeine Marktstimmung beeinflussen könnten.
- Spezifische Handelsanweisungen für MSFT, da die AI-Integration potenziell neue Chancen bringt.
- Mehr spezifische Informationen über JPM und XOM, um die Einflüsse der AI-Technologie besser zu verstehen.

**Verpasste oder falsch gehandelte Bewegungen:**
- AAPL: Keine Anpassung der Strategie obwohl es potenzielle Chancen in den AI- und Software-segmenten gab.
- MSFT: Keine Anpassung der Strategie trotz der verstärkten Marktprospekte in verschiedenen AI-segmenten.
- JPM: Keine Anpassung der Strategie obwohl es potenzielle Veränderungen im Wealth Management-Sektor durch AI geben könnte.
- XOM: Keine Anpassung der Strategie trotz der potenziellen Veränderungen durch strukturelle Meldungen.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.7 %, Rohöl Brent (BZ=F) +4.7 %, Weizen (ZW=F) +5.8 %, Gold (GC=F) -1.5 %, Erdgas (NG=F) -11.3 %, Volatilitätsindex VIX (^VIX) -29.5 %, US-Zinsen 10 Jahre (^TNX) +3.4 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AAPL | positiv | Der Markt ist auf AI-Technologien wie Apple ausgerichtet, und die Schlagzeilen deuten auf wachsende Nachfrage in diesem Bereich hin. Darüber hinaus sind wichtigere Technologie-Aktien wie Microsoft und Amazon im positiven Bereich, was auch für Apple vorteilhaft sein könnte. | AMZN, MSFT, TSLA, FB, CL=F, Semiconductor Index, Technology Sector Performance, US-China Trade Relations, Global Economic Growth |
| MSFT | neutral | Die Schlagzeilen sind eher neutral und positiv, da sie zukünftige Marktgrowth und technische Entwicklungen betreffen. Dennoch gibt es einige Risiken wie volatiles Rohöl und Erdgas, was ein negatives Indikator sein könnte. | INTC, AMZN, GOOGL, CL=F, OIL, Semikonditorbranche, E-Commerce, Suchmaschinen, Energiesektor |
| JPM | neutral | Die aktuellen Marktindikatoren deuten weder auf eine klare positive noch negative Entwicklung hin. Die steigenden Rohstoffpreise und die Verringerung des VIX-Index könnten eine positive Auswirkung auf JPM haben, während niedrige Erdgaspreise potenziell negativ wirken könnten. Die aktuellen Schlagzeilen deuteln jedoch positiv, da sie auf Innovations- und Growth-Chancen im Bereich AI und Wealth Management hinweisen. | JPM, US-Erdöl-Futures, US-Wirtschaftskonditionen, BANKNIFTY, US-IR |
| XOM | neutral | Die Makro-Indikatoren weisen eine Mischung von positiven und negativen Trends auf. Die Ölpreise sind gestiegen, aber die Erdgaspreise sind stark gestürzt. Die VIX und die Zinssätze sind abgefallen, was das Risiko reduziert. Die Schlagzeilen deuten auf wachsende Optimismus hin, insbesondere in Bezug auf die Ölpreise. Allerdings gibt es auch Hinweise auf politische Unsicherheit und mögliche Risiken für die Ölindustrie. | CVX, SLB, BP, TTEHY, Oil Prices, OPEC+ Meetings, Economic Growth |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und den erfassten Lehren, könnte eine Verbesserung der Strategie durch die Überprüfung spezifischer Marktreaktionen und die Berücksichtigung geopolitischer und technologischer Entwicklungen bei wichtigen Unternehmen erfolgen. Es ist auch wichtig, die strategische Leitung auf den makroökonomischen Kontext abzustimmen, um Kursbewegungen besser zu erkennen.

- rsi_reversion(2, 30, 75): Anpassung der RSI-Periode zur besseren Reaktion auf schnelle Kursbewegungen.
- sma_cross(5, 100): Kürzere schnelle SMA zur schnelleren Überwindung von Trendwandel.
- trend_rsi(2, 5, 70, 200): Verlängern des Trendtages für eine bessere Einbindung langfristiger Trends.
- trend_rsi(5, 10, 60, 150): Kürzung der RSI-Periode für eine schnellere Reaktion auf Kursbewegungen.
- sma_cross(10, 100): Kürzung der schnellen SMA zur schnelleren Erkennung von Trendänderungen.
- rsi_reversion(14, 25, 60): Veränderung der RSI-Periode und des Verkaufs-Parameters zur besseren Auffangung von Kursrücken.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
