# Paper-Trading 2026-12-31 (Spielgeld, keine echten Orders)

Depot eröffnet am 2026-12-20.

| Kennzahl | USD | EUR |
| --- | --- | --- |
| Startkapital | 10,000.00 | 9,485.00 |
| Marktwert Portfolio | 2,172.00 | 2,060.14 |
| Liquidität (Cash) | 7,838.01 | 7,434.35 |
| **Depotwert gesamt** | **10,010.01** | **9,494.49** |
| **Performance seit Start** | **+10.01 (+0.10 %)** | |
| Vergleich S&P 500 (SPY) seit Start | -0.55 % | |

EUR umgerechnet zum aktuellen Kurs 1 USD = 0.9485 EUR.

- AAPL (aufwaerts): hold – Kein Signal
- MSFT (aufwaerts): hold – Kein Signal
- NVDA (abwaerts): hold – Kein Signal
- AMZN (aufwaerts): hold – Kein Signal
- GOOGL (abwaerts): hold – Kein Signal
- META (aufwaerts): hold – Kein Signal
- JPM (seitwaerts): hold – Kein Signal
- XOM (aufwaerts): hold – Kein Signal
- KO (aufwaerts): hold – Kein Signal
- SPY (seitwaerts): hold – Kein Signal; 1 neue Meldung(en), Sprachmodell: unveraendert (Keine eindeutig kursrelevanten Nachrichten für SPY.)
- **SH** (seitwaerts): executed – seitwaerts: regel({"einstieg": {"alle": [{"links": {"groesse": "rsi", "n": 2}, "vergleich": "kreuzt_ueber", "rechts": 50}]}, "ausstieg": {"links": {"groesse": "rsi", "n": 2}, "vergleich": "<", "rechts": 45}})
- PSQ (seitwaerts): hold – Kein Signal
- ANT (ipo): hold – IPO: abwarten – Kurs 143.97 außerhalb der Kaufzone 149.07–151.78, kein Ausbruch
- TSLA (seitwaerts): hold – Kein Signal; 1 neue Meldung(en), Sprachmodell: unveraendert (Keine direkten Firmenereignisse, nur allgemeine Marktsicht.)
- PLTR (aufwaerts): hold – Kein Signal
- COIN (abwaerts): hold – Kein Signal
- AMD (aufwaerts): hold – Kein Signal
- SMCI (abwaerts): hold – Kein Signal

## Portfolio (gehaltene Wertpapiere)

| Wertpapier | Stück | Einstandskurs USD | Aktueller Kurs USD | Marktwert USD | Unrealisierter G/V % |
| --- | --- | --- | --- | --- | --- |
| ANT | 4 | 150.42 | 143.97 | 575.88 | -4.28 |
| SH | 47 | 33.98 | 33.96 | 1,596.12 | -0.05 |

## Offene Orders (erteilt, noch nicht ausgeführt)

| Wertpapier | Ordertyp | Stück | Auslösekurs |
| --- | --- | --- | --- |
| ANT | Trailing-Stop-Order (Verkauf), 15 % unter Höchstkurs 154.88 | 4 | bei 131.50 USD oder tiefer |
| ANT | Take-Profit-Order (Limit-Verkauf) | 4 | bei 195.73 USD oder höher |
| SH | Stop-Loss-Order (Verkauf) | 47 | bei 32.96 USD oder tiefer |
| SH | Take-Profit-Order (Limit-Verkauf) | 47 | bei 36.10 USD oder höher |

## Transaktionen (Trades: ausgeführte Käufe und Verkäufe)

Bisher 12 Transaktionen: 7 Käufe, 5 Verkäufe.

| Datum | Wertpapier | Art | Stück | Ausführungskurs USD | Kurswert USD | Gebühr USD | Grund |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-31 | SH | Kauf | 47 | 33.98 | 1,596.92 | 0.35 | Marktlage: Seitwärtsphase (kein klarer Trend). Kaufsignal: Eigene Regel: RSI 2 kreuzt nach oben durch 50. Verkaufsbedingung: RSI 2 liegt unter 45. |
| 2026-12-29 | ANT | Kauf | 4 | 150.42 | 601.66 | 0.35 | IPO-Regel: Rücksetzer in die Kaufzone 145.40–150.46 bei intaktem IPO-Trend (Anker 115.21) |
| 2026-12-24 | JPM | Verkauf | 3 | 310.63 | 931.90 | 0.35 | Marktlage: Seitwärtsphase (kein klarer Trend). Verkaufssignal: RSI steigt über 70 (Erholung abgeschlossen). |
| 2026-12-23 | KO | Verkauf | 10 | 93.52 | 935.23 | 0.35 | Marktlage: Aufwärtstrend (Kurs über dem steigenden 200-Tage-Durchschnitt). Verkaufssignal: RSI steigt über 50 oder Kurs fällt unter diesen Durchschnitt. |
| 2026-12-22 | PSQ | Verkauf | 37 | 27.18 | 1,005.52 | 0.35 | seitwaerts: keine Strategie für diese Marktlage |
| 2026-12-22 | SH | Verkauf | 29 | 34.01 | 986.23 | 0.35 | seitwaerts: keine Strategie für diese Marktlage |
| 2026-12-21 | AAPL | Verkauf | 2 | 341.84 | 683.68 | 0.35 | Marktlage: Aufwärtstrend (Kurs über dem steigenden 200-Tage-Durchschnitt). Verkaufssignal: RSI steigt über 50 oder Kurs fällt unter diesen Durchschnitt. |
| 2026-12-18 | PSQ | Kauf | 37 | 26.80 | 991.73 | 0.35 | Marktlage: Volatile Phase (Schwankung deutlich über dem Jahresmittel). Kaufsignal: Rücksetzer im Trend: RSI über 2 Tage unter 20 und Kurs über dem Durchschnitt der letzten 100 Tage. Verkaufsbedingung: RSI steigt über 50 oder Kurs fällt unter diesen Durchschnitt. |
| 2026-12-18 | SH | Kauf | 29 | 34.03 | 986.78 | 0.35 | Marktlage: Volatile Phase (Schwankung deutlich über dem Jahresmittel). Kaufsignal: Rücksetzer im Trend: RSI über 2 Tage unter 20 und Kurs über dem Durchschnitt der letzten 100 Tage. Verkaufsbedingung: RSI steigt über 50 oder Kurs fällt unter diesen Durchschnitt. |
| 2026-12-18 | KO | Kauf | 10 | 93.43 | 934.27 | 0.35 | Marktlage: Aufwärtstrend (Kurs über dem steigenden 200-Tage-Durchschnitt). Kaufsignal: Rücksetzer im Trend: RSI über 4 Tage unter 30 und Kurs über dem Durchschnitt der letzten 100 Tage. Verkaufsbedingung: RSI steigt über 50 oder Kurs fällt unter diesen Durchschnitt. |
| 2026-12-18 | JPM | Kauf | 3 | 304.38 | 913.15 | 0.35 | Marktlage: Seitwärtsphase (kein klarer Trend). Kaufsignal: Kurzer Rücksetzer: RSI über 5 Tage fällt unter 10 (überverkauft). Verkaufsbedingung: RSI steigt über 70 (Erholung abgeschlossen). |
| 2026-12-18 | AAPL | Kauf | 2 | 337.93 | 675.86 | 0.35 | Marktlage: Aufwärtstrend (Kurs über dem steigenden 200-Tage-Durchschnitt). Kaufsignal: Kurzer Rücksetzer: RSI über 5 Tage fällt unter 20 (überverkauft). Verkaufsbedingung: RSI steigt über 70 (Erholung abgeschlossen). |

Geschlossene Positionen mit realisiertem G/V: 5
