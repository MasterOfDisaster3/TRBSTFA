# IPO-Analyse ANT

Seit Börsengang 2026-11-19 (21 Handelstage): Kurs 155.07 USD, Ausgabepreis 83.0 USD (+86.8 %).
Schwankung (annualisiert) 96 %, durchschnittliche Tagesspanne (ATR) 11.28 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 135.28 |
| 10-Tage-Schnitt | 126.52 |
| Anker (VWAP seit IPO) | 109.45 |
| Kaufzone | 126.52–135.28 |
| Stop-Abstand (2 x ATR) | 22.56 |

**Entscheidung jetzt:** abwarten – Kurs 155.07 außerhalb der Kaufzone 126.52–135.28, kein Ausbruch

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +20.7 | +20.1 | 1 | 4.5 | +20.1 |
| sma_cross(8, 35) | +19.5 | +20.1 | 1 | 4.5 | +20.1 |
| rsi_reversion(2, 10, 60) | +1.5 | +0.0 | 0 | 0.0 | +20.1 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +20.1 |
| breakout(20, 10) | +10.0 | +20.1 | 1 | 4.5 | +20.1 |
| breakout(35, 14) | +12.4 | +20.1 | 1 | 4.5 | +20.1 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.
