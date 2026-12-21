# Laborbericht 2026-12-21 13:18 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Keine Gewinne verzeichnet, die Strategie muss optimiert werden.
- Ohne geöffnete trades sind keine handelbaren Trends zu beobachten.
- Gebühren sind bei der momentanen Leistung nicht relevant.

**Fehlende Informationen:**
- Termine wie Quartalszahlen oder Makrodaten fehlen, die den Handel beeinflussen könnten.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Ursache - fehlende Kursbewegungen deuten darauf hin, dass keine handelbaren Trends existierten.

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

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.7 %, Rohöl Brent (BZ=F) +4.2 %, Weizen (ZW=F) +5.8 %, Gold (GC=F) -0.8 %, Erdgas (NG=F) -11.2 %, Volatilitätsindex VIX (^VIX) -29.7 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| ANT | negativ | Die Aktie ANT zeigt einen starken Anstieg in den letzten Tagen, aber Schlagzeilen weisen auf mögliche Risiken hin. Darüber hinaus ist die Rohölpreisgesteigerung negativ für Antigenproduzenten wie ANT, insbesondere wenn dies zu Kostendruck führt. | VRTX, AMGN, GILD, CL=F, OIH, Pharmazeutische Marktpenken, Vaccinproduktion, Globaler Epidemien-Status, Crude Oil Preise |

## Ideen des Sprachmodells

Basisstrategien mit Anpassungen und neue Ideen zur Verbesserung der Leistung.

- rsi_reversion(5, 20, 75): Bereich über 70 mit leicht erhöhtem Kauf- und Verkaufs-Signal unter 55.
- trend_rsi(2, 10, 60, 150): Kürzere Periode und längere Trend-Perioden, um Reaktionen auf kurzfristige Schwankungen zu verbessern.
- sma_cross(8, 200): Kürzere schnelle SMA, um Reaktionen auf Kursbewegungen zu verbessern.
- rsi_reversion(10, 30, 70): Mittlere RSI-Periode und hohe Verkaufs-Signal um 70, um Reaktionen auf Trendendes zu verbessern.
- trend_rsi(2, 5, 55, 200): Kürzere RSI-Periode und hohe Verkaufs-Signal um 55, um Reaktionen auf kurzfristige Schwankungen zu verbessern.
- sma_cross(10, 300): Längere langsame SMA, um Reaktionen auf langfristige Trends zu verbessern.
- rsi_reversion(14, 35, 75): Langere RSI-Periode und hoher Verkaufs-Signal um 75, um Reaktionen auf langfristige Trends zu verbessern.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
