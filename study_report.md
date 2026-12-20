# Backtest-Studie 2026-12-20

33 Werte, 63 Strategie-Kandidaten, 4 Marktlagen, Training 70 % / Test 30 % der Historie, netto nach Gebühren, Spread und Slippage.

## 1. Strategiefamilien je Marktlage (Testzeitraum)

Anteil = wie oft die Familie netto im Plus war; Vorsprung = Sharpe der Strategie minus Kaufen-und-Halten.

| Familie | Marktlage | Fälle | Anteil im Plus | Median Testrendite % | Median Sharpe-Vorsprung | Ø Trades |
| --- | --- | --- | --- | --- | --- | --- |
| sma_cross | abwaerts | 330 | 30 % | +0.00 | +0.00 | 4.2 |
| rsi_reversion | abwaerts | 355 | 42 % | +0.00 | +0.00 | 8.9 |
| trend_rsi | abwaerts | 185 | 20 % | +0.00 | +0.00 | 2.2 |
| breakout | abwaerts | 107 | 16 % | +0.00 | -0.24 | 2.8 |
| rsi_reversion | aufwaerts | 388 | 45 % | +0.00 | +0.11 | 18.1 |
| trend_rsi | aufwaerts | 682 | 44 % | +0.00 | +0.02 | 18.3 |
| sma_cross | aufwaerts | 462 | 44 % | -1.35 | +0.00 | 9.1 |
| breakout | aufwaerts | 223 | 46 % | +0.00 | +0.00 | 7.5 |
| rsi_reversion | seitwaerts | 404 | 47 % | +0.00 | +0.04 | 8.8 |
| trend_rsi | seitwaerts | 425 | 24 % | +0.00 | +0.00 | 2.8 |
| breakout | seitwaerts | 190 | 18 % | +0.00 | -0.06 | 3.7 |
| sma_cross | seitwaerts | 447 | 30 % | -1.11 | -0.11 | 7.6 |
| sma_cross | volatil | 353 | 29 % | +0.00 | +0.00 | 3.1 |
| rsi_reversion | volatil | 331 | 36 % | +0.00 | +0.00 | 3.9 |
| breakout | volatil | 118 | 23 % | +0.00 | +0.00 | 2.3 |
| trend_rsi | volatil | 264 | 25 % | +0.00 | +0.00 | 2.3 |

## 2. Overfitting: Hält der Trainingssieger im Test?

| Marktlage | Trainingssieger bestehen Test | Rangkorrelation Training→Test (Median) |
| --- | --- | --- |
| aufwaerts | 8 von 33 (24 %) | -0.12 |
| abwaerts | 7 von 30 (23 %) | +0.09 |
| seitwaerts | 9 von 33 (27 %) | +0.08 |
| volatil | 9 von 32 (28 %) | +0.02 |

Rangkorrelation nahe 0 heißt: Training sagt wenig über den Test aus. Dann ist die Auswahl eher Zufall.

## 3. Kosten

Gebühren, Spread und Slippage kosten die Trainingssieger im Testzeitraum im Median 0.26 Prozentpunkte Rendite (Durchschnitt 0.65).

## 4. Ohne Marktlagen-Filter: Familie gegen Kaufen-und-Halten (Testzeitraum)

| Familie | Fälle | Anteil besser als K&H | Median Differenz %-Punkte |
| --- | --- | --- | --- |
| rsi_reversion | 594 | 46 % | -2.15 |
| sma_cross | 462 | 34 % | -4.18 |
| trend_rsi | 792 | 39 % | -5.80 |
| breakout | 231 | 36 % | -5.95 |

## 5. Robusteste Parameter-Sätze (über alle Aktien und Marktlagen)

| Strategie | Fälle | schlägt K&H im Test |
| --- | --- | --- |
| rsi_reversion(5, 30, 50) | 119 | 34 % |
| rsi_reversion(5, 20, 50) | 103 | 34 % |
| trend_rsi(2, 10, 50, 200) | 62 | 34 % |
| rsi_reversion(2, 10, 70) | 122 | 34 % |
| trend_rsi(5, 20, 50, 200) | 40 | 32 % |
| trend_rsi(2, 10, 70, 200) | 65 | 32 % |
| rsi_reversion(2, 20, 70) | 128 | 32 % |
| trend_rsi(2, 20, 70, 200) | 80 | 30 % |
| rsi_reversion(14, 30, 50) | 68 | 29 % |
| rsi_reversion(2, 10, 50) | 121 | 28 % |
| trend_rsi(5, 30, 50, 200) | 59 | 27 % |
| rsi_reversion(5, 10, 70) | 45 | 27 % |
| trend_rsi(5, 20, 50, 100) | 47 | 26 % |
| rsi_reversion(5, 20, 70) | 110 | 25 % |
| trend_rsi(2, 10, 70, 100) | 83 | 25 % |
