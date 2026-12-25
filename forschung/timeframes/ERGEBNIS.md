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

## Stunden- und Minutenkerzen: Entwicklungsjahre (23. bis 25.12.2026)

**Ergebnis: Auf 5 Minuten, 15 Minuten und Stundenkerzen verdient keine der Strategien nach Kosten nachweisbar Geld.** Kauf am Boden des
Kanals, Ziel mindestens 2:1, weiter oder enger Stop, Trendfilter, kleiner Kanal im großen: Alles liegt nach Kosten so weit hinten, wie die
Kosten hoch sind, und unterscheidet sich nicht von Zufallskäufen derselben Aktien. Die Schlussprüfung bleibt ungeöffnet.

### 5 und 15 Minuten auf 156 neuen Aktien (Juli 2022 bis Juni 2023)

Vorher festgelegt waren zwei Fragen:

1. **Hält die beste 15-Minuten-Variante (`klein dreh`, Stop 4 ATR)? Nein.** Mit Verkauf `laufen` wurden aus +0,20 % je Trade -0,16 % (3.894 Trades),
   mit `ziel` aus -0,03 % -0,20 %. Der Vorsprung vor Zufallskäufen fiel von +0,43 und +0,33 % auf -0,02 und -0,08 %.
2. **Liegt auf 5 Minuten eine Variante im Plus? Praktisch nicht.** Eine von 298, mit +0,02 % je Trade (t = 0,1).

| Timeframe | Varianten ab 300 Trades | im Plus | Ø je Trade nach Kosten | Ø Vorsprung vor Zufall | höchster t-Wert Gewinn | höchster t-Wert gegen Zufall |
| --- | --- | --- | --- | --- | --- | --- |
| 5 Minuten | 298 | 1 | -0,29 % | -0,02 % | 0,1 | 1,3 |
| 15 Minuten | 254 | 5 | -0,25 % | -0,05 % | 0,3 | 1,0 |

- **Niedrigere Kosten retten es nicht:** Mit 0,05 % statt 0,17 % je Order bleiben im Mittel -0,06 % (5 Minuten) und -0,02 % (15 Minuten).
- **Die Regel hinter dem Apple-Trade** (`bot`) verliert auf 5 Minuten 0,31 % und auf 15 Minuten 0,25 % je Trade, bei 42.577 und 15.154 Trades.
- **Kleiner Kanal im großen:** auf 5 Minuten 0,05 Punkte besser als ohne, das ist ein Siebtel der Kosten.
- BALL und BNY fehlen: Unter diesen Kürzeln liefert Twelve Data für die Zeit davor ein anderes Wertpapier. BNY steckt noch in den 136 Aktien
  mit Stundenkerzen, eine von 136 ändert dort nichts Wesentliches.

### Wiederholung auf 136 neuen Aktien: der Hinweis war Zufall

Dieselben Varianten auf Stundenkerzen, dieselben Jahre, aber 136 Aktien, die in keiner Runde vorkamen (die nächsten aus derselben
Ziehung). Die Prüfung stand vorher fest: Bleibt der Vorsprung des kleinen Abwärtskanals zum Boden bestehen?

| Kauf mit kleinem Abwärtskanal, 24 Varianten je Kauf | 62 Aktien | 136 neue Aktien |
| --- | --- | --- |
| `boden`: Vorsprung vor Zufallskäufen | +0,15 % (t 0,7) | -0,07 % (t -0,3) |
| `dreh`: Vorsprung vor Zufallskäufen | +0,07 % (t 0,2) | +0,06 % (t 0,2) |
| Beste Variante aus Runde 3: Gewinn je Trade nach Kosten | +1,02 % (67 Trades) | -0,09 % (163 Trades) |

- **Nein.** Von den zehn Varianten mit dem größten t-Wert gegen den Zufall bleibt auf den neuen Aktien im Mittel +0,01 % übrig.
- **Auch dort ist nichts belegt:** 65 von 282 Varianten liegen im Plus, der höchste t-Wert ist 1,4, beim Gewinn wie beim Vorsprung.
- **Später Kauf über der Kanalmitte** (`spaet`) ist als einzige Gruppe auf beiden Aktienmengen meist im Plus, zusammen bis +0,6 % je Trade,
  t höchstens 0,7. Der
  Gewinn stammt aus dem Marktanstieg 2021 (+2,4 %), 2022 waren es -1,9 %. Zufallskäufe derselben Aktien bringen fast dasselbe.
- **Rücksetzer** (RSI 2 über dem 200-Tage-Durchschnitt) mit engem Stop: Vorsprung +0,05 und +0,03 %, also gleiches Vorzeichen, aber nur ein
  Zehntel der Kosten.
- **Mehr Aktien helfen kaum:** Sie bewegen sich mit dem Markt, deshalb wächst der t-Wert langsamer als die Zahl der Trades.

**Folge:** Kanalstrategien auf Stundenkerzen werden nicht weiter verfeinert, und keine kommt in den Bot. Die Schlussprüfung bleibt
ungeöffnet, denn keine Variante hat sie verdient. Die Jahre ab 2024 stehen so für eine bessere Idee unberührt bereit.

### Vier Runden auf 62 Aktien

**Keine Strategie ist belegt.** Gerechnet sind 1.668 Varianten in vier Runden, keine kommt auch nur in die Nähe von t = 2,5, weder beim
Gewinn nach Kosten noch beim Vorsprung vor Zufallskäufen. Die Schlussprüfung wurde nicht geöffnet.

Aktien: 62 zufällig gezogene S&P-500-Mitglieder von Juli 2020, die heute noch im Index sind (Startwert 2020, Kurse von Twelve Data bis Ende
2023). Ausgeschiedene Firmen fehlen, das schönt den Gewinn, aber nicht den Vergleich mit Zufallskäufen. 5- und 15-Minuten-Kerzen liegen erst
für 8 Aktien und ein Jahr vor. Dividenden sind nicht enthalten. 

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
- **Einziger Hinweis (auf neuen Aktien nicht bestätigt, siehe oben):** Führt auf Stundenkerzen ein kleiner Abwärtskanal zum Boden des mittleren Aufwärtskanals, verbessern sich alle sechs
  Paare in Runde 2, im Mittel von -0,37 % auf -0,01 % je Trade. In Runde 3 liegen 48 solche Varianten im Mittel 0,09 Punkte vor dem Zufall, die beste
  bei +1,02 % je Trade mit nur 67 Trades und t = 1,0. Das kann Zufall sein.
- **Regeln aus Studien:** Der Rücksetzer (RSI 2 über dem 200-Tage-Durchschnitt) ist auf Stundenkerzen mit +0,1 bis +0,6 % je Trade im Plus, der
  Vorsprung vor Zufallskäufen beträgt höchstens 0,2 Punkte (t = 0,7). Jahreshoch und Sturz in einer Stunde bringen keinen Vorsprung.
