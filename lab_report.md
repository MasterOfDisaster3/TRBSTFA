# Laborbericht 2026-12-22 21:33 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | aufwaerts | behalten | trend_rsi(5, 20, 50, 80) | 9.6 | 9.8 | 1.41 / 0.45 | 2/3 im Plus (–, +0.1, +3.4, -0.1) | Weiterhin bester Kandidat |
| AAPL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | volatil | behalten | rsi_reversion(2, 15, 60) | 9.2 | 19.6 | 2.02 / 1.78 | 2/2 im Plus (–, –, +2.6, +0.5) | Kein besserer Kandidat gefunden |
| MSFT | aufwaerts | verbessert | rsi_reversion(5, 15, 50) | 3.2 | -19.4 | 0.46 / -1.01 | 2/3 im Plus (–, -0.0, +5.0, +0.3) | Ersetzt trend_rsi(2, 8, 50, 100) |
| MSFT | abwaerts | behalten | trend_rsi(2, 10, 86, 75) | 11.0 | 27.1 | 1.46 / 1.10 | 0/1 im Plus (-0.9, –, –, –) | Kein besserer Kandidat gefunden |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 10, 56) | 11.2 | -10.4 | 1.43 / -0.61 | 2/3 im Plus (-0.5, –, +9.9, +0.9) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -5.1 | 0.75 / 0.05 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -18.2 | 0.13 / -0.82 | 2/2 im Plus (–, –, +11.1, +12.5) | Kein besserer Kandidat gefunden |
| AMZN | aufwaerts | behalten | rsi_reversion(3, 20, 75) | 22.8 | -18.6 | 1.13 / -0.52 | 3/3 im Plus (–, +14.3, +5.2, +7.2) | Bestehende Strategie bleibt besser |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | aufwaerts | behalten | rsi_reversion(14, 30, 65) | 22.4 | 30.2 | 2.17 / 0.92 | 2/2 im Plus (–, –, +5.2, +0.5) | Bestehende Strategie bleibt besser |
| GOOGL | abwaerts | verbessert | rsi_reversion(4, 15, 70) | 11.7 | -1.8 | 1.64 / -0.16 | 2/2 im Plus (+15.5, –, –, +4.4) | Ersetzt rsi_reversion(2, 10, 88) |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | behalten | rsi_reversion(3, 20, 65) | 18.1 | -2.9 | 1.41 / -0.13 | 1/1 im Plus (–, –, –, +3.6) | Bestehende Strategie bleibt besser |
| META | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | behalten | rsi_reversion(2, 20, 40) | 21.9 | 24.4 | 1.12 / 0.77 | 1/1 im Plus (+14.2, –, –, –) | Weiterhin bester Kandidat |
| META | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | volatil | behalten | trend_rsi(2, 30, 70, 100) | 0.3 | -0.4 | 0.66 / -0.01 | 1/1 im Plus (–, +1.4, –, –) | Bestehende Strategie bleibt besser |
| JPM | aufwaerts | behalten | rsi_reversion(2, 19, 60) | 8.3 | -14.1 | 0.74 / -0.53 | 2/4 im Plus (+8.2, -13.5, +1.0, -13.8) | Bestehende Strategie bleibt besser |
| JPM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | seitwaerts | behalten | rsi_reversion(5, 10, 70) | 5.7 | 10.7 | 1.52 / 0.86 | 2/2 im Plus (–, +4.6, –, +0.4) | Bestehende Strategie bleibt besser |
| JPM | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | aufwaerts | behalten | rsi_reversion(2, 15, 80) | 30.9 | 33.7 | 1.75 / 1.05 | 1/3 im Plus (-9.3, -6.3, +8.4, –) | Bestehende Strategie bleibt besser |
| XOM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | seitwaerts | behalten | rsi_reversion(5, 10, 50) | 5.9 | 2.7 | 1.43 / 0.42 | 1/2 im Plus (+4.2, –, -1.3, –) | Weiterhin bester Kandidat |
| XOM | volatil | behalten | rsi_reversion(2, 10, 70) | 1.7 | 0.1 | 1.44 / 0.08 | 1/1 im Plus (–, –, –, +4.9) | Bestehende Strategie bleibt besser |
| KO | aufwaerts | behalten | sma_cross(20, 160) | 16.4 | 13.3 | 0.88 / 0.73 | 1/3 im Plus (-8.3, –, +0.4, -8.0) | Weiterhin bester Kandidat |
| KO | abwaerts | neu | rsi_reversion(5, 15, 50) | 3.7 | 3.5 | 1.06 / 0.99 | 1/2 im Plus (+1.6, -9.5, –, –) | Neu ins Repertoire aufgenommen |
| KO | seitwaerts | behalten | sma_cross(5, 50) | 5.2 | 8.2 | 1.23 / 1.04 | 3/4 im Plus (+5.6, -6.3, +2.2, +5.5) | Kein besserer Kandidat gefunden |
| KO | volatil | behalten | trend_rsi(2, 25, 70, 100) | 8.4 | 7.1 | 1.33 / 0.77 | 1/1 im Plus (–, –, –, +5.0) | Bestehende Strategie bleibt besser |
| SPY | aufwaerts | behalten | trend_rsi(5, 20, 62, 125) | 4.6 | 5.1 | 1.03 / 0.40 | 3/4 im Plus (+0.5, +3.0, +6.5, -1.1) | Weiterhin bester Kandidat |
| SPY | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | volatil | verbessert | rsi_reversion(4, 15, 70) | 5.6 | -1.3 | 0.72 / -0.10 | 2/2 im Plus (–, –, +3.9, +10.2) | Ersetzt rsi_reversion(2, 20, 80) |
| SH | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | abwaerts | neu | rsi_reversion(10, 20, 62) | 0.3 | -4.3 | 0.09 / -0.24 | 1/2 im Plus (–, -7.2, +3.1, –) | Neu ins Repertoire aufgenommen |
| SH | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | volatil | behalten | trend_rsi(2, 20, 50, 100) | 4.3 | -0.3 | 1.42 / 0.01 | 1/1 im Plus (–, –, –, +0.2) | Weiterhin bester Kandidat |
| PSQ | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | abwaerts | neu | trend_rsi(2, 30, 60, 100) | 0.3 | -7.9 | 0.08 / -0.29 | 1/2 im Plus (–, -1.8, –, +1.3) | Neu ins Repertoire aufgenommen |
| PSQ | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | volatil | behalten | trend_rsi(2, 20, 50, 100) | 8.8 | -2.8 | 1.70 / -0.10 | 0/2 im Plus (–, –, -0.3, -3.5) | Bestehende Strategie bleibt besser |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-22: 2, Ergebnis +11.85 USD, Gebühren 0.70 USD.

**Lehren:**
- trend_rsi(2, 20, 50, 100) hat im volatilen Regime Schwierigkeiten, was darauf hinweist, dass dieser Indikator möglicherweise nicht ideal für solche Bedingungen ist.
- Die Strategie hat nicht profitabel gehandelt, obwohl es eine signifikante Kursbewegung von PSQ (13.1) gab. Dies deutet darauf hin, dass der Strategie eine detailliertere Analyse der Aktienbewegungen notwendig ist.

**Fehlende Informationen:**
- Keine Nachrichten für Microsoft (MSFT), Amazon (AMZN), Google (GOOGL) und Meta (META), die potenzielle strategische und wirtschaftliche Ereignisse könnten beeinflusst haben.
- Keine Nachrichten für Anthropic (ANT), die mögliche Konkurrenzrisiken und Innovationsentwicklungen berücksichtigen sollten.

**Verpasste oder falsch gehandelte Bewegungen:**
- NVIDA (NVDA): Die Nachrichten könnten einen Einfluss auf die Marktposition und zukünftige Chancen von NVIDA gehabt haben, obwohl der Bot sie nicht berücksichtigte.
- Meta (META): Der Bot hat bei Meta keine relevanten Nachrichten erkannt, obwohl es eine Untersuchung durch die Behörden gab, die die Geschäftsstruktur beeinflussen könnte.

## IPO-Analyse ANT

Seit Börsengang 2026-11-19 (23 Handelstage): Kurs 137.85 USD, Ausgabepreis 83.0 USD (+66.1 %).
Schwankung (annualisiert) 99 %, durchschnittliche Tagesspanne (ATR) 12.11 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 142.06 |
| 10-Tage-Schnitt | 131.91 |
| Anker (VWAP seit IPO) | 111.84 |
| Kaufzone | 131.91–142.06 |
| Stop-Abstand (2 x ATR) | 24.21 |

**Entscheidung jetzt:** abwarten – Terminfenster: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung) am 2026-12-21, keine neuen Käufe

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +22.3 | +3.6 | 2 | 12.3 | +4.8 |
| sma_cross(8, 35) | +21.2 | +4.8 | 1 | 12.3 | +4.8 |
| rsi_reversion(2, 10, 60) | +1.5 | +0.8 | 2 | 0.1 | +4.8 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +4.8 |
| breakout(20, 10) | +11.5 | +3.6 | 2 | 12.3 | +4.8 |
| breakout(35, 14) | +14.0 | +3.6 | 2 | 12.3 | +4.8 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.


## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +11.1 %, Rohöl Brent (BZ=F) +9.9 %, Weizen (ZW=F) -2.5 %, Gold (GC=F) -3.3 %, Erdgas (NG=F) -7.5 %, Volatilitätsindex VIX (^VIX) -31.7 %, US-Zinsen 10 Jahre (^TNX) +3.5 %, Euro in Dollar (EURUSD=X) -0.4 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AAPL | positiv | Apple hat positive Veröffentlichungen bezüglich der Verkaufsleistungen ihrer Produkte und gibt indirekt eine optimistische Nachricht über den AI-Markt. Makroökonomische Indikatoren wie die VIX und die US-Zinsen sind positiv, was die Marktkonjunktur stabilisieren kann. Das Semicondusctor-Index zeigt trotz der Korrigerung eine positive Dynamik. | AAPL, TSLA, AMZN, MSFT, CL=F, Semiconductor Index, Technology Sector Performance, US-China Trade Relations, Global Economic Growth |
| MSFT | positiv | MSFT verzeichnet positive Kursentwicklungen in den letzten 5 Tagen, unterstützt durch positive Schlagzeilen. Die Börsen und Marktindikatoren weisen ebenfalls positive Trends auf. Neben den positiven technologischen Trends gibt es auch ein positives Klima in den semikonductortechnologien und Cloud-Diensten. | INTC, AMZN, GOOGL, FB, CL=F,  semiconductors, tech competition, cloud services, advertising market |
| NVDA | neutral | Die Schlagzeilen weisen sowohl auf positive als auch negative Aspekte hin. Es gibt ein gemischtes Bild in der Technologie-Sektorengeschäftslandschaft, und die makroökonomischen Indikatoren deuten auf eine variierende Volatilität hin, die sowohl Chancen als auch Risiken beinhaltet. | AMD, MSFT, INTC, OIL, CL=F, semikonditorische Branche, Energemarkt, Microchip-Markt, Technologie-Sektoren |
| AMZN | neutral | Die Aktie Amazon (AMZN) hat einen positiven Trend in den letzten 5 Tagen, jedoch gibt es auch einige negative Indikatoren wie der VIX, der ein Ansteigen der Volatilität voraussagt. Die Schlagzeilen sind variabel und weisen weder überwiegend positive noch negative Trends auf. Die Verbundenheit mit anderen Technologie-Aktien zeigt gemischte Ergebnisse, was den Gesamtposten neutral biegt. | AMZN.DE, NFLX, GOOGL, FB, CL=F, China-US Handelskrieg, Cloud-Dienstleistungen, E-Commerce |
| GOOGL | neutral | Die Schlagzeilen deuten auf positive Trends für Google (GOOGL), da die Aktie stieg und es positive Nachrichten aus der Branche gibt. Allerdings gibt es auch einige Risiken, insbesondere in der Konzernwechsel-Thematik, die potenziell negative Auswirkungen haben können. | GOOGL, AMZN, MSFT, FB, NFLX, AAPL, Konzernwechsel, Cloud-Dienste, Wachstumsinvestitionen, Digitalisierung |
| META | positiv | Die Schlagzeilen deuten auf positive Entwicklungen hin, insbesondere in Bezug auf die AI-Ausgaben und die KI-Strategie von Meta. Der Metaverse-Bereich bietet auch potenzielle Chancen, obwohl es kontroverse Meinungen gibt. Allerdings bleiben gesundheitsbedingte Risiken und mögliche Zuwächse in den Rohstoffkursen aufmerksam. | FB, AMZN, NFLX, GOOGL, OIL, Metaverse, Privacy regulations, Advertising market trends, Cloud services competition |
| JPM | neutral | Die Schlagzeilen sind weitgehend positiv und beinhalten Pressemitteilungen von Unternehmen, deren Aktien präsentiert werden. Die Makrolage zeigt gemischte Trends, die für JPM weder eine klare positive noch negative Auswirkung haben. Die US-Wirtschaft und die Börsenperformance sind auch nicht eindeutig positiv oder negativ. | JPM, JPM.N, WFC, MS, XOM, CL=F, US-Wirtschaft, Börsenperformance, US-Zinskursentwicklung, Krise in Russland-Ukraine |
| XOM | – | Sprachmodell-Fehler: KI-Anfrage fehlgeschlagen: HTTP Error 500: Internal Server Error | – |
| KO | neutral | Die aktuellen Schlagzeilen zeigen eine Mischung von positiven und negativen Aspekten. Coca-Cola erfreut sich einer stabilen Performance, während andere Konkurrenten wie PepsiCo und Kimberly-Clark einige Herausforderungen erleben. Das Rohöl markt sich stärker, was das Unternehmen positiv beeinflussen könnte, jedoch gibt es auch Risiken im Hinblick auf mögliche Schwankungen. | AAPL, PEP, MDT, CL=F, OIL, Apple, PepsiCo, Medtronic, Crude Oil Futures |
| SPY | neutral | Die Schlagzeilen deuten sowohl auf positive als auch negative Entwicklungen hin. Die Rohölpreise sind gestiegen, was die Aktienpreise in den letzten Tagen positiv beeinflusst hat, obwohl der VIX Index, ein Indikator für Marktvorfreude, deutlich gesunken ist. Dies könnte darauf hindeuten, dass die Markterwartungen weniger Unsicherheit sind. Allerdings gibt es auch Risiken, wie die potenzielle Steigerung von US-Zinsen, die eine höhere Kostenschuldigkeit für Unternehmen und eine höhere Kapitalanlagequote für Anleger mit Einfluss auf die Aktienmarktpreise haben könnten. | GLD, TLT, EFA, EMB, TLH, US-Dollar, Bundesrechnungsbilanz, EU-Staatsschulden, US-Zinsen |
| SH | negativ | Die aktuelle Makrolage zeigt eine globale Wachstumskorrektur, insbesondere aufgrund der steigenden Rohstoffkurse, was die Aktie SH negativ beeinflussen könnte. Die Schlagzeilen deuten auf eine zögerliche Akzeptanz der Energiewende und hohen Strompreise hin, was die Risiken erhöht. Zudem ist der Trend der Aktie SH in den letzten fünf Tagen abwärts gerichtet. | HSHN.DE, VOW3.DE, E.ON.DE, TTF.N, Energiewende, Nuclear Energy, Renewable Energy, Gas Prices |
| PSQ | negativ | Die aktuelle Entwicklung zeigt eine negative Richtung, insbesondere durch die Falltrends von Rohöl und Gold, sowie durch die Schlagzeilen, die den Tech-Sektoren Schwierigkeiten signalisieren. Diese Faktoren könnten PSQ negativ beeinflussen, insbesondere wenn die technische Unterlage schwankt. | AAPL, MSFT, GOOGL, CL=F, OIL, Apple Supply Chain, Tech Market Trends, Oil Prices, Semiconductor Industry |
| ANT | neutral | Die Makro-Marktindikatoren sind gemischt, mit einigen steigenden und anderen fallenden Preisen. Die Schlagzeilen zeigen verschiedene Themen, die beide positive und negative Elemente enthalten. Aktuell gibt es keine klare Tendenz, die die Zukunft der Aktie deutlich beeinflussen würde. | ANTG, VOD, ZAL, COF, CL=F, Deutschland, 5G, Telekommunikation, Rohstoffpreisentwicklung |

## Vorgemerkte Neuprüfungen erledigt

- ANT: 12 Meldung(en) seit 2026-12-22T07:25, zuletzt: Risiko von Konkurrenz durch OpenAI und Unbestimmtheit im AI-Markt
- NVDA: 22 Meldung(en) seit 2026-12-22T07:50, zuletzt: NVIDIAs Kreditrating wurde durch S&P Global Ratings abgenommen, was auf mögliche internale Probleme hinweist. Zusätzlich gibt es Indikationen für strategische Herausforderungen durch Konkurrenten und geopolitische Risiken. Diese Ereignisse könnten die Marktposition und zukünftige Chancen von NVIDA e
- JPM: 10 Meldung(en) seit 2026-12-22T08:05, zuletzt: neue Analysten-Vorschläge und eine unerwartete Kapitalhilfe von der Federal Reserve könnten die strategische Position und das Geschäft von JPMorgan stark verändern.
- MSFT: 5 Meldung(en) seit 2026-12-22T10:30, zuletzt: 
- META: 8 Meldung(en) seit 2026-12-22T10:30, zuletzt: Meta wird unter neuem Antitrust-Schmunzelsaugen durchgesucht, was potenzielle Veränderungen in der Geschäftsstruktur oder -praktiken bedeuten kann und die Firmenbasis beeinflussen könnte.
- AAPL: 2 Meldung(en) seit 2026-12-22T10:40, zuletzt: 
- GOOGL: 8 Meldung(en) seit 2026-12-22T10:40, zuletzt: 
- AMZN: 2 Meldung(en) seit 2026-12-22T14:10, zuletzt: Walmart plant eine Strategieänderung, die Amazon direkt beeinträchtigen könnte. Dies ist ein firmenspezifisches Ereignis, das die Grundlage ändern könnte.
- XOM: 1 Meldung(en) seit 2026-12-22T17:00, zuletzt: 

## Ideen des Sprachmodells

Betrachtet die Ergebnisse und kritische Punkte, erkennt man, dass die Strategien insbesondere bei geringer Aktivität und fehlenden Kursbewegungen schwach sind. Es fehlen potentiell relevante Ereignisse und fehlende Kursbewegungen, die die Strategien beeinflussen sollten.

- trend_rsi(2, 20, 50, 100): Verbessert die Reaktion auf Kursbewegungen in volatilen Marktbedingungen.
- rsi_reversion(3, 15, 70): Verbessert die Handhabung von Trendänderungen.
- sma_cross(20, 50): Verbessert die Sensibilität gegenüber Kursbewegungen in ruhigeren Marktbedingungen.
- rsi_reversion(10, 20, 50): Verbessert die Reaktion auf Kursbewegungen in volatilen Marktbedingungen.
- trend_rsi(2, 30, 60, 100): Verbessert die Handhabung von langfristigen Trends.
- sma_cross(30, 100): Verbessert die Sensibilität gegenüber Kursbewegungen in ruhigeren Marktbedingungen.
- rsi_reversion(5, 15, 50): Verbessert die Handhabung von Trendänderungen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
