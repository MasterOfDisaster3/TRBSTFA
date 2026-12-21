# Laborbericht 2026-12-21 11:44 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -17.9 | 0.28 / -0.93 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Bestehende Strategie bleibt besser |
| MSFT | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | seitwaerts | behalten | rsi_reversion(5, 30, 40) | 6.8 | -11.5 | 0.84 / -0.69 | 3/3 im Plus (+0.2, –, +9.7, +2.0) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Bestehende Strategie bleibt besser |
| SPY | aufwaerts | behalten | trend_rsi(5, 20, 62, 125) | 4.6 | 5.9 | 1.03 / 0.45 | 3/4 im Plus (+0.5, +3.0, +6.5, -1.1) | Bestehende Strategie bleibt besser |
| SPY | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | volatil | neu | rsi_reversion(2, 20, 80) | 3.6 | -1.5 | 0.42 / -0.11 | 1/2 im Plus (–, –, +3.6, -1.5) | Neu ins Repertoire aufgenommen |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- keine Gewinne durch fehlende Trade-Aktivitäten
- keine Gebühren wurden gezahlt

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.5 %, Rohöl Brent (BZ=F) +3.9 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -0.7 %, Erdgas (NG=F) -10.5 %, Volatilitätsindex VIX (^VIX) -28.0 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | neutral | Der aktuelle Markt und die Gesamtlage sind momentan ausgewogen, da positive Faktoren wie die steigenden Aktienkurse von Microsoft und das positive Kursgewinnungspotenzial bei den verbundenen Unternehmen wie Intel und Google auf der einen Seite und negative Faktoren wie die fallenden Rohstoffpreise und die zunehmende Geopolitik auf der anderen Seite wirken. | INTC, GOOGL, AMZN, META, CL=F, Russland-Ukraine-Konflikt, Inflation, Zinsen |
| SPY | neutral | Der Makro-Markt zeiget gemischte Trends, mit einigen steigenden Preisen wie Rohöl und Weizen, und einen signifikanten Fall von Erdgas. Das VIX, ein Indikator für Marktvorsorge, ist stark abgesunken, was die Gemütlichkeit des Marktes unterstützt. Die Sektorenspezifischen Themen und die Aktien des S&P 500 deuten auf eine Mischung von positiven und negativen Faktoren hin, was eine neutral-biasede Einschätzung für die kommenden Wochen rechtfertigt. | GOOG, AMZN, MSFT, AAPL, TLT, Technologie-Sektoren, Digitalisierung, Cloud-Dienste, Künstliche Intelligenz |

## Ideen des Sprachmodells

Es zeigt sich, dass der Bot in vielen Fällen keine Gewinne erzielt hat, was auf ineffektive Handelslogik hinweist. Es fehlen große Kursbewegungen und geschlossene Trades, sodass die Leistung des Bots nicht prüfbar ist. Basierend auf den bisherigen Ergebnissen sind neue Strategie-Ideen vorgeschlagen, die eine bessere Reaktion auf marktbedingte Ereignisse erlauben.

- rsi_reversion(2, 20, 80): Erweiterung der RSI-Periode für eine bessere Reaktion auf marktbedingte Ereignisse.
- trend_rsi(2, 10, 60, 150): Erweiterung der RSI-Periode und Verkaufsperiode, um bessere Trends zu erkennen.
- sma_cross(5, 150): Kürzerer Schnell-SMA mit längeren Langsam-SMAs, um schnellere Kursänderungen zu erkennen.
- rsi_reversion(15, 40, 75): Verwendung längerer RSI-Periode, um starke Marktbewegungen zu erkennen.
- trend_rsi(3, 15, 75, 200): Bessere Reaktion auf langfristige Trends durch Verlängerung der RSI-Periode und Verkaufsperiode.
- sma_cross(10, 200): Bessere Verbindung von kurzfristigen Kursänderungen und langfristigen Trends.
- rsi_reversion(5, 30, 65): Kurze RSI-Periode, um schnelle Marktreaktionen zu erkennen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
