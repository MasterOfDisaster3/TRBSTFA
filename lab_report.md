# Laborbericht 2026-12-21 14:39 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | aufwaerts | behalten | rsi_reversion(5, 20, 70) | 9.4 | 8.9 | 0.69 / 0.42 | 3/3 im Plus (–, +8.6, +12.8, +1.9) | Weiterhin bester Kandidat |
| AAPL | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AAPL | volatil | neu | rsi_reversion(2, 15, 60) | 9.2 | 19.6 | 2.02 / 1.78 | 2/2 im Plus (–, –, +2.6, +0.5) | Neu ins Repertoire aufgenommen |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -18.9 | 0.28 / -0.98 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Bestehende Strategie bleibt besser |
| MSFT | abwaerts | verbessert | trend_rsi(2, 10, 86, 75) | 11.0 | 27.1 | 1.46 / 1.10 | 0/1 im Plus (-0.9, –, –, –) | Ersetzt trend_rsi(2, 10, 60, 75) |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 20, 62) | 6.9 | -9.8 | 0.79 / -0.57 | 2/3 im Plus (-2.5, –, +12.5, +1.0) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Die Schlagzeilen und Nachrichten sollten genauer analysiert werden, um relevante Informationen für die Handelsstrategie zu extrahieren.
- Die Kursbewegungen der großen Aktien wurden nicht korrekt erkannt, was zu einem PnL von 0 führt.
- Eine stärkere Integration von Makrodaten und spezifischen Nachrichten in die Handelsstrategie ist notwendig, um besser gezielt zu handeln.
- Die Strategie sollte flexibler sein, um auf plötzliche Kursbewegungen wie die bei Meta reagieren zu können.

**Fehlende Informationen:**
- Quartalszahlen
- Makrodaten
- Sektortrends

**Verpasste oder falsch gehandelte Bewegungen:**
- META: Panikverkauf durch unzureichende Reaktion auf den starken Kursrückgang.
- SPY: Fehlen relevante Informationen über Marktstimmung und Panikverkauf.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.3 %, Rohöl Brent (BZ=F) +4.5 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.3 %, Erdgas (NG=F) -11.1 %, Volatilitätsindex VIX (^VIX) -29.6 %, US-Zinsen 10 Jahre (^TNX) +3.5 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AAPL | positiv | Die Schlagzeilen deuten auf positive Entwicklungsmöglichkeiten hin, insbesondere im Bereich der Technologie, was auch die 5-Tage-Performance von Apple (AAPL) unterstützt. Zusätzlich haben Unternehmen wie Microsoft (MSFT) und Google (GOOGL) positive Trends, die den Markt für Apple positiv beeinflussen könnten. | MSFT, AMZN, GOOGL, TSLA, NVDA, Semikundenschach, Technologie-Markt, E-ECommerce, Elektrofahrzeuge |
| MSFT | positiv | Microsoft profitiert von der stärksten Ansteiger-Rate unter den betrachteten Aktien, was eine positive Entwicklung zeigt. Geopolitische Risiken sind gering, und die Schlagzeilen deuten auf zukünftige Chancen hin. | INTC, AMZN, ADBE, APPL, CL=F, Semikundenschäume, E-Commerce, Software-Markt, Apple |

## Ideen des Sprachmodells

Betrachtet werden sollten strategische Anpassungen, um die Handelschancen zu verbessern, insbesondere durch die Berücksichtigung von Makrodaten, Sektortrends und Nachrichten. Flexibilität der Strategie ist ebenfalls entscheidend, um plötzliche Kursbewegungen wie bei Meta zu meistern.

- rsi_reversion(2, 15, 60): Optimiertes Wiederkehren des RSI an Kriticalitätsniveaus
- trend_rsi(3, 20, 75, 150): Erhöhter Trend-RSI mit längeren Trend-Filtern
- sma_cross(5, 200): Kürzere Kürzungsperiode für schnelleres Handeln
- rsi_reversion(10, 25, 80): Erhöhte RSI-Periode für längere Kursbewegungen
- trend_rsi(2, 10, 55, 75): Kürzere RSI-Periode mit kürzeren Trend-Filtern
- sma_cross(15, 120): Mittlere Kürzungsperiode für Balance zwischen Geschwindigkeit und Stabilität
- rsi_reversion(5, 20, 60): Optimierte Wiederkehren des RSI an Kriticalitätsniveaus

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
