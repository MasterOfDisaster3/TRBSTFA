# Laborbericht 2026-12-21 21:37 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | aufwaerts | verbessert | trend_rsi(5, 20, 50, 80) | 9.6 | 9.6 | 1.41 / 0.44 | 2/3 im Plus (–, +0.1, +3.4, -0.1) | Ersetzt rsi_reversion(5, 20, 70) |
| AAPL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | volatil | behalten | rsi_reversion(2, 15, 60) | 9.2 | 19.6 | 2.02 / 1.78 | 2/2 im Plus (–, –, +2.6, +0.5) | Kein besserer Kandidat gefunden |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -18.9 | 0.28 / -0.98 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Kein besserer Kandidat gefunden |
| MSFT | abwaerts | behalten | trend_rsi(2, 10, 86, 75) | 11.0 | 27.1 | 1.46 / 1.10 | 0/1 im Plus (-0.9, –, –, –) | Kein besserer Kandidat gefunden |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 10, 56) | 11.2 | -10.4 | 1.43 / -0.61 | 2/3 im Plus (-0.5, –, +10.6, +2.0) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -3.2 | 0.75 / 0.10 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Kein besserer Kandidat gefunden |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.3 | 0.13 / -0.63 | 2/2 im Plus (–, –, +11.1, +12.5) | Kein besserer Kandidat gefunden |
| AMZN | aufwaerts | behalten | rsi_reversion(4, 25, 70) | 22.0 | -18.6 | 1.16 / -0.52 | 1/3 im Plus (–, +11.7, -0.6, -0.6) | Kein besserer Kandidat gefunden |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | aufwaerts | behalten | rsi_reversion(14, 30, 65) | 22.4 | 29.4 | 2.17 / 0.89 | 2/2 im Plus (–, –, +5.2, +0.5) | Bestehende Strategie bleibt besser |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 88) | 6.2 | -1.8 | 0.96 / -0.15 | 2/2 im Plus (+16.7, –, –, +14.5) | Kein besserer Kandidat gefunden |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | behalten | rsi_reversion(3, 20, 65) | 18.1 | -2.9 | 1.41 / -0.13 | 1/1 im Plus (–, –, –, +3.6) | Bestehende Strategie bleibt besser |
| META | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | behalten | rsi_reversion(2, 20, 40) | 21.9 | 24.4 | 1.12 / 0.77 | 1/1 im Plus (+14.2, –, –, –) | Weiterhin bester Kandidat |
| META | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | volatil | behalten | trend_rsi(2, 30, 70, 100) | 0.3 | -0.4 | 0.66 / -0.01 | 1/1 im Plus (–, +1.4, –, –) | Kein besserer Kandidat gefunden |
| JPM | aufwaerts | behalten | rsi_reversion(2, 19, 60) | 8.3 | -14.2 | 0.74 / -0.53 | 2/4 im Plus (+8.2, -13.5, +1.0, -13.8) | Kein besserer Kandidat gefunden |
| JPM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | seitwaerts | behalten | rsi_reversion(5, 10, 70) | 5.2 | 10.1 | 1.40 / 0.82 | 2/2 im Plus (–, +4.6, –, +0.4) | Bestehende Strategie bleibt besser |
| JPM | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | aufwaerts | behalten | rsi_reversion(2, 15, 80) | 30.9 | 33.7 | 1.75 / 1.05 | 1/3 im Plus (-9.3, -6.2, +8.4, –) | Kein besserer Kandidat gefunden |
| XOM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | seitwaerts | behalten | rsi_reversion(5, 10, 50) | 5.9 | -1.6 | 1.43 / -0.19 | 1/2 im Plus (+4.2, –, -0.9, –) | Weiterhin bester Kandidat |
| XOM | volatil | behalten | rsi_reversion(2, 10, 70) | 1.7 | 0.1 | 1.44 / 0.08 | 1/1 im Plus (–, –, –, +4.9) | Bestehende Strategie bleibt besser |
| KO | aufwaerts | behalten | sma_cross(20, 160) | 15.7 | 12.7 | 0.85 / 0.70 | 1/3 im Plus (-8.3, –, +0.4, -8.0) | Weiterhin bester Kandidat |
| KO | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| KO | seitwaerts | behalten | sma_cross(5, 50) | 5.2 | 8.8 | 1.23 / 1.11 | 3/4 im Plus (+5.6, -6.3, +2.2, +5.5) | Kein besserer Kandidat gefunden |
| KO | volatil | behalten | trend_rsi(2, 25, 70, 100) | 8.4 | 7.1 | 1.33 / 0.77 | 1/1 im Plus (–, –, –, +5.0) | Bestehende Strategie bleibt besser |
| SPY | aufwaerts | behalten | trend_rsi(5, 20, 62, 125) | 4.6 | 5.3 | 1.03 / 0.42 | 4/4 im Plus (+0.5, +3.0, +6.7, +0.1) | Weiterhin bester Kandidat |
| SPY | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | volatil | behalten | rsi_reversion(2, 20, 80) | 3.6 | -1.0 | 0.42 / -0.06 | 1/2 im Plus (–, –, +3.6, -1.5) | Kein besserer Kandidat gefunden |
| SH | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | volatil | behalten | trend_rsi(2, 20, 50, 100) | 3.8 | -0.7 | 1.30 / -0.03 | 1/1 im Plus (–, –, –, +0.2) | Weiterhin bester Kandidat |
| PSQ | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | volatil | behalten | trend_rsi(2, 20, 50, 100) | 7.3 | -4.1 | 1.49 / -0.17 | 0/2 im Plus (–, –, -0.3, -3.5) | Weiterhin bester Kandidat |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot ignoriert Kursbewegungen ohne explizite Kursrelevanz, was zu Leertrades führt.
- Die Interpretation der Nachrichten ist nicht präzise genug, um relevante Handlungen zu ergreifen.
- Gebühren sind im Verhältnis zum Ergebnis vertretbar, da der Bot nur wenige trades ausführt.
- Der Bot verpasst Kursbewegungen, die auf Panikmärschen basieren, da er sie als nicht relevant ansieht.

**Fehlende Informationen:**
- Termine wie Quartalszahlen oder Makrodaten, die die Aktienpreise beeinflussen könnten.

**Verpasste oder falsch gehandelte Bewegungen:**
- ANT: Der Bot hätte eine Kaufchance verpassen können, da der Kursverfall auf Panik oder Marktstimmung basierte, die nicht als Kursrelevant erkannt wurde.
- MSFT: Der Bot hätte möglicherweise eine neuere Prüfung durchführen sollen, da die Nachricht, obwohl nicht direkt relevant, potenzielle Finanzrisiken andeutete, die den Markt beeinflussen können.
- AMZN: Der Bot hätte möglicherweise eine neuere Prüfung durchführen sollen, da die Nachricht, obwohl nicht direkt relevant, potenzielle Finanzrisiken andeutete, die den Markt beeinflussen können.

## IPO-Analyse ANT

Seit Börsengang 2026-11-19 (22 Handelstage): Kurs 148.50 USD, Ausgabepreis 83.0 USD (+78.9 %).
Schwankung (annualisiert) 96 %, durchschnittliche Tagesspanne (ATR) 11.75 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 140.34 |
| 10-Tage-Schnitt | 129.80 |
| Anker (VWAP seit IPO) | 111.01 |
| Kaufzone | 129.80–140.34 |
| Stop-Abstand (2 x ATR) | 23.51 |

**Entscheidung jetzt:** abwarten – Terminfenster: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung) am 2026-12-21, keine neuen Käufe

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +23.5 | +13.8 | 1 | 11.2 | +13.8 |
| sma_cross(8, 35) | +22.3 | +13.8 | 1 | 11.2 | +13.8 |
| rsi_reversion(2, 10, 60) | +1.5 | +0.0 | 0 | 0.0 | +13.8 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +13.8 |
| breakout(20, 10) | +12.5 | +13.8 | 1 | 11.2 | +13.8 |
| breakout(35, 14) | +15.0 | +13.8 | 1 | 11.2 | +13.8 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.


## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.5 %, Rohöl Brent (BZ=F) +4.6 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.4 %, Erdgas (NG=F) -11.6 %, Volatilitätsindex VIX (^VIX) -30.9 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AAPL | positiv | Apple (AAPL) zeigt starke Wachstum im Voraussichtszeitraum und hat positive Schlagzeilen. Die globale AI-Entwicklung, die zu einem Bounceback der Börsen führt, tritt ebenfalls zu Gunsten von AAPL hin. Obwohl es Risiken gibt, sind sie insgesamt geringer als die Chancen. | AAPL, TSLA, GOOGL, MSFT, CL=F, Semiconductor shortages, Chip market trends, Technology sector performance, Global economic recovery |
| MSFT | neutral | Die Makro-Marktbedingungen zeigen eine gemischte Dynamik, mit positiven Trends in einigen Werten und negativen in anderen. Die aktuelle Aktienbewegung von Microsoft ist stark, aber es gibt auch bedenkliche Schlagzeilen und verbundenen Aktienbewegungen in der Branche. Die Themen um Cloud Computing und Semiconductor Industry bieten Möglichkeiten, jedoch stehen auch riskante Faktoren im Vordergrund. | INTC, AMZN, GOOGL, AAPL, TSLA, Semiconductor Industry, Cloud Computing Market, Economic Growth, Trade Relations |
| NVDA | neutral | Derzeit gibt es einige positive Indikatoren wie die steigende Aktie von Nvidia und die optimistische Nachrichten aus der AI-Szene, aber auch negative Aspekte wie die Wachstumsmarkt-Rückgang und die geografischen Risiken, die durch geopolitische Unsicherheiten verstärkt werden. | AMD, MSFT, INTC, OIH, 半导体供应链, 科技行业趋势, 地缘政治, 通胀 |
| AMZN | neutral | Die Makroökonomie zeigt eine Mischung von positiven und negativen Indikatoren, mit den Rohölpreisen im Anstieg und der Erdgaspreissturz. Die schlagzeilen weisen auf wachsende AI-Integration und mögliche Reaktionen der Fed hin, was beide neutral wirken. Die verbundenen Aktien zeichnen sich durch variierende Trends aus, was den Gesamtbefund neutral gestaltet. | AMZN, AMZN.N, GOOGL, ADBE, NFLX, CL=F, China-US Handelskonflikte, E-Commerce-Markt, Cloud-Rechnungsmarkt, Streaming-Dienste |
| GOOGL | neutral | Der aktuelle Markt und die Aktien des betrachteten Portfolios zeigen eine gemischte Dynamik, wobei einige Aktien wie INTT und MSFT in positiver Richtung weisen, während andere wie GOOGL und NFLX neutral bleiben. Makroereignisse und geopolitische Unsicherheiten wirken sich auf die Marktentwicklung aus, jedoch gibt es keine klaren Trends. | GOOGL, AMZN, FB, NFLX, INTC, MSFT, Cloud-Dienste, Wirtschaftswachstum, Handelskriege, Technologie-Gegenzüge |
| META | neutral | Die Makroindikatoren weisen eine Mischung positiver und negativer Trends auf, was für die Aktie von Meta eine neutrale Perspektive liefert. Schlagzeilen deuten auf positive Entwicklungen hin, insbesondere in Bezug auf den Anstieg von Meta-Aktien und den Antrieb durch die Digitalisierung und KI, aber auch auf negative Aspekte wie die Abhängigkeit von geopolitischen Spannungen in Asien. | FB, AMZN, GOOGL, INTC, CL=F, OIL, digitalisierung, werbeanzeigengewerbe, chips, geopolitische Spannungen in Asien |
| JPM | neutral | Die Makrodaten zeigen gemischte Indikatorn, wobei einige Rohstoffe gestiegen sind, andere gesunken. Die aktuellen Schlagzeilen deuten auf mögliche positive Nachrichten hin, aber auch auf Herausforderungen für JPMorgan. Die geopolitischen und regulativen Themen sind eher kontrovers und könnten in verschiedenen Richtungen wirken. | JPM, Bundesbank, US-Wirtschaft, Trade-Konflikte, Banken-Regulierung |
| XOM | neutral | Die aktuellen Marktdaten und Schlagzeilen weisen keine deutlich positive oder negative Dynamik auf. Rohölpreise und ExxonMobil's Aktie steigen, jedoch wird die Erdgaspreisbewegung negativ beeinflusst. Die geopolitischen Entwicklungen im OPEC+ kontrahieren mit den wirtschaftlichen Perspektiven. | CL=F, SHY, OPEC+, Crude Oil Prices, US Dollar Index, Global Economic Growth |
| KO | neutral | Die Makrolage zeigt eine Mischung von positiven und negativen Indikatoren, was die Aktie KO im Moment neutral positioniert. Die Schlagzeilen deuten auf unterschiedliche Themen hin, die den Markt in verschiedenen Richtungen lenken können. | GOOGL, PEP, MNST, CL=F, OIL, Google, PepsiCo, Shopify, Crude Oil Futures |
| SPY | neutral | Die aktuelle Lage ist gemischt. Der SPY hat sich in den letzten fünf Tagen positiv entwickelt, während der VIX und der Erdgas-Kurs umgefallen sind. Dies könnte auf eine wachsende Wachspanik hinweisen, da der VIX ein Indikator für die Erwartungen der Anleger an Marktvoltzität ist. Einige der verbundenen ETFs wie QQQ und DIA haben ebenfalls positiv reagiert, was einen gewissen Optimismus bezeigt, während TLT und IEF in den negativen Bereichen liegen, was auf eine mögliche Zinszulassung hinweisen könnte. | QQQ, DIA, IWM, TLT, IEF, US-Elektronik-Index, US-Werkstätten-Index, US-Mini-Wertpapierspiegel-Index, Langfristige-Rendite-Notes |
| SH | neutral | Die Makroindikatoren deuten auf eine instabile Situation hin, insbesondere die steigenden Rohölpreise und die fallenden Erdgaspreise. Geopolitische Unsicherheiten und die aufschlussreichen Schlagzeilen deuten auf mögliche Schwankungen hin. Der Zusammenhang mit anderen Börsensegmenten und Themen scheint neutral. | SHN.DE, BMW.DE, DAX.DE, EUREQ.DE, COAL.F, Automobile-Sektor, Deutsche Bösewichte, Energietransitionsprozess, Deutsche Wirtschaft |
| PSQ | negativ | Derzeitige Schlagzeilen und Trends deuten auf eine schwierige Situation hin, insbesondere bei den Technologie-ETFs und AI-Sicherheit. Zudem haben sich die Kurse der Aktie PSQ negativ entwickelt und es gibt keine positive Nachrichten zu erwähnen. | EOG, CVX, CL=F, OIL, SHY, US Oil Production, Global Oil Demand, Interest Rates, Renewable Energy Trends |
| ANT | negativ | Die aktuellen Schlagzeilen weisen auf eine gemischte Entwicklung hin, mit spezifischen negativen Einflüssen auf Anthropic (ANT), was die Kursentwicklung in den kommenden Wochen besorgt machen könnte. | ANTG, VOD, NFLX, INTC, CL=F, 5G-Technologie, Kommunikationstechnik, Streaming-Dienste, Semiconductor-Markt |

## Ideen des Sprachmodells

Basierend auf den Nachbetrachtungen wurden schwache Punkte identifiziert, darunter die Abwesenheit relevanter makroökonomischer Indikatoren, das Ignorieren von Kursbewegungen und die Präzision der Nachrichteninterpretation. Neue Strategie-Ideen sind darauf ausgelegt, diese Schwachstellen zu adressieren.


Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
