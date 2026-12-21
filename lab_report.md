# Laborbericht 2026-12-21 15:50 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -3.2 | 0.75 / 0.10 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -13.0 | 0.13 / -0.56 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Die Strategie sollte dynamischer sein und auf kurzfristigen Kursbewegungen reagieren.
- Es ist wichtig, sich an externen Ereignissen und Nachrichten zu orientieren, um Handlungsanweisungen zu erhalten.

**Fehlende Informationen:**
- Termine wie Quartalszahlen und Makrodaten könnten die Strategie weiter verbessern.
- Spezifische AI-Entwicklungen und ihre Auswirkungen auf Unternehmen sollten detaillierter analysiert werden.

**Verpasste oder falsch gehandelte Bewegungen:**
- AAPL: Schlagzeilen beziehen sich auf selten Erdöhränder, die keine direkte Beziehung zu Apple haben. Die Strategie hätte flexibler sein sollen, um diese Indikatoren zu berücksichtigen.
- NVDA: Unsicherheiten bezüglich AI-Projekte könnten kurzfristig negative Auswirkungen haben. Die Strategie hätte die potenziellen negativen Auswirkungen besser abwägen sollen.
- ANT: Warnung von Dan Niles über potenzielle Verluste bei Nvidia könnte zu negativen Auswirkungen auf AI-Infrastruktur-Verbrauch führen. Die Strategie hätte diese Anzeichen früher berücksichtigen sollen.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.2 %, Rohöl Brent (BZ=F) +4.4 %, Weizen (ZW=F) +5.9 %, Gold (GC=F) -1.4 %, Erdgas (NG=F) -11.8 %, Volatilitätsindex VIX (^VIX) -29.8 %, US-Zinsen 10 Jahre (^TNX) +3.4 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | positiv | Die Aktie NVIDIA (NVDA) profitiert möglicherweise von einem starkeren Trend in der Technologie-Branche, insbesondere in Bezug auf KI-Technologien. Neben positiven Schlagzeilen gibt es auch wachsende Anliegen in der Branche, die KI-Technologien fördern, wie beispielsweise die Optimismus über KI in Asien. Die niedrige Zinsrendite und die stärkere Volatilität könnten ebenfalls positiv auswirken. | AMD, MSFT, GOOGL, AAPL, INTC, Semikondensator-Markt, Technologie-Branche, Wirtschaftswachstum, Geopolitische Spannungen |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und den durchgeführten Nachbetrachtungen, zeichnet sich ein Trend nach mehr Flexibilität und einem stärkeren Fokus auf makroökonomische und spezifische Unternehmensereignisse ab.

- rsi_reversion(5, 15, 75): Optimiertes Kompromiss zwischen über- und unterschreiten des RSI-Wertes.
- trend_rsi(2, 10, 65, 90): Verbessertes Verhalten auf steigenden Trends.
- sma_cross(10, 100): Schnellere Kritzelei von SMA-Zeilen für rasche Reaktion.
- rsi_reversion(2, 20, 85): Optimiertes Verhalten im extrem aufwärts gerichteten Markt.
- trend_rsi(2, 25, 60, 120): Verbesserte Reaktion auf seltene, aber starke Trends.
- rsi_reversion(2, 10, 70): Verbesserte Reaktion im volatilen Markt.
- sma_cross(5, 50): Optimierung der Kritzelei für einen schnelleren Ein- und Ausgang.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
