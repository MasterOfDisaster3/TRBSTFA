# IPO-Analyse ANT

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
