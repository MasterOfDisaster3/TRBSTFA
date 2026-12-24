# IPO-Analyse ANT

Seit Börsengang 2026-11-19 (24 Handelstage): Kurs 152.91 USD, Ausgabepreis 83.0 USD (+84.2 %).
Schwankung (annualisiert) 101 %, durchschnittliche Tagesspanne (ATR) 12.38 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 146.37 |
| 10-Tage-Schnitt | 135.35 |
| Anker (VWAP seit IPO) | 112.95 |
| Kaufzone | 135.35–146.37 |
| Stop-Abstand (2 x ATR) | 24.75 |

**Entscheidung jetzt:** abwarten – Terminfenster: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung) am 2026-12-21, keine neuen Käufe

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +26.9 | +2.5 | 3 | 12.2 | +14.2 |
| sma_cross(8, 35) | +25.7 | +13.1 | 3 | 12.2 | +14.2 |
| rsi_reversion(2, 10, 60) | +1.5 | +10.9 | 2 | 0.1 | +14.2 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +14.2 |
| breakout(20, 10) | +15.7 | +1.8 | 3 | 12.2 | +14.2 |
| breakout(35, 14) | +18.3 | +1.9 | 2 | 12.2 | +14.2 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.
