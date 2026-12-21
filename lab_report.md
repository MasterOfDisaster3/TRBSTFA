# Laborbericht 2026-12-21 22:05 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -18.9 | 0.28 / -0.98 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Bestehende Strategie bleibt besser |
| MSFT | abwaerts | behalten | trend_rsi(2, 10, 86, 75) | 11.0 | 27.1 | 1.46 / 1.10 | 0/1 im Plus (-0.9, –, –, –) | Kein besserer Kandidat gefunden |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 10, 56) | 11.2 | -10.4 | 1.43 / -0.61 | 2/3 im Plus (-0.5, –, +10.6, +2.0) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |
| META | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | behalten | rsi_reversion(2, 20, 40) | 21.9 | 24.4 | 1.12 / 0.77 | 1/1 im Plus (+14.2, –, –, –) | Weiterhin bester Kandidat |
| META | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | volatil | behalten | trend_rsi(2, 30, 70, 100) | 0.3 | -0.4 | 0.66 / -0.01 | 1/1 im Plus (–, +1.4, –, –) | Kein besserer Kandidat gefunden |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine geschlossenen Trades, was darauf hindeutet, dass keine handelbaren Kursbewegungen festgegriffen wurden. Dies deutet möglicherweise auf eine zu vorsichtige oder zu unpräzise Strategie hin.
- Für die Aktie MSFT wurde eine unlogische Anweisung gegeben, die Strategie neu zu prüfen, ohne spezifische Gründe. Dies ist ineffektiv und sollte vermeidbar sein.
- Für GOOGL und META wurde eine Entscheidung getroffen, die Strategie unverändert zu lassen, obwohl dies auf mögliche relevante Nachrichten basiert. Die Bot sollte darauf trainiert werden, relevante Nachrichten auch zu berücksichtigen, selbst wenn sie nicht direkt relevant für die Strategie erscheinen

**Fehlende Informationen:**
- Fehlen spezifische Daten über die Firma Anthropic, die die Nachrichten betreffen, was die Entscheidung für ANTP und ANTN verbessern könnte.
- Es fehlen termine wie Quartalszahlen und Makrodaten, die einen tieferen Einblick in die wirtschaftlichen Entwicklungen und die potenziellen Auswirkungen auf die Börsenpositionen bieten könnten.

**Verpasste oder falsch gehandelte Bewegungen:**
- ANTP: Die Nachrichten über eine starker Kursrückgang aus Panik oder Marktstimmung sollten genutzt werden, um Positionen zu eröffnen, da die Unternehmensprobleme nicht nachhaltig sind.
- META: Geopolitische Unsicherheiten und technologische Abhängigkeiten sind relevant für die Strategie und sollten berücksichtigt werden, um eventuelle Schwankungen vorzubeuten.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.5 %, Rohöl Brent (BZ=F) +4.7 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.5 %, Erdgas (NG=F) -11.6 %, Volatilitätsindex VIX (^VIX) -30.9 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | neutral | Die aktuellen Makroindikatoren weisen eine gemischte Dynamik auf, mit steigenden Rohstoffpreisen und niedrigeren Zinsen, was für Microsoft insgesamt neutrale Auswirkungen haben könnte. Die Schlagzeilen zeigen gemischte Entwicklungen, mit positiven und negativen Aspekten für den Markt. Microsoft selbst hat eine positive Trendbewegung in den letzten 5 Tagen. | INTC, GOOGL, AMZN, NVDA, AAPL, Semikundenschatten, Suchmaschinenmarkt, Cloud-Dienste, Einkommenssteuerreform |
| META | neutral | Die aktuellen Entwicklungstrends sind ausgewogen, mit einige positiven und negative Indikatoren. Die kürzliche Ansteigerung von Meta war stark, aber es gibt auch einige Risiken, insbesondere die mögliche Nachwirkung von Zinskürzungen und wachsende Konkurrenz. | FB, AMZN, NFLX, AAPL, GOOGL, Apple, Cloud Services, Advertising Market, Enterprise Software |

## Ideen des Sprachmodells

Die Strategie-Berater sieht die Vor- und Nachteile der bisherigen Strategien und schlägt neue Vorschläge mit deutlichem Fokus auf die Verbesserung der Schlagzeilenanalyse und die Berücksichtigung von Makro-Indikatoren.

- trend_rsi(2, 20, 60, 100): Verbesserte Trenderkennung, um Kursbewegungen auf Panikmärsche zu reagieren.
- rsi_reversion(3, 15, 50): Kurze RSI-Reversionen, um schnell handelbare Kursbewegungen zu erkennen.
- sma_cross(6, 200): Langfristige SMA-Kreuzungen, um makroökonomische Trends zu berücksichtigen.
- rsi_reversion(5, 30, 60): Logischer Kursbewegungsansatz, um schnell handelbare Kursbewegungen aufzufangen.
- trend_rsi(2, 10, 70, 100): Verbesserte Trenderkennung für Kursbewegungen auf Panikmärsche.
- rsi_reversion(4, 25, 60): Erhöhte Sensitivität für kurzfristige RSI-Reversionen.
- trend_rsi(2, 10, 80, 100): Verbesserte Trenderkennung, um Kursbewegungen auf Panikmärsche zu erkennen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
