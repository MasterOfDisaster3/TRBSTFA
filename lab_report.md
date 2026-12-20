# Laborbericht 2026-12-20 19:41 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | neu | trend_rsi(5, 30, 60, 200) | 7.6 | -2.9 | 0.38 / 0.11 | 4/4 im Plus (+7.0, +29.4, +28.6, +9.4) | Neu ins Repertoire aufgenommen |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-20: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine Trades abgeschlossen, was zu einem Total-Profit-and-Loss (PnL) von 0 führt.
- Es sind keine Kursbewegungen registriert, die der Bot verpasst oder falsch gehandelt hätte, da der 'big_moves' Array leer ist.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.5 %, Rohöl Brent (BZ=F) +3.6 %, Weizen (ZW=F) +3.0 %, Gold (GC=F) -1.8 %, Erdgas (NG=F) -10.1 %, Volatilitätsindex VIX (^VIX) -25.2 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -1.1 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Die aktuellen Makroindikatoren weisen gemischte Trends auf, insbesondere die signifikante Fallquote des Erdgases. Geopolitische Spannungen und trade-Konflikte könnten Unsicherheit stiften. Die Aktie von NVDA hat eine positive Entwicklung gezeigt, ist jedoch verbunden mit wachsenden Risiken im Chip-Markt und bei Wettbewerbern. | AMD, MSFT, TXN, INTC, CL=F, Semikonduktortechnologie, Technologie-Markt, Globaler Wirtschaftswachstum, Trade-Konflikte |

## Ideen des Sprachmodells

Die Strategien scheinen aufgrund der fehlenden Trades und den geringen Sharpe-Verhältnissen in einigen Fällen nicht optimal zu funktionieren. Es ist notwendig, neue Parametervarianten zu prüfen, um den Profit zu verbessern.

- rsi_reversion(5, 10, 75): Eine höhere Periode könnte die Anpassungsfähigkeit verbessern.
- trend_rsi(2, 30, 70, 150): Eine längere Tagesperiode könnte die Trends besser identifizieren.
- rsi_reversion(10, 20, 80): Eine längere Periode könnte den RSI-Index stabilisieren und seltene, aber starken Trends besser erkennen.
- trend_rsi(5, 30, 60, 200): Eine kürzere Periode könnte schneller Sensitivität an sich aufbauen und Trends erkennen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
