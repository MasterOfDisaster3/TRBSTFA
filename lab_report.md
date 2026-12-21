# Laborbericht 2026-12-21 17:15 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Die Strategie sollte Sensibilität gegenüber Kursbewegungen in der Cloud-Industrie und AI-Technologien steigern.
- Untersuchungen in Bezug auf AI-Entwicklungen und deren Auswirkungen auf Unternehmen sind notwendig.
- Die Analyse von Nachrichten sollte tiefer gehen, um sicherzustellen, dass keine relevanten Informationen übersehen werden.
- Die Strategie sollte flexibler sein, um schneller auf geänderte Marktbedingungen reagieren zu können.

**Fehlende Informationen:**
- Termine wie Quartalszahlen und Makrodaten, die potenziell Kursbewegungen verursachen könnten.
- Spezifische AI-Entwicklungen und ihre Auswirkungen auf bestimmte Unternehmen.

**Verpasste oder falsch gehandelte Bewegungen:**
- GOOGL: Potenzielle Veränderungen durch Cloud-Industrie-Entwicklungen und Konkurrenz aus OpenAI und Nvidia.
- NVDA: Mögliche Auswirkungen von AI-Entwicklungen und Panikverkaufsgerüchten.
- META: Neue Partnerschaft mit Amazon und mögliche Veränderungen im Geschäftsmodell.
- ANT: Ernennung von Jensen Huang als Person des Jahres im Bereich Kryptowährungen.

## IPO-Analyse ANT

Seit Börsengang 2026-11-19 (22 Handelstage): Kurs 142.86 USD, Ausgabepreis 83.0 USD (+72.1 %).
Schwankung (annualisiert) 100 %, durchschnittliche Tagesspanne (ATR) 11.75 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 139.21 |
| 10-Tage-Schnitt | 129.24 |
| Anker (VWAP seit IPO) | 110.33 |
| Kaufzone | 129.24–139.21 |
| Stop-Abstand (2 x ATR) | 23.51 |

**Entscheidung jetzt:** abwarten – Terminfenster: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung) am 2026-12-21, keine neuen Käufe

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +20.1 | +15.9 | 1 | 11.3 | +15.9 |
| sma_cross(8, 35) | +18.9 | +15.9 | 1 | 11.3 | +15.9 |
| rsi_reversion(2, 10, 60) | +1.5 | +0.0 | 0 | 0.0 | +15.9 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +15.9 |
| breakout(20, 10) | +9.4 | +15.9 | 1 | 11.3 | +15.9 |
| breakout(35, 14) | +11.9 | +15.9 | 1 | 11.3 | +15.9 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.


## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.7 %, Rohöl Brent (BZ=F) +3.7 %, Weizen (ZW=F) +5.8 %, Gold (GC=F) -1.3 %, Erdgas (NG=F) -11.2 %, Volatilitätsindex VIX (^VIX) -28.0 %, US-Zinsen 10 Jahre (^TNX) +3.2 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| ANT | negativ | Die Aktie ANT hat einen erheblichen Fall von mehr als 10% erlebt, was auf negative Marktreaktionen hinweist. Zusätzlich gibt es Schlagzeilen, die darauf hinweisen, dass die Aktie an ihrem Marktdebüt schwierig umsteigen muss. Das Schlagzeileneinschläge deuten auch auf politische und technologische Herausforderungen hin, die die Aktie beeinträchtigen könnten. | AAPL, GOOGL, MSFT, AMZN, NVDA, Semikonduktortechnologie, Chipmangel, Digitalisierung |

## Ideen des Sprachmodells

Betrachtung der Testergebnisse und Nachbetrachtungen führt zu neuen Hypothesen, die spezifischer und dynamischer sind. Dabei werden insbesondere zukunftsweisende Branchen und Makroindikatoren integriert, um die Strategie zu verbessern.

- rsi_reversion(2, 20, 70): Basis- und Anpassungsparameter mit hohem Potenzial in stabilen Marktphasen.
- trend_rsi(2, 10, 60, 100): Kombination von RSI-Reversion und Trendfolge für volatilere Marktphasen.
- rsi_reversion(14, 30, 65): Verwendung der RSI-Reversion für Aktien mit starken Trends, um maximale Nutzen aus den Trends zu ziehen.
- trend_rsi(2, 15, 60, 72): Optimierung der Trendfolge für volatilere Marktphasen, um schnellere Reaktionen auf Trends zu ermöglichen.
- rsi_reversion(4, 25, 70): Kombination von RSI-Reversion und stabilen Marktphasen für maximale Profitabilität.
- sma_cross(20, 160): Berechnet Kurskreuzung basierend auf langfristigen Trends, um langfristige Trends zu erkennen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
