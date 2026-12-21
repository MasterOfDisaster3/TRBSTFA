# IPO-Analyse ANT

Seit Börsengang 2026-11-19 (22 Handelstage): Kurs 140.15 USD, Ausgabepreis 83.0 USD (+68.9 %).
Schwankung (annualisiert) 103 %, durchschnittliche Tagesspanne (ATR) 11.75 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 138.67 |
| 10-Tage-Schnitt | 128.97 |
| Anker (VWAP seit IPO) | 110.20 |
| Kaufzone | 128.97–138.67 |
| Stop-Abstand (2 x ATR) | 23.51 |

**Entscheidung jetzt:** abwarten – Terminfenster: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung) am 2026-12-21, keine neuen Käufe

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +20.1 | +13.6 | 1 | 11.3 | +13.6 |
| sma_cross(8, 35) | +18.9 | +13.6 | 1 | 11.3 | +13.6 |
| rsi_reversion(2, 10, 60) | +1.5 | +0.0 | 0 | 0.0 | +13.6 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +13.6 |
| breakout(20, 10) | +9.4 | +13.6 | 1 | 11.3 | +13.6 |
| breakout(35, 14) | +11.9 | +13.6 | 1 | 11.3 | +13.6 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.
