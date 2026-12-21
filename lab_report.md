# Laborbericht 2026-12-21 11:29 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | verbessert | trend_rsi(2, 15, 60, 72) | 13.0 | -2.9 | 0.75 / 0.11 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Ersetzt trend_rsi(2, 10, 56, 160) |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Keine abgeschlossenen Trade, aber PnL Total = 0, könnte auf einen fehlerhaften Befehl oder eine unbehandelte Situation hinweisen.
- Keine großen Kursbewegungen, aber auch keine verpassten oder falsifizierten Trade, könnte darauf hindeuten, dass der Bot aktuell keine relevanten Kursbewegungen erkannt hat.

**Fehlende Informationen:**
- Keine Nachrichten in den Daten, könnten wichtige Ereignisse oder Trends verpasst werden, wenn relevante Nachrichten nicht berücksichtigt werden.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Fehlen relevante Kursbewegungen, kann darauf hindeuten, dass der Bot fehlende Informationen oder nicht optimale Regeln hat.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.1 %, Rohöl Brent (BZ=F) +3.7 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -0.7 %, Erdgas (NG=F) -10.2 %, Volatilitätsindex VIX (^VIX) -27.8 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | positiv | Die aktuelle Entwicklung der Aktie Nvidia (NVDA) zeigt positive Trends, wobei die KI-Märkte und der Chipsektor im Allgemeinen aufsteigen. Das in den Schlagzeilen erwähnte Wachstum in nur sechs Tagen deutet auf starke Anträge hin. Das Verbundungspotential mit AMD, Microsoft und Intel sowie die breiten Anwendungen in der KI-Technologie lassen zuversichtliche Prognosen zu. | AMD, MSFT, INTC, GAAN, Chipmärkte, Technologie, Gewinneprozentsätze, Geopolitik |

## Ideen des Sprachmodells

Die Strategie-Bot-Tests haben gezeigt, dass einige Strategien wie RSI-Reversion und SMA-Cross-Over gut im Test und Paper-Trading funktionieren, während andere Strategien wie Breakout oder Trend-RSI weniger Erfolg hatten. Allerdings wurden keine geschlossenen Trades, und es gibt keine großen Kursbewegungen, die verpasst wurden. Dies deutet darauf hin, dass der Bot möglicherweise nicht effektiv genug handelt oder dass er auf die aktuellen Marktbedingungen nicht ordnungsgemäß abgestimmt ist. Die fehlenden Nachrichten und relevante Ereignisse könnten wichtige Einflussfaktoren fehlen.

- rsi_reversion(2, 10, 40): Verringere die Einstiegspunktperiode und den Verkaufs-Punkter zu optimieren.
- trend_rsi(2, 15, 60, 90): Verringere die Einstiegstagsperiode und erhöhe den Verkaufs-Punkt um Flexibilität zu gewinnen.
- trend_rsi(3, 20, 80, 100): Erhöhen der Verkaufs-Punkter, um langfristigere Trends besser zu erfassen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
