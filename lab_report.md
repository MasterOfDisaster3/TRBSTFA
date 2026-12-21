# Laborbericht 2026-12-21 18:55 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -18.9 | 0.28 / -0.98 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Bestehende Strategie bleibt besser |
| MSFT | abwaerts | behalten | trend_rsi(2, 10, 86, 75) | 11.0 | 27.1 | 1.46 / 1.10 | 0/1 im Plus (-0.9, –, –, –) | Kein besserer Kandidat gefunden |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 10, 56) | 11.2 | -10.1 | 1.43 / -0.59 | 2/3 im Plus (-0.5, –, +11.1, +0.1) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |
| AMZN | aufwaerts | behalten | rsi_reversion(4, 25, 70) | 22.0 | -19.0 | 1.16 / -0.54 | 2/3 im Plus (–, +11.7, +1.1, -4.8) | Kein besserer Kandidat gefunden |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Kursrückgänge ohne sichtbare Gründe sollten nicht als Anhaltspunkte für nachkaufen interpretiert werden, sondern weiter beobachtet werden.
- Strategien sollten auf langfristigen Trends basieren, nicht auf kurzfristigen Kursbewegungen.
- Die Analyse von Nachrichtentexten muss präzise sein, um nicht auf irreführende Informationen zu reagieren.
- Geopolitische Unsicherheiten und energiebezogene Faktoren sollten als relevante Faktoren in der Strategie integriert werden.

**Fehlende Informationen:**
- Termine wie Quartalszahlen oder Makrodaten fehlen, die das Umfeld der Aktien weiter verstehen helfen könnten.

**Verpasste oder falsch gehandelte Bewegungen:**
- GOOGL: Die Nachrichten waren nicht direkt relevant für GOOGL, daher wurde die Strategie nicht geändert.
- AMZN: Die Nachrichten betrafen andere Unternehmen, also wurde die Strategie nicht geändert.
- NVDA: Die Nachrichten konnten nicht als relevante Kursbewegung interpretiert werden, daher blieb die Strategie unverändert.
- SPY: Keine relevanten Nachrichten existierten, daher blieb die Strategie unverändert.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.2 %, Rohöl Brent (BZ=F) +4.2 %, Weizen (ZW=F) +5.7 %, Gold (GC=F) -1.3 %, Erdgas (NG=F) -11.2 %, Volatilitätsindex VIX (^VIX) -30.3 %, US-Zinsen 10 Jahre (^TNX) +3.2 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | neutral | Die Aktie MSFT zeigte in den letzten fünf Tagen einen positiven Trend, trotz der gemischten Schlagzeilen. Das makroökonomische Szenario zeigt einige Unsicherheiten, insbesondere in Bezug auf Erdgaspreise, was einen möglichen negativen Einfluss auf die Aktie haben könnte. | INTC, AMZN, GOOGL, FB, CL=F, Semiconductor Sector, Cloud Services Market, Economic Growth, Monetary Policy |
| AMZN | neutral | Die Makro-Marktindikatoren weisen weder deutlich positive noch negative Trends auf, was die Aktie von Amazon neutral aussehe. Neben positiven Trends in den Schlagzeilen sind auch kritische Anmerkungen zu AI-Innovationen und möglichen Risiken vorhanden. | AMZN.DE, GOOGL, NFLX, INTC, CL=F, Semiconductor shortages, E-commerce trends, Cloud computing market, Remote work impacts |

## Ideen des Sprachmodells

Die aktuellen Strategien scheinen stabil und haben in den Test- und Paper-Trading-Szenarien gute Ergebnisse erzielt. Allerdings gibt es Raum für Verbesserungen, insbesondere durch eine schnellere Reaktion auf Kursbewegungen und ein besseres Verständnis des allgemeinen Marktumfelds, das durch makroökonomische Indikatoren und spezifische Ereignisse unterstützt werden kann. Hier sind einige neue Vorschläge für Strategien, die diese Aspekte berücksichtigen.


Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
