# Laborbericht 2026-12-20 14:14 UTC

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | aufwaerts | behalten | rsi_reversion(5, 20, 70) | 8.4 | 7.2 | 0.65 / 0.37 | Bestehende Strategie bleibt besser |
| AAPL | abwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | seitwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | volatil | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | aufwaerts | behalten | rsi_reversion(2, 8, 50) | 2.6 | -17.0 | 0.26 / -0.93 | Kein besserer Kandidat gefunden |
| MSFT | abwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 20, 70) | 3.8 | -11.0 | 0.47 / -0.69 | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 4.8 | -5.8 | 0.82 / -0.27 | Kein besserer Kandidat gefunden |
| NVDA | aufwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | abwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.2 | 0.13 / -0.64 | Kein besserer Kandidat gefunden |
| AMZN | aufwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | abwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| GOOGL | aufwaerts | neu | rsi_reversion(11, 30, 50) | 21.4 | 28.9 | 1.53 / 0.90 | Neu ins Repertoire aufgenommen |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 50) | 4.7 | -4.2 | 0.77 / -0.47 | Kein besserer Kandidat gefunden |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.1 | -7.5 | 0.77 / -0.46 | Kein besserer Kandidat gefunden |
| GOOGL | volatil | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | aufwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | behalten | rsi_reversion(2, 20, 40) | 20.3 | 22.3 | 1.09 / 0.75 | Weiterhin bester Kandidat |
| META | seitwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | volatil | neu | trend_rsi(2, 30, 70, 100) | 0.3 | -0.3 | 0.66 / -0.01 | Neu ins Repertoire aufgenommen |
| JPM | aufwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | abwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| JPM | seitwaerts | behalten | rsi_reversion(5, 10, 70) | 4.5 | 9.2 | 1.26 / 0.77 | Bestehende Strategie bleibt besser |
| JPM | volatil | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | aufwaerts | neu | sma_cross(6, 50) | 35.6 | 33.3 | 1.29 / 1.05 | Neu ins Repertoire aufgenommen |
| XOM | abwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| XOM | seitwaerts | verbessert | rsi_reversion(5, 10, 50) | 4.9 | -1.2 | 1.24 / -0.14 | Ersetzt trend_rsi(2, 10, 50, 200) |
| XOM | volatil | behalten | rsi_reversion(2, 10, 70) | 1.7 | 0.1 | 1.44 / 0.08 | Bestehende Strategie bleibt besser |
| KO | aufwaerts | verbessert | sma_cross(20, 160) | 16.4 | 13.4 | 0.88 / 0.73 | Ersetzt trend_rsi(4, 30, 50, 100) |
| KO | abwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| KO | seitwaerts | behalten | sma_cross(5, 50) | 5.2 | 8.2 | 1.23 / 1.05 | Kein besserer Kandidat gefunden |
| KO | volatil | verbessert | trend_rsi(2, 25, 70, 100) | 8.3 | 7.0 | 1.33 / 0.77 | Ersetzt rsi_reversion(2, 38, 62) |
| SPY | aufwaerts | neu | trend_rsi(5, 20, 98, 125) | 12.3 | 5.5 | 1.00 / 0.45 | Neu ins Repertoire aufgenommen |
| SPY | abwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | seitwaerts | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | volatil | keine | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
