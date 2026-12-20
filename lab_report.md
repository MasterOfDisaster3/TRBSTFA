# Laborbericht 2026-12-20 22:54 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 20, 70, 150) | 8.9 | -2.9 | 0.44 / 0.11 | 4/4 im Plus (+23.5, +24.3, +36.5, +22.3) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-20: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine Transaktionen abgeschlossen, sodass keine direkten Ergebnisse oder Lektionen aus den Handelsdaten abgeleitet werden können. Das könnte darauf hindeuten, dass der Trade-Regelungskodex nicht korrekt eingerichtet oder eine fehlende Information wie Termine, Makrodaten oder Sektortrends
- Die gesamte Bilanz (PNL Total) und Gebühren (Fees Paid) sind null. Dies deutet darauf hin, dass entweder der Bot keine Handelsgeschehnisse hatte oder die Handelsregeln nicht aktiviert wurden.

**Fehlende Informationen:**
- Termine wie Quartalszahlen
- Makrodaten

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Keine Kursbewegungen wurden erfasst, da keine Handelsgeschehnisse protokolliert wurden.
- Aktie: Der Bot hat keine großen Kursbewegungen verpasst, da keine Handelsgeschehnisse protokolliert wurden.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.5 %, Rohöl Brent (BZ=F) +3.6 %, Weizen (ZW=F) +3.0 %, Gold (GC=F) -1.8 %, Erdgas (NG=F) -10.1 %, Volatilitätsindex VIX (^VIX) -25.2 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -1.0 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Die aktuellen Markttrends und Schlagzeilen zeigen eine Mischung verschiedener Faktoren, die sowohl positive als auch negative Auswirkungen auf die Aktie NVDA haben könnten. Es gibt ein positives Signal durch die positive Entwicklung der Aktie selbst und die Unterstützung durch AMD, jedoch gibt es auch Risiken wie die Unstabilität in der Technologiebranche und höhere Zinssätze. | AMD, MSFT, GOOGL, CL=F, OIL, Semikonductoren-Markt, Technologie-Industrie, Energiepreise, Geopolitik im Nahen Osten |

## Ideen des Sprachmodells

Betrachtung der aktuellen Strategien und die Identifikation von Schwachstellen, um neue, optimierte Varianten zu entwickeln.

- rsi_reversion(3, 15, 65): Ein Kompromiss zwischen RSI-Überkaufs-Signalen und den überkompensierten Signalen.
- sma_cross(8, 150): Mittlere Kurskorsing-Signale, um den zu oft angeschnittenen Trend zu vermeiden.
- trend_rsi(2, 20, 70, 200): Mehrfache Anwendung des RSI-Verfahrens, um den Trend zu bestätigen.
- sma_cross(10, 200): SMA-Überkorsing mit langem Langssignal, um langfristige Trends zu erfassen.
- trend_rsi(2, 30, 65, 200): Trend_rsi mit kürzerem Einsteigungszeitraum, um schnellere Signale zu erhalten.
- rsi_reversion(14, 30, 70): Langfristige RSI-Überkaufs-Signale, um potenziell stärkere Anreizwerte zu erzeugen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
