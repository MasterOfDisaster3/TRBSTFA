# Laborbericht 2026-12-22 04:35 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -3.2 | 0.75 / 0.10 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.3 | 0.13 / -0.63 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-22: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine trades abgeschlossen, was einen Null-Profit bewirkt. Dies deutet darauf hin, dass der Algorithmus noch nicht optimal calibriert ist.

**Fehlende Informationen:**
- Keine fehlenden Informationen notiert, da die Liste leer ist.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Ursache: Der Bot hat vermutlich keine Kursbewegungen getroffen, da es keine abgeschlossenen Trades gab. Ursache könnte in einem fehlenden Signal oder einer unzureichenden Analyse liegen.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +7.2 %, Rohöl Brent (BZ=F) +6.3 %, Weizen (ZW=F) -1.0 %, Gold (GC=F) -3.1 %, Erdgas (NG=F) -8.6 %, Volatilitätsindex VIX (^VIX) -30.9 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.5 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Die aktuellen Makroindikatoren sind gemischt, mit einigen positiven wie der Zinssenkung und einigen negativen wie den fallenden Rohölpreisen. Die Aktie NVDA hat sich in den letzten Tagen stark erholt, was ein positiver Trend deutet. Allerdings gibt es einige schlaglichtartige Risiken, darunter die ARK-Gestionärin Cathie Wood, die Nvidia und Palantir verkaufen will, und Warnungen bezüglich des Nachwuchsaufbaus bei Microsoft. Im Semikonduktor-Sektor gibt es wachsende Bedenken bezüglich der Chipmobilitätskrise und wachsender Nachfrage nach Halbleitern für die Automobilindustrie. | AMD, MSFT, TSLA, AAPL, INTC, Chipmobilitätskrise, Semikonduktor-Markt, Automotive-Trends, Apple |

## Ideen des Sprachmodells

Die Strategien haben in Testphasen gut erprobt werden können, aber Paper-Trading zeigte in keiner einzigen Aktie positive Ergebnisse. Es fehlen ausreichende Transaktionen, um die Handlungsentscheidungen zu evaluieren. Vorschläge sollten auf diese Schwächen abgestimmt sein.

- trend_rsi(2, 10, 80, 100): Verringert den Trend-Detektor und verlängert die Verkaufsperiode, um langfristige Trends besser zu erkennen.
- rsi_reversion(5, 30, 50): Verlängert die RSI-Periode, um RSI-Kreuzungen besser zu erkennen und Handlungen zu optimieren.
- sma_cross(10, 200): Kürzt die schnelle SMA-Periode, um schneller auf Kursbewegungen zu reagieren und potenziell profitabler zu sein.
- trend_rsi(2, 15, 60, 80): Kürzt die RSI-Periode und verlängert die Verkaufsperiode, um kurzfristige Trends besser zu erkennen.
- rsi_reversion(2, 20, 40): Verkürzt die RSI-Periode, um Kursbewegungen schneller zu erkennen und Handlungen zu optimieren.
- sma_cross(15, 100): Kürzt die langsame SMA-Periode, um schneller auf Kursbewegungen zu reagieren.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
