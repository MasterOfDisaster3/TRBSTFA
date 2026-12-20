# Timeframe-Studie

Frage: Auf welchem Zeitraster und wie oft soll der Bot entscheiden, damit nach Gebühren am meisten bleibt?
Intraday-Kurse gibt es kostenlos nur begrenzt rückwirkend (5 und 15 Minuten: ca. 60 Tage, Stunde: ca. 2 Jahre).

## A. Auf welchem Zeitraster funktionieren die Strategien?

Je Zeitraster alle Kandidaten auf jeder Aktie, bestanden = im unbekannten Testzeitraum netto im Plus und Sharpe mindestens 0,05 über Kaufen-und-Halten.

| Zeitraster | Testzeitraum | Tests | bestanden | Anteil | Median Test netto % | Median Sharpe Strategie / K&H | Ø Trades im Test | Ø Kosten im Test % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1d | ca. 449 Tage | 561 | 147 | 26 % | +1.91 | 0.21 / 0.49 | 19.6 | 1.97 |
| 60m | ca. 298 Tage | 603 | 92 | 15 % | -4.37 | -0.44 / 0.57 | 65.4 | 6.12 |
| 15m | ca. 21 Tage | 591 | 144 | 24 % | -1.33 | -2.72 / -0.61 | 16.8 | 1.61 |
| 5m | ca. 24 Tage | 594 | 94 | 16 % | -3.37 | -5.03 / -1.32 | 58.1 | 5.39 |

## B. Wie oft soll der Bot seine Strategie prüfen?

Repertoire-Strategien auf 9 Aktien (AAPL, MSFT, NVDA, GOOGL, META, JPM, XOM, KO, SPY), gleicher Zeitraum der letzten ca. 60 Tage, Stop-Loss 8 %, netto nach Gebühren, Spread und Slippage.

| Prüfintervall | Ø Ergebnis netto % | Median % | Ø Trades je Aktie | Ø Kosten $ je Aktie | Ø max. Rückgang % |
| --- | --- | --- | --- | --- | --- |
| Einmal täglich (Tagesschluss) | +0.38 | +0.76 | 4.0 | 38.01 | 8.07 |
| Stündlich | +3.09 | +1.32 | 6.1 | 60.86 | 8.63 |
| Alle 15 Minuten | +1.91 | +0.98 | 11.2 | 109.80 | 8.68 |
| Alle 5 Minuten | +0.92 | +1.02 | 16.6 | 161.13 | 9.24 |
