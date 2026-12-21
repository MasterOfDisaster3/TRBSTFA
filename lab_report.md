# Laborbericht 2026-12-21 16:05 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMZN | aufwaerts | verbessert | rsi_reversion(4, 25, 70) | 22.0 | -18.9 | 1.16 / -0.54 | 2/3 im Plus (–, +11.7, +1.1, -4.8) | Ersetzt trend_rsi(3, 20, 70, 200) |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Gebühren sind im Verhältnis zum Ergebnis vertretbar, da keine Transaktionen ausgeführt wurden.
- Unsicherheitsmeldungen sollten genau analysiert werden, um keine Kursbewegungen zu verpassen.

**Fehlende Informationen:**
- Termine wie Quartalszahlen oder Sektortrendinformationen könnten hilfreich sein, um eine umfassendere Einschätzung der aktuellen Marktsituation zu ermöglichen.

**Verpasste oder falsch gehandelte Bewegungen:**
- ANT: Die Ankündigung des Kondensationsballons an AI-Infrastruktur-Verbrauch war eine Kursbewegung, die verpasst wurde.
- NVDA: Die Unsicherheit durch mögliche Strafverfolgung und Regulierungsanpassungen war eine wichtige Information, die nicht korrekt erfasst wurde.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.0 %, Rohöl Brent (BZ=F) +4.1 %, Weizen (ZW=F) +6.0 %, Gold (GC=F) -1.2 %, Erdgas (NG=F) -12.2 %, Volatilitätsindex VIX (^VIX) -30.3 %, US-Zinsen 10 Jahre (^TNX) +3.3 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AMZN | neutral | Die aktuellen Makroindikatoren sind gemischt, mit steigenden Rohölpreisen und erwarteten Wachstum in Asien und Afrika, aber auch fallenden Erdgaspreisen. Amazon selbst hat positive und negative Nachrichten. Die Marktreaktionen sind positiv, aber verbindungslos mit den Themen, was auf ungewisse zukünftige Trends hinweist. | AMZN, AMZN.DE, ADS.DE, GOOGL, NFLX, CL=F, Kaufkraft der Verbraucher, E-Commerce-Markt, Cloud-Dienste, Globaler Wirtschaftswachstum |

## Ideen des Sprachmodells

Basierend auf den Ergebnissen und den bisherigen Nachbetrachtungen, schlage ich mehrere neue Strategie-Optionen für einige der Aktien vor. Diese Strategien sind flexibler und berücksichtigen wichtige Marktänderungen und Nachrichten. Ich werde eine Nullhypothese für jede Idee festlegen, die den Zeitraum angibt, ab wann eine Strategie als widerlegt gilt.

- rsi_reversion(5, 25, 70): Aufwärts-Korrekturen nutzen, indem RSI unter 50 liegt, um schnelle Handlungen auszulösen.
- trend_rsi(2, 8, 55, 100): Trendfolge anpassen, indem RSI unter 55 liegt, um langfristige Tendenz zu erkennen.
- rsi_reversion(10, 30, 75): Langfristige RSI-Korrekturen nutzen, um langfristige Kursbewegungen zu erkennen.
- trend_rsi(2, 10, 60, 125): Trendfolge anpassen, um langfristige Tendenz zu erkennen, indem RSI unter 60 liegt.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
