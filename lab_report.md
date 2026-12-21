# Laborbericht 2026-12-21 12:04 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -17.9 | 0.28 / -0.93 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Bestehende Strategie bleibt besser |
| MSFT | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | seitwaerts | behalten | rsi_reversion(5, 30, 40) | 6.8 | -11.5 | 0.84 / -0.69 | 3/3 im Plus (+0.2, –, +9.7, +2.0) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine Gewinne erzielt, was auf einen Mangel an effektiver Handelshandhabung oder fehlenden Marktnachrichten hinweist.
- Es könnte sein, dass der Bot nicht in der Lage war, sich auf wichtige Kursbewegungen zu konzentrieren, da keine großen Bewegungen in den Daten vorhanden waren.

**Fehlende Informationen:**
- Termine wie Quartalszahlen oder Makrodaten
- Sektortrends

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Der Bot hat keine großen Kursbewegungen verpasst, da keine in den Daten vorhanden waren.
- Fehlen wichtiger Nachrichten, die eine Handlung hätten veranlassen können.

## IPO-Analyse ANT

Seit Börsengang 2026-11-19 (21 Handelstage): Kurs 155.07 USD, Ausgabepreis 83.0 USD (+86.8 %).
Schwankung (annualisiert) 96 %, durchschnittliche Tagesspanne (ATR) 11.28 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 135.28 |
| 10-Tage-Schnitt | 126.52 |
| Anker (VWAP seit IPO) | 109.45 |
| Kaufzone | 126.52–135.28 |
| Stop-Abstand (2 x ATR) | 22.56 |

**Entscheidung jetzt:** abwarten – Kurs 155.07 außerhalb der Kaufzone 126.52–135.28, kein Ausbruch

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +20.7 | +20.1 | 1 | 4.5 | +20.1 |
| sma_cross(8, 35) | +19.5 | +20.1 | 1 | 4.5 | +20.1 |
| rsi_reversion(2, 10, 60) | +1.5 | +0.0 | 0 | 0.0 | +20.1 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +20.1 |
| breakout(20, 10) | +10.0 | +20.1 | 1 | 4.5 | +20.1 |
| breakout(35, 14) | +12.4 | +20.1 | 1 | 4.5 | +20.1 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.


## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.3 %, Rohöl Brent (BZ=F) +3.7 %, Weizen (ZW=F) +5.5 %, Gold (GC=F) -0.8 %, Erdgas (NG=F) -10.6 %, Volatilitätsindex VIX (^VIX) -28.4 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | neutral | Die aktuellen Makroindikatoren weisen gemischte Trends auf, was sowohl positive als auch negative Auswirkungen auf Microsoft haben könnte. Geheimdienstwarnungen und ständige Fragen zur Sicherheit könnten negative Konsequenzen haben, während Wachstumstreiber wie Cloud-Dienste und KI weiterhin positive Auswirkungen versprechen. | INTC, GOOGL, AMZN, AAPL, NVDA, CL=F, Semiconductor Warnings, Cloud Services Competition, Technology Sector Trends, Economic Growth Indicators |
| ANT | neutral | Die aktuelle Situation ist komplex und zeigt both positive und negative Aspekte. Positive Trends umfassen den Eingang von ANT in den Nasdaq-100 und eine starke Aktienbewertung. Negative Faktoren sind die abnehmenden Kurse von verbundenen Unternehmen und die Anzeichen für mögliche Lieferkettenschwierigkeiten. Makro-Indikatoren sind gemischt, was die Bilanz insgesamt stabil hält. | ANTG, DELL, NVDA, CL=F, OIH, Semiconductor Sector, Tech Supply Chain, Economic Growth, Oil Prices |

## Ideen des Sprachmodells

Basierend auf den vorliegenden Ergebnissen, lassen sich einige Schwächen erkennen, insbesondere den Mangel an Trade-Aktivität und den fehlenden Gewinn. Es könnte darauf hindeuten, dass die Strategien noch nicht optimal eingesetzt werden.


Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
