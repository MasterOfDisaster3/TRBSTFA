# Laborbericht 2026-12-28 21:38 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | aufwaerts | verbessert | rsi_reversion(2, 10, 50) | 18.2 | 9.1 | 1.98 / 0.43 | 1/2 im Plus (+13.0, –, -1.9, –) | Ersetzt trend_rsi(5, 20, 50, 80) |
| AAPL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | seitwaerts | behalten | rsi_reversion(5, 30, 50) | 9.6 | 0.5 | 1.17 / 0.74 | 1/1 im Plus (–, +2.4, –, –) | Bestehende Strategie bleibt besser |
| AAPL | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | aufwaerts | neu | rsi_reversion(2, 20, 65) | 1.5 | -18.8 | 0.31 / -0.97 | 2/4 im Plus (+17.9, -0.6, -8.1, +19.5) | Neu ins Repertoire aufgenommen |
| MSFT | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 10, 56) | 3.3 | -10.4 | 1.18 / -0.61 | 1/2 im Plus (–, –, +3.1, -1.4) | Bestehende Strategie bleibt besser |
| MSFT | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | aufwaerts | behalten | sma_cross(20, 50) | 35.9 | -8.5 | 1.09 / -0.04 | 3/3 im Plus (+19.0, +12.5, +12.5, –) | Weiterhin bester Kandidat |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | aufwaerts | neu | trend_rsi(5, 30, 70, 100) | 8.5 | 29.5 | 1.83 / 0.90 | 1/2 im Plus (–, –, +7.9, -2.4) | Neu ins Repertoire aufgenommen |
| GOOGL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 22.3 | -7.8 | 1.78 / -0.45 | 1/1 im Plus (–, +5.2, –, –) | Bestehende Strategie bleibt besser |
| GOOGL | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | aufwaerts | behalten | rsi_reversion(2, 8, 70) | 2.9 | -11.8 | 1.23 / -0.42 | 0/1 im Plus (–, -7.2, –, –) | Bestehende Strategie bleibt besser |
| JPM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| KO | aufwaerts | behalten | sma_cross(20, 50) | 16.6 | 15.2 | 0.99 / 0.81 | 1/2 im Plus (–, –, +7.2, -2.0) | Weiterhin bester Kandidat |
| KO | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| KO | seitwaerts | behalten | rsi_reversion(2, 10, 70) | 6.5 | 8.1 | 1.38 / 1.04 | 0/2 im Plus (–, –, -1.6, -1.9) | Bestehende Strategie bleibt besser |
| KO | volatil | behalten | trend_rsi(2, 25, 70, 100) | 13.8 | 7.1 | 1.35 / 0.77 | 0/0 im Plus (–, –, –, –) | Kein besserer Kandidat gefunden |
| SPY | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | abwaerts | verbessert | rsi_reversion(2, 16, 50) | 4.8 | -3.6 | 1.17 / -0.18 | 2/3 im Plus (+2.6, -2.0, +6.5, –) | Ersetzt rsi_reversion(2, 30, 88) |
| SH | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |
| TSLA | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| TSLA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| TSLA | seitwaerts | neu | rsi_reversion(5, 30, 50) | 21.0 | -17.7 | 1.55 / -0.55 | 1/2 im Plus (–, -1.5, –, +42.0) | Neu ins Repertoire aufgenommen |
| TSLA | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PLTR | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PLTR | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PLTR | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PLTR | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| COIN | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| COIN | abwaerts | neu | rsi_reversion(2, 20, 50) | 30.7 | -37.9 | 1.25 / -0.38 | 1/2 im Plus (-11.5, –, –, +31.0) | Neu ins Repertoire aufgenommen |
| COIN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| COIN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMD | aufwaerts | neu | trend_rsi(4, 20, 70, 200) | 18.7 | 67.2 | 1.42 / 0.96 | 2/4 im Plus (-2.3, +15.7, -2.9, +5.1) | Neu ins Repertoire aufgenommen |
| AMD | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMD | seitwaerts | neu | rsi_reversion(2, 30, 70) | 16.1 | 25.7 | 1.15 / 1.08 | 1/2 im Plus (–, –, -8.0, +19.0) | Neu ins Repertoire aufgenommen |
| AMD | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SMCI | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SMCI | abwaerts | neu | rsi_reversion(2, 16, 50) | 41.6 | 31.7 | 1.39 / 0.67 | 1/2 im Plus (–, –, -1.9, +11.6) | Neu ins Repertoire aufgenommen |
| SMCI | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SMCI | volatil | neu | rsi_reversion(2, 10, 50) | 48.0 | 13.4 | 1.35 / 0.49 | 0/2 im Plus (–, -6.8, –, -9.7) | Neu ins Repertoire aufgenommen |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-25: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot ignoriert Aktien mit der aktuellen Schlagzeilenanalyse, was zu einer fehlenden Handelsaktivität führt.
- Es fehlen Kriterien, um Schlagzeilen zu priorisieren, die relevante Kursinformationen enthalten.

**Fehlende Informationen:**
- Kursrelevanten Schlagzeilen oder Nachrichten, die die Handelsstrategie beeinflussen könnten.

**Verpasste oder falsch gehandelte Bewegungen:**
- META: Schlagzeilenanalyse konnte keine relevante Neuigkeit für die Kursentwicklung identifizieren.
- TSLA: Keine relevante Nachricht gefunden.
- NVDA: Keine relevante Nachricht gefunden.
- AMZN: Keine relevante Nachricht gefunden.
- MSFT: Keine relevante Nachricht gefunden.
- GOOGL: Keine relevante Nachricht gefunden.
- ANT: Keine relevante Nachricht gefunden.
- AAPL: Positive Schlagzeile, aber in Routine-Zeitrahne, ohne direktes Kursveränderungspotenzial.

## IPO-Analyse ANT

Seit Börsengang 2026-11-19 (26 Handelstage): Kurs 154.16 USD, Ausgabepreis 83.0 USD (+85.7 %).
Schwankung (annualisiert) 98 %, durchschnittliche Tagesspanne (ATR) 11.32 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 161.87 |
| 5-Tage-Schnitt | 150.09 |
| 10-Tage-Schnitt | 142.69 |
| Anker (VWAP seit IPO) | 114.47 |
| Kaufzone | 142.69–150.09 |
| Stop-Abstand (2 x ATR) | 22.64 |

**Entscheidung jetzt:** abwarten – Kurs 154.16 außerhalb der Kaufzone 142.69–150.09, kein Ausbruch

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +31.5 | +0.6 | 3 | 12.2 | +12.1 |
| sma_cross(8, 35) | +30.2 | +10.9 | 3 | 12.2 | +12.1 |
| rsi_reversion(2, 10, 60) | +1.5 | +10.8 | 3 | 0.2 | +12.1 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +12.1 |
| breakout(20, 10) | +19.9 | -4.2 | 4 | 15.1 | +12.1 |
| breakout(35, 14) | +22.6 | -4.7 | 3 | 15.6 | +12.1 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.


## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) -1.3 %, Rohöl Brent (BZ=F) -2.1 %, Weizen (ZW=F) -2.4 %, Gold (GC=F) -1.9 %, Erdgas (NG=F) -23.1 %, Volatilitätsindex VIX (^VIX) -11.3 %, US-Zinsen 10 Jahre (^TNX) +1.1 %, Euro in Dollar (EURUSD=X) -0.5 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AAPL | neutral | Die Makroökonomischen Indikatoren zeigen gemischte Trends, wobei der Erdgaspreis stark abgetaucht ist, während andere Rohstoffe und Zinssätze eher stabil sind. Die Schlagzeilen sind positiv, da sie Apple und seine Konkurrenten positiv betonen. Allerdings gibt es auch negative Indikatoren, wie der Sinken von Rohölpreisen und die Rückgang von Einnahmen in der Energiebranche, was einen neutralen Standpunkt rechtfertigt. | TSLA, MSFT, GOOGL, CL=F, Tesla, Semiconductor Index, Technology Sector, Oil Prices |
| MSFT | neutral | Die Schlagzeilen sind gemischt und weisen weder klare positive noch negative Trends hin. Das Makroenvironment zeigts einige negative Trends, wie bei Erdgas, aber auch einige positive, wie bei der Abkühlung von AI-Spending-Sorgen. Die 5-Tage-Performance von MSFT ist positiv, was zumindest kurzfristig eine positive Dynamik bietet. | INTC, AMZN, GOOGL, FB, CL=F, Semiconductor Market, Cloud Services Competitiveness, Advertising Revenues, Global Economic Conditions |
| NVDA | neutral | Die aktuelle Makroenvironement zeigt Mischsignale, wobei die meisten Werte nur geringfügig verändert sind. In den Schlagzeilen wird keine klare positive oder negative Richtung deutlich, lediglich einige zentrale Themen wie den Mikrochipmangel und die Zinssatzentwicklung werden erwähnt. | AMD, MSFT, INTC, CL=F, UNG, Semiconductor Industry, Tech Market Trends, Chip Shortages, Interest Rates |
| AMZN | neutral | Die Makrodaten weisen einige variierte Trends auf, mit einem gemischten Einfluss auf Amazon. Die negative Entwicklung des Erdgases könnte auf die Energiekosten Einfluss nehmen, während der VIX-Index abgefallen ist, was eine allgemeinere Stabilität im Markt suggeriert. Die positiven Bewertungen der Amazon-Aktie in den letzten fünf Tagen deuten auf aktuelle Stabilität hin, obwohl es auch negative Schlagzeilen gibt, die eine vorsichtige Haltung nahelegen. | AMZN, AMZN.DE, ADS.DE, CL=F, FB, Krypto-Markt, E-Commerce, Digitalisierung |
| GOOGL | neutral | Die Schlagzeilen zeigen eine Mischung aus positiven und negativen Nachrichten, wobei es sich um technische und marktliche Entwicklungen handelt, die sowohl für Google als auch für die anderen genannten Unternehmen relevant sind. | GOOGL, AMZN, FB, NFLX, INTC, AWS, E-Commerce, Social Media, Streaming |
| META | neutral | Die Makroindikatoren weisen ein gemischtes Bild auf, mit einem starken Fall im Erdgaspreis, was möglicherweise positive Auswirkungen auf Kosten hat, aber auch starker Volatilität. Die Aktie selbst hat sich in den letzten fünf Tagen positiv entwickelt, was ein optimistisches Signal darstellt. Allerdings gibt es einige Risiken, die die Aktie beeinflussen können, insbesondere im Hinblick auf ihre Abhängigkeiten und Konkurrenz. | FB, AMZN, NFLX, INTC, AAPL, Zulieferer, Großkunden, Konkurrenten, Technologie-Index |
| JPM | neutral | Die makroökonomischen Indikatoren deuten auf eine allgemeine Stabilisierung hin, während der Aktienmarkt kurzfristig positiv reagiert. Die Schlagzeilen betreffen hauptsächlich präzisionsmedizinische Konferenzen, was für JPM in diesem Bereich positiv ist. Allerdings gibt es einige negative Aspekte, wie die fallenden Rohstoffe und die Börsenbelastungen durch politische Ereignisse. | JPM, US-Ersteiger, Börsen, Zinssatzpolitik |
| XOM | neutral | Die Makroökonomische Daten sind gemischt, mit gemischten Trends in Rohöl, Erdgas und Gold. Die Aktie XOM hat kurzfristig einen positiven Trend, aber es gibt einige geopolitische Risiken und Volatilität im Energie-Sektor. | CL=F, SLB, CVX, BP, Kohlenhydrate-Straßengarantie, OPEC+, Erdölpreise, Energiepolitik |
| KO | neutral | Die aktuellen Entwicklungstrends zeigen gemischte Indikatoren. Eine positive Richtung zeigt der Börsenkurs von Coca-Cola KO, der angetrieben wird durch ein geringeres VIX und eine stärkere US-Zinsenraten, was zu einem allgemeinen Anstieg von Aktien führen kann. Allerdings gibt es auch einige negative Indikatoren, darunter die herabgesetzten Prognosen für PepsiCo und die erhöhten Energiepreise, die durch das Erdgas-Preisanstieg von -23.13% und die zunehmende Unbeständigkeit in der US-Elektrizitätserzeugung verursacht werden. Die Getränke-Industrie, die eine wichtige Rolle in KO spielt, zeigt au | KKCO, PEP, TM, MMM, CL=F, US-Elektrizitätserzeugung, Getränke-Industrie, Energiepreise, Konsumgüter |
| SPY | neutral | Der Makro-Markt signalisiert eine gemischte Entwicklung, wobei die VIX und US-Zinsen leicht steigen, während Rohstoffe abfallen. Geopolitische und technologische Schlagzeilen dehnen das Risiko, aber es gibt auch positive Aspekte wie eine gesteigerte Diversifikation. Die Aktien selbst zeigten eine mäßig positive Entwicklung in den letzten Tagen. | GOOG, AMZN, MSFT, QCOM, CL=F, Technologie, Wirtschaftswachstum, FED-Rate, Geopolitik |
| SH | neutral | Die makroökonomischen Indikatoren zeigen eher positive Trends, da Rohstoffe und der Volatilitätsindex abklingen. Allerdings hat die Aktie selbst in den letzten fünf Tagen einen negativen Trend. Die Schlagzeilen deuten auf zukünftige Strategien hin, die aber im Moment noch unklar sind. Die verbundenen Aktien HNQ und HBM haben ebenfalls negative Trends, was ein weiteres Negativsignal ist. | HNQ, HBM, E-Mobilität, Hydrogen Economy, Batterietechnologie |
| PSQ | negativ | Die schlagzeilen deuten auf ein bearischer Marktzustand hin, insbesondere im Tech-Sektor. Zusätzlich liegt ein Fall des Rohölpreises vor, was den PSQ als Rohölproduzenten potenziell negativ beeinflussen könnte. Das Makro-Klima zeigt eine allgemeine Stärkung des US-Dollars und erhöhte Zinsen, was Aktien allgemein unter Druck setzt. | SHW, VWO, BBD, Trade Krieg, Globaler Wirtschaftswachstum, Bauwirtschaft |
| ANT | neutral | Die Makrolage zeigt eine gemischte Entwicklung, wobei einige Rohstoffe und Aktien steigen, während andere fallen. Die Schlagzeilen weisen auf wachsende geopolitische Spannungen hin, die sich möglicherweise negativ auf die Technologiebranche auswirken können. Allerdings gibt es auch positive Aspekte wie die Steigerung der 5G-Infrastruktur und die wachsende Bedeutung von KI. | ANTG, AVGO, AMD, NVDA, CL=F, OIH, Semiconductor Industry Trends, Chip Shortage, 5G Infrastructure, Geopolitical Tensions in Semiconductor Supply |
| TSLA | neutral | Die Makroindikatoren weisen gemischte Trends auf, mit negativen und positiven Elementen. Im Vergleich zu den 5-Tage-Performance der Tesla-Aktie ist sie eher neutral, da der Kurs abgenommen hat. Die Schlagzeilen deuten weder entschieden positiv noch negativ auf, sondern berichten über unterschiedliche Themen, die unterschiedliche Auswirkungen auf das Unternehmen haben können. | CAT, AMD, GOOGL, NIO, CL=F, Semikondensatoren, Autofirmen, Cloud-Computing, Elektrofahrzeuge |
| PLTR | neutral | Die Makroindikatoren weisen keine starke Trends auf, die PLTR direkt beeinflussen. Die aktuellen Schlagzeilen sind gemischt, wobei einige positiv, andere neutral oder sogar negativ sind. Die abhängigen Aktien in den thematischen Bereichen sind in verschiedenen Richtungen bewegt, was das Gesamtrisiko für PLTR balanciert. | VRTX, AMZN, SHOP, NFLX, SQ, Remote Work Trends, Healthcare Tech, Subscription Services, SaaS Market |
| COIN | negativ | Die kryptoverwandelt COIN hat Schwierigkeiten mit starker Volatilität und negativen Schlagzeilen. Obwohl es kurzfristig gestiegen ist, sind die allgemeinen Trends und die negativen Nachrichten besorgniserregend. | NFLX, AMZN, AAPL, BTC-USD, Streaming-Dienste, E-Commerce, Kryptowährungen, Börsenentwicklung |
| AMD | negativ | Die aktuelle Makrolage zeigt allgemeine Schwächen, insbesondere in der Energiebranche, wobei der Erdgaspreis deutlich gefallen ist. Die Schlagzeilen deuten darauf hin, dass AMD und der Chipmärkte insgesamt Schwierigkeiten haben, was auch den Markt für andere Technologieunternehmen beeinträchtigt. Dies deutet auf negative Trends hin, insbesondere wenn die KI-Blase weiter einbricht. | INTC, NVDA, MSFT, CL=F, Semikonduktortechnologie, Chipmärkte, Technologie-Markt, Energiepreise |
| SMCI | neutral | Die Makro-Marktindikatoren sind gemischt, mit negativen Trends bei Erdgas und Super Micro selbst, während andere Rohstoffe leichte Verluste zeigen. Schlagzeilen deuten auf verschiedene Entwicklungen hin, die sowohl positive als auch negative Auswirkungen haben könnten. | VRTX, GILD, AMGN, CL=F, OIH, Biotech, Pharmazeutische Industrie, Genetische Therapien, Crude Oil |

## Vorgemerkte Neuprüfungen erledigt

- MSFT: 14 Meldung(en) seit 2026-12-25T07:06, zuletzt: positive Nachricht über Azure, die Potenzial für das Unternehmen offenbart und den Markt zum Wachstum motiviert. Dieses Ereignis könnte die strategische Grundlage für Microsoft ändern.
- AMZN: 5 Meldung(en) seit 2026-12-25T07:23, zuletzt: 
- NVDA: 28 Meldung(en) seit 2026-12-25T10:57, zuletzt: firmenspezifisches Ereignis, das die Grundlage ändert (Gewinnwarnung, Übernahme, Aufspaltung, Regulierung oder Verbot, das diese Firma direkt trifft)
- GOOGL: 11 Meldung(en) seit 2026-12-25T10:57, zuletzt: 
- KO: 4 Meldung(en) seit 2026-12-25T20:22, zuletzt: 
- ANT: 14 Meldung(en) seit 2026-12-26T04:29, zuletzt: 
- AAPL: 4 Meldung(en) seit 2026-12-27T15:08, zuletzt: 
- META: 3 Meldung(en) seit 2026-12-27T16:33, zuletzt: 
- JPM: 4 Meldung(en) seit 2026-12-27T20:03, zuletzt: 
- SMCI: 3 Meldung(en) seit 2026-12-28T11:29, zuletzt: 
- AMD: 7 Meldung(en) seit 2026-12-28T11:54, zuletzt: 
- SPY: 1 Meldung(en) seit 2026-12-28T13:34, zuletzt: nebenbei vorkommende positive Entwicklung der Dividendenszene, aber Unsicherheit im Markt
- COIN: 4 Meldung(en) seit 2026-12-28T14:04, zuletzt: 
- TSLA: 4 Meldung(en) seit 2026-12-28T15:54, zuletzt: 

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und der Nachbetrachtung, sind einige Schwachstellen sichtbar, insbesondere im Hinblick auf die fehlende Aktivierung aufgrund Firmen- oder Schlagzeilen-Spezifizität. Vorschläge zur Verbesserung der Strategie umfassen neue Parametervarianten und die Integration von Nachrichtenanalyse in die Regeln.

- trend_rsi(5, 20, 50, 120): Erhöhung des Trend-Tagen um 25 Tage könnte die Reaktion auf langfristige Trends verbessern.
- rsi_reversion(2, 25, 70): Kürzere RSI-Perioden könnten schnellerer Reaktion auf Umschwünge ermöglichen.
- sma_cross(20, 50): Geringere Schnell-SMA-Perioden könnten höhere Handelsaktivität generieren.
- trend_rsi(5, 20, 70, 200): Erhöhung des Trend-Tagen um 150 Tage könnte langfristige Trends besser berücksichtigen.
- rsi_reversion(2, 20, 65): Verkürzung der RSI-Perioden könnte schnellerer Reaktion auf Umschwünge ermöglichen.
- sma_cross(10, 50): Kürzere Schnell-SMA-Perioden könnten höhere Handelsaktivität generieren.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
