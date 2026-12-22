# Laborbericht 2026-12-22 06:35 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MSFT | aufwaerts | behalten | trend_rsi(2, 8, 50, 100) | 2.3 | -18.9 | 0.28 / -0.98 | 3/4 im Plus (+13.1, +2.2, +3.1, -0.5) | Bestehende Strategie bleibt besser |
| MSFT | abwaerts | behalten | trend_rsi(2, 10, 86, 75) | 11.0 | 27.1 | 1.46 / 1.10 | 0/1 im Plus (-0.9, –, –, –) | Kein besserer Kandidat gefunden |
| MSFT | seitwaerts | behalten | rsi_reversion(2, 10, 56) | 11.2 | -10.4 | 1.43 / -0.61 | 2/3 im Plus (-0.5, –, +10.6, +2.0) | Bestehende Strategie bleibt besser |
| MSFT | volatil | behalten | sma_cross(6, 200) | 5.0 | -6.0 | 0.82 / -0.25 | 2/2 im Plus (–, –, +0.3, +3.8) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-22: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine geschlossenen Trades, was darauf hindeutet, dass er möglicherweise nicht aktiv genug handelt oder an der richtigen Stelle. Dies könnte darauf zurückzuführen sein, dass er zu viel auf Gebühren achtet oder die Marktaktivität nicht gut genug verfolgt.
- Es gibt keine größeren Kursbewegungen vermisst, aber auch keine in der Liste. Dies könnte bedeuten, dass entweder der Bot nicht in der Lage war, Kursbewegungen zu identifizieren, oder dass es in der gewählten Zeit keinen signifikanten Marktbewegungen gab.

**Verpasste oder falsch gehandelte Bewegungen:**
- {'Aktie': 'N/A', 'Ursache': 'Der Bot hat keine Trades abgeschlossen, was darauf hindeutet, dass er möglicherweise an der richtigen Zeit nicht eingegriffen hat oder zu viele Gebühren vermeiden wollte.'}

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +6.9 %, Rohöl Brent (BZ=F) +6.0 %, Weizen (ZW=F) -0.9 %, Gold (GC=F) -3.3 %, Erdgas (NG=F) -7.7 %, Volatilitätsindex VIX (^VIX) -30.9 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.5 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| MSFT | neutral | Die aktuelle Makrolage zeigt eine gemischte Entwicklung, wobei einige Indikatoren positiv, wie die US-Zinsen, und einige negativ, wie der Erdgas-Preis, sind. Die Schlagzeilen weisen sowohl positive als auch negative Aspekte auf. MSFT bleibt in einem gemäßigte stabilen Bereich, obwohl es Herausforderungen in der Technologiebranche gibt. | INTC, GOOGL, AMZN, AAPL, NVDA, CL=F, Semiconductor Index, Tech Sector Performance, Cloud Services Market Trends, 5G Technology Developments |

## Ideen des Sprachmodells

Die aktuellen Strategien zeigen, dass der Bot noch nicht optimal calibriert ist. Es gibt Hinweise darauf, dass die Sensibilität der Regeln und die Kursbewegungen nicht optimal ausgenutzt werden. Basierend auf den fehlenden Trades und den negativen Ergebnissen wird vorgeschlagen, neue Strategien zu testen.

- rsi_reversion(3, 15, 55): Erhöhung der RSI-Perioden ermöglicht möglicherweise eine bessere Kursbewegungserkennung und -reaktion.
- trend_rsi(3, 10, 70, 90): Verringern der Trend-Perioden und Anpassen des Verkaufs-Criteria soll eine bessere Reaktion auf Kursbewegungen ermöglichen.
- rsi_reversion(2, 25, 60): Verringern der RSI-Perioden und Anpassen des Kauf-Criteria kann eine bessere Reaktion auf kurzfristige Kursbewegungen ermöglichen.
- trend_rsi(2, 15, 55, 85): Verringern der RSI-Perioden und Anpassen des Verkaufs-Criteria soll eine bessere Reaktion auf Kursbewegungen ermöglichen.
- rsi_reversion(5, 25, 60): Erhöhung der RSI-Perioden könnte eine bessere Kursbewegungserkennung und -reaktion ermöglichen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
