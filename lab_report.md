# Laborbericht 2026-12-21 14:48 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMZN | aufwaerts | behalten | trend_rsi(3, 20, 70, 200) | 16.9 | -19.0 | 0.91 / -0.54 | 2/3 im Plus (–, +12.8, +5.6, -1.9) | Kein besserer Kandidat gefunden |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Vermeidung unnötiger Handelsaktivitäten, da sie die Gebühren und Risiken erhöhen können.
- Auffangen von Panikverkaufs- oder Panikkaufs-Chancen bei signifikanten Kursrückgangen.
- Berücksichtigung geopolitischer und technologischer Entwicklungen bei wichtigen Unternehmen.
- Regelmäßige Überprüfung der Strategie um eventuelle Anpassungen vorzunehmen.
- Betrachten der makroökonomischen Indikatoren, um die Verbindung von makroökonomischen Trends zu Aktien zu verstehen.

**Fehlende Informationen:**
- Quartalszahlen und andere künftige finanzielle Prognosen
- Spezifische Marktreaktionen und politische Ereignisse
- Sektortrends und spezifische Konkurrenzinformationen

**Verpasste oder falsch gehandelte Bewegungen:**
- MSFT: Geopolitische und technologische Entwicklungen könnten die Geschäftsprospekte stark beeinflussen.
- ANT: Air-Pockets in AI-Infrastruktur-Verbrauch und negative Entwicklung bei OpenAI.
- AMZN: Potentielle Auswirkungen von Nuklearbündnissen und Studien.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.3 %, Rohöl Brent (BZ=F) +4.5 %, Weizen (ZW=F) +5.8 %, Gold (GC=F) -1.2 %, Erdgas (NG=F) -11.4 %, Volatilitätsindex VIX (^VIX) -30.1 %, US-Zinsen 10 Jahre (^TNX) +3.4 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AMZN | positiv | Amazon profitiert möglicherweise von einem nuklearen Energieprojekt und hat positive Prognosen von Analysten. Die Technologie-Sektore sind auch positiv gestimmt, was Amazon zu Gunsten ziehen könnte. | AMZN.DE, NFLX, GOOGL, FB, CL=F, Konzernzusammenschlüsse, Streaming-Markt, Kaufhäuser, Digitale Werbung |

## Ideen des Sprachmodells

Basisstrategien wie RSI-Reversion und SMACross haben gezeigt, dass sie sich in verschiedenen Marktphasen auf unterschiedliche Weise verhalten können. Um die Strategie zu verbessern, sollten wir diese Bausteine flexibil gestalten und zusätzliche Informationen integrieren, um bessere Handlungen zu ermöglichen.


Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
