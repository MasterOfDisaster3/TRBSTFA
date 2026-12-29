# Ergebnis vom 29.12.2026

Gerechnet nach dem Prüfplan in `README.md`, Teil 1 bis 3 mit Stand `6f7ee2d`, jedes Programm genau einmal. Vorab geprüft: Zuordnung von Firmen und
Aktien (581 von 606 über die Firmennummer), alle 457 Fälle der Vorstandskäufe aus den Rohdaten nachgerechnet, gemeldete Preise gegen Kurse verglichen
(99,4 % passen).

**Keine der Regeln für Käufe ist belegt, und keine erreicht die niedrigere Stufe für einen Versuch im Paper-Trading.** Belegt ist eine Aussage zum Risiko: Kurz vor
Quartalszahlen fällt der Verlust am Stop größer aus als geplant (Teil 4). Teil 4 bis 7 kamen am selben Tag dazu, jeder Plan stand vor seinem Ergebnis fest.

## Teil 1: Körbe aus Firmenzahlen (29.03.2012 bis 21.12.2026, 50 Aktien, nach Kosten)

| Korb | Alpha pro Jahr | t | Hälften | Jahre vorn | bei doppelten Kosten | Rangkorrelation (t) | Urteil |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ertragskraft | +1,2 % | 0,99 | +1,0 % und +1,5 % | 8 von 15 | +1,1 % | 0,010 (0,90) | nein |
| Auszahlung | +0,8 % | 0,56 | +0,5 % und +1,2 % | 9 von 15 | +0,6 % | 0,023 (1,63) | nein |
| Ruhig und zahlend | +2,2 % | 1,47 | +3,9 % und +0,5 % | 9 von 15 | +1,9 % | 0,006 (0,31) | nein |
| Gewinndynamik | -0,8 % | -0,70 | -0,2 % und -1,6 % | 6 von 15 | -1,7 % | -0,007 (-0,83) | nein |
| Alle vier | +2,2 % | 1,74 | +3,8 % und +0,6 % | 9 von 15 | +1,8 % | 0,015 (1,30) | nein |

| Korb | Rendite pro Jahr | dieselben Aktien | SPY | Sharpe Ratio (Korb, Aktien, SPY) | Größter Rückgang | Umschlag pro Jahr |
| --- | --- | --- | --- | --- | --- | --- |
| Ertragskraft | +14,2 % | +13,4 % | +13,8 % | 0,86, 0,82, 0,86 | -34,0 % | 0,4 |
| Auszahlung | +14,3 % | +12,9 % | +13,8 % | 0,80, 0,79, 0,86 | -43,6 % | 0,6 |
| Ruhig und zahlend | +12,9 % | +12,9 % | +13,8 % | 0,88, 0,79, 0,86 | -37,7 % | 0,7 |
| Gewinndynamik | +11,4 % | +12,9 % | +13,8 % | 0,71, 0,79, 0,86 | -38,1 % | 2,4 |
| Alle vier | +13,5 % | +12,8 % | +13,8 % | 0,89, 0,79, 0,86 | -37,6 % | 1,0 |

Vier von fünf Körben liegen leicht vorn, wie es die Forschung für solche Merkmale erwarten lässt (0 bis 1 % pro Jahr, hier etwas mehr). Mit 15 Jahren und
50 Aktien lässt sich das nicht vom Zufall trennen. Der Vorsprung der besten beiden stammt fast ganz aus den Jahren bis 2018, danach bleibt etwa ein
halbes Prozent. Gegen den SPY bleibt bei der Rendite nichts übrig, nur die Schwankung ist bei „Ruhig und zahlend“ und „Alle vier“ etwas kleiner.

## Teil 2: Käufe von Vorständen und Aufsichtsräten

| Fälle | Anzahl | Vorsprung je Fall vor Kosten | Alpha pro Jahr | t |
| --- | --- | --- | --- | --- |
| alle | 457 | +1,7 % | -2,6 % | -1,43 |
| bis 2015 | 216 | +3,0 % | -1,4 % | -0,43 |
| ab 2016 | 241 | +0,5 % | -2,8 % | -1,32 |

Urteil: nein. Je Fall steht vor Kosten ein Plus, im Alpha ein Minus. Das Alpha zieht Kosten und Marktrisiko ab und zählt Tage statt Fälle. Viele Fälle
liegen in Krisen (55 allein 2008), danach erholten sich solche Aktien mit dem Markt.

## Teil 3: Pflichtmeldungen nach Art, Suche 2005 bis 2014, vor Kosten

| Art | Anzahl | Vorsprung je Fall | Alpha pro Jahr | t |
| --- | --- | --- | --- | --- |
| 7.01 freiwillige Mitteilung | 3.046 | -0,2 % | -1,6 % | -1,77 |
| 5.02 Wechsel im Vorstand | 4.260 | -0,2 % | -1,0 % | -1,40 |
| 5.07 Hauptversammlung | 1.441 | +0,2 % | +1,8 % | 0,98 |
| 2.03 neue Schulden | 1.355 | +0,1 % | +1,1 % | 0,77 |
| 5.03 Satzung geändert | 1.425 | -0,3 % | -1,2 % | -0,74 |
| 1.01 wichtiger Vertrag | 2.832 | -0,0 % | -1,1 % | -0,70 |
| 1.02 Vertrag beendet | 494 | +0,4 % | +1,2 % | 0,47 |
| 2.05 Umbau, Stellenabbau | 233 | +0,6 % | +0,9 % | 0,42 |
| 8.01 sonstiges Ereignis | 4.446 | -0,0 % | -0,2 % | -0,35 |
| 2.01 Kauf oder Verkauf von Firmenteilen | 376 | +0,2 % | +0,6 % | 0,29 |
| 3.03 Rechte der Aktionäre geändert | 266 | -0,0 % | -1,6 % | -0,29 |

Keine Art erreichte t = 2,0, deshalb gab es ab 2015 nichts zu bestätigen. Diese Jahre sind für diese Frage unbenutzt. Bei elf Arten wäre schon durch
Zufall ein Wert um 1,9 zu erwarten.

## Teil 4: Kauf kurz vor einem Bericht (Stand `959e15d`, ein Lauf, 602 Aktien, 2006 bis 2026)

| Aussage | kurz davor | andere Käufe am selben Tag | Unterschied | t | Hälften | Urteil |
| --- | --- | --- | --- | --- | --- | --- |
| Netto je Trade | +0,91 % | +0,44 % | +0,48 % | 2,40 | +0,45 % und +0,50 % | keine Sperre nötig |
| Verlust am Stop, geplant = 1 | 1,14 | 1,07 | 0,07 | 5,28 | 0,05 und 0,09 | belegt |

| Handelstage bis zum erwarteten Bericht | Trades | Netto je Trade | Gewinner | Verlust am Stop | Stop um mehr als ein Viertel übersprungen |
| --- | --- | --- | --- | --- | --- |
| 1 bis 5 | 5.966 | +0,67 % | 36 % | 1,17 | 12 % |
| 6 bis 10 | 6.239 | +0,68 % | 35 % | 1,10 | 8 % |
| 11 bis 20 | 12.474 | +0,77 % | 35 % | 1,07 | 7 % |
| 21 bis 40 | 25.132 | +0,59 % | 34 % | 1,07 | 6 % |
| 41 bis 70 | 24.769 | +0,41 % | 32 % | 1,04 | 5 % |

Käufe kurz vor einem Bericht gehen nicht schlechter aus. Wird der Stop ausgelöst, ist der Verlust dort aber im Schnitt 14 % größer als geplant statt 7 %. Wer
das Risiko je Trade festlegt, sollte das einrechnen. Dass solche Käufe sogar besser liefen, war nicht vorhergesagt und bestätigte sich nicht (Teil 5).
Der erwartete Termin lag bei 90 % der Signaltage höchstens fünf Handelstage daneben.

## Teil 5: Kauf kurz vor dem Bericht, Bestätigung an neuen Aktien (Stand `22a8d91`, ein Lauf)

| Aktien | Vergleich | Unterschied je Trade | t | Hälften |
| --- | --- | --- | --- | --- |
| neue (entscheiden) | andere Käufe desselben Tages | -0,05 % | -0,27 | -0,05 % und -0,05 % |
| neue (entscheiden) | alle Aktien halten, dieselben Tage | -0,25 % | -1,57 | -0,08 % und -0,33 % |
| S&P 500 | andere Käufe desselben Tages | +0,48 % | 2,40 | +0,45 % und +0,50 % |
| S&P 500 | alle Aktien halten, dieselben Tage | +0,01 % | 0,03 | -0,31 % und +0,24 % |

**Urteil: nein.** Der auffällige Wert aus Teil 4 wiederholt sich an 648 neuen Aktien mit 2.815 Käufen nicht. Auch beim S&P 500 waren diese Käufe nur besser als andere
Käufe nach denselben Regeln, nicht besser als einfaches Halten.

Von 1.000 gezogenen Firmen hatten 946 Kurse, die meisten übrigen wurden 2026 übernommen. Acht gezogene Firmen standen früher unter anderem Kürzel im S&P 500 (VYX, CAR, VAL,
CVSA, VIAV, BFH, FHI, TNL). Sie hatten in keinem früheren Test Kurse aus ihrer Indexzeit, die Ziehung blieb deshalb unverändert. Alle 24 Tagessprünge über +100 %
oder unter -70 % wurden vor dem Lauf angesehen, offensichtliche Datenfehler waren nicht dabei.

## Teil 6: Nachlauf nach dem Bericht (Stand `9a3a793`, ein Lauf, dieselben neuen Aktien)

| Aktien | Regel | Fälle | Vorsprung je Fall vor Kosten | Alpha pro Jahr | t | Alpha bis 2015 und ab 2016 | Urteil |
| --- | --- | --- | --- | --- | --- | --- | --- |
| neue (entscheiden) | kaufen, Reaktion ab +2 | 4.211 | -0,2 % | -1,8 % | -1,35 | -0,8 % und -2,7 % | nein |
| neue (entscheiden) | meiden, Reaktion ab -2 | 4.047 | -0,1 % | -2,9 % | -2,07 | -4,7 % und -0,8 % | Kandidat |
| S&P 500 | kaufen | 6.619 | -0,0 % | -1,2 % | -1,50 | -0,2 % und -2,1 % | |
| S&P 500 | meiden | 6.315 | +0,0 % | +0,1 % | 0,12 | +0,3 % und -0,2 % | |

| Reaktion in üblichen Bewegungen | neue Aktien, 60 Tage danach | S&P 500, 60 Tage danach |
| --- | --- | --- |
| unter -4 | +0,28 % | -0,38 % |
| -4 bis -2 | -0,40 % | +0,24 % |
| -2 bis 0 | -0,06 % | +0,10 % |
| 0 bis 2 | +0,14 % | -0,07 % |
| 2 bis 4 | +0,32 % | -0,26 % |
| über 4 | -0,79 % | +0,40 % |

**Kaufen nach starken Zahlen bringt nichts.** „Meiden“ nach schwachen Zahlen erreicht nach der festgelegten Regel gerade die Stufe Kandidat. Eingebaut werden sollte es
trotzdem nicht: Seit 2016 ist fast nichts davon übrig (t = -0,55), nach den schwächsten Berichten liefen die Aktien sogar etwas besser als der Durchschnitt, beim S&P 500
zeigt sich nichts, und bei 27 Aussagen ist ein t-Wert um 2 schon durch Zufall zu erwarten.

## Teil 7: Änderungen am Text der Berichte (Stand `4552531`, ein Lauf, 31.03.2006 bis 21.12.2026)

| Regel | Alpha pro Jahr | t | bis 2015 und ab 2016 | Rangkorrelation (t) | Urteil |
| --- | --- | --- | --- | --- | --- |
| kaufen: 50 Aktien mit kaum geändertem Text, nach Kosten | -0,1 % | -0,15 | -0,1 % und -0,2 % | 0,009 (1,21) | nein |
| meiden: stark geändertes Fünftel, 3.562 Fälle | +2,4 % | 2,73 | +2,4 % und +2,5 % | | nein |

Der Korb brachte +12,7 % pro Jahr, dieselben Aktien im Schnitt +12,6 %, der SPY +10,7 %. Der Abstand zum SPY sagt nichts, weil es Texte nur für Firmen gibt, die
heute noch groß sind. Bei „meiden“ zeigt das Vorzeichen in die falsche Richtung: Diese Aktien liefen besser als der Durchschnitt, nicht schlechter. **Daraus folgt
keine Kaufregel, denn der Maßstab passt hier nicht:** Verglichen wird mit allen Indexaktien, auch den später abgestiegenen. Nachgerechnet nach dem Test brachten die
484 Aktien mit Texten 13,25 % pro Jahr, alle Indexaktien 11,65 %. Allein das erklärt 1,6 der 2,4 Prozentpunkte. Diesen Vergleich hätte schon der Plan richtig festlegen
müssen. Am Urteil ändert es nichts, denn auch gegen den passenden Maßstab liefen diese Aktien nicht schlechter.

Vorab ohne Renditen geprüft: Ein Lagebericht fand sich in 91 % von 34.134 Berichten, 17 von 20 Stichproben waren richtig abgegrenzt (genau die verlangte Zahl). In
3,5 % der Lageberichte steckt eine Bilanz mit, vor allem bei Banken. Der Median der Ähnlichkeit macht 2020 keinen Sprung (0,993 nach 0,995). Die Berichte sind insgesamt
fast wortgleich, der Rang trennt also oft winzige Unterschiede.

## Was daraus folgt

- Bei großen US-Aktien steckt in frei verfügbaren Firmendaten kein Vorteil, der sich mit dieser Datenmenge belegen lässt. Das deckt sich mit den
  Tests aus Kursen (`../timeframes`, `../rangliste`, `../lernen`).
- Die Art der Meldung allein sagt nichts über die Richtung, und wie stark sich ein Bericht ändert, auch nicht. Nicht geprüft ist, was inhaltlich drinsteht.
- Bekannte Grenzen: 82 von 7.967 Indexjahren ohne Meldungen (vor allem Zweitaktien wie GOOG und NWS), Kurse verschwundener Firmen fehlen zum Teil.
- Versuche in diesem Ordner bisher: fünf Körbe, eine Regel zu Käufen, elf Arten von Meldungen, vier Aussagen zu Käufen vor Berichten, zwei zum Nachlauf,
  zwei zu Textänderungen.
