# Laborbericht 2026-12-21 17:30 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVDA | aufwaerts | behalten | trend_rsi(2, 15, 60, 72) | 13.0 | -3.2 | 0.75 / 0.10 | 4/4 im Plus (+21.2, +21.8, +7.5, +9.0) | Kein besserer Kandidat gefunden |
| NVDA | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| NVDA | volatil | behalten | rsi_reversion(5, 30, 50) | 1.1 | -14.2 | 0.13 / -0.63 | 2/2 im Plus (–, –, +11.1, +12.5) | Weiterhin bester Kandidat |
| KO | aufwaerts | behalten | sma_cross(20, 160) | 15.7 | 12.6 | 0.85 / 0.69 | 1/3 im Plus (-8.3, –, +0.4, -8.0) | Kein besserer Kandidat gefunden |
| KO | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| KO | seitwaerts | behalten | sma_cross(5, 50) | 5.2 | 8.8 | 1.23 / 1.11 | 3/4 im Plus (+5.6, -6.3, +2.2, +5.5) | Kein besserer Kandidat gefunden |
| KO | volatil | behalten | trend_rsi(2, 25, 70, 100) | 8.4 | 7.1 | 1.33 / 0.77 | 1/1 im Plus (–, –, –, +5.0) | Bestehende Strategie bleibt besser |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Die Strategie sollte klarere Handlungsempfehlungen basierend auf den Nachrichtentexten und Makrodaten geben, um Panikverkaufsgerüchte zu entscheiden.
- Strategie-Regeln sollten flexibel sein, um Reaktionen auf strukturelle Änderungen oder erhebliche Ereignisse zu erzwingen.

**Fehlende Informationen:**
- Termine wie Quartalszahlen oder Sektortrends, die möglicherweise die Marktrichtungen beeinflussen, fehlen.

**Verpasste oder falsch gehandelte Bewegungen:**
- NVDA: Schlagzeilen über AI-Entwicklungen sollten eine Reaktion der Strategie ausgelöst haben, da es sich um eine relevante Industrie ist.
- ANT: Die Ernennung von Jensen Huang als Person des Jahres im Bereich Kryptowährungen sollte eine Reaktion auf die Strategie ausgelöst haben.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.5 %, Rohöl Brent (BZ=F) +3.6 %, Weizen (ZW=F) +5.5 %, Gold (GC=F) -1.3 %, Erdgas (NG=F) -11.3 %, Volatilitätsindex VIX (^VIX) -27.1 %, US-Zinsen 10 Jahre (^TNX) +3.2 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| NVDA | neutral | Die aktuellen Daten weisen sowohl positive als auch negative Indikatoren für Nvidia (NVDA) auf. Der Aktienkurs hat sich in den letzten 5 Tagen stark erhöht, was positive Indikationen bietet. Allerdings gibt es auch negative Nachrichten, wie die Warnungen von tech-Investoren und die Fluktuationen in den Rohstoffpreisen, insbesondere Erdgas, die potenzielle Risiken darstellen. | AMD, MSFT, INTC, CL=F, ES=F, Semikonduktoren-Markt, AI-Entwicklung, HPC-Anwendungen, Energiepreise |
| KO | neutral | Die aktuellen Makroindikatoren weisen weder klare positive noch negative Trends auf, was die aktuelle Lage von Coca-Cola (KO) neutral erscheinen lässt. Schlagzeilen zeigen, dass es aktuell keine überwiegend positiven oder negativen Nachrichten gibt, die die Aktie stark beeinflussen könnten. | AAPL, PEP, GD, CL=F, OIH, US-Elektronik-Produktion, Getränke-Branchenentwicklung, Verbraucherpsychologie, Energiepreise |

## Ideen des Sprachmodells

Bewertung der aktuellen Strategien und Vorschläge für Verbesserungen basierend auf den Nachbetrachtungen.


Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
