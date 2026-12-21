# Laborbericht 2026-12-21 09:36 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 10, 56, 160) | 14.4 | -2.9 | 0.71 / 0.11 | 4/4 im Plus (+14.0, +27.5, +10.1, +7.3) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine Trade-Abschlüsse, daher kann keine Bewertung des Gesamtgewinns gegeben werden.
- In der Liste der großen Kursbewegungen fehlen Einträge, was die Analyse erschwert.

**Fehlende Informationen:**
- Es fehlen Trade-Daten, um spezifische Handelsstrategien zu evaluieren.

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Keine Daten verfügbar
- Bereits festgestellt, dass keine spezifischen Kursbewegungen oder trade-Abgeschlossenen trades vorhanden sind

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.0 %, Rohöl Brent (BZ=F) +3.3 %, Weizen (ZW=F) +5.7 %, Gold (GC=F) -0.8 %, Erdgas (NG=F) -10.9 %, Volatilitätsindex VIX (^VIX) -27.9 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Die Makroindikatoren deuten auf eine instabile Umgebung hin, wobei die Volatilität abnimmt. Die positiven Schlagzeilen bezüglich Nvidia und AMD deuten auf Chancen hin, jedoch bestehen auch Risiken, insbesondere in Bezug auf geopolitische Spannungen und technologische Herausforderungen. | AMD, MSFT, FSLY, CL=F, ES=F, Semikundenschatten, Technologie-Markt, FPGA-Entwicklung, Energiefutures |

## Ideen des Sprachmodells

Bewertung der bisherigen Strategien und Vorschläge für optimierte Parametervarianten.

- rsi_reversion(2, 30, 80): Erhöhung der RSI-Periode kann eine bessere Kursreversion aufweisen.
- trend_rsi(2, 8, 50, 100): Besteht die Tendenz, dann sollte das Kaufsignal aktiver ausgeführt werden.
- sma_cross(10, 100): Schnellere SMA-Kreuzungskombination kann schneller Reaktionen ermöglichen.
- rsi_reversion(14, 40, 60): Ermöglicht eine bessere Anpassung an langfristige Trends.
- trend_rsi(3, 10, 50, 150): Verringert die RSI-Periode, um schnellerere Tendenzänderungen zu erkennen.
- sma_cross(20, 100): Längere Zeitspannen ermöglichen eine bessere Abwägung zwischen Lang- und Kurzfrist.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
