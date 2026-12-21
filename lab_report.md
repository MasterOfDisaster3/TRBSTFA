# Laborbericht 2026-12-21 12:39 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -17.9 | 0.28 / -0.93 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Kein besserer Kandidat gefunden |
| MSFT | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| MSFT | seitwaerts | verbessert | rsi_reversion(2, 20, 62) | 6.9 | -11.5 | 0.79 / -0.69 | 2/3 im Plus (-2.5, –, +11.3, +2.0) | Ersetzt rsi_reversion(5, 30, 40) |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -2.9 | 0.75 / 0.11 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Bestehende Strategie bleibt besser |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Bestehende Strategie bleibt besser |
| GOOGL | aufwaerts | behalten | rsi_reversion(14, 30, 62) | 15.2 | 29.5 | 1.71 / 0.90 | 1/1 im Plus (–, –, +7.3, –) | Bestehende Strategie bleibt besser |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 88) | 6.2 | -4.3 | 0.96 / -0.46 | 2/2 im Plus (+19.8, –, –, +14.5) | Kein besserer Kandidat gefunden |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | behalten | rsi_reversion(3, 20, 65) | 18.1 | -2.9 | 1.41 / -0.13 | 1/1 im Plus (–, –, –, +3.6) | Bestehende Strategie bleibt besser |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Keine Gewinne erzielt, möglicherweise fehlen wichtige Informationen
- Gebühren wurden zu hoch bezahlt, obwohl es keine Transaktionen gab

**Fehlende Informationen:**
- Keine Informationen zur Zeit der Nachrichten oder makroökonomischen Daten

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.7 %, Rohöl Brent (BZ=F) +4.0 %, Weizen (ZW=F) +5.7 %, Gold (GC=F) -0.9 %, Erdgas (NG=F) -11.3 %, Volatilitätsindex VIX (^VIX) -28.9 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | neutral | Die aktuellen Entwicklungstrende sind gemischt, wobei positive und negative Aspekte für Microsoft (MSFT) vorhanden sind. Die AI-Spekulationen und die positive Volatilitätsbewegung könnten kurzfristige Chancen bieten, aber auch Gefahren, wie bei den cyberangriffen, bestehen. | INTC, AMZN, ADBE, FB, CL=F, semiconductor shortage, cloud computing trends, technology sector performance, advertising market |
| NVDA | neutral | Die Aktie NVDA hat eine positive Tagesentwicklung, wird jedoch von negativen Trends im Erdgasmarkt und in der Makroökonomie beeinflusst. Es gibt auch spezifische Risiken im Semikonduktor-Sektor und in der Energieentwicklung. | AMD, MSFT, GOOGL, CL=F, Semikonductoren-Markt, AI-Entwicklung, Technologie-Unternehmenszusammenhänge, Energiepreisentwicklung |
| GOOGL | neutral | Die aktuelle Makroökonomie zeigt gemischte Trends, bei der Google-Aktie sind positive Schlagzeilen vorhanden, aber auch einige Risiken. Die Cloud-Dienste und AI-Entwicklung sind aktuelle Themen, die positiv sind, während Risiken wie fallende Rohstoffe und die volatilitätssenkende VIX anzeigt, dass das Marktgespür im Moment eher neutral ist. | GOOGL, AMZN, FB, NFLX, INTC, MSFT, Cloud-Dienste, Online-Warenverkauf, Digitale Werbung, AI-Entwicklung |

## Ideen des Sprachmodells

Die Strategie-Bot-Analyse zeigt, dass der Bot in den meisten Fällen fehlende Transaktionen und keine Gewinne erzielt hat. Dies deutet auf potenzielle Schwachstellen in der Handhabung, Analyse und Reaktion auf Kursbewegungen hin. Hier werden neueste Strategie-Varianten vorgeschlagen, um diese Schwachstellen zu überwinden.

- rsi_reversion(2, 20, 70): Änderung der RSI-Periode, um schnelleren Anpassungsmechanismus zu ermöglichen.
- trend_rsi(2, 10, 50, 120): Kürzere Einstiegstages- und langere Ausstiegstages-Periode um potenzielle Trends besser zu erkennen.
- sma_cross(8, 200): Verkürzte Kürzere SMA um schnelleren Signalreagierungsmechanismus zu ermöglichen.
- rsi_reversion(2, 30, 80): Längere RSI-Periode um tiefsitzende Kursbewegungen besser zu erkennen.
- trend_rsi(3, 15, 65, 100): Verkürzte Einstiegstages- und verlängerte Ausstiegstages-Periode um potenzielle Trends besser zu erkennen.
- sma_cross(12, 200): Kürzere Kürzere SMA um schnelleren Signalreagierungsmechanismus zu ermöglichen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
