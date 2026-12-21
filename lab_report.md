# Laborbericht 2026-12-21 13:43 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -17.9 | 0.28 / -0.93 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Bestehende Strategie bleibt besser |
| MSFT | abwaerts | neu | trend_rsi(2, 10, 60, 75) | 8.5 | 27.1 | 1.24 / 1.10 | 0/1 im Plus (-1.3, –, –, –) | Neu ins Repertoire aufgenommen |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 20, 62) | 6.9 | -11.5 | 0.79 / -0.69 | 2/3 im Plus (-2.5, –, +11.3, +2.0) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Ohne abgeschlossene Handelstransaktionen ist es schwierig, spezifische Lessons zu ermitteln.

**Fehlende Informationen:**
- Termine wie Quartalszahlen, Makrodaten, Sektortrends könnten nützlich gewesen sein.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Ursache, da keine handelten Transaktionen vorhanden sind, kann keine spezifische Analyse durchgeführt werden.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.1 %, Rohöl Brent (BZ=F) +4.3 %, Weizen (ZW=F) +5.7 %, Gold (GC=F) -0.9 %, Erdgas (NG=F) -11.1 %, Volatilitätsindex VIX (^VIX) -29.3 %, US-Zinsen 10 Jahre (^TNX) +3.0 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | neutral | Die kürzliche Entwicklung der Aktie MSFT ist positiv, da sie 2.78% gestiegen ist. Allerdings gibt es einige Risiken, da es auch Schlagzeilen gibt, die auf mögliche Herausforderungen hinweisen. Die geopolitischen Spannungen und die Abhängigkeiten von Verbundfirmen könnten negative Auswirkungen haben, wenn es zu Schwierigkeiten kommt. | INTC, AMZN, ADBE, FNGU, semikondukteure, cloud-dienste, ai-entwicklung, chinesische-markt-zugang |

## Ideen des Sprachmodells

Betrachtet die fehlenden Informationen und die Tatsache, dass keine Transaktionen durchgeführt wurden, schlage ich folgende Strategien und Parametervarianten vor.

- rsi_reversion(5, 35, 75): Folgt dem RSI-Verhalten, kann in RSI-Überkäufe und Unterkäufe handeln, um Abweichungen in den Kursen auszugleichen.
- sma_cross(10, 200): Verfolgt die Schnittmechanismen von SMA, um Trends zu identifizieren.
- trend_rsi(2, 10, 60, 75): Nutzt den RSI, um die Trends zu bestimmen und anhand des Differenzierungszeitraums handelt.
- rsi_reversion(3, 30, 65): Eine Anpassung der RSI-Reversion, um eine höhere Empfindlichkeit auf den Kursverhalten zu legen.
- sma_cross(20, 150): Ein weiterer Versuch, um die Schnittmechanismen von SMA zu nutzen, um Trends zu bestimmen.
- trend_rsi(2, 15, 65, 100): Eine Anpassung der Trends, um sie auf längere Zeiträume zu verlängern und die Handelszeiten zu optimieren.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
