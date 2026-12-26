# Laborbericht 2026-12-26 03:13 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | – | Fehler | – | – | – | – | – | The read operation timed out |
| AAPL | aufwaerts | behalten | trend_rsi(5, 20, 50, 80) | 7.9 | 10.8 | 1.54 / 0.48 | 0/0 im Plus (–, –, –, –) | Bestehende Strategie bleibt besser |
| AAPL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | seitwaerts | behalten | rsi_reversion(5, 30, 50) | 9.6 | 0.5 | 1.17 / 0.74 | 1/1 im Plus (–, +2.4, –, –) | Weiterhin bester Kandidat |
| AAPL | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | aufwaerts | behalten | sma_cross(20, 50) | 13.9 | -7.7 | 1.09 / -0.01 | 2/2 im Plus (+12.7, –, +12.5, –) | Weiterhin bester Kandidat |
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
| KO | aufwaerts | behalten | sma_cross(20, 50) | 14.1 | 14.3 | 0.97 / 0.77 | 1/2 im Plus (–, –, +7.2, -2.0) | Weiterhin bester Kandidat |
| KO | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| KO | seitwaerts | behalten | rsi_reversion(2, 10, 70) | 5.4 | 7.0 | 1.13 / 0.90 | 0/2 im Plus (–, –, -1.6, -1.5) | Bestehende Strategie bleibt besser |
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

Geschlossene Trades seit 2026-12-25: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Keine Aktivierungsregeln wurden für Aktien berücksichtigt, die signifikante Firmenspezifität haben.

**Fehlende Informationen:**
- Keine spezifischen Firmen- oder Industrie-Meldungen, die die Strategie beeinflussen könnten.

**Verpasste oder falsch gehandelte Bewegungen:**
- NVDA: Firmenspezifische Ereignisse wurden nicht erkannt, die die Strategie ändern könnten.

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
| sma_cross(5, 20) | +24.5 | +6.6 | 3 | 12.2 | +18.7 |
| sma_cross(8, 35) | +23.3 | +17.5 | 3 | 12.2 | +18.7 |
| rsi_reversion(2, 10, 60) | +1.5 | +10.9 | 2 | 0.1 | +18.7 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +18.7 |
| breakout(20, 10) | +13.4 | +1.6 | 3 | 13.6 | +18.7 |
| breakout(35, 14) | +16.0 | +0.9 | 3 | 14.2 | +18.7 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.


## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) -0.7 %, Rohöl Brent (BZ=F) +1.3 %, Weizen (ZW=F) -0.4 %, Gold (GC=F) -2.4 %, Erdgas (NG=F) -4.5 %, Volatilitätsindex VIX (^VIX) -27.3 %, US-Zinsen 10 Jahre (^TNX) +1.1 %, Euro in Dollar (EURUSD=X) -0.1 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AAPL | neutral | Die Makroökonomischen Indikatoren weisen auf eine gemischte Entwicklung hin. Obwohl die Volatilität zurückgegangen ist, haben einige Kursmärkte wie Erdgas signifikante Abwärtstrenden. Der technologische Sektor, darunter Apple, ist in verschiedenen Schlagzeilen positiv erwähnt, was ein optimistischer Ton hinsichtlich der Zukunft potenziell positiv beeinflusst. Allerdings besteht das Risiko, dass dieser Trend zurückgehen kann, besonders wenn es zu weiteren Schwankungen in den Rohstoffmärkten kommt. | AAPL, TSLA, AMZN, MSFT, CL=F, Semiconductors, Technology Sector Performance, Economic Growth, Trade Policies |
| MSFT | neutral | Die Makroindikatoren weisen gemischte Trends auf, wobei einige Kurse steigen und andere fallen. Die positiven Schlagzeilen um Microsoft wirken sich positiv auf die Aktie aus, jedoch bleiben einige Konkurrenten im Niedergang. Das Thema Cloud-Dienste und die fortschreitende Digitalisierung könnten zu weiteren Chancen führen, aber auch Risiken bestehen. | INTC, GOOGL, AMZN, AAPL, TXN, Semiconductor Supply Chain, Cloud Services Market Share, 5G Technologies, Remote Work Trends |
| NVDA | neutral | Die aktuellen Makroindikatoren weisen unterschiedliche Trends auf, was einen neutralen Standpunkt ermöglicht. Der VIX und andere Indikatoren deuten auf eine Wohlgehegten-Marktstimmung hin, während Kursentwicklungen und Schlagzeilen sowohl positive als auch negative Aspekte aufzeigen. | AMD, MSFT, AAPL, INTC, Semiconductor Warnings, Tech Sector Performance, Economic Recovery, Chip Shortage |
| AMZN | neutral | Die Schlagzeilen und Makroindikatoren sind gemischt, was keinen starken positiven oder negativen Trend deutet. Der 5-Tage-Performance von Amazon ist gut, aber die anderen Aktien in der Branche weisen ebenfalls positive Trends auf, was einen relativ stabilen Markt nahelegt. | AMZN, NFLX, GOOGL, ADBE, CL=F, Kaufhausmarktpenale, Streaming-Dienste, Wolke-Dienste, E-Commerce |
| GOOGL | positiv | Google (GOOGL) profitiert von einem positiven makroökonomischen Hintergrund, insbesondere durch eine abnehmende Volatilität. Schlagzeilen deuten auf potenzielle neue Geschäftschancen hin, einschließlich der KI-Aussichten und einer möglichen Expansion in Indien. Die Werte sind in den letzten 5 Tagen gestiegen, was eine positive Entwicklung zeigt. | GOOGL, AMZN, FB, NFLX, PANW, CL=F, Cloud-Dienste, E-Commerce, Soziale Medien, Streaming |
| META | neutral | Die Makrolage zeigt eine Mischung von positiven und negativen Indikatoren, was die Aktie von META in den kommenden Wochen neutral aussehen lässt. Zudem gibt es keine überwältigenden positiven oder negativen Schlagzeilen, die eine klare Richtung voraussagen lassen. Die Verbundenheit mit anderen Tech-Aktien zeigt, dass es auch positive Trends gibt, aber keine starken Anregungen. | FB, AMZN, NFLX, GOOGL, CL=F, Kommunikationstechnologien, Digitalisierung, Wirtschaftswachstum, USA-Elektronischer Handel |
| JPM | neutral | Die Schlagzeilen weisen weder stark positive noch negative Tendenzen auf. Die Makrolage ist gemischt, da es sowohl positive als auch negative Trends gibt. Die Aktie JPM verlagert sich insgesamt positiv, aber es gibt auch Herausforderungen, insbesondere in Bezug auf den Erdölpreis und die steigenden Zinsen. | AXP, BAC, C, MS, CL=F, US-Elektronikexport, Bundesreserverate, Erdölpreis, Bundesbank-Zinsraten |
| XOM | neutral | Die Aktie XOM hat in den letzten fünf Tagen ein positives Performance-Spektrum gezeigt. Allerdings weisen die Makroindikatoren eine gemischte Dynamik auf, insbesondere das Fallende Erdgas-Kursniveau und der fallende Gold-Kurs könnten negative Auswirkungen haben. | CVX, BP, SHY, OIL, CL=F, OPEC+ Meetings, Energy Prices, Climate Policy, Recovery from Pandemic |
| KO | neutral | Die Makrolage zeigt gemischte Trends, aber der VIX-Index und die US-Zinssätze sind stabil oder leichten Anstieg. Die Schlagzeilen sind positiv, da sie auf Dividenden und starker Marktpositionen schließen. Allerdings könnte ein Fall in andere Aktien wie PFE und PG negativ beeinflussen. | AAPL, PG, ADM, PFE, CL=F, Technologie Marktposition, Wettbewerber im Getränkebereich, Rohstoffpreise, Pharmaindustrie Trends |
| SPY | neutral | Der Aktienmarkt verliert in den letzten Tagen an Kurs, obwohl einige ETFs wie SPY und IVV positiv entwickeln. Das VIX-Minimum zeigt eine erhöhte Unsicherheit, was die Mischung komplex macht. Schlagzeilen deuten auf positive Entwicklungen hin, insbesondere in der Dividendenszene, aber auch auf Schwierigkeiten in der US-Ernte und Zinssatzentwicklung. | IVV, QQQ, DIA, TLT, IEF, US-Ernte, Zinssätze, Währungsgeschwindigkeit, Kürzefonds |
| SH | neutral | Die Schlagzeilen weisen keine klare Tendenz auf, sondern behandeln verschiedene Themen. Derzeitige Entwicklungsmeldungen sind weder deutlich positiv noch negativ, sondern vielmehr neutral. | HO, VH, Deutsche Börse, Siliciumpreise |
| PSQ | negativ | Der makroökonomische Umfeld zeigt ein gemischtes Bild, mit Verringerungen beispielsweise bei Erdgas und Rohöl. Allerdings steigen US-Zinsen, was oft negativ auf Aktien Einfluss hat. Die Schlagzeilen deuten auf mögliche Marktunsicherheit hin, was zu Kursrückgängen führen kann. Zudem sind weitere Risiken aus den abhängigen Aktien und Themen zu bedenken. | SHY, AMC, TSLA, CL=F, UNG, BundesREP10Y, Kunstmarkt, Automotive, Energiesektoren |
| ANT | neutral | Die Schlagzeilen zeigen ein Mischbild positiver und negativer Nachrichten, wobei keine eindeutig positive oder negative Trends für Anthropic deutlich sind. Die technologische Branche zeigt einige Herausforderungen und Chancen, aber insgesamt gibt es keine klaren Indikatoren für eine starke Bewegung der Aktie im nächsten Monat. | INTC, MSFT, AMZN, FB, CL=F, Semikonduktor-Markt, Technologie-Industrie, Wirtschaftswachstum, US-Dollar-Wechselfälle |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und der Nachbetrachtung, scheint das RSI-Verfahren in bestimmten Fällen besser zu funktionieren, insbesondere bei Umschwungen. Die Gebühren sind relativ niedrig, was die Ergebnisse verbessert.

- trend_rsi(2, 10, 50, 80): Eine kürzere Periode und ein höherer Verkaufs-Signal-Wert können bei Umschwungen das Verhalten der Strategie verbessern.
- rsi_reversion(2, 20, 70): Ein kürzere Periode und ein höhere Käufersignal-Wert können bei Trendreversal Strategie helfen, schneller zu reagieren.
- sma_cross(20, 50): Eine Kombination von SMACross und RSI Reversion kann bei flacheren Marktlagen hilfreich sein.
- rsi_reversion(3, 30, 80): Ein kleinerer RSI Wert kann bei Trendreversal Strategie besser reagieren und weniger Fehlsignale produzieren.
- trend_rsi(5, 20, 60, 90): Ein leicht längeres Trend Tages-Zeitraum kann bei flacheren Marktlagen helfen, um die Tendenz besser zu erkennen.
- sma_cross(15, 50): Ein kürzeres Schnell-SMA-Zeitraum kann bei flacheren Marktlagen besser reagieren, indem es die Schwankungen besser fängt.
- rsi_reversion(2, 15, 70): Ein kürzere Periode kann bei RSI Reversion Strategie besser reagieren, indem sie schneller auf Schwankungen reagiert.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
