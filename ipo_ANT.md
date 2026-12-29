# IPO-Analyse ANT

Seit Börsengang 2026-11-19 (27 Handelstage): Kurs 150.34 USD, Ausgabepreis 83.0 USD (+81.1 %).
Schwankung (annualisiert) 97 %, durchschnittliche Tagesspanne (ATR) 11.35 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 161.87 |
| 5-Tage-Schnitt | 150.46 |
| 10-Tage-Schnitt | 145.40 |
| Anker (VWAP seit IPO) | 115.21 |
| Kaufzone | 145.40–150.46 |
| Stop-Abstand (2 x ATR) | 22.70 |

**Entscheidung jetzt:** kaufen – Rücksetzer in die Kaufzone 145.40–150.46 bei intaktem IPO-Trend (Anker 115.21)

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +37.2 | -8.0 | 4 | 13.1 | +2.6 |
| sma_cross(8, 35) | +35.8 | +1.5 | 3 | 12.3 | +2.6 |
| rsi_reversion(2, 10, 60) | +1.5 | +11.5 | 5 | 1.4 | +2.6 |
| rsi_reversion(5, 25, 70) | +4.9 | -0.2 | 1 | 0.2 | +2.6 |
| breakout(20, 10) | +25.0 | -8.3 | 4 | 15.1 | +2.6 |
| breakout(35, 14) | +27.9 | -12.7 | 4 | 17.5 | +2.6 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.
