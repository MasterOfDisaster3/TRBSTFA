# Laborbericht 2026-12-22 04:05 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-22: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Keine Gewinne trotz Null Gebühren deuten darauf hin, dass der Bot möglicherweise keine effektiven Handlungen durchgeführt hat oder die verfügbaren Daten nicht ausreichend profitabel waren.
- Ohne genaue informationen über Handelsergebnisse kann keine tiefere Analyse durchgeführt werden, aber eine stärkere Reaktion auf Kursbewegungen sollte das Ziel sein.

**Verpasste oder falsch gehandelte Bewegungen:**
- {'Aktie': 'Unbekannt', 'Ursache': 'Es fehlen Daten, um die Ursache für verpasste Kursbewegungen zu identifizieren.'}

## IPO-Analyse ANT

Seit Börsengang 2026-11-19 (22 Handelstage): Kurs 148.50 USD, Ausgabepreis 83.0 USD (+78.9 %).
Schwankung (annualisiert) 96 %, durchschnittliche Tagesspanne (ATR) 11.75 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 140.34 |
| 10-Tage-Schnitt | 129.80 |
| Anker (VWAP seit IPO) | 111.04 |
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

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +6.9 %, Rohöl Brent (BZ=F) +6.1 %, Weizen (ZW=F) -0.9 %, Gold (GC=F) -3.0 %, Erdgas (NG=F) -8.3 %, Volatilitätsindex VIX (^VIX) -30.9 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.5 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| ANT | neutral | Die Aktie ANT hat im letzten Tag stark zugelegt, obwohl der Makro-Umfeld noch instabil ist, insbesondere durch Ölpreise. Die Schlagzeilen deuten sowohl auf positive als auch auf negative Entwicklungen. | ANTG, VRSK, PANW, CL=F, OIL, 5G-Technologie, VR/AR-Markt, Netzwerke und Sicherheit, Ölpreise |

## Ideen des Sprachmodells

Die vorhandenen Strategien haben gemischte Ergebnisse, insbesondere bei den seltenen Trade-Chancen und der fehlenden Nutzung von Makrodaten. Wir können neue Strategien vorschlagen, die die Sensitivität und die Reaktion auf wichtige Ereignisse erhöhen.

- rsi_reversion(2, 20, 70): Erhöht die Sensitivität und Reaktion auf Kursbewegungen bei wichtigen Ereignissen.
- trend_rsi(2, 10, 80, 100): Verbessert die Reaktion auf langfristige Trends, insbesondere bei wichtigen Unternehmensereignissen.
- sma_cross(12, 160): Bessert die Handelsentscheidungen durch das Berücksichtigen von langfristigen Trends.
- rsi_reversion(3, 20, 75): Verbessert die Reaktion auf kurze Kursbewegungen und wichtige Ereignisse.
- trend_rsi(4, 15, 65, 100): Verbessert die Handelsentscheidungen durch das Berücksichtigen von Kursbewegungen und wichtigen Ereignissen.
- sma_cross(10, 200): Optimiert die Handelsentscheidungen durch das Berücksichtigen von langfristigen Trends.
- rsi_reversion(2, 15, 65): Verbessert die Reaktion auf kurze Kursbewegungen und wichtige Ereignisse.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
