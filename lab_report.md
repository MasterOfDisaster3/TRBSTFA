# Laborbericht 2026-12-22 01:05 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMZN | aufwaerts | behalten | rsi_reversion(4, 25, 70) | 22.0 | -20.2 | 1.16 / -0.59 | 1/3 im Plus (–, +11.7, -0.6, -0.6) | Bestehende Strategie bleibt besser |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | aufwaerts | behalten | trend_rsi(5, 20, 62, 125) | 4.6 | 5.3 | 1.03 / 0.42 | 4/4 im Plus (+0.5, +3.0, +6.7, +0.1) | Bestehende Strategie bleibt besser |
| SPY | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| SPY | volatil | behalten | rsi_reversion(2, 20, 80) | 3.6 | -1.5 | 0.43 / -0.11 | 1/2 im Plus (–, –, +3.6, -1.5) | Bestehende Strategie bleibt besser |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Der Bot sollte Kursbewegungen in der Nähe von Wandelpunkten oder wichtigen Ereignissen besser handeln. Aktuell scheint er nicht die richtige Sensitivität zu haben, um solche Situationen zu erkennen.
- Die Strategie sollte eine bessere Kombination aus Makrodaten und spezifischen Unternehmensereignissen finden, um die Handlungsanweisungen zu optimieren.

**Fehlende Informationen:**
- Termine wie Quartalszahlen und spezifische Unternehmenskommunikation, die die Strategie verbessern könnten.

**Verpasste oder falsch gehandelte Bewegungen:**
- NVDA: Unsicherheiten über die Geschäftsführung und mögliche Investitionsstops, die den Kurs negativ beeinflusst haben könnten.
- AMZN: Potenzielle negative Auswirkungen auf AMZN, da es sich um ein technisches Unternehmen im AI-Sektor handelt, ohne die Strategie entsprechend zu ändern.
- SPY: Einige wichtige Tech-Unternehmen sind in der AI-Rallye, was eine mögliche Handlungsempfehlung erfordert.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.5 %, Rohöl Brent (BZ=F) +4.7 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.6 %, Erdgas (NG=F) -11.0 %, Volatilitätsindex VIX (^VIX) -30.9 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.4 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AMZN | positiv | Die Aktie Amazon (AMZN) profitiert aus einer stärkeren S&P 500 und einem verstärkten AI-Rally, das in den Schlagzeilen erwähnt wird. Neben positiven Makroindikatoren wie dem fallenden Erdgaspreis und einer geringeren Volatilität, gibt es auch relevante Unterstützung durch positive Nachrichten und schlaglichtartige E-Mails, die auf KI und E-Commerce hindeuten. | AMZN, AMZN.DE, ADBE, NFLX, INTC, CL=F, Künstliche Intelligenz, E-Commerce, Cloud-Dienste, Semiconductor-Markt |
| SPY | neutral | Die recenten Schwankungen in Rohstoffen und dem Dollar weisen auf wettbewerbsfähige Preise hin, was für die SPY-Aktie neutral wirkt. Die geografischen und sectorbezogenen Herausforderungen und Chancen deuten nicht klar zu einem deutlichen Trend. | QQQ, DIA, IWM, TLT, IEF, US-Elektroniksektor, US-Branche, Rohstoffpreisentwicklung, US-Gebundeschatzobligationen |

## Ideen des Sprachmodells

Die aktuellen Ergebnisse deuten darauf hin, dass die Strategie insgesamt anpassungsfähig und flexibel sein sollte. Es gibt jedoch noch Raum zur Verbesserung, insbesondere in der Berücksichtigung von makroökonomischen Indikatoren und spezifischen Unternehmensereignissen.

- trend_rsi(2, 10, 50, 120): Kurzfristige Trends besser erkennen
- rsi_reversion(3, 25, 70): Bessere Reaktion auf Kursbewegungen
- sma_cross(10, 200): Langfristige Trends stabilisieren
- trend_rsi(2, 20, 70, 150): Langfristige Trends besser erkennen
- rsi_reversion(2, 15, 60): Reaktion auf Kursbewegungen optimieren
- sma_cross(5, 100): Kurzfristige Trends besser erkennen

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
