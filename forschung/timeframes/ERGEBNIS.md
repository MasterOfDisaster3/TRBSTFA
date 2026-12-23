# Ergebnisse

## Trendkanäle auf Tageskerzen: Bruch und Boden (23.12.2026)

658 Reihen (647 Aktien, 11 Fonds), Tageskerzen ab 2003, Rechnung aus `kanal.py`, Regeln in `bruch.py` vor dem Lauf festgelegt. Verglichen
wird mit zufälligen Tagen derselben Aktie im selben Jahr mit gleich weit entfernten Marken.

**Kein Vorteil belegt, weder für den Bruch noch für den Boden.** Ab 2016 erreicht keine der 42 Einstellungen einen t-Wert von 2.

| Mittlerer Kanal, Grenze 0,5 ATR | Kanal bis 2015 | Zufall | t | Kanal ab 2016 | Zufall | t |
| --- | --- | --- | --- | --- | --- | --- |
| Boden berührt: Kurs erreicht die Mitte, bevor er gleich weit fällt | 61,8 % | 59,8 % | 1,1 | 58,4 % | 58,7 % | -0,1 |
| Nach dem Bruch nach unten: Kurs erreicht trotzdem die Mitte zuerst | 65,6 % | 60,4 % | 3,8 | 60,6 % | 59,5 % | 0,4 |

- **Boden:** Bei kleinen Kanälen erreicht der Kurs die Mitte ab 2016 sogar 0,8 bis 1,8 Punkte seltener als an zufälligen Tagen, bei mittleren
  liegt der Unterschied zwischen -0,6 und +1,5 Punkten. Beides ist Zufallsschwankung. Der Boden allein ist auf Tageskerzen kein Kaufgrund.
- **Bruch:** Bis 2015 kehrte der Kurs nach dem Bruch mittlerer Kanäle 3 bis 5 Punkte öfter zur Mitte zurück als an zufälligen Tagen, seit 2016
  nicht mehr. Ein Bruch sagt also nicht, dass es weiter fällt. Keine Grenze zwischen 0 und 2 ATR ist nachweislich besser, 0,5 ATR bleibt.
- **Große Kanäle** kommen auf Tageskerzen zu selten vor (178 bis 626 Fälle je Einstellung), ihre Werte sind nicht zu deuten.
- **Grenzen:** Gemessen wird ab dem Schluss der Kerze, nicht ab einer Limit-Order auf der Linie. Kosten sind nicht enthalten. Viele
  verschwundene Aktien fehlen bei Yahoo. Über Stunden- und Minutenkerzen sagt der Test nichts.

## Stunden- und Minutenkerzen: Entwicklungsjahre, Zwischenstand (23.12.2026)

**Bisher ist keine Strategie belegt.** Gerechnet sind 1.668 Varianten in vier Runden, keine kommt auch nur in die Nähe von t = 2,5, weder beim
Gewinn nach Kosten noch beim Vorsprung vor Zufallskäufen. Die Schlussprüfung wurde nicht geöffnet.

Aktien: 62 zufällig gezogene S&P-500-Mitglieder von Juli 2020, die heute noch im Index sind (Startwert 2020, Kurse von Twelve Data bis Ende
2023). Ausgeschiedene Firmen fehlen, das schönt den Gewinn, aber nicht den Vergleich mit Zufallskäufen. 5- und 15-Minuten-Kerzen liegen erst
für 8 Aktien und ein Jahr vor. Dividenden sind nicht enthalten. Die im Plan gezogenen 64 Aktien folgen, wenn der Mac wieder erreichbar ist.

| Timeframe | Varianten ab 100 Trades | davon im Plus | höchster t-Wert Gewinn | höchster t-Wert gegen Zufall |
| --- | --- | --- | --- | --- |
| 5 Minuten | 150 | 0 | -0,5 | 1,8 |
| 15 Minuten | 106 | 1 | 0,6 | 1,7 |
| Stunde | 280 | 56 | 1,1 | 1,4 |
| Tag | 119 | 68 | 0,8 | 1,3 |

Ohne Bot-Regel und ohne `frueh`, Kosten 0,17 % je Order.

- **Kosten entscheiden auf kleinen Kerzen.** Auf 5 Minuten verliert fast jede Variante um 0,32 % je Trade, die Kosten allein sind 0,34 %. Vor
  Kosten bleibt also nichts übrig, was man sparen könnte: Mit 0,05 % je Order sind es immer noch -0,08 %.
- **Ein Ziel von 2:1 macht aus einem Kauf ohne Vorteil keinen Gewinn.** Es braucht mehr als ein Drittel Gewinner. Auf 5 Minuten erreichen die
  Kanalkäufe in Runde 1 10 bis 25 %, auf Stundenkerzen meist 22 bis 34 %, genau wie Zufallskäufe mit denselben Marken.
- **Kauf am Boden** ist auf Stundenkerzen nicht besser als ein späterer Kauf (-0,30 % gegen -0,02 % je Trade, beides nicht belegt).
- **Weiter Stop:** Auf Stunden- und Tageskerzen steigt der Gewinn je Trade mit dem Abstand, der von Zufallskäufen aber ebenso. Das ist der
  steigende Markt bei längerer Haltedauer, kein Vorteil der Regel.
- **Einziger Hinweis:** Führt auf Stundenkerzen ein kleiner Abwärtskanal zum Boden des mittleren Aufwärtskanals, verbessern sich alle sechs
  Paare in Runde 2, im Mittel von -0,37 % auf -0,01 % je Trade. In Runde 3 liegen 48 solche Varianten im Mittel 0,09 Punkte vor dem Zufall, die beste
  bei +1,02 % je Trade mit nur 67 Trades und t = 1,0. Das kann Zufall sein. Um 0,4 Punkte zu belegen, braucht es ungefähr 1.200 Trades,
  also mehrere hundert Aktien.
- **Regeln aus Studien:** Der Rücksetzer (RSI 2 über dem 200-Tage-Durchschnitt) ist auf Stundenkerzen mit +0,1 bis +0,6 % je Trade im Plus, der
  Vorsprung vor Zufallskäufen beträgt höchstens 0,2 Punkte (t = 0,7). Jahreshoch und Sturz in einer Stunde bringen keinen Vorsprung.
