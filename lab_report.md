# Laborbericht 2026-12-21 12:13 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -2.9 | 0.75 / 0.11 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Bestehende Strategie bleibt besser |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine trades abgeschlossen, was ein deutliches Indiz dafür ist, dass er möglicherweise in der Handhabung oder der Analyse der Daten Schwierigkeiten hatte.
- Da der Gesamtertrag 0 ist, deutet dies darauf hin, dass der Bot in der Handhabung seiner Strategien nicht erfolgreich war.

**Fehlende Informationen:**
- Es fehlen wichtige Informationen wie Quartalszahlen, Makrodaten und Sektortrends, die wahrscheinlich für die erfolgreiche Handhabung von Aktien entscheidend wären.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Der Bot hat keine großen Kursbewegungen verpasst, da keine existieren, aber er hat auch keine trades abgeschlossen, was bedeutet, dass er möglicherweise Schwierigkeiten hatte, die richtigen Zeiten für Handel zu identifizieren.
- Ursache: Möglicherweise fehlen ihm wichtige Informationen oder hat er Schwierigkeiten mit der Datenanalyse.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.5 %, Rohöl Brent (BZ=F) +3.8 %, Weizen (ZW=F) +5.5 %, Gold (GC=F) -0.9 %, Erdgas (NG=F) -10.3 %, Volatilitätsindex VIX (^VIX) -28.6 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | negativ | Die Schlagzeilen deuten auf wachsende Sorgen hin, die in den zuletzt 5 Tagen gemeldet wurden. Zudem zeigt der Aktienkurs von -10.26% für Erdgas einen signifikanten Abfall, was die Wirtschafts- und Marktbedingungen negativ beeinflusst. Auch die Schlagzeile 'Jefferies Has a Surprising Message for Nvidia Stock Investors' deutet auf potenzielle negative Entwicklungen hin. | TSLA, MSFT, AMD, INTC, CL=F, Elektronikindustrie, Autofahrzeugsektoren, Technologie-Markt, Semikondensatoren |

## Ideen des Sprachmodells

Betrachtet die Ergebnisse und Tendenzen, wird vorgeschlagen, Strategien, die häufigere Handelshandhabung und die Berücksichtigung von Makrodaten und Quartalszahlen zu integrieren, um das Modell zu verbessern.

- rsi_reversion(2, 15, 70): Kurze Zeiträume und hohe Sensitivität für Verkaufs- und Kaufsignalen könnten zu häufigeren und profitablen Transaktionen führen.
- trend_rsi(3, 15, 65, 120): Mittlere Zeiträume und hohe Sensitivität könnten zu stärkeren Trends und besseren Handelssignalen führen.
- sma_cross(15, 200): Langfristiger Schnell-SMA kann zu stärkeren Kursbewegungen führen und mehr Gewinnchancen eröffnen.
- trend_rsi(5, 20, 70, 250): Erhöhte Anzahl der Tageskursbewegungen könnte zu besserem Timing und besseren Transaktionen führen.
- rsi_reversion(3, 20, 80): Kurze Zeiträume und hohe Sensitivität könnten zu häufigeren und profitablen Transaktionen führen.
- sma_cross(10, 150): Mittelwerte Zeiträume könnten zu stärkeren Kursbewegungen führen und mehr Gewinnchancen eröffnen.
- trend_rsi(4, 20, 75, 100): Kurze Zeiträume und hohe Sensitivität könnten zu häufigeren und profitablen Transaktionen führen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
