# Laborbericht 2026-12-21 11:53 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| META | aufwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| META | abwaerts | behalten | rsi_reversion(2, 20, 40) | 21.9 | 24.4 | 1.12 / 0.77 | 1/1 im Plus (+21.4, –, –, –) | Weiterhin bester Kandidat |
| META | seitwaerts | behalten | rsi_reversion(2, 30, 50) | 6.6 | 8.2 | 0.48 / 0.39 | 1/2 im Plus (+14.2, –, –, -0.6) | Weiterhin bester Kandidat |
| META | volatil | behalten | trend_rsi(2, 30, 70, 100) | 0.3 | -0.4 | 0.66 / -0.01 | 1/1 im Plus (–, +1.4, –, –) | Kein besserer Kandidat gefunden |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot scheint keinen Profit erzielt zu haben, was darauf hindeutet, dass die Handelssignale nicht optimal funktioniert haben. Es ist wichtig, die Strategie und das Modell zu überprüfen.

**Fehlende Informationen:**
- Es fehlen Kursbewegungen, die der Bot verpasst hat, um diese Analyse durchzuführen.

**Verpasste oder falsch gehandelte Bewegungen:**
- {'Aktie': 'N/A', 'Ursache': 'Keine Kursbewegungen in der Liste, um spezifische Fehlhandlungen zu identifizieren.'}

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.6 %, Rohöl Brent (BZ=F) +4.0 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -0.8 %, Erdgas (NG=F) -10.1 %, Volatilitätsindex VIX (^VIX) -28.2 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| META | negativ | Die Aktie META zeigt eine negative Entwicklung mit einem fallenden Volumen von 3.65%. Zusätzlich bedrängt die negative Presse über die finanziellen Herausforderungen der Firma und den Rückgang von Kapazitätsausgaben. Auch die zukunftsmäßig wichtigen Cloud-Dienste sind in einer negativen Diskussion, die die Zukunft von META beeinträchtigen könnte. | GOOGL, AMZN, MSFT, INTC, FB, Cloud-Dienste, Weltwirtschaft, Technologie-Markt, Regulierungsrisiken |

## Ideen des Sprachmodells

Die Strategien haben in den Tests und Paper-Trading-Tests keine erheblichen Gewinne erzielt. Es fehlen Handelssignale und Kursbewegungen, um eine positive PnL zu erzielen. Die aktuellen Strategien scheinen ineffektiv zu sein.

- rsi_reversion(2, 15, 75): Kürzere Reversionperiode und höhere Verkaufsbedingung, um Schnelle Handelsbewegungen zu nutzen.
- trend_rsi(2, 10, 75, 150): Kürzere Reversionperiode und höhere Trendtage, um schnelle Trends zu erkennen.
- sma_cross(5, 120): Kürzere Kürzelzeitspanne und längere Langsamzeitspanne, um schnelle Bewegungen zu erkennen.
- sma_cross(2, 100): Kürzere Kürzelzeitspanne und längere Langsamzeitspanne, um schnelle Trends zu erkennen.
- rsi_reversion(3, 30, 65): Mittlere Reversionperiode und hohe Verkaufsbedingung, um balancede Handelsbewegungen zu nutzen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
