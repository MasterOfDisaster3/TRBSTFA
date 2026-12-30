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
  aus der Zukunft ein. Üblicher Umsatz ab 1 Million Euro (10 Millionen Kronen) je Woche.
- **Gruppen, jede Woche neu, gleich gewichtet, ab 10 Aktien:** *leer* (Summe der Positionen über null), *stark leer* (Summe ab 3 %), *gerade beendet* (die
  letzte Position ist in den vergangenen 12 Wochen weggefallen), *frei* (alle übrigen).
- **Messung:** Alpha pro Jahr gegen die Gruppe *frei*, Wochenrenditen, Fehler nach Newey-West mit 8 Wochen. Hälften bis 2019 und ab 2020.
- **Datenfehler:** Wochen mit mehr als 50 % Bewegung, die in der Woche danach fast genau zurückgenommen wird, fallen heraus.

## Aussagen (je Land drei, zusammen sechs)

1. Aktien mit Leerverkäufern laufen schlechter als freie.
2. Aktien mit einer Summe ab 3 % laufen schlechter als freie.
3. Aktien, bei denen der letzte Leerverkäufer gerade ausgestiegen ist, laufen weiter schlechter. In den USA war das so ([Blocher und andere
   2022](https://alphaarchitect.com/2023/03/short-covering/)).

**Belegt** ab t = -3,5 in beiden Hälften mit demselben Vorzeichen (rund 200 Aussagen samt allen bisherigen). **Spur** ab t = -2,0, beide Hälften und beide
Länder mit demselben Vorzeichen. Ein Ergebnis in die Gegenrichtung ist keine Kaufregel, sondern höchstens Anlass für einen neuen Plan. Gemessen wird ohne
Kosten, denn etwas nicht zu kaufen, kostet nichts.

## Nach dem Laden ergänzt, vor der ersten Rendite

- Frankreich: 42.319 Meldungen zu 275 ISIN. Für 87 % der Meldungen gibt es Kurse (187 Aktien). Es fehlen vor allem Firmen, die es nicht mehr gibt: Von den
  2013 bis 2016 gemeldeten haben 77 bis 79 % Kurse, ab 2023 93 bis 99 %. Unter den fehlenden sind mehrere Pleiten, ein Nachteil wird also eher zu klein
  gemessen als zu groß.
- Das Ende der Veröffentlichung steht in der Datei bei jeder Zeile einer Kette, auch bei den älteren. Damit kein Wissen aus der Zukunft einfließt, gilt eine
  Position nur bis zur nächsten Meldung desselben Halters.
- Alte und neue ISIN einer Firma laufen unter einem Kürzel. Meldungen über 25 % sind Tippfehler und fallen weg.
- Die Hürde für „belegt“ steigt von 3,3 auf 3,5, weil die Landkarte viele Aussagen dazugebracht hat.
- Frankreich wird einmal gerechnet, Nordeuropa später einmal für sich.
- Veröffentlicht ein Halter am selben Tag mehrere Meldungen, gilt die mit der jüngsten Position. Was nachgereicht wird, obwohl schon eine jüngere Position
  bekannt ist, zählt nicht.
- **Kein Mindestkurs mehr.** Yahoo rechnet alte Kurse nach Zusammenlegungen hoch und nach Kapitalerhöhungen herunter, den damaligen Kurs gibt es dort nicht.
  Orpea stünde 2021 bei 6 statt bei 97 Euro. Jeder Filter auf den Kurs wüsste, wer später frisches Geld brauchte. Es bleibt der Mindestumsatz, den die
  Umrechnung nicht verändert.
- Vier falsch umgerechnete Stellen zählen nicht: Atos (Wochen ab 08.11. bis 29.11.2024), Emeis (10.11. bis 24.11.2023), Neovacs (28.01.2022) und Vivendi
  (06.12.2024, der Wert der Abspaltungen fehlt). Festgelegt, bevor eine Gruppenrendite berechnet war.

## Wiederholung: Schweden und die Niederlande (festgelegt nach Frankreich, vor der ersten Rendite von dort)

- Beide Aufsichten erlauben die Nutzung mit Quellenangabe: [Finansinspektionen](https://www.fi.se/sv/om-fi/om-webbplatsen/oppen-data/) und
  [AFM](https://www.afm.nl/nl-nl/over-de-afm/over-deze-website), Stand 28.12.2026. Norwegen gibt nur die letzten zwei Jahre heraus und fällt weg.
- Schweden: 40.238 Meldungen zu 424 ISIN, 90 % davon mit Kursen, anfangs 72 bis 79 %. Niederlande: 22.394 Meldungen zu 88 ISIN, 99,5 % mit Kursen.
- Der Tag der Veröffentlichung fehlt. Gemeldet wird bis zum nächsten Handelstag, deshalb zählt eine Position erst ab dem zweiten Handelstag danach.
- In Schweden haben 134 alte Positionen nie eine Schlussmeldung. Jede Meldung verfällt nach zwei Jahren.
- Beide Länder werden zusammen gerechnet. Vorher wird je Woche der Unterschied der Länder abgezogen, sonst würde man Schweden gegen die Niederlande messen.
- Falsch verrechnete Ausschüttungen werden wie bei den kleinen Firmen berichtigt.
- Zusätzlich werden beide Schätzungen nach Genauigkeit zusammengefasst. **Belegt** ist eine Aussage auch, wenn sie dort t = -3,5 erreicht und in beiden
  Ländern beide Hälften negativ sind.
- **Zu früh umgerechnet:** Seit 2024 rechnet Yahoo Kapitalerhöhungen und Abspaltungen drei bis acht Handelstage zu früh ein und lässt die Kurse davor stehen.
  So entsteht ein Sturz, den es nie gab, bei Bonava -40 % statt +6 % in einer Woche. Das trifft oft Firmen mit Leerverkäufern und würde die These künstlich
  stützen. Eine feste Regel erkennt solche Tage am Wechsel von echten zu krummen Kursen (20 Tage echt, dann 2 bis 12 krumm), sie zählen als null. Sie findet
  alle 22 bekannten Fälle ohne Fehlalarm. Keine Einzelliste, damit niemand unbewusst auswählt.
- Vier Wochen mit fehlenden großen Ausschüttungen zählen nicht: Kinnevik (November 2019, Juni 2024), MTG (Juni 2022), Tele2 (Mai 2013).
- Drei Wochen nach Kapitalerhöhungen mit riesigen Kursgewinnen, die so kaum jemand erzielen konnte (Intrum, Viaplay, Xbrane), bleiben drin. Sie sprechen gegen
  die These, und sie zu streichen, würde ihr helfen.
- **Frankreich wird mit denselben Berichtigungen noch einmal gerechnet,** weil der Fehler auch dort steckt (Clariane, Eutelsat, Alstom) und das erste Ergebnis
  zugunsten der These verzerrt. Beide Zahlen werden berichtet, es gilt die berichtigte.
