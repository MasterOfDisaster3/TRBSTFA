# IPO-Analyse ANT

Seit Börsengang 2026-11-19 (23 Handelstage): Kurs 137.85 USD, Ausgabepreis 83.0 USD (+66.1 %).
Schwankung (annualisiert) 99 %, durchschnittliche Tagesspanne (ATR) 12.11 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 142.06 |
| 10-Tage-Schnitt | 131.91 |
| Anker (VWAP seit IPO) | 111.84 |
| Kaufzone | 131.91–142.06 |
| Stop-Abstand (2 x ATR) | 24.21 |

**Entscheidung jetzt:** abwarten – Terminfenster: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung) am 2026-12-21, keine neuen Käufe

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +22.3 | +3.6 | 2 | 12.3 | +4.8 |
| sma_cross(8, 35) | +21.2 | +4.8 | 1 | 12.3 | +4.8 |
| rsi_reversion(2, 10, 60) | +1.5 | +0.8 | 2 | 0.1 | +4.8 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +4.8 |
| breakout(20, 10) | +11.5 | +3.6 | 2 | 12.3 | +4.8 |
| breakout(35, 14) | +14.0 | +3.6 | 2 | 12.3 | +4.8 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.
