# Laborbericht 2026-12-21 13:13 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine Gewinne erzielt, was deutet darauf hin, dass keine Transaktionen stattgefunden haben. Dies könnte bedeuten, dass der Bot die richtigen Trading-Decisionen getroffen hat, oder dass die richtigen Handelsmomente nicht erschlossen wurden.

**Fehlende Informationen:**
- Es fehlen Informationen über große Kursbewegungen, um zu bestimmen, ob der Bot wichtige Marktbewegungen verpasst hat.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Keine genauen Informationen verfügt, aber es deutet auf fehlende Handelschancen hin, da keine Transaktionen abgeschlossen wurden.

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

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.8 %, Rohöl Brent (BZ=F) +4.2 %, Weizen (ZW=F) +5.8 %, Gold (GC=F) -0.9 %, Erdgas (NG=F) -11.7 %, Volatilitätsindex VIX (^VIX) -29.4 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| ANT | neutral | Die Schlagzeilen weisen unterschiedliche Tendenzen auf, was einen neutralen Standpunkt nahelegt. Die Kursbewegung der Anteile ist stark und könnte weiter steigen, aber gleichzeitig gibt es auch Risiken durch mögliche Kursabschläge und geopolitische Unsicherheiten. | ANTG, NFLX, GOOGL, CL=F, OIL, Streaming-Dienste, Netzwerke, Technologie-Markt, Energiepreise |

## Ideen des Sprachmodells

Basis ist, dass der Bot in den vorliegenden Tests keine Transaktionen absolviert hat. Deshalb ist es wichtig, neue Strategien zu entwickeln, die effektivere Handelssignale erzeugen und eventuelle große Kursbewegungen besser erkennen. Zusätzlich sind Makroökonomische Ereignisse oder wichtige Informationen zu berücksichtigen.

- rsi_reversion(3, 25, 75): Mittlere RSI-Periode und eine relative hohe Ausstiegs-Marke, um Kursbewegungen besser zu erkennen.
- trend_rsi(2, 10, 60, 80): Kurze RSI-Periode und hohe Ausstiegs-Marke, um schnelle Kursbewegungen zu erkennen und zu reagieren.
- rsi_reversion(5, 20, 70): Optimale RSI-Periode mit einer geringen Ausstiegs-Marke, um schnell reagieren zu können.
- trend_rsi(3, 20, 60, 100): Kurze RSI-Periode und hohe Ausstiegs-Marke, um schnelle Kursbewegungen zu erkennen und zu reagieren.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
