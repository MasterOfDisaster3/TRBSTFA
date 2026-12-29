# Umsatz: Erholen sich Aktien nach einem Ausverkauf mit hohem Umsatz?

Die stärkste Spur aus zwölf Forschungsrunden am 29.12.2026. Die Vermutung von Claude: In unruhigen Zeiten verkaufen manche aus Not. Das erkennt man am
Umsatz, und danach erholt sich der Kurs. Auf den 200 Aktien der Gegenprobe lagen solche Aktien nach 5, 10 und 20 Tagen 0,34, 0,43 und 0,61 % vor dem Markt
(p 0,034, 0,021, 0,008, vor Kosten), ohne hohen Umsatz war es fast nichts. Es war die beste von 34 Vermutungen, und eine liegt immer vorn. Deshalb
einmal auf Aktien, an denen diese Frage noch nie gestellt wurde.

## Prüfplan, festgelegt vor dem ersten Lauf

- **Lage:** RSI der letzten 2 Tage unter 10, Umsatz über dem 1,5-Fachen des 20-Tage-Schnitts, Marktlage der Aktie „volatil“. Genau so stand sie im
  Versuchsbuch, nichts wird verändert.
- **Aktien:** die 301 aus `../haltedauer`, frühere und heutige Mitglieder des S&P 500, 2003 bis 2023, je nur solange sie im Index waren. Nur sie entscheiden.
  Die 200 stehen zum Vergleich daneben. Kurse ab 2024 bleiben zu.
- **Frage 1, steckt eine Information darin?** Gegen ähnlich schwankende Aktien ohne Signal am selben Tag, Verkauf nach 5, 10 oder 20 Tagen, ohne Stop.
- **Frage 2, lässt sie sich handeln?** Gegen den Markt in denselben Tagen, nach Kosten: Ausstieg wie der Bot, 10 und 20 Tage mit Stop 8 % und Ziel 16 %.
- **Belegt** ist etwas ab p höchstens 0,05 geteilt durch drei, je Frage. Käufe desselben Halbjahrs zählen zusammen als ein Fall. Gerechnet wird wie in
  `../haltedauer`, dort stehen auch Kontrolle und Grenzen.
- **Nur zur Ansicht:** dieselbe Lage ohne hohen Umsatz (ganz sauber trennt das nicht, er kann ein paar Tage davor gelegen haben), die beiden Hälften
  der Jahre, ohne Krisen, heutige Mitglieder und ausgeschiedene.

Ist Frage 2 belegt, geht die Regel mit dem besten Ausstieg in die Schlussprüfung ab 2024. Ist nur Frage 1 belegt, erfährt es die KI als Baustein, gehandelt
wird es nicht. Ist nichts belegt, erfährt sie das ebenso und sucht woanders.

## Laufen lassen

```bash
python forschung/umsatz/umsatz.py QUELLE data/gegenprobe ergebnis.json
```
