# IPO-Analyse ANT

Seit Börsengang 2026-11-19 (26 Handelstage): Kurs 154.16 USD, Ausgabepreis 83.0 USD (+85.7 %).
Schwankung (annualisiert) 98 %, durchschnittliche Tagesspanne (ATR) 11.32 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 161.87 |
| 5-Tage-Schnitt | 150.09 |
| 10-Tage-Schnitt | 142.69 |
| Anker (VWAP seit IPO) | 114.47 |
| Kaufzone | 142.69–150.09 |
| Stop-Abstand (2 x ATR) | 22.64 |

**Entscheidung jetzt:** abwarten – Kurs 154.16 außerhalb der Kaufzone 142.69–150.09, kein Ausbruch

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +31.5 | +0.6 | 3 | 12.2 | +12.1 |
| sma_cross(8, 35) | +30.2 | +10.9 | 3 | 12.2 | +12.1 |
| rsi_reversion(2, 10, 60) | +1.5 | +10.8 | 3 | 0.2 | +12.1 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +12.1 |
| breakout(20, 10) | +19.9 | -4.2 | 4 | 15.1 | +12.1 |
| breakout(35, 14) | +22.6 | -4.7 | 3 | 15.6 | +12.1 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.
