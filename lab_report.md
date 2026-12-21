# Laborbericht 2026-12-21 18:00 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMZN | aufwaerts | behalten | rsi_reversion(4, 25, 70) | 22.0 | -18.9 | 1.16 / -0.54 | 2/3 im Plus (–, +11.7, +1.1, -4.8) | Bestehende Strategie bleibt besser |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Informationen aus Nachrichten sind irrelevant, wenn sie nicht direkt auf die betrachteten Aktien einwirken.
- Geopolitische Risiken und Wettbewerbsbedingungen sollten regulär überwacht werden, um gezielte Handlungen zu ergreifen.
- Eine pausierende oder prüfende Handlung bei NVDA und AMZN sollte eine spezifische Begründung enthalten, um die Strategie klar zu gestalten.
- Kurzfristige Kursbewegungen, die auf Panik oder Marktstimmung basieren, sollten nicht als Indikatoren für langfristige Trends wahrgenommen werden.

**Fehlende Informationen:**
- Quartalszahlen für Unternehmen wie NVDA und AMZN
- Makrodaten, insbesondere in Bezug auf Inflation und Zinssatzentwicklung

**Verpasste oder falsch gehandelte Bewegungen:**
- AAPL: Keine direkten Nachrichten, obwohl AI-Technologien im Markt eine wichtige Rolle spielen.
- NVDA: Schlagzeilen über privaten Kommentare haben keinen direkten Einfluss.
- AMZN: Neues Geschäftsmodell mit Zipline sollte geprüft werden.
- GOOGL: Strategische Entwicklungen durch Musk und Zipline könnten relevante Marktreaktionen auslösen.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.8 %, Rohöl Brent (BZ=F) +3.9 %, Weizen (ZW=F) +5.9 %, Gold (GC=F) -1.3 %, Erdgas (NG=F) -11.0 %, Volatilitätsindex VIX (^VIX) -29.1 %, US-Zinsen 10 Jahre (^TNX) +3.2 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AMZN | neutral | Die Kursentwicklung ist stabil, aber es gibt weder positive noch negative Trends, die die Aktie deutlich beeinflussen. Makroökonomische Indikatoren wie die Kursentwicklung der Aktie selbst und die Schlagzeilen deuten auf Stabilität hin, während geopolitische und makroökonomische Faktoren variieren und kein klarer Trend aufweisen. | EBAY, GOOGL, CL=F, OIL, Chip-Mangel, Logistikprobleme, E-Commerce, Ölpreisfluktuationen |

## Ideen des Sprachmodells

Die strategischen Bausteine haben ihre Stärken und Schwächen. Schwache Punkte sind vor allem die Ignorierung von Markttrends und marktrelevanten Ereignissen, die nicht in den Bausteinen implizit berücksichtigt sind. Wir schlagen neue Parametervarianten vor, die diese Faktoren berücksichtigen und die Nullhypothese klar definieren.

- trend_rsi(2, 25, 65, 100): Kontrolle des Trends über einen längeren Zeitraum und eine höhere Belastungsfähigkeit
- rsi_reversion(4, 15, 60): Kurze RSI-Periode, um schnelle Reaktionen auf kürzere Kursbewegungen zu erhaschen
- sma_cross(8, 150): Kurze Schnell-SMA, um schneller Trends zu identifizieren
- trend_rsi(3, 20, 70, 100): Mittlere RSI-Periode, um ein ausgeglichenes Verhältnis zwischen kurz- und langfristigen Trends zu erzielen
- rsi_reversion(3, 20, 65): Verwendung des RSI-Indikators, um schnell auf Kursbewegungen zu reagieren
- sma_cross(5, 200): Lange Langsame-SMA, um langfristige Trends zu berücksichtigen

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
