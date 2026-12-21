# Laborbericht 2026-12-21 08:21 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 10, 56, 160) | 14.4 | -2.9 | 0.71 / 0.11 | 4/4 im Plus (+14.0, +27.5, +10.1, +7.3) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine Trades abgeschlossen, sodass keine Einnahmen oder Verluste registriert wurden. Dies könnte darauf hindeuten, dass der Algorithmus noch nicht ausreichend trainiert wurde oder dass die Handelsmöglichkeiten in der Datenbasis mangelhaft sind.
- Keine Gebühren wurden gezahlt, was möglicherweise darauf schließen lässt, dass der Bot noch nicht aktiv in handelbarem Umfang arbeitet oder dass die Datenbank keine aktiven Transaktionen enthält.

**Fehlende Informationen:**
- Keine Informationen vorhanden, um spezifische Fehlereinfüllungen oder fehlende Daten zu identifizieren.

**Verpasste oder falsch gehandelte Bewegungen:**
- Keine Informationen vorhanden, um spezifische Kursbewegungen zu identifizieren, die verpasst wurden.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +3.9 %, Rohöl Brent (BZ=F) +3.3 %, Weizen (ZW=F) +5.8 %, Gold (GC=F) -0.7 %, Erdgas (NG=F) -11.0 %, Volatilitätsindex VIX (^VIX) -25.2 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -1.0 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | negativ | Der aktuelle Trend ist eher negativ, da NVDA einen signifikanten Anstieg von 10.73% in den letzten fünf Tagen registriert hat. Zudem weisen Schlagzeilen auf potenzielle Risiken hin, insbesondere in Bezug auf die AI-Chip-Schulden von SpaceX und Warnungen über AI-Valuierungsoverheating von Paul Isaac. Zusätzlich besteht die Gefahr eines möglichen Abkommens von Microsoft, das potenziell für die Börse negativ wirken könnte. | MSFT, AMZN, INTC, APPL, CL=F, Semikonductoren-Markt, Technologie-Industrie, Cloud-Dienste, Geopolitik |

## Ideen des Sprachmodells

Hier sind einige neue Strategie-Ideen, basierend auf den vorhandenen Daten und der Fehlersuche, sowie der Beobachtung, dass der Bot noch nicht aktuell genug ist, um Handelsbewegungen zu erkennen.

- rsi_reversion(2, 10, 80): Für die aktuellsten Trends mit einem RSI-Verfall, der in der Anfangsphase stark sein kann.
- sma_cross(20, 100): Eine einfache SMA-Kreuzung für längere Trends, die möglicherweise nicht in den vorhandenen Strategien abgedeckt sind.
- trend_rsi(2, 20, 60, 150): Für langfristige Trends, die sich langsam entwickeln, können diese Parameter besser aufnehmen.
- rsi_reversion(14, 30, 68): Eine konsistente Anwendung des RSI-Verfalls, um in den zukünftigen Trends zu investieren, bei denen eine Kursinkreisung zu erwarten ist.
- trend_rsi(2, 30, 75, 120): Für eine genauere Abgrenzung der Trends, die sich langsam entwickeln, können diese Parameter besser aufnehmen.
- sma_cross(10, 150): Eine längere Langschnell-Kreuzung, die sich gut für Langfristinvestitionen eignet.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
