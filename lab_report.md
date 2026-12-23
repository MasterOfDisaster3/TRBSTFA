# Laborbericht 2026-12-23 23:40 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | aufwaerts | behalten | trend_rsi(5, 20, 50, 80) | 7.9 | 10.0 | 1.54 / 0.46 | 0/0 im Plus (–, –, –, –) | Bestehende Strategie bleibt besser |
| AAPL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | seitwaerts | neu | rsi_reversion(5, 30, 50) | 9.6 | 0.5 | 1.17 / 0.74 | 1/1 im Plus (–, +2.4, –, –) | Neu ins Repertoire aufgenommen |
| AAPL | volatil | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| MSFT | aufwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| MSFT | abwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 10, 56) | 3.3 | -10.4 | 1.19 / -0.61 | 1/2 im Plus (–, –, +3.1, -1.4) | Bestehende Strategie bleibt besser |
| MSFT | volatil | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| NVDA | aufwaerts | verbessert | sma_cross(20, 50) | 13.9 | -7.5 | 1.09 / -0.01 | 2/2 im Plus (+12.7, –, +12.5, –) | Ersetzt trend_rsi(2, 15, 60, 72) |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| AMZN | aufwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | aufwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| GOOGL | abwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 22.3 | -7.8 | 1.79 / -0.45 | 1/1 im Plus (–, +5.2, –, –) | Bestehende Strategie bleibt besser |
| GOOGL | volatil | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| META | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| META | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | volatil | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| JPM | aufwaerts | verbessert | rsi_reversion(2, 8, 70) | 2.9 | -14.0 | 1.23 / -0.52 | 0/1 im Plus (–, -7.2, –, –) | Ersetzt rsi_reversion(2, 19, 60) |
| JPM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | seitwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| JPM | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | aufwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| XOM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | seitwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| XOM | volatil | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| KO | aufwaerts | verbessert | sma_cross(20, 50) | 14.1 | 13.7 | 0.97 / 0.74 | 1/2 im Plus (–, –, +7.2, -2.0) | Ersetzt sma_cross(20, 160) |
| KO | abwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| KO | seitwaerts | verbessert | rsi_reversion(2, 10, 70) | 6.2 | 7.7 | 1.26 / 0.99 | 0/2 im Plus (–, –, -0.8, -1.9) | Ersetzt sma_cross(5, 50) |
| KO | volatil | behalten | trend_rsi(2, 25, 70, 100) | 13.8 | 7.1 | 1.35 / 0.77 | 0/0 im Plus (–, –, –, –) | Kein besserer Kandidat gefunden |
| SPY | aufwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| SPY | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | volatil | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| SH | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | abwaerts | verbessert | rsi_reversion(2, 30, 88) | 2.7 | -3.9 | 0.64 / -0.21 | 2/4 im Plus (+2.6, -2.0, +2.7, -1.6) | Ersetzt rsi_reversion(10, 20, 62) |
| SH | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | volatil | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| PSQ | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | abwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| PSQ | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | volatil | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Regel)

Geschlossene Trades seit 2026-12-22: 3, Ergebnis +12.12 USD, Gebühren 1.05 USD.

## IPO-Analyse ANT

Seit Börsengang 2026-11-19 (23 Handelstage): Kurs 152.91 USD, Ausgabepreis 83.0 USD (+84.2 %).
Schwankung (annualisiert) 94 %, durchschnittliche Tagesspanne (ATR) 12.05 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 145.08 |
| 10-Tage-Schnitt | 133.41 |
| Anker (VWAP seit IPO) | 112.11 |
| Kaufzone | 133.41–145.08 |
| Stop-Abstand (2 x ATR) | 24.10 |

**Entscheidung jetzt:** abwarten – Terminfenster: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung) am 2026-12-21, keine neuen Käufe

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +26.9 | +2.5 | 3 | 12.2 | +14.2 |
| sma_cross(8, 35) | +25.7 | +13.1 | 3 | 12.2 | +14.2 |
| rsi_reversion(2, 10, 60) | +1.5 | +10.9 | 2 | 0.1 | +14.2 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +14.2 |
| breakout(20, 10) | +15.7 | +1.8 | 3 | 12.2 | +14.2 |
| breakout(35, 14) | +18.3 | +1.9 | 2 | 12.2 | +14.2 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.


## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +3.7 %, Rohöl Brent (BZ=F) +2.5 %, Weizen (ZW=F) +1.3 %, Gold (GC=F) +0.1 %, Erdgas (NG=F) -18.2 %, Volatilitätsindex VIX (^VIX) -38.3 %, US-Zinsen 10 Jahre (^TNX) +3.9 %, Euro in Dollar (EURUSD=X) -0.8 %

## Vorgemerkte Neuprüfungen erledigt

- AMZN: 4 Meldung(en) seit 2026-12-22T22:30, zuletzt: Stichwortregel: strukturelle Meldung, Strategie wird neu geprüft
- GOOGL: 4 Meldung(en) seit 2026-12-22T23:00, zuletzt: Stichwortregel: strukturelle Meldung, Strategie wird neu geprüft
- AAPL: 2 Meldung(en) seit 2026-12-23T00:30, zuletzt: Stichwortregel: strukturelle Meldung, Strategie wird neu geprüft
- MSFT: 3 Meldung(en) seit 2026-12-23T04:30, zuletzt: Stichwortregel: strukturelle Meldung, Strategie wird neu geprüft
- ANT: 6 Meldung(en) seit 2026-12-23T04:30, zuletzt: 
- NVDA: 10 Meldung(en) seit 2026-12-23T07:50, zuletzt: Stichwortregel: strukturelle Meldung, Strategie wird neu geprüft
- JPM: 1 Meldung(en) seit 2026-12-23T14:18, zuletzt: 
- XOM: 1 Meldung(en) seit 2026-12-23T14:18, zuletzt: 
