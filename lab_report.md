# Laborbericht 2026-12-21 16:15 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| META | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | behalten | rsi_reversion(2, 20, 40) | 21.9 | 24.4 | 1.12 / 0.77 | 1/1 im Plus (+14.2, –, –, –) | Weiterhin bester Kandidat |
| META | seitwaerts | verworfen | – | – | – | – | – | Verworfen: besteht den Test nicht mehr |
| META | volatil | behalten | trend_rsi(2, 30, 70, 100) | 0.3 | -0.4 | 0.66 / -0.01 | 1/1 im Plus (–, +1.4, –, –) | Kein besserer Kandidat gefunden |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Die Nachrichtenanalyse sollte stärker auf die relevanten Markteinträge ausgerichtet sein, um unverwandte Informationen zu filtern.
- Die Strategie sollte flexible Anpassungen bei kritischen Marktveränderungen vornehmen, wie z.B. bei strukturellen Änderungen in der Industrie.
- Die Beobachtung von Makroökonomikindikatoren und deren Auswirkungen auf die Marktreaktionen ist wichtig, um gezielte Handlungen zu ergreifen.

**Fehlende Informationen:**
- Termine mit Quartalszahlen
- Makrodaten und deren Auswirkungen auf die Aktienpreise
- Spezifische Trends in der Cloud- und AI-Industrie

**Verpasste oder falsch gehandelte Bewegungen:**
- META: Ignorierung der strukturellen Änderungen in der Cloud-Dienste-Branche und der steigenden AI-Relevanz
- ANT: Fehlen von Kursrelevanten Nachrichten, die die Strategie ändern sollten
- AMZN: Strukturelle Änderungen im Unternehmen und AI-Kritik
- GOOGL: Neglect der AI-Entwicklungen und deren potenzielle Auswirkungen auf den Markt

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.1 %, Rohöl Brent (BZ=F) +4.2 %, Weizen (ZW=F) +6.0 %, Gold (GC=F) -1.2 %, Erdgas (NG=F) -12.0 %, Volatilitätsindex VIX (^VIX) -30.4 %, US-Zinsen 10 Jahre (^TNX) +3.4 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| META | neutral | Die Schlagzeilen weisen weder deutliche positive noch negative Trends, sondern zeigen eher gemischte Perspektiven. Die Makro-Move sind auch nicht eindeutig, da einige Indikatoren positiv, andere negativ laufen. | FB, AMZN, GOOGL, INTC, MSFT, AAPL, digitale Transformation, Soziale Medien, Weltwirtschaft, Technologie |

## Ideen des Sprachmodells

Die Strategien haben sich im Test und im Paper-Trading bewährt, insbesondere bei starken Kursbewegungen. Um die Leistung weiter zu verbessern, sollten wir dynamischer reagieren und auf externen Ereignissen und Makrodaten reagieren.

- rsi_reversion(3, 20, 80): Kurzfristige RSI-Überlastung, um auf schnellen Kursverlusten reagieren zu können.
- trend_rsi(2, 10, 75, 100): Kurze RSI-Periode und hohe Verkaufs-Grenze, um auf schnellen Kursanstieg reagieren zu können.
- rsi_reversion(5, 20, 90): Höhere Verkaufs-Grenze, um auf langfristige Kursabwägungen reagieren zu können.
- trend_rsi(3, 10, 60, 120): Kurze RSI-Periode und hohe Verkaufs-Grenze, um auf schnellen Kursanstieg reagieren zu können.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
