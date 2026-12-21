# Laborbericht 2026-12-21 18:30 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMZN | aufwaerts | behalten | rsi_reversion(4, 25, 70) | 22.0 | -19.0 | 1.16 / -0.54 | 2/3 im Plus (–, +11.7, +1.1, -4.8) | Bestehende Strategie bleibt besser |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | aufwaerts | behalten | trend_rsi(5, 20, 62, 125) | 4.6 | 5.3 | 1.03 / 0.42 | 3/4 im Plus (+0.5, +3.0, +7.8, -1.6) | Bestehende Strategie bleibt besser |
| SPY | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | volatil | behalten | rsi_reversion(2, 20, 80) | 3.6 | -1.2 | 0.42 / -0.08 | 1/2 im Plus (–, –, +3.6, -1.5) | Kein besserer Kandidat gefunden |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Die Strategie sollte auf Kursbewegungen reagieren, anstatt statisch zu bleiben.
- Innovationen und spezifische Ereignisse wie der von X-energy könnten in der Zukunft strategisch relevant sein.
- Mehr Fokus auf makroökonomische Indikatoren wäre sinnvoll, um die allgemeine Kursentwicklung besser zu verstehen.

**Fehlende Informationen:**
- Termine wie Quartalszahlen und Makrodaten
- Sektortrends und spezifische Marktreaktionen

**Verpasste oder falsch gehandelte Bewegungen:**
- X-energy: Keine Reaktion auf einen signifikanten Kursanstieg.
- AMZN: Schlagzeilen über ein Amazon-Backed Projekt hätten strategische Relevanz.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.8 %, Rohöl Brent (BZ=F) +3.9 %, Weizen (ZW=F) +5.7 %, Gold (GC=F) -1.6 %, Erdgas (NG=F) -10.9 %, Volatilitätsindex VIX (^VIX) -29.8 %, US-Zinsen 10 Jahre (^TNX) +3.3 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AMZN | neutral | Der aktuelle Markt ist von verschiedenen positiven und negativen Faktoren getragen, wobei die Auswirkungen auf Amazon unklar bleiben. Wirtschaftliche Daten deuten eher auf eine stabilisierte Situation hin, während technische Indikatoren positive Dynamik zeigen. Schlagzeilen sind gemischt, was die aktuelle Situation unbestimmt lässt. | AMZN, AMZN.DE, ADBE, NFLX, CL=F, Kaufkraft von Konsumgütern, Digitale Streaming-Dienste, Wirtschaftswachstum, Monopooliberalisierung |
| SPY | neutral | Die Schlagzeilen weisen keine klaren negativen oder positiven Tendenzen auf. Der Fall von SPY von 9.5% in den letzten fünf Tagen und die steigenden Kurse anderer ETFs deuten weder auf optimistische noch pessimistische Trends hin. | QQQ, DIA, EEM, TLT, IEF, US-Bond-Yield, Fed-Schnupperung, Technologie-Markt, Emerging-Markets |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und den Erkenntnissen aus den Nachbetrachtungen, werden kritisch betrachtete Parametervarianten vorgeschlagen, die schneller reagieren können und fokussiert auf Kursbewegungen sind. Zusätzlich werden makroökonomische Indikatoren berücksichtigt, um die allgemeine Kursentwicklung besser zu verstehen.

- rsi_reversion(2, 10, 50): Fokussiert auf schnellere Reaktionen in negativer Richtung, um schnelle Marktreaktionen aufzuzeichnen.
- trend_rsi(2, 5, 40, 50): Raffiniertere Trenderkennung, die den allgemeinen Marktstatus berücksichtigt.
- rsi_reversion(2, 15, 60): Schnellere Reaktion auf negative Marktreaktionen, um schnellere Handlungen zu ermöglichen.
- trend_rsi(2, 10, 55, 75): Fokussiert auf langfristige Trends, um makroökonomische Indikatoren zu berücksichtigen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
