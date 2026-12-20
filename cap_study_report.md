# Depotgrößen-Studie

Frage: Ab welchem Kapital lohnt sich der Bot? Vier robuste Strategien je Aktie, unbekannter Testzeitraum (letzte ca. 1,3 Jahre), das ganze Kapital für jeweils eine Aktie. Gebühren: IBKR Tiered (US) bzw. IBKR Europa (0,05 %, mind. 1,25) für europäische Börsen; zum Vergleich eine Pauschale von 1,00 je Order.

## IBKR, nur ganze Stücke

| Startkapital | Median netto % | Anteil im Plus | Median Gebühren in % des Kapitals | kein Kauf möglich |
| --- | --- | --- | --- | --- |
| 50 | -12.25 | 25 % | 8.01 | 48 von 64 |
| 100 | -5.78 | 40 % | 4.78 | 44 von 64 |
| 250 | +0.72 | 53 % | 2.50 | 21 von 64 |
| 500 | +1.35 | 62 % | 2.15 | 12 von 64 |
| 1,000 | +2.08 | 63 % | 1.54 | 2 von 64 |
| 2,000 | +2.47 | 62 % | 1.46 | 0 von 64 |
| 5,000 | +2.78 | 62 % | 1.46 | 0 von 64 |
| 10,000 | +2.85 | 61 % | 1.47 | 0 von 64 |
| 20,000 | +2.90 | 61 % | 1.47 | 0 von 64 |

## IBKR, Bruchstücke erlaubt

| Startkapital | Median netto % | Anteil im Plus | Median Gebühren in % des Kapitals | kein Kauf möglich |
| --- | --- | --- | --- | --- |
| 50 | -12.00 | 28 % | 11.91 | 0 von 64 |
| 100 | -3.68 | 41 % | 6.70 | 0 von 64 |
| 250 | +0.48 | 53 % | 3.69 | 0 von 64 |
| 500 | +1.77 | 56 % | 2.62 | 0 von 64 |
| 1,000 | +2.27 | 59 % | 1.86 | 0 von 64 |
| 2,000 | +2.74 | 61 % | 1.48 | 0 von 64 |
| 5,000 | +2.85 | 61 % | 1.47 | 0 von 64 |
| 10,000 | +2.89 | 61 % | 1.47 | 0 von 64 |
| 20,000 | +2.91 | 61 % | 1.47 | 0 von 64 |

## Pauschale 1,00 je Order, Bruchstücke

| Startkapital | Median netto % | Anteil im Plus | Median Gebühren in % des Kapitals | kein Kauf möglich |
| --- | --- | --- | --- | --- |
| 50 | -30.94 | 12 % | 23.09 | 0 von 64 |
| 100 | -18.03 | 28 % | 12.15 | 0 von 64 |
| 250 | -3.82 | 38 % | 5.59 | 0 von 64 |
| 500 | -0.51 | 47 % | 3.40 | 0 von 64 |
| 1,000 | +1.48 | 56 % | 2.31 | 0 von 64 |
| 2,000 | +2.23 | 61 % | 1.76 | 0 von 64 |
| 5,000 | +2.75 | 61 % | 1.43 | 0 von 64 |
| 10,000 | +2.86 | 61 % | 1.33 | 0 von 64 |
| 20,000 | +2.92 | 61 % | 1.27 | 0 von 64 |

## Mindestkapital je Aktie

| Aktie | Kurs zuletzt | Mindestkapital (ganze Stücke, IBKR) | Ergebnis bei 1.000 / 20.000 % |
| --- | --- | --- | --- |
| AAPL | 337.76 | 2,000 | +16.5 / +18.9 |
| MSFT | 452.15 | lohnt sich im Test nicht | -5.0 / -3.9 |
| NVDA | 141.22 | lohnt sich im Test nicht | -8.3 / -8.5 |
| AMZN | 264.38 | 2,000 | +12.9 / +17.0 |
| GOOGL | 282.49 | 5,000 | +14.4 / +16.2 |
| META | 712.46 | 2,000 | -1.2 / +1.7 |
| JPM | 304.23 | 2,000 | +1.2 / +1.6 |
| XOM | 154.31 | 5,000 | +9.7 / +11.8 |
| KO | 93.38 | 1,000 | +7.3 / +8.0 |
| SPY | 727.39 | 5,000 | +1.5 / +3.5 |
| F | 11.86 | lohnt sich im Test nicht | -0.2 / -0.1 |
| NOK | 8.35 | 500 | +5.5 / +5.5 |
| SOFI | 13.13 | lohnt sich im Test nicht | -5.7 / -5.6 |
| PLUG | 1.13 | lohnt sich im Test nicht | -5.2 / -5.3 |
| RHM.DE | 776.40 | lohnt sich im Test nicht | +0.0 / -16.1 |
| SAP.DE | 187.20 | 5,000 | +0.6 / +1.7 |

Hinweis: Im Portfolio-Modus verteilt der Bot das Kapital auf mehrere Aktien (max. 10 % je Aktie). Das nötige Gesamtkapital ist dann etwa zehnmal so hoch wie das Mindestkapital je Aktie.
