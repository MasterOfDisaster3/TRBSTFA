# Laborbericht 2026-12-20 18:16 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | aufwaerts | behalten | rsi_reversion(5, 20, 70) | 8.7 | 7.4 | 0.65 / 0.37 | 3/3 im Plus (–, +8.6, +12.8, +1.9) | Bestehende Strategie bleibt besser |
| AAPL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | aufwaerts | behalten | rsi_reversion(2, 8, 50) | 2.7 | -17.9 | 0.26 / -0.93 | 3/4 im Plus (+13.1, +4.4, +3.2, -0.5) | Kein besserer Kandidat gefunden |
| MSFT | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 20, 70) | 4.0 | -11.5 | 0.47 / -0.69 | 2/3 im Plus (-1.0, –, +13.9, +2.0) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Kein besserer Kandidat gefunden |
| NVDA | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Kein besserer Kandidat gefunden |
| AMZN | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | aufwaerts | behalten | rsi_reversion(11, 30, 50) | 22.1 | 29.5 | 1.53 / 0.90 | 1/2 im Plus (–, +13.5, -0.0, –) | Weiterhin bester Kandidat |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 50) | 4.8 | -4.3 | 0.77 / -0.46 | 2/2 im Plus (+8.3, –, –, +14.0) | Kein besserer Kandidat gefunden |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | behalten | rsi_reversion(2, 20, 40) | 21.9 | 24.4 | 1.12 / 0.77 | 1/1 im Plus (+21.4, –, –, –) | Weiterhin bester Kandidat |
| META | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | volatil | behalten | trend_rsi(2, 30, 70, 100) | 0.3 | -0.4 | 0.66 / -0.01 | 1/1 im Plus (–, +1.4, –, –) | Weiterhin bester Kandidat |
| JPM | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | seitwaerts | behalten | rsi_reversion(5, 10, 70) | 4.6 | 9.5 | 1.26 / 0.77 | 2/2 im Plus (–, +4.6, –, +0.4) | Bestehende Strategie bleibt besser |
| JPM | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | aufwaerts | behalten | sma_cross(6, 50) | 36.0 | 33.7 | 1.29 / 1.05 | 0/3 im Plus (-14.9, -4.3, -13.3, –) | Weiterhin bester Kandidat |
| XOM | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | seitwaerts | behalten | rsi_reversion(5, 10, 50) | 4.9 | -1.2 | 1.24 / -0.14 | 1/2 im Plus (+4.2, –, -1.3, –) | Weiterhin bester Kandidat |
| XOM | volatil | behalten | rsi_reversion(2, 10, 70) | 1.7 | 0.1 | 1.44 / 0.08 | 1/1 im Plus (–, –, –, +4.9) | Bestehende Strategie bleibt besser |
| KO | aufwaerts | behalten | sma_cross(20, 160) | 16.5 | 13.5 | 0.88 / 0.73 | 1/3 im Plus (-8.3, –, +0.4, -8.0) | Weiterhin bester Kandidat |
| KO | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| KO | seitwaerts | behalten | sma_cross(5, 50) | 5.2 | 8.3 | 1.23 / 1.05 | 3/4 im Plus (+5.6, -6.3, +2.2, +5.5) | Kein besserer Kandidat gefunden |
| KO | volatil | behalten | trend_rsi(2, 25, 70, 100) | 8.4 | 7.1 | 1.33 / 0.77 | 1/1 im Plus (–, –, –, +5.0) | Weiterhin bester Kandidat |
| SPY | aufwaerts | behalten | trend_rsi(5, 20, 98, 125) | 13.3 | 5.9 | 0.99 / 0.45 | 4/4 im Plus (+10.9, +5.1, +9.1, +10.3) | Weiterhin bester Kandidat |
| SPY | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Regel)

Geschlossene Trades seit 0000: 0, Ergebnis +0.00 USD, Gebühren 1.05 USD.
