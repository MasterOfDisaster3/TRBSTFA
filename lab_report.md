# Laborbericht 2026-12-21 14:23 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine Gewinne oder Verluste erbracht, was bedeutet, dass er möglicherweise keine sinnvollen Handlungen ausgeführt hat. Dies deutet darauf hin, dass der Algo möglicherweise nicht korrekt oder fehlerhaft ist.

**Fehlende Informationen:**
- Keine Nachrichtentexte in den Daten sind vorhanden, um zu sehen, ob relevante Ereignisse unbearbeitet waren.

**Verpasste oder falsch gehandelte Bewegungen:**
- {'Aktie': 'Unbekannt', 'Ursache': 'Der Bot konnte keine Handlungen ausführen, da keine trades abgeschlossen wurden. Möglicherweise fehlen ihm Kriterien zur Entscheidung für oder gegen eine Handlung.'}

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

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.5 %, Rohöl Brent (BZ=F) +4.6 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.3 %, Erdgas (NG=F) -10.9 %, Volatilitätsindex VIX (^VIX) -29.5 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| ANT | negativ | Die Schlagzeilen weisen auf mögliche Risiken hin, insbesondere die Warnung von RBC über einen Kondensationsballon an AI-Infrastruktur-Verbrauch. Gleichzeitig zeigten die Aktien von Verbündeten wie TSM und QCOM aufsteigende Trends, was eine positive Dynamik für den Markt allgemein andeutet, aber für ANT eine herausfordernde Situation bedeutet. | ANTG, TSM, QCOM, CL=F, OIL, 5G-Technologie, Semikonduktoren, Ölpreise, Technologie-Markt |

## Ideen des Sprachmodells

Basiert auf den Ergebnissen und den Nachbetrachtungen, werden neue Strategie-Ideen vorgeschlagen, die spezifischere Marktbedingungen berücksichtigen, Stop-Loss- und Gewinn-Aufnahmemechanismen einbinden sowie die Einführung von Positionen für Gewinnabzüge in Betracht ziehen.

- rsi_reversion(2, 15, 65): Mittlere RSI-Werte mit einem hohen Verkaufs-Trigger, um scharfe RSI-Hochpunkte zu identifizieren.
- trend_rsi(2, 20, 60, 150): Long-term-tendenz basierend auf RSI mit einem hohen Verkaufs-Trigger.
- trend_rsi(5, 30, 70, 200): Long-term-tendenz basierend auf RSI mit einem niedrigen Verkaufs-Trigger.
- rsi_reversion(3, 20, 60): Mittlere RSI-Werte mit einem niedrigen Verkaufs-Trigger, um RSI-Niedrigpunkte zu identifizieren.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
