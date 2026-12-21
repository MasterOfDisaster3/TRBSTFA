# Laborbericht 2026-12-21 21:00 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -18.9 | 0.28 / -0.98 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Bestehende Strategie bleibt besser |
| MSFT | abwaerts | behalten | trend_rsi(2, 10, 86, 75) | 11.0 | 27.1 | 1.46 / 1.10 | 0/1 im Plus (-0.9, –, –, –) | Bestehende Strategie bleibt besser |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 10, 56) | 11.2 | -10.4 | 1.43 / -0.61 | 2/3 im Plus (-0.5, –, +10.6, +2.0) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Das Modell hat sich oft auf Schlagzeilen nicht korrekt konzentriert, die nicht direkt relevant für die Aktie waren.
- Fehlende oder unzureichende Schlagzeilen haben zur Unentschlossenheit oder falschen Handlungen geführt.
- Kursbewegungen, die durch Makro-Indikatoren und allgemeine Marktstimmungen verursacht wurden, wurden oft nicht erkannt.
- Die Entscheidungen basieren oft zu stark auf hypothetischen Faktoren und nicht auf realem Handelsverhalten.

**Fehlende Informationen:**
- Termine wie Quartalszahlen und Sektortrends waren nicht verfügbar.
- Aktuelle makroökonomische Indikatoren fehlten.

**Verpasste oder falsch gehandelte Bewegungen:**
- ANT: Marktpanik verpasst, da Schlagzeilen nicht direkt relevant.
- SPY: Allgemeine Marktentwicklungen wurden nicht korrekt interpretiert.
- NVDA: Allgemeiner Tech-Ärger im Nachmittag, der nicht durch spezifische Nachrichten erklärt wurde.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.4 %, Rohöl Brent (BZ=F) +4.5 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.5 %, Erdgas (NG=F) -11.5 %, Volatilitätsindex VIX (^VIX) -31.0 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | neutral | Die Schlagzeilen deuten sowohl auf positive Entwicklungen im Bereich Cloud Computing und AI, wie auch auf negative Trends wie den Rückgang von Rohölpreisen. Die makroökonomischen Indikatoren weisen ein gemischtes Bild auf, mit einigen positiven Entwicklungen wie der Rückgang des VIX-Index und einigen negativen wie den Anstieg der US-Zinsen. Die Aktie MSFT hat in den letzten fünf Tagen eine positive Entwicklung, was jedoch von der allgemeinen Mischung im Markt beeinflusst wird. | INTC, AMD, GOOGL, META, CL=F, Semiconductor Industry Trends, Cloud Computing Market, Economic Growth, Interest Rates |

## Ideen des Sprachmodells

Die aktuellen Ergebnisse deuten darauf hin, dass die Strategie bei sehr hohem Makro-Risiko (wie bei NVDA) und bei starkem Trend (wie bei AMZN) besonders erfolgreich sein kann. Allerdings ist es wichtig, relevante Nachrichten und Marktindikatoren besser zu integrieren, um Missverständnisse zu vermeiden.

- rsi_reversion(14, 30, 65): Fokus auf den Trend in einer steigenden Marktphase
- sma_cross(20, 200): Schwerpunkt auf langfristigen Durchbruchszeichen
- trend_rsi(2, 15, 60, 72): Kombination von RSI-Verweichselung und Trenderkennung
- rsi_reversion(3, 20, 65): Optimierung für hohe Volatilität und Trendbewegungen
- trend_rsi(2, 30, 70, 100): Basis für volatil und abwärts tendinge Markttrend
- sma_cross(6, 200): Schwerpunkt auf langfristig stabilen Signalen
- rsi_reversion(5, 20, 70): Kombination von kurzfristigen RSI-Verweichselungen und langfristigen Trends
- trend_rsi(2, 10, 86, 75): Kombination von RSI-Verweichselung und langfristigen Trends

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
