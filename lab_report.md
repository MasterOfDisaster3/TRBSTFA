# Laborbericht 2026-12-25 06:21 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | aufwaerts | behalten | trend_rsi(5, 20, 50, 80) | 7.9 | 10.8 | 1.54 / 0.48 | 0/0 im Plus (–, –, –, –) | Bestehende Strategie bleibt besser |
| AAPL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | seitwaerts | behalten | rsi_reversion(5, 30, 50) | 9.6 | 0.5 | 1.17 / 0.74 | 1/1 im Plus (–, +2.4, –, –) | Weiterhin bester Kandidat |
| AAPL | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 10, 56) | 3.3 | -10.4 | 1.18 / -0.61 | 1/2 im Plus (–, –, +3.1, -1.4) | Bestehende Strategie bleibt besser |
| MSFT | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | aufwaerts | behalten | sma_cross(20, 50) | 13.9 | -7.7 | 1.09 / -0.01 | 2/2 im Plus (+12.7, –, +12.5, –) | Kein besserer Kandidat gefunden |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 22.3 | -7.8 | 1.78 / -0.45 | 1/1 im Plus (–, +5.2, –, –) | Bestehende Strategie bleibt besser |
| GOOGL | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | aufwaerts | behalten | rsi_reversion(2, 8, 70) | 2.9 | -12.7 | 1.23 / -0.45 | 0/1 im Plus (–, -7.2, –, –) | Weiterhin bester Kandidat |
| JPM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| KO | aufwaerts | behalten | sma_cross(20, 50) | 14.1 | 14.3 | 0.97 / 0.77 | 1/2 im Plus (–, –, +7.2, -2.0) | Kein besserer Kandidat gefunden |
| KO | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| KO | seitwaerts | behalten | rsi_reversion(2, 10, 70) | 5.4 | 7.0 | 1.13 / 0.90 | 0/2 im Plus (–, –, -1.6, -1.5) | Weiterhin bester Kandidat |
| KO | volatil | behalten | trend_rsi(2, 25, 70, 100) | 13.8 | 7.1 | 1.35 / 0.77 | 0/0 im Plus (–, –, –, –) | Kein besserer Kandidat gefunden |
| SPY | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | abwaerts | behalten | rsi_reversion(2, 30, 88) | 2.7 | -3.6 | 0.63 / -0.19 | 2/4 im Plus (+2.6, -2.0, +2.7, -1.6) | Weiterhin bester Kandidat |
| SH | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-24: 1, Ergebnis +18.06 USD, Gebühren 0.35 USD.

**Lehren:**
- Das RSI-Verfahren für den Umschwung erkannt hat, scheint in diesem Fall funktioniert zu haben.
- Der Bot hat keine große Kursbewegung verpasst, da keine großen News-Auswirkungen in den Nachrichten zu finden waren.
- Gebühren betrug 0,35, was im Verhältnis zum Gewinn von 18,06 verhältnismäßig niedrig war.

**Fehlende Informationen:**
- Für AAPL: Keine relevante Nachrichten über Apple, iPhone, etc.
- Für AMZN: Keine relevante Nachrichten über Amazon.
- Für GOOGL: Keine relevante Nachrichten über Alphabet oder Google.
- Für ANT: Keine relevante Nachrichten über Anthropic oder Claude.
- Für NVDA: Keine relevante Nachrichten über Nvidia oder NVIDIA.
- Für KO: Keine relevante Nachrichten über Coca-Cola oder Coke.

**Verpasste oder falsch gehandelte Bewegungen:**
- AAPL: Fehlen Informationen über Apple und iPhone, die eventuell Einfluss auf den Kurs gehabt hätten.
- AMZN: Fehlen Informationen über Amazon, die eventuell Einfluss auf den Kurs gehabt hätten.
- GOOGL: Fehlen Informationen über Alphabet oder Google, die eventuell Einfluss auf den Kurs gehabt hätten.
- ANT: Fehlen Informationen über Anthropic oder Claude, die eventuell Einfluss auf den Kurs gehabt hätten.
- NVDA: Fehlen Informationen über Nvidia oder NVIDIA, die eventuell Einfluss auf den Kurs gehabt hätten.
- KO: Fehlen Informationen über Coca-Cola oder Coke, die eventuell Einfluss auf den Kurs gehabt hätten.

## IPO-Analyse ANT

Seit Börsengang 2026-11-19 (25 Handelstage): Kurs 157.05 USD, Ausgabepreis 83.0 USD (+89.2 %).
Schwankung (annualisiert) 99 %, durchschnittliche Tagesspanne (ATR) 11.82 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 161.87 |
| 5-Tage-Schnitt | 150.28 |
| 10-Tage-Schnitt | 139.44 |
| Anker (VWAP seit IPO) | 113.80 |
| Kaufzone | 139.44–150.28 |
| Stop-Abstand (2 x ATR) | 23.64 |

**Entscheidung jetzt:** abwarten – Kurs 157.05 außerhalb der Kaufzone 139.44–150.28, kein Ausbruch

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +24.5 | +4.7 | 3 | 12.2 | +16.8 |
| sma_cross(8, 35) | +23.3 | +15.6 | 3 | 12.2 | +16.8 |
| rsi_reversion(2, 10, 60) | +1.5 | +10.9 | 2 | 0.1 | +16.8 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +16.8 |
| breakout(20, 10) | +13.5 | -0.2 | 3 | 13.4 | +16.8 |
| breakout(35, 14) | +16.0 | -0.8 | 3 | 14.0 | +16.8 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.


## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) -0.7 %, Rohöl Brent (BZ=F) -1.6 %, Weizen (ZW=F) -0.4 %, Gold (GC=F) -2.4 %, Erdgas (NG=F) -13.4 %, Volatilitätsindex VIX (^VIX) -27.3 %, US-Zinsen 10 Jahre (^TNX) +1.1 %, Euro in Dollar (EURUSD=X) +0.3 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AAPL | neutral | Die aktuellen Makroindikatoren weisen gemischte Trends auf, wobei einige Kurse steigen und andere fallen. Die positiven Werte in der Volatilitätsindex und US-Zinsen dehnen sich, während Rohöl, Gold und Erdgas preismäßig abnehmen. In der Schlagzeilenanalyse zeigt Apple eine starke Wachstumsquote, wobei die Verbundenheit mit anderen Unternehmen eher neutral ausgewogen ist. Die aktuellen Themen wie Elektrische Autos, Cloud-Dienstleistungen und Klimapolitik bieten both Chancen und Risiken, die im Moment ausgeglichen wirken. | TSLA, GOOGL, MSFT, AMZN, OIL, Elektrische Autos, Cloud-Dienstleistungen, 5G-Technologie, Klimapolitik |
| MSFT | neutral | Die aktuellen Makroindikatoren weisen gemischte Trends auf, während positive Nachrichten für Microsoft vorhanden sind. Die zukünftigen Trends in Technologie und Cloud-Betrieb könnten positive, aber auch negative Auswirkungen haben. | INTC, AMZN, ADBE, FB, CL=F, Semiconductor Industry, Tech Sector Performance, Cloud Computing Trends, Social Media Advertising |
| NVDA | neutral | Die Schlagzeilen weisen sowohl positive als auch negative Indikationen auf. Die Aktie von Nvidia (NVDA) bleibt in den Schlagzeilen positiv erwähnt, obwohl es auch Warnungen von Analysten gibt. Die geopolitischen Entwicklungen und die Zinssatzentwicklung sind variabel, was das Risiko erhöht, aber auch potenzielle Chancen bietet. | AMD, MSFT, GOOGL, CL=F, Semiconductor Warnings, Tech Sector Performance, Interest Rates, China-US Trade Relations |
| AMZN | neutral | Der Makro-Markt zeigt gemischte Trends, mit insgesamt einiger Abkühlung in der Ölbranche. Die Amazon-Aktie profitierte kurzfristig, aber es gibt mehrere negative Schlagzeilen und Risiken. Das Thema Cloud-Rechnungsstellungen fehlt, während Streaming-Dienste einigermaßen stabil sind. Die geopolitischen Risiken und Abhängigkeiten bleiben anhaltend. | AMZN, NFLX, GOOGL, FB, CL=F, Cloud-Rechnungsstellen, Streaming-Dienste, Wirtschaftswachstum, Oil Prices |
| GOOGL | neutral | Die aktuellen Makroindikatoren weisen auf eine stabilisierte Volatilität hin, während US-Zinsen leicht gestiegen sind. Die Schlagzeilen deuten auf eine gemischte Performance der Big Tech-Unternehmen hin, wobei Google (GOOGL) die Marktrenden übertrifft. | GOOGL, GOOGL.C, FB, AMZN, NFLX, INTC, Tech-Industrie, Marketing-Technologien, Privacy-Schikanen, Wirtschaftswachstum |
| META | neutral | Die aktuelle Makrolage und die Schlagzeilen deuten in verschiedenen Richtungen, was eine neutrale Bilanz ergibt. Es gibt einige positive Elemente wie die Verbesserung des VIX und ein starker Aktienanstieg, aber auch negative Aspekte wie die Warnungen in den Schlagzeilen und die wachsende Bedeutung von Zulieferern und Technologie-Mikrochiphändel, die Unsicherheiten bereiten können. | FB, AMZN, NFLX, INTC, GOOGL, AAPL, Zulieferer-Performance, Digitalisierung, Wachstumsmärkte, Technologie-Mikrochip-Handel |
| JPM | neutral | Die Makro-Indikatoren sind gemischt, mit einer signifikanten Fallquote bei Erdgas, was das Risiko erhöht. Die Schlagzeilen weisen beide Richtungen auf, und JPMorgan gibt positive und negative Analysen. Das Verbundsspektrum zeigt keinen eindeutigen Trend, was den neutralen Standpunkt rechtfertigt. | JPM, Bundesbank-Zinsen, US-Wirtschaft, Börsenindizes |
| XOM | neutral | Die makroökonomischen Indikatoren zeigen gemischtes Bild. Erdgas und Gold zeigen negative Tendenz, während andere Rohstoffe leicht ansteigen. ExxonMobil hat positive Zuwächse, was auf wachsende Antriebskraft hindeutet. Die verbundenen Aktien zeigten ähnliche Bewegungen, was auf eine starker Korrelation im Segment hinweist. Schlagzeilen deuten auf positive Entwicklungen hin, aber auch auf Risiken. | CVX, SLB, BP, OXY, CL=F, Umweltregulierungen, Erdölpreise, Klimapolitik, Pandemieentwicklung |
| KO | neutral | Die aktuellen Makroindikatoren weisen auf eine stabilisierende Tendenz hin, insbesondere der fallende Erdgaspreis könnte für Coca-Cola positive Auswirkungen haben. Die aktie hat ebenfalls einen positiven Trend. Allerdings gibt es einige Risiken, insbesondere bei dem fallenden Erdgaspreis, der den Einfluss von Kosteneinsparungen auf die Gewinne beeinträchtigen könnte. | AAPL, PEP, MCD, CL=F, OIH, Apple, PepsiCo, McDonald's, Crude Oil Futures |
| SPY | neutral | Die Makroindikatoren weisen gemischte Tendenzen auf, wobei einige Kurse abstiegen, insbesondere Erdgas, was ein Potential für SPY abzusehen ist. Geht es jedoch um die Schlagzeilen, so deuten einige auf wachsende Marktkonzenpte hin, während andere Risiken und Herausforderungen hervorheben. Die verbundenen ETFs und deren Tagesleistungen variieren, was einen stabilen, aber nicht optimistischen Markt vorhersagen lässt. | QQQ, DIA, EEM, TLT, IWM, US-Elektronik-Sektorausschuss, Europäische Börsen, Wachstumsmarkt-ETF, Debt-Ceiling-Diskussionen |
| SH | negativ | Der Makroindex zeigte eine negative Entwicklung, insbesondere bei Erdgas, was die Energiesektor- Aktien negativ beeinflussen könnte. Schlagzeilen deuten auf einen möglichen Bearischen Markt zu, was das Risiko erhöht. Im Unternehmensbereich sind keine klaren positive Trends zu erkennen. | HSY, KHC, KO, CL=F, OIH, Coronavirus, Vaccinationen, Hygieneprodukte, Klimawandel |
| PSQ | negativ | Die aktuellen Marktdepressionen und besondere AI-Sicherheitsbesorgnisse beeinträchtigen die Aktie PSQ. Die Rohölpreise sind stabil, was das Risiko für PSQ reduziert, aber die allgemeine Marktstimmung ist negativ. | EOG, DVN, SLB, CL=F, OIH, Crude Oil Prices, E&P Sector Performance, US Dollar Index, Energy Prices |
| ANT | neutral | Die Makro-Indikatoren weisen gemischte Trends auf, wobei einige Anzeichen von Stärke in den Finanzmärkten zu erkennen sind, während andere wie Erdgaspreise und Goldbewegungen deutliche Schwächezeichen aufweisen. Die Aktie ANT hat sich in den letzten fünf Tagen gut entwickelt, aber Schlagzeilen deuten auf potenzielle Schwierigkeiten in der Streaming-Industrie hin. Verbundene Unternehmen und Themen fallen insgesamt nicht stark negativ aus. | ANTG, AMZN, NFLX, CL=F, OIL, Amazon Geschäftsführungsänderung, Streaming-Industrie, Energiepreise |

## Ideen des Sprachmodells

Betrachtung der aktuellen Ergebnisse und Fehlende Information zu Nachrichten und Makrodaten. Vorschläge für neue Strategien, die diese Punkte berücksichtigen.


Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
