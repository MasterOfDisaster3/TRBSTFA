# Laborbericht 2026-12-21 01:23 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 20, 70, 150) | 8.9 | -2.9 | 0.44 / 0.11 | 4/4 im Plus (+23.5, +24.3, +36.5, +22.3) | Weiterhin bester Kandidat |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-20: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Derzeit fehlen ausreichende geschlossene Trades, um konkrete Lektionen zu ziehen.

**Fehlende Informationen:**
- Mehr Informationen zur Handelsgeschichte und Kursbewegungen sind notwendig, um Fehlern auf der Spur zu bleiben.

**Verpasste oder falsch gehandelte Bewegungen:**
- {'Aktie': 'Unbekannt', 'Ursache': 'Keine geschlossenen Trades zur Verfügung.'}

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.7 %, Rohöl Brent (BZ=F) +4.0 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) +0.0 %, Erdgas (NG=F) -10.7 %, Volatilitätsindex VIX (^VIX) -25.2 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.9 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Die recenten positive Trends bei Nvidia (NVDA) sind eindeutig, jedoch gibt es auch einige riskante Faktoren wie die Fallstricke im Rohöl-Preis. Zusätzlich ist die Volatilität der Börsenkurse im Moment ungewöhnlich niedrig, was sowohl Chancen als auch Risiken suggeriert. | MSFT, GOOGL, AMZN, APPL, CL=F, Semiconductor Industry Trends, Tech Market Sentiment, Economic Growth, Interest Rates |

## Ideen des Sprachmodells

Bisherige Strategie erkennt keinen Handel, was zu nullen PnL führt. Es fehlen relevante Handelsinformationen wie Termine, Makrodaten und geschlossene Trades.

- rsi_reversion(2, 5, 70): Kurzfristige RSI-Reverse sind oft präzise.
- trend_rsi(2, 20, 70, 150): Trend- und RSI-Regeln kombiniert, um Langzeittrends zu identifizieren.
- sma_cross(10, 100): Langfristige SMA-Cross-Regeln können langsame Kursbewegungen einfangen.
- rsi_reversion(14, 30, 65): Langfristige RSI-Reverse sind robust und präzise.
- trend_rsi(5, 20, 70, 200): Kombinierte RSI und Trend-Regeln sind effektiv bei starken Trends.
- sma_cross(6, 50): Kurzfristige SMA-Cross-Regeln können schnelle Kursbewegungen einfangen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
