# Prüfplan: Kauf nach einem starken Verlust am Freitag

Eingecheckt am 29.12.2026 vor der Rechnung. Ergebnis: [ERGEBNIS.md](ERGEBNIS.md).

## Woher die Idee kommt

Von 41 Strategien der KI, die sich auf den eigenen und auf 200 neuen Aktien messen ließen, liegen drei auf beiden unter der Grenze von 25 % Zufall. So viele wären
etwa auch ohne jeden echten Vorteil zu erwarten (ein Viertel von einem Viertel von 41 sind 2,6). Zwei der drei sind bei einer Prüfung mit festem Plan schon
durchgefallen ([Sturz ohne Meldung](../meldungen/ERGEBNIS.md), [Ausverkauf mit hohem Umsatz](../umsatz/ERGEBNIS.md)). Diese ist die dritte.

- **Grund laut KI (46e890):** Kurzfristige Händler wollen fallende Aktien nicht übers Wochenende halten und verkaufen am Freitag zu jedem Preis. Danach endet der
  Druck. Ein Freitagsverlust über 3 % sollte deshalb binnen fünf bis zehn Tagen stärker aufgeholt werden als derselbe Verlust an anderen Tagen.
- **Strategie (783326):** Kauf nach einem Verlust über 3 % am Freitag, Stop und Ziel wie beim Bot. Eigene Aktien: 148 Trades, +0,47 % je Trade vor dem Markt,
  p 0,24. 200 neue Aktien: 1.360 Trades, +0,30 %, p 0,177.

## Daten und Rechnung

Die Firmen außerhalb des S&P 500, die Umsatzgrenze (Median 10 Mio. $ am Tag), der Markt und die Jahre bis 2023 sind dieselben wie im
[Prüfplan zu den Meldungen](../meldungen/PRUEFPLAN.md). Wie sich dort Aktien nach einem Sturz insgesamt entwickelten, ist bekannt, nach Wochentagen hat es noch
niemand angesehen.

- **Lage:** Der Schlusskurs am Freitag liegt mehr als 3 % unter dem vom Vortag. **Kontrolle:** derselbe Verlust von Montag bis Donnerstag.
- **Haltedauer:** 10 Handelstage, gekauft wird zum Schlusskurs des Folgetags, meist also am Montag. Das ist die Grenze, die die KI selbst nannte.

## Entscheidung

Es ist eine einzige Prüfung, die Grenze liegt bei p 0,05.

1. **Bestätigt,** wenn der Abstand zur Kontrolle über null liegt mit p höchstens 0,05 **und** der Vorsprung vor dem Markt über null mit p höchstens 0,05.
2. **Ein Versuch mit Spielgeld,** wenn sie bestätigt ist und die Strategie mit Stop, Ziel und Kosten auch hier vor dem Markt liegt, mit höchstens 25 % Zufall. Sie kauft
   auf den Aktien des Bots mit 4,5 Trades in 60 Tagen etwas zu selten für die sonst verlangten 5. Diese Hürde fiele dann weg.

Alles andere (5, 20 und 60 Tage, Hälften, Krisenjahre, Zeitfenster) steht nur zur Ansicht dabei. Gerechnet wird einmal. Fällt sie durch, trägt das Versuchsbuch das bei beiden
Einträgen ein, und niemand verschiebt die Schwelle oder den Wochentag.

## Grenzen, vorher bekannt

- Alle Firmen gibt es heute noch. Der Vorsprung vor dem Markt sieht deshalb zu gut aus, auch bei der Strategie. Der Abstand zur Kontrolle leidet darunter kaum.
- Endet der Druck schon am Montag, ist der größte Teil der Erholung beim Kauf vorbei. Das ist kein Fehler der Prüfung: Früher könnte der Bot auch nicht kaufen.
