# Laborbericht 2026-12-24 21:16 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | aufwaerts | behalten | trend_rsi(5, 20, 50, 80) | 7.9 | 10.8 | 1.54 / 0.48 | 0/0 im Plus (–, –, –, –) | Bestehende Strategie bleibt besser |
| AAPL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | seitwaerts | behalten | rsi_reversion(5, 30, 50) | 9.6 | 0.5 | 1.17 / 0.74 | 1/1 im Plus (–, +2.4, –, –) | Weiterhin bester Kandidat |
| AAPL | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 10, 56) | 3.3 | -10.4 | 1.18 / -0.61 | 1/2 im Plus (–, –, +3.1, -1.4) | Bestehende Strategie bleibt besser |
| MSFT | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | aufwaerts | behalten | sma_cross(20, 50) | 13.9 | -7.7 | 1.09 / -0.01 | 2/2 im Plus (+12.7, –, +12.5, –) | Kein besserer Kandidat gefunden |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 22.3 | -7.8 | 1.78 / -0.45 | 1/1 im Plus (–, +5.2, –, –) | Bestehende Strategie bleibt besser |
| GOOGL | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | aufwaerts | behalten | rsi_reversion(2, 8, 70) | 2.9 | -12.7 | 1.23 / -0.45 | 0/1 im Plus (–, -7.2, –, –) | Weiterhin bester Kandidat |
| JPM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| KO | aufwaerts | behalten | sma_cross(20, 50) | 14.1 | 14.3 | 0.97 / 0.77 | 1/2 im Plus (–, –, +7.2, -2.0) | Kein besserer Kandidat gefunden |
| KO | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| KO | seitwaerts | behalten | rsi_reversion(2, 10, 70) | 5.4 | 7.0 | 1.13 / 0.90 | 0/2 im Plus (–, –, -1.6, -1.5) | Weiterhin bester Kandidat |
| KO | volatil | behalten | trend_rsi(2, 25, 70, 100) | 13.8 | 7.1 | 1.35 / 0.77 | 0/0 im Plus (–, –, –, –) | Kein besserer Kandidat gefunden |
| SPY | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | abwaerts | behalten | rsi_reversion(2, 30, 88) | 2.7 | -3.6 | 0.63 / -0.19 | 2/4 im Plus (+2.6, -2.0, +2.7, -1.6) | Weiterhin bester Kandidat |
| SH | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SH | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| PSQ | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Regel)

Geschlossene Trades seit 2026-12-24: 1, Ergebnis +18.06 USD, Gebühren 0.35 USD.

## IPO-Analyse ANT

Seit Börsengang 2026-11-19 (25 Handelstage): Kurs 157.05 USD, Ausgabepreis 83.0 USD (+89.2 %).
Schwankung (annualisiert) 99 %, durchschnittliche Tagesspanne (ATR) 11.82 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 161.87 |
| 5-Tage-Schnitt | 150.28 |
| 10-Tage-Schnitt | 139.44 |
| Anker (VWAP seit IPO) | 113.79 |
| Kaufzone | 139.44–150.28 |
| Stop-Abstand (2 x ATR) | 23.64 |

**Entscheidung jetzt:** abwarten – Kurs 157.05 außerhalb der Kaufzone 139.44–150.28, kein Ausbruch

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +24.5 | +4.7 | 3 | 12.2 | +16.8 |
| sma_cross(8, 35) | +23.3 | +15.6 | 3 | 12.2 | +16.8 |
| rsi_reversion(2, 10, 60) | +1.5 | +10.9 | 2 | 0.1 | +16.8 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +16.8 |
| breakout(20, 10) | +13.5 | -0.2 | 3 | 13.4 | +16.8 |
| breakout(35, 14) | +16.0 | -0.8 | 3 | 14.0 | +16.8 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.


## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) -0.7 %, Rohöl Brent (BZ=F) -1.6 %, Weizen (ZW=F) -0.4 %, Gold (GC=F) -2.4 %, Erdgas (NG=F) -13.4 %, Volatilitätsindex VIX (^VIX) -27.3 %, US-Zinsen 10 Jahre (^TNX) +1.1 %, Euro in Dollar (EURUSD=X) +0.3 %

## Vorgemerkte Neuprüfungen erledigt

- AAPL: 1 Meldung(en) seit 2026-12-24T03:30, zuletzt: indirekte Nachricht über Verkaufsleistungen von Apple, die die Firma direkt betreffen und die Strategie im Fokus nehmen könnte.
- MSFT: 2 Meldung(en) seit 2026-12-24T03:30, zuletzt: Stichwortregel: strukturelle Meldung, Strategie wird neu geprüft
- NVDA: 3 Meldung(en) seit 2026-12-24T03:30, zuletzt: Stichwortregel: strukturelle Meldung, Strategie wird neu geprüft
- ANT: 1 Meldung(en) seit 2026-12-24T03:31, zuletzt: 
- GOOGL: 1 Meldung(en) seit 2026-12-24T15:43, zuletzt: Stichwortregel: strukturelle Meldung, Strategie wird neu geprüft
