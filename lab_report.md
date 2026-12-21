# Laborbericht 2026-12-21 19:35 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMZN | aufwaerts | behalten | rsi_reversion(4, 25, 70) | 22.0 | -18.8 | 1.16 / -0.53 | 2/3 im Plus (–, +11.7, +1.1, -4.8) | Bestehende Strategie bleibt besser |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Keine klaren Kursbewegungen wurden verpasst, aber die Strategie sollte auf kritische Nachrichten reagieren.
- Der Bot sollte Kursbewegungen in der Nähe von Schlüssel-Markt-Indikatoren besser abfragen.
- Begrenzte Reaktion auf geographische und makroökonomische Faktoren.

**Fehlende Informationen:**
- Termine wie Quartalszahlen, Makrodaten, Sektortrend

**Verpasste oder falsch gehandelte Bewegungen:**
- NVDA: Geopolitische Faktoren und mögliche Wettbewerbsbedingungen. Die Fehlanalyse der Nachricht hat zu einer Pausierungsbeschluss geführt, der die Kursbewegung entlang verpasst hat.
- AMZN: Eintrag in eine 20-Jahrige Nuklearkraftvertragsvereinbarung mit einer Leistung von 1,872 MW. Der Beschluss, die Strategie neu zu prüfen, könnte zu einer Verspätung der Handlung geführt haben.

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +5.0 %, Rohöl Brent (BZ=F) +4.2 %, Weizen (ZW=F) +5.4 %, Gold (GC=F) -1.5 %, Erdgas (NG=F) -11.1 %, Volatilitätsindex VIX (^VIX) -30.5 %, US-Zinsen 10 Jahre (^TNX) +3.1 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AMZN | neutral | Die Makroindikatoren deuten auf eine mehr oder weniger stabil gehaltene Wirtschaftslandschaft hin, ohne ausgeprägte Trends. Amazon profitiert möglicherweise von neuen Deals, obwohl geopolitische Unsicherheiten und fallende Kurse von Abhängigen eine gewisse Unsicherheit schaffen. | AMZN.Z, ADBE, NFLX, INTC, CL=F, China-US Handelskrieg, Digitalisierung, Nutzernumer, Cloud-Dienste |

## Ideen des Sprachmodells

Betrachtet werden sollten strategische Verbesserungen, die die Reaktion auf spezifische Ereignisse und Kursbewegungen verbessern. Es wird empfohlen, den Fokus auf langfristige Trends zu legen, um die Kursbewegungen besser zu verstehen. Zudem sollte die Analyse von Nachrichten und makroökonomischen Indikatoren stärker integriert werden, um Kursbewegungen zu präziseren Reaktionen zu verbinden.

- rsi_reversion(2, 20, 90): Eine geringere Periode und ein höherer Verkaufs-Signalwert könnten Kursbewegungen besser abfangen.
- sma_cross(5, 200): Ein Kürzerer Kürzel-Periodenwert und ein längeres Langsam-Periodenwert könnten die Reaktion auf kurzfristige Kursbewegungen verbessern.
- trend_rsi(2, 10, 90, 120): Ein Kürzerer Kürzel-Periodenwert und ein längeres Trend-Tage-Wert könnten die Reaktion auf kurzfristige Kursbewegungen verbessern.
- rsi_reversion(4, 30, 75): Eine geringere Periode und ein mittlerer Verkaufs-Signalwert könnten Kursbewegungen besser abfangen.
- trend_rsi(2, 15, 65, 80): Ein Kürzerer Kürzel-Periodenwert und ein geringeres Verkaufs-Signalwert könnten Kursbewegungen besser abfangen.
- sma_cross(10, 200): Ein längeres Langsam-Periodenwert könnten Kursbewegungen besser abfangen.
- rsi_reversion(3, 20, 60): Ein Kürzerer Kürzel-Periodenwert und ein geringeres Verkaufs-Signalwert könnten Kursbewegungen besser abfangen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
