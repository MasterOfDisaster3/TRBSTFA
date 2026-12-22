# Paper-Trading 2026-12-22 (Spielgeld, keine echten Orders)

Depot eröffnet am 2026-12-20.

| Kennzahl | USD | EUR |
| --- | --- | --- |
| Startkapital | 10,000.00 | 9,342.00 |
| Marktwert Portfolio | 1,851.75 | 1,729.91 |
| Liquidität (Cash) | 8,170.85 | 7,633.21 |
| **Depotwert gesamt** | **10,022.60** | **9,363.12** |
| **Performance seit Start** | **+22.60 (+0.23 %)** | |
| Vergleich S&P 500 (SPY) seit Start | +0.02 % | |

EUR umgerechnet zum aktuellen Kurs 1 USD = 0.9342 EUR.

- AAPL (aufwaerts): hold – Kurs 342.73
- MSFT (aufwaerts): hold – Kurs 459.28; 1 neue Meldung(en), Sprachmodell: unveraendert (Die Schlagzeile deutet lediglich darauf hin, dass Microsoft eine wichtige Rolle in den Investitionen spielt, was jedoch keine direkten Kursbewegungen oder strategischen Änderungen bedeuten könnte. Die aktuelle Lage bildet einen neutralen Hintergrund, und die Strategie rechnet auf Tageskerzen. Keine )
- NVDA (volatil): hold – Kurs 135.67; 1 neue Meldung(en), Sprachmodell: unveraendert (Die Schlagzeile bezieht sich auf Anthropic und zeigt keine direkten Auswirkungen auf NVDA. Die strategische Position des Aktien-Trading-Bots ist auf Tageskerzen ausgerichtet, und die nächste Kerze ist noch nicht abgeschlossen. Die Geopolitik und die allgemeine Marktunsicherheit sind bereits im Lageb)
- AMZN (aufwaerts): hold – Kurs 271.17
- GOOGL (abwaerts): hold – Kurs 289.21
- META (aufwaerts): hold – Kurs 731.50
- JPM (seitwaerts): hold – Kurs 307.07; 1 neue Meldung(en), Sprachmodell: neu_pruefen ()
- XOM (aufwaerts): hold – Kurs 159.14
- KO (aufwaerts): hold – Kurs 93.06
- SPY (seitwaerts): hold – Kurs 727.55
- SH (seitwaerts): hold – Kurs 34.01
- PSQ (seitwaerts): hold – Kurs 27.17
- ANT (ipo): hold – IPO: abwarten – Terminfenster: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung) am 2026-12-21, keine neuen Käufe

## Portfolio (gehaltene Wertpapiere)

| Wertpapier | Stück | Einstandskurs USD | Aktueller Kurs USD | Marktwert USD | Unrealisierter G/V % |
| --- | --- | --- | --- | --- | --- |
| JPM | 3 | 304.38 | 307.07 | 921.20 | +0.88 |
| KO | 10 | 93.43 | 93.06 | 930.55 | -0.40 |

## Offene Orders (erteilt, noch nicht ausgeführt)

| Wertpapier | Ordertyp | Stück | Auslösekurs |
| --- | --- | --- | --- |
| JPM | Trailing-Stop-Order (Verkauf), 8 % unter Höchstkurs 307.23 | 3 | bei 282.65 USD oder tiefer |
| JPM | Take-Profit-Order (Limit-Verkauf) | 3 | bei 395.50 USD oder höher |
| KO | Trailing-Stop-Order (Verkauf), 8 % unter Höchstkurs 94.19 | 10 | bei 86.66 USD oder tiefer |
| KO | Take-Profit-Order (Limit-Verkauf) | 10 | bei 121.39 USD oder höher |

## Transaktionen (Trades: ausgeführte Käufe und Verkäufe)

Bisher 8 Transaktionen: 5 Käufe, 3 Verkäufe.

| Datum | Wertpapier | Art | Stück | Ausführungskurs USD | Kurswert USD | Gebühr USD | Grund |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22 | PSQ | Verkauf | 37 | 27.18 | 1,005.52 | 0.35 | seitwaerts: keine Strategie für diese Marktlage |
| 2026-12-22 | SH | Verkauf | 29 | 34.01 | 986.23 | 0.35 | seitwaerts: keine Strategie für diese Marktlage |
| 2026-12-21 | AAPL | Verkauf | 2 | 341.84 | 683.68 | 0.35 | Marktlage: Aufwärtstrend (Kurs über dem steigenden 200-Tage-Durchschnitt). Verkaufssignal: RSI steigt über 50 oder Kurs fällt unter diesen Durchschnitt. |
| 2026-12-18 | PSQ | Kauf | 37 | 26.80 | 991.73 | 0.35 | Marktlage: Volatile Phase (Schwankung deutlich über dem Jahresmittel). Kaufsignal: Rücksetzer im Trend: RSI über 2 Tage unter 20 und Kurs über dem Durchschnitt der letzten 100 Tage. Verkaufsbedingung: RSI steigt über 50 oder Kurs fällt unter diesen Durchschnitt. |
| 2026-12-18 | SH | Kauf | 29 | 34.03 | 986.78 | 0.35 | Marktlage: Volatile Phase (Schwankung deutlich über dem Jahresmittel). Kaufsignal: Rücksetzer im Trend: RSI über 2 Tage unter 20 und Kurs über dem Durchschnitt der letzten 100 Tage. Verkaufsbedingung: RSI steigt über 50 oder Kurs fällt unter diesen Durchschnitt. |
| 2026-12-18 | KO | Kauf | 10 | 93.43 | 934.27 | 0.35 | Marktlage: Aufwärtstrend (Kurs über dem steigenden 200-Tage-Durchschnitt). Kaufsignal: Rücksetzer im Trend: RSI über 4 Tage unter 30 und Kurs über dem Durchschnitt der letzten 100 Tage. Verkaufsbedingung: RSI steigt über 50 oder Kurs fällt unter diesen Durchschnitt. |
| 2026-12-18 | JPM | Kauf | 3 | 304.38 | 913.15 | 0.35 | Marktlage: Seitwärtsphase (kein klarer Trend). Kaufsignal: Kurzer Rücksetzer: RSI über 5 Tage fällt unter 10 (überverkauft). Verkaufsbedingung: RSI steigt über 70 (Erholung abgeschlossen). |
| 2026-12-18 | AAPL | Kauf | 2 | 337.93 | 675.86 | 0.35 | Marktlage: Aufwärtstrend (Kurs über dem steigenden 200-Tage-Durchschnitt). Kaufsignal: Kurzer Rücksetzer: RSI über 5 Tage fällt unter 20 (überverkauft). Verkaufsbedingung: RSI steigt über 70 (Erholung abgeschlossen). |

Geschlossene Positionen mit realisiertem G/V: 3
