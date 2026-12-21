# Laborbericht 2026-12-21 17:35 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -3.2 | 0.75 / 0.10 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.2 | 0.13 / -0.63 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Inaktive Nachrichten sollten besser überprüft werden, um Unabsichtlichkeiten zu vermeiden.
- Fehlende Markttrends oder signifikante Kursbewegungen in der Datenanalyse werden ignoriert.
- Die Überprüfung von strukturellen Änderungen und geopolitischen Spannungen ist notwendig, um zu vermeiden, dass solche Faktoren die Strategie falsch beeinflussen.
- Die Analyse von Nachrichten sollte den Fokus auf direkten Einfluss auf den Kurs richten, um Zeit und Ressourcen effizient einzusetzen.

**Fehlende Informationen:**
- Konkrete Kursbewegungen und marktrelevanten Ereignisse, die die Strategie beeinflussen könnten.
- Spezifische Informationen über strukturelle Änderungen und geopolitische Faktoren, die die zukünftige Marktposition von Unternehmen beeinflussen.

**Verpasste oder falsch gehandelte Bewegungen:**
- XOM: Inaktivität der Nachrichten, trotz potenzieller Marktreaktionen auf hypothetische Einnahmen.
- META: Unabsichtliche Ignorierung der Schlagzeile, obwohl sie keine Kursrelevanz hat.
- NVDA: Fehlende Überprüfung der strukturellen Änderungen und geopolitischen Spannungen, die die zukünftige Marktposition beeinflussen.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.6 %, Rohöl Brent (BZ=F) +3.7 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.4 %, Erdgas (NG=F) -11.3 %, Volatilitätsindex VIX (^VIX) -27.1 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | negativ | Die Schlagzeilen deuten auf mögliche Herausforderungen hin, die Nvidia in den kommenden Wochen zu meistern hat. Neben den positiven Kursentwicklungen der vergangenen 5 Tage (14.49%) besteht ein Risiko durch Geopolitik und Abhängigkeiten von anderen Unternehmen, insbesondere AMD und Microsoft. | AMD, MSFT, GOOGL, INTC, CL=F, 半導体短缺, 科技股表现, 半导体行业动态, 全球经济增长 |

## Ideen des Sprachmodells

Betrachtet die Ergebnisse und Lehren, identifizieren wir potenzielle Verbesserungen der Strategie, um Sensibilität gegenüber Kursbewegungen in der Cloud-Industrie und AI-Technologien zu erhöhen.

- rsi_reversion(2, 10, 90): Erhöht die Sensibilität gegenüber kurzfristigen Kursbewegungen in volatilen Szenarien.
- trend_rsi(2, 10, 55, 80): Verbessert die Handhabung von Kursbewegungen in stabilen und starken Trends.
- rsi_reversion(10, 30, 60): Verbessert die Performance in stabilen und langfristig aufsteigenden Marktlagen.
- trend_rsi(3, 15, 75, 100): Verbessert die Handhabung von Kursbewegungen in starken Trends und volatilen Szenarien.
- rsi_reversion(5, 20, 80): Verbessert die Reaktion auf kurzfristige Kursbewegungen in starken Trends.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
