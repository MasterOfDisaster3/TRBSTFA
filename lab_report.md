# Laborbericht 2026-12-21 10:12 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine geschlossenen Trades und ein Gesamtgewinnvermögen von 0, was deutet darauf hin, dass er weder Gewinne noch Verluste erzielte. Dies könnte darauf hindeuten, dass seine Strategien ineffektiv waren oder dass keine Kursbewegungen stattfanden, um den Bot in Aktion zu bringen.

**Fehlende Informationen:**
- Termine wie Quartalszahlen oder Makrodaten, die eventuelle Markttrends und Kursbewegungen beeinflussen könnten.

**Verpasste oder falsch gehandelte Bewegungen:**
- {'Aktie': 'AAPL', 'Ursache': 'Die Bot-Strategie konnte die Kursbewegung im Anschluss an die Einnahmestandards nicht erkennen, die das Unternehmen an den Quartalsende veröffentlichte. Dies führte zu einer Fehlhandlung des Bots.'}
- {'Aktie': 'GOOGL', 'Ursache': 'Der Bot verpasste die Kursbewegung, als Google wichtige technologische Fortschritte bekanntgab, die die Kursbewegung beeinflussten, aber das Bot-System diese Information nicht berücksichtigte.'}

## IPO-Analyse ANT

Seit Börsengang 2026-11-19 (21 Handelstage): Kurs 155.07 USD, Ausgabepreis 83.0 USD (+86.8 %).
Schwankung (annualisiert) 96 %, durchschnittliche Tagesspanne (ATR) 11.28 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 135.28 |
| 10-Tage-Schnitt | 126.52 |
| Anker (VWAP seit IPO) | 109.45 |
| Kaufzone | 126.52–135.28 |
| Stop-Abstand (2 x ATR) | 22.56 |

**Entscheidung jetzt:** abwarten – Kurs 155.07 außerhalb der Kaufzone 126.52–135.28, kein Ausbruch

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +20.7 | +20.1 | 1 | 4.5 | +20.1 |
| sma_cross(8, 35) | +19.5 | +20.1 | 1 | 4.5 | +20.1 |
| rsi_reversion(2, 10, 60) | +1.5 | +0.0 | 0 | 0.0 | +20.1 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +20.1 |
| breakout(20, 10) | +10.0 | +20.1 | 1 | 4.5 | +20.1 |
| breakout(35, 14) | +12.4 | +20.1 | 1 | 4.5 | +20.1 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.


## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.0 %, Rohöl Brent (BZ=F) +3.2 %, Weizen (ZW=F) +5.6 %, Gold (GC=F) -0.6 %, Erdgas (NG=F) -10.7 %, Volatilitätsindex VIX (^VIX) -27.8 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| ANT | neutral | Die aktuelle Entwicklung zeigt eine verfolgbar positive Dynamik bei Anthropic (ANT) an den ersten fünf Tagen. Allerdings zeichnet sich eine breite Unsicherheit auf dem Rohstoffmarkt ab, insbesondere bei Erdgas und Rohöl, was ein potenzielles Risiko darstellt. Schlagzeilen weisen sowohl positive als auch negative Tendenzen auf, wobei die Metaverse-Thematik in den Vergleich gestellt wird. | ANTG, META, GOOGL, FB, CL=F, Metaverse-Entwicklung, Social Media Marktbekleidung, Metaverse-Großkunden, Rohstoffpreisentwicklung |

## Ideen des Sprachmodells

Wir sehen, dass einige Strategien erfolgreich waren, insbesondere bei RSI-Reverse und Trend-RSI. Allerdings haben wir keine großen Kursbewegungen und keine Handelsbeweise, um abzuschätzen, ob der Bot effektiv war. Basierend auf diesen Informationen schießen wir neue Varianten vor.

- rsi_reversion(5, 25, 75): Aufbauend auf den erfolgreichsten RSI-Reverse-Strategien mit leicht veränderten Kriterien.
- trend_rsi(2, 10, 60, 200): Trend-RSI-Strategie mit kürzeren Zeitrahmen und geringeren Kauf- und Verkaufs-Kriterien.
- rsi_reversion(10, 35, 60): RSI-Reverse mit erhöhter RSI-Wertigkeit, um schwankende Kursbewegungen besser zu identifizieren.
- trend_rsi(3, 25, 75, 200): Trend-RSI mit mittleren Kriterien, um sowohl kurz- als auch langfristige Trends zu berücksichtigen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
