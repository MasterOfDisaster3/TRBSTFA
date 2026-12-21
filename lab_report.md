# Laborbericht 2026-12-21 22:35 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GOOGL | aufwaerts | behalten | rsi_reversion(14, 30, 65) | 22.4 | 29.4 | 2.17 / 0.89 | 2/2 im Plus (–, –, +5.2, +0.5) | Bestehende Strategie bleibt besser |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 88) | 6.2 | -1.8 | 0.96 / -0.15 | 2/2 im Plus (+16.7, –, –, +14.5) | Bestehende Strategie bleibt besser |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | behalten | rsi_reversion(3, 20, 65) | 18.1 | -2.9 | 1.41 / -0.13 | 1/1 im Plus (–, –, –, +3.6) | Bestehende Strategie bleibt besser |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot zeigt keine klaren Handelssignale, da die Nachrichten meistens nicht direkt auf die betroffenen Aktien verweisen.
- Makroökonomische Indikatoren und geopolitische Unsicherheiten haben keinen direkten Einfluss auf die Handelsentscheidungen.
- Fehlende spezifische Nachrichten über spezifische Unternehmen führen zu einer erweiterten Auffrischung der Strategie.

**Fehlende Informationen:**
- Mehr spezifische Nachrichten über spezifische Unternehmen und ihre Strategien
- Kurzfristige und langfristige Makroökonomische Indikatoren
- Termine wie Quartalszahlen und Sektortrends

**Verpasste oder falsch gehandelte Bewegungen:**
- NVDA: Keine klare Nachricht, die den Markt beeinflusst
- AMZN: Langfristige Herausforderungen, keine direkten Handlungsempfehlungen
- GOOGL: Anthropic und OpenAI, keine direkten Einflüsse
- META: Geopolitische und technologische Abhängigkeiten, keine aktuellen Anhaltspunkte
- MSFT: Keine relevanten Nachrichten
- ANT: Negativität über Anthropic, positive Entwicklungen für Anthropic nicht berücksichtigt
- KO: Geschäftsupdate, nicht direkt relevant
- SPY: Personale Finanzstrategie, keine relevanten Informationen

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.5 %, Rohöl Brent (BZ=F) +4.7 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.5 %, Erdgas (NG=F) -11.6 %, Volatilitätsindex VIX (^VIX) -30.9 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| GOOGL | positiv | Die Aktie Google (GOOGL) profitiert von positiven Schlagzeilen über neue AI-Modelle und positiven Kursentwicklungen. Das makroökonomische Szenario ist neutral, da es keine deutlichen Trends in Richtung inflationärer oder deflationärer Entwicklung gibt. | GOOGL, AMZN, MSFT, FB, INTC, Währung, Trade Krieg, Digitaler Marketingsegmentierung, Cloud-Rechnungszahlungen |

## Ideen des Sprachmodells

Basis für die Überlegungen ist die Analyse der verfügbaren Strategien mit deren Ergebnissen, die bereits getestet wurden. Dabei wurden kritische Punkte identifiziert, darunter die fehlende Praxis relevanter Nachrichten und die Unvollständigkeit der Makroökonomischen Indikatoren.

- trend_rsi(2, 10, 70, 100): Die vorliegende Strategie hat einen hohen Sharpe-Verhältnis und präzise Handlungsanweisungen bei Kursbewegungen.
- rsi_reversion(2, 15, 80): Eine Anpassung der RSI-Perioden kann zu weiteren Verbesserungen bei volatilen Aktien führen.
- sma_cross(5, 50): Die Kombination von Kurz- und Langfrist-SMA kann kürzere Trends besser erkennen.
- trend_rsi(2, 20, 75, 100): Eine längere Trend-Periode kann bessere Ergebnisse bei langfristigen Tendenzbewegungen liefern.
- rsi_reversion(3, 20, 55): Eine Anpassung der Käufereingrenzung kann die Sensitivität der Strategie verbessern.
- sma_cross(10, 200): Die Kombination von Kurz- und Langfrist-SMA kann Kürzere Trends besser erkennen.
- trend_rsi(3, 20, 70, 100): Eine Kombination von Trend- und RSI-Indikatoren kann bei langfristigen Trends effektiv sein.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
