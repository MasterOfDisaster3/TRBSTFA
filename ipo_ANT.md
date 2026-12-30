# IPO-Analyse ANT

Seit Börsengang 2026-11-19 (28 Handelstage): Kurs 153.37 USD, Ausgabepreis 83.0 USD (+84.8 %).
Schwankung (annualisiert) 95 %, durchschnittliche Tagesspanne (ATR) 11.37 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 161.87 |
| 5-Tage-Schnitt | 153.57 |
| 10-Tage-Schnitt | 147.82 |
| Anker (VWAP seit IPO) | 115.85 |
| Kaufzone | 147.82–153.57 |
| Stop-Abstand (2 x ATR) | 22.73 |

**Entscheidung jetzt:** kaufen – Rücksetzer in die Kaufzone 147.82–153.57 bei intaktem IPO-Trend (Anker 115.85)

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +32.5 | -6.5 | 4 | 9.1 | +6.3 |
| sma_cross(8, 35) | +31.2 | +5.4 | 4 | 8.2 | +6.3 |
| rsi_reversion(2, 10, 60) | +1.5 | +11.3 | 6 | 1.5 | +6.3 |
| rsi_reversion(5, 25, 70) | +4.9 | +1.8 | 1 | 0.8 | +6.3 |
| breakout(20, 10) | +20.8 | -6.8 | 4 | 11.2 | +6.3 |
| breakout(35, 14) | +23.5 | -11.2 | 4 | 13.7 | +6.3 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.
