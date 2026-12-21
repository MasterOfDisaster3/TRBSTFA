# Laborbericht 2026-12-21 13:48 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GOOGL | aufwaerts | behalten | rsi_reversion(14, 30, 62) | 15.2 | 29.5 | 1.71 / 0.90 | 1/1 im Plus (–, –, +7.3, –) | Bestehende Strategie bleibt besser |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 88) | 6.2 | -4.3 | 0.96 / -0.46 | 2/2 im Plus (+19.8, –, –, +14.5) | Bestehende Strategie bleibt besser |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | behalten | rsi_reversion(3, 20, 65) | 18.1 | -2.9 | 1.41 / -0.13 | 1/1 im Plus (–, –, –, +3.6) | Bestehende Strategie bleibt besser |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot sollte Mindestgewinne einrichten, um ungewollte Verluste zu vermeiden.
- Es wäre sinnvoll, einen stop-loss-Mechanismus einzuführen, um eventuelle Verluste zu begrenzen.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Ursache
- Keine geschlossenen Trades, PnL Total 0: Der Bot hat keine Handelsmöglichkeiten identifiziert oder ausgeführt.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.2 %, Rohöl Brent (BZ=F) +4.4 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.0 %, Erdgas (NG=F) -11.4 %, Volatilitätsindex VIX (^VIX) -29.4 %, US-Zinsen 10 Jahre (^TNX) +3.0 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| GOOGL | neutral | Die Schlagzeilen deuten weder auf positive noch negative Entwicklungen hin. Die Makroökonomie zeigten gemischte Indikatoren, mit Werten wie Erdgas (NG=F) stark abnehmend, während andere Indikatoren wie Rohöl WTI (CL=F) und Weizen (ZW=F) anstiegen. Für GOOGL selbst gab es positive Schlagzeilen, aber es gibt auch Anzeichen von Schwierigkeiten im Online-Shopping-Sektor, was ein ausgeglichenes Bild ergeben. | GOOGL, AAPL, AMZN, MSFT, FB, Chipmobilitätskette, Währungsgewinne, Online-Shopping, Cloud-Rechnungsk incontri |

## Ideen des Sprachmodells

Betrachtungen: Der Bot hat in den meisten Fällen keine Transaktionen getätigt, wodurch es schwierig ist, spezifische Lessons zu ziehen. Es gibt keine großen Kursbewegungen, die den Bot beeinflusst hätten, und keine relevanten Termine wie Makrodaten oder Quartalszahlen. Es ist notwendig, die Strategien zu optimieren, um Mindestgewinne und stop-loss-Mechanismen einzuführen.

- rsi_reversion(2, 20, 65): Einfachere RSI-Regression mit einem niedrigeren Kuppler für eine schnellere Reaktion auf Kursbewegungen.
- trend_rsi(2, 8, 55, 120): Erweiterung des Trend-Periodenfensters um 20 Tage, um mögliche längere Trends besser zu erkennen.
- sma_cross(15, 200): Verringerung des schnellen SMA-Periodenfensters für schnelleres Reagieren auf kurzfristige Trends.
- rsi_reversion(14, 30, 60): Optimierung der RSI-Regression für hohe Volatilität mit Kuppler 60, um Reaktionen auf Kursbewegungen zu verbessern.
- trend_rsi(3, 15, 75, 150): Anpassung der RSI-Regression für hohe Volatilität mit Kuppler 75 und längere Trend-Pegel für dauerhaftere Trends.
- sma_cross(8, 100): Verkürzung des schnellen SMA-Periodenfensters, um schnellere Trends zu erkennen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
