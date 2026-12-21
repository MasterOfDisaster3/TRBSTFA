# Laborbericht 2026-12-21 17:00 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GOOGL | aufwaerts | verbessert | rsi_reversion(14, 30, 65) | 22.4 | 29.4 | 2.17 / 0.89 | 2/2 im Plus (–, –, +5.2, +0.5) | Ersetzt rsi_reversion(14, 30, 62) |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 88) | 6.2 | -1.7 | 0.96 / -0.15 | 2/2 im Plus (+17.3, –, –, +14.5) | Bestehende Strategie bleibt besser |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | behalten | rsi_reversion(3, 20, 65) | 18.1 | -2.9 | 1.41 / -0.13 | 1/1 im Plus (–, –, –, +3.6) | Bestehende Strategie bleibt besser |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Vermeiden Sie unnötige Neu-Analyse: Die Entscheidung 'neu_pruefen' für JPM und NVDA sollte basierend auf stärkeren Indikatoren erfolgen.
- Analyse von zukunftsweisenden Branchen: Es ist wichtig, sich der Entwicklung in AI und Wealth Management zu stellen, die für JPM relevant sind.
- Kernprozesse berücksichtigen: Fehlen Informationen über kritische Kernprozesse bei Anthropic, was zu unentschlossenen Handlungen führt.
- Beachten Sie Makroindikatoren: Makrobedingungen sollten stärker integriert werden, um strategische Entscheidungen zu unterstützen.

**Fehlende Informationen:**
- Strategische Information: Termine wie Quartalszahlen oder Sektortrends fehlen.
- Kernprozessinformationen: Details über die spezifischen Geschäftsmodelle und -prozesse bei Anthropic.

**Verpasste oder falsch gehandelte Bewegungen:**
- JPM: Fehlende Information über Innovations- und Growth-Chancen im AI-Bereich.
- NVDA: Unsicherheit wegen angekündigter Schwierigkeiten im kommenden Jahr.
- ANT: Fehlende Information über die genauen Auswirkungen der strukturellen Änderungen.

## IPO-Analyse ANT

Seit Börsengang 2026-11-19 (22 Handelstage): Kurs 142.94 USD, Ausgabepreis 83.0 USD (+72.2 %).
Schwankung (annualisiert) 100 %, durchschnittliche Tagesspanne (ATR) 11.75 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 139.23 |
| 10-Tage-Schnitt | 129.24 |
| Anker (VWAP seit IPO) | 110.30 |
| Kaufzone | 129.24–139.23 |
| Stop-Abstand (2 x ATR) | 23.51 |

**Entscheidung jetzt:** abwarten – Terminfenster: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung) am 2026-12-21, keine neuen Käufe

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +20.1 | +16.0 | 1 | 11.3 | +16.0 |
| sma_cross(8, 35) | +18.9 | +16.0 | 1 | 11.3 | +16.0 |
| rsi_reversion(2, 10, 60) | +1.5 | +0.0 | 0 | 0.0 | +16.0 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +16.0 |
| breakout(20, 10) | +9.4 | +16.0 | 1 | 11.3 | +16.0 |
| breakout(35, 14) | +11.9 | +16.0 | 1 | 11.3 | +16.0 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.


## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.1 %, Rohöl Brent (BZ=F) +4.0 %, Weizen (ZW=F) +5.9 %, Gold (GC=F) -1.2 %, Erdgas (NG=F) -10.8 %, Volatilitätsindex VIX (^VIX) -28.0 %, US-Zinsen 10 Jahre (^TNX) +3.0 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| GOOGL | positiv | Die positiven Schlagzeilen um OpenAI und die hohen Kurssteigerungen von 5% in fünf Tagen deuten auf eine optimistische Sichtweise hin. Neben den positiven Makroindikatoren wie der Verfall des VIX, die eine niedrige Volatilität signalisiert, und der Stärkung des US-Dollars, wirkt sich auch der positive Makro-Background positiv auf die Aktie aus. | GOOGL, AMZN, FB, NFLX, META, CL=F, Cloud-Dienste, E-Commerce, Social Media, Filminhalte |
| ANT | neutral | Die aktuelle Situation ist mixed. Anthropic profitiert kurzfristig von steigenden Rohstoffpreisen und einem stärkeren US-Dollar, was negativ für den Aktien-Kurs wirkt. Allerdings dehnen sich positive Trends im AI-Bereich aus, was kurzfristig positive Impulse verspricht. Die zukünftigen Risiken sind jedoch hoch, da die Abhängigkeit von technologischen Lizenzen und die wachsende Konkurrenz zu Unsicherheiten führen können. | ANTG, AMD, NVDA, CL=F, OIH, 半導体行业, 全球贸易关系, 半导体短缺, 能源价格波动 |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und den erkannten M Mustern, können wir spezifische Parametervarianten vorschlagen, um die Leistung zu verbessern. Es ist wichtig, zusätzliche Informationen wie Makrodaten, Sektortrends und spezifische Firmen- und Branchen-News in Betracht zu ziehen.

- rsi_reversion(2, 30, 75): Kürzere Perioden könnten Reversals früher erkennen und Verluste reduzieren.
- sma_cross(20, 200): Langfristiger SMA kann die Stabilität der Strategie erhöhen.
- trend_rsi(5, 30, 60, 75): Erhöhung der Tagesperiode könnte langfristige Tendenz besser erkennen.
- rsi_reversion(14, 30, 65): Verlängerte Perioden könnten Reversals in schwierigeren Marktbedingungen besser erkennen.
- trend_rsi(5, 20, 70, 100): Kürzere Perioden könnten schneller auf Kursbewegungen reagieren.
- rsi_reversion(3, 20, 70): Kürzere Perioden könnten Reversals in schwierigeren Marktbedingungen besser erkennen.
- sma_cross(10, 150): Kürzere Periode für schnelles SMA könnte schneller auf Kursbewegungen reagieren.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
