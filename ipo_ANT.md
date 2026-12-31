# IPO-Analyse ANT

Seit Börsengang 2026-11-19 (29 Handelstage): Kurs 144.70 USD, Ausgabepreis 83.0 USD (+74.3 %).
Schwankung (annualisiert) 96 %, durchschnittliche Tagesspanne (ATR) 11.52 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 161.87 |
| 5-Tage-Schnitt | 151.92 |
| 10-Tage-Schnitt | 149.15 |
| Anker (VWAP seit IPO) | 116.45 |
| Kaufzone | 149.15–151.92 |
| Stop-Abstand (2 x ATR) | 23.05 |

**Entscheidung jetzt:** abwarten – Kurs 144.70 außerhalb der Kaufzone 149.15–151.92, kein Ausbruch

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +38.1 | -9.2 | 4 | 9.2 | -2.5 |
| sma_cross(8, 35) | +36.8 | +2.3 | 4 | 8.3 | -2.5 |
| rsi_reversion(2, 10, 60) | +1.5 | +11.9 | 8 | 2.2 | -2.5 |
| rsi_reversion(5, 25, 70) | +4.9 | -3.9 | 1 | 7.1 | -2.5 |
| breakout(20, 10) | +25.9 | -9.5 | 4 | 11.3 | -2.5 |
| breakout(35, 14) | +28.7 | -13.8 | 4 | 13.8 | -2.5 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.
