# Leerverkäufer in Europa: Was verraten ihre Positionen?

Festgelegt am 29.12.2026, bevor ein Kurs mit einer Position verbunden war. Getrennt vom Bot.

Wer in Europa mindestens 0,5 % der Aktien einer Firma leer verkauft hat, muss das mit Namen veröffentlichen. Diese Anleger rechnen mit fallenden Kursen, und
die Forschung gibt ihnen im Schnitt recht: Ihre Positionen in 15 Ländern brachten 2012 bis 2014 rund 5 bis 7 % pro Jahr ([Jank,
Smajlbegovic](https://www.cfr-cologne.de/download/workingpaper/cfr-15-15.pdf)), nach Abzug bekannter Muster aber nichts mehr. Neu ist hier der lange Zeitraum
danach. Der Bot verkauft nicht leer. Nützlich wäre das Ergebnis als Warnung: diese Aktien nicht kaufen.

## Daten

- **Frankreich:** alle seit November 2012 veröffentlichten Positionen, [data.gouv.fr](https://www.data.gouv.fr/datasets/62738e33f1be79935d3e5553), Licence
  Ouverte 2.0.
- **Nordeuropa als Wiederholung:** Schweden, Norwegen und die Niederlande zusammen, soweit deren Aufsicht das Laden durch Programme erlaubt. Großbritannien
  fällt weg, die FCA verbietet es.
- Tageskurse von Yahoo. Pleiten und Übernahmen fehlen dort zum Teil. Das lässt Aktien mit Leerverkäufern besser aussehen, als sie waren.

## Regeln

- **Wann bekannt:** Eine Position zählt ab dem Tag nach ihrer Veröffentlichung. Gemessen wird von Wochenschluss zu Wochenschluss.
- **Auswahl:** nur Firmen, für die bis dahin schon einmal eine Position veröffentlicht war. Wer erst später dazukommt, zählt vorher nicht, sonst flösse Wissen
  aus der Zukunft ein. Kurs ab 1 Euro (10 Kronen), üblicher Umsatz ab 1 Million Euro (10 Millionen Kronen) je Woche.
- **Gruppen, jede Woche neu, gleich gewichtet, ab 10 Aktien:** *leer* (Summe der Positionen über null), *stark leer* (Summe ab 3 %), *gerade beendet* (die
  letzte Position ist in den vergangenen 12 Wochen weggefallen), *frei* (alle übrigen).
- **Messung:** Alpha pro Jahr gegen die Gruppe *frei*, Wochenrenditen, Fehler nach Newey-West mit 8 Wochen. Hälften bis 2019 und ab 2020.
- **Datenfehler:** Wochen mit mehr als 50 % Bewegung, die in der Woche danach fast genau zurückgenommen wird, fallen heraus.

## Aussagen (je Land drei, zusammen sechs)

1. Aktien mit Leerverkäufern laufen schlechter als freie.
2. Aktien mit einer Summe ab 3 % laufen schlechter als freie.
3. Aktien, bei denen der letzte Leerverkäufer gerade ausgestiegen ist, laufen weiter schlechter. In den USA war das so ([Blocher und andere
   2022](https://alphaarchitect.com/2023/03/short-covering/)).

**Belegt** ab t = -3,3 in beiden Hälften mit demselben Vorzeichen (rund 111 Aussagen samt den bisherigen). **Spur** ab t = -2,0, beide Hälften und beide
Länder mit demselben Vorzeichen. Ein Ergebnis in die Gegenrichtung ist keine Kaufregel, sondern höchstens Anlass für einen neuen Plan. Gemessen wird ohne
Kosten, denn etwas nicht zu kaufen, kostet nichts.
