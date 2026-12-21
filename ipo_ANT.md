# IPO-Analyse ANT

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
