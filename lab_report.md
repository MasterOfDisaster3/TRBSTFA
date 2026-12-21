# Laborbericht 2026-12-21 10:49 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 10, 56, 160) | 14.4 | -2.9 | 0.71 / 0.11 | 4/4 im Plus (+14.0, +27.5, +10.1, +7.3) | Kein besserer Kandidat gefunden |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.4 | 0.13 / -0.64 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot hat keine geschlossenen Trades, daher ist es schwer, konkrete Lektionen zu ziehen. Allerdings fehlen Daten, um die Leistung des Bots zu bewerten.

**Fehlende Informationen:**
- Keine geschlossenen Trades
- Gesamtgewinn/Verlust fehlt

**Verpasste oder falsch gehandelte Bewegungen:**
- Aktie: Keine Kursbewegungen, daher kann die Ursache nicht bestimmt werden

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.1 %, Rohöl Brent (BZ=F) +3.5 %, Weizen (ZW=F) +5.8 %, Gold (GC=F) -0.8 %, Erdgas (NG=F) -10.7 %, Volatilitätsindex VIX (^VIX) -28.0 %, US-Zinsen 10 Jahre (^TNX) +2.0 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Die aktuelle Makrolage zeigt eine Mischung von positiven und negativen Indikatoren. Die Aktie NVDA hat einen starken Anstieg in den letzten fünf Tagen, was positiv ist, aber es gibt auch kritische Schlagzeilen, die eine potenzielle Korrektur anzeigen. Die technische Dynamik des Marktes deutet ebenfalls auf eine Beruhigung in den Tech-Unternehmen hin, was neutral wirkt. | AMD, MSFT, INTC, CL=F, OIH, chipmkt, techsector, semiconductor, oilprices |

Sprachmodell für Strategie-Ideen nicht erreichbar: Expecting ',' delimiter: line 9 column 6 (char 739)
