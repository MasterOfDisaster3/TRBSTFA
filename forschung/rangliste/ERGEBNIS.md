# Ergebnis: Ranglisten nicht bestanden, Schwankung und Berichtstage bestanden

Gerechnet am 23.12.2026 nach dem Prüfplan in `README.md`, ein Durchlauf, keine Einstellung nachträglich geändert (Stand `b50b5af`). Der Test der Quartalszahlen
kam am 29.12.2026 dazu, eigener Abschnitt unten.
Test vom 01.02.2012 bis 21.12.2026 auf 592 Aktien des S&P 500, 408.212 Zeilen, scikit-learn 1.10.0.

## Was belegt ist und was nicht

| Aussage | Ergebnis an ungesehenen Jahren | Bestanden |
| --- | --- | --- |
| Rangliste: Welche Aktien laufen besser als der Durchschnitt? | Alpha -5,8 % pro Jahr nach Kosten, t = -1,72 | nein |
| Ähnliche frühere Lagen sagen das Ergebnis voraus | Zusammenhang 0,002, t = 0,35 | nein |
| Fibonacci-Marken helfen | echte und erfundene Marken gleich gut (Zusammenhang je -0,0102), beide nicht besser als gar keine (t = 0,16 und 0,20) | nein |
| Schwankung der nächsten 20 Handelstage | Fehler 15 % kleiner als bei der einfachen Fortschreibung, in 93 % der Jahre besser, t = 9,01 | ja |
| Auffälliger Tag warnt vor Unruhe | 5.548 Fälle, danach 1,36-fache Schwankung, t = 3,06 | ja |
| Stop-Abstand nach Schwankung statt fester 8 % | +0,04 % je Trade, t = 0,23 | nein |
| Ordergröße nach Schwankung statt gleicher Beträge | Alpha +0,2 % pro Jahr, t = 0,55 | nein |
| Rangliste aus Quartalszahlen (29.12.) | Alpha -1,3 % pro Jahr nach Kosten, t = -0,37 | nein |
| Nächster Berichtstag aus dem Vorjahr (29.12.) | 84 % auf fünf Handelstage genau | ja |
| Sprung am Berichtstag (29.12.) | 3,2-fache Bewegung, je Aktie verschieden und vorhersagbar, t = 23,8 | ja |

## Prüfplan der Rangliste

| Prüfung | Ergebnis | Bestanden |
| --- | --- | --- |
| 1. Alpha nach Kosten > 0 mit t ≥ 2 | -5,8 % pro Jahr, t = -1,72, Beta 1,13 | nein |
| 2. Sharpe Ratio höher als SPY und einfache Rangliste | 0,43 gegen 0,88 und 0,63 | nein |
| 3. Beide Hälften und mindestens 60 % der Jahre positiv | Alpha -11,0 % und -1,1 %, 5 von 15 Jahren | nein |
| 4. Alpha auch bei doppelten Kosten > 0 | -9,1 % pro Jahr, t = -2,70 | nein |

| Depot nach Kosten | Rendite pro Jahr | Schwankung | Sharpe Ratio | Größter Rückgang |
| --- | --- | --- | --- | --- |
| Modell, 20 Aktien | +7,5 % | 23,5 % | 0,43 | -46,2 % |
| Durchschnitt aller Aktien | +13,4 % | 17,2 % | 0,82 | -39,3 % |
| Einfache Rangliste nach Kursanstieg | +14,4 % | 27,2 % | 0,63 | -44,7 % |
| SPY (S&P 500) | +14,2 % | 16,7 % | 0,88 | -33,7 % |
| RSP (S&P 500 gleichgewichtet) | +12,3 % | 17,0 % | 0,77 | -39,0 % |

Zusammenhang zwischen Rang und späterer Rendite: -0,012, t = -1,30. Mit vermischten Ergebnissen: -0,001 bis 0,006. Es gibt also
keinen Hinweis, dass das Modell in die Zukunft sieht, und keinen belegten Zusammenhang. Umdrehen lohnt sich deshalb auch nicht.
Von 43 einzelnen Kennzahlen erreichen zwei einen t-Wert über 2, so viele sind bei 43 Versuchen durch Zufall zu erwarten.

## Regel des Bots: trend_rsi(2, 10, 50, 200)

| Rang der Aktie beim Kauf | Trades | Netto je Trade | Durchschnitt der Aktien im selben Zeitraum | Überrendite |
| --- | --- | --- | --- | --- |
| alle | 44.271 | -0,10 % | +0,18 % | -0,29 % |
| unteres Drittel | 14.108 | -0,10 % | +0,18 % | -0,28 % |
| mittleres Drittel | 15.234 | -0,14 % | +0,16 % | -0,29 % |
| oberes Drittel | 14.929 | -0,08 % | +0,21 % | -0,28 % |

Die Rangliste hilft als Filter nicht. Die Regel selbst bringt vor Kosten etwa +0,24 % je Trade, die angenommenen Kosten von 0,34 % für Kauf und
Verkauf (Order zu 500 $) verbrauchen das ganz. Getestet ist die reine Regel auf allen Aktien, ohne die Stops des Bots und ohne die Auswahl
durch das Labor.

## Nach einem auffälligen Tag

Bewegung ab dem 4-Fachen der üblichen Tagesschwankung bei mindestens 3-fachem Volumen, gegen den Durchschnitt aller Aktien:

| Richtung | Fälle | nach 5 Tagen | t-Wert | nach 20 Tagen | t-Wert |
| --- | --- | --- | --- | --- | --- |
| Sprung nach oben | 2.295 | -0,19 % | -1,08 | -0,02 % | -0,12 |
| Sprung nach unten | 3.253 | -0,03 % | -0,40 | +0,08 % | 0,47 |

Der Tag warnt vor Unruhe, sagt aber nichts über die Richtung.

## Schwankungsformel für den Bot

    ueblicher_tag = exp(-1,63539 + 0,10848 ln(s5) + 0,10938 ln(s20) + 0,23631 ln(s60) + 0,28457 ln(s120) + 0,18367 ln(VIX))

`s5` bis `s120` sind die Schwankungen der letzten 5, 20, 60 und 120 Handelstage: Wurzel aus dem Mittel der quadrierten ln-Tagesrenditen, aus Schlusskursen, die
um Splits und Dividenden bereinigt sind. Der VIX geht als Punktwert ein (zum Beispiel 17,0). Die Bewegung über 20 Handelstage ist `ueblicher_tag` mal Wurzel
aus 20. Gelernt aus allen Daten bis zum 21.12.2026, geprüft mit Formeln, die das jeweilige Testjahr nicht kannten.

## Stop-Abstand und Ordergröße nach Schwankung

Stand `ff02309`, ein Durchlauf. Das Vielfache aus den Jahren vor 2012 beträgt 4,84 übliche Tagesschwankungen.

| Prüfung | Ergebnis | Bestanden |
| --- | --- | --- |
| Stop-Abstand | +0,04 % je Trade, t = 0,23, Hälften -0,32 % und +0,36 %, schlechteste 5 % der Trades um 2,8 Prozentpunkte schlechter | nein |
| Ordergröße | Alpha +0,2 % pro Jahr, t = 0,55, Hälften +0,5 % und -0,1 %, größter Rückgang -38,4 % statt -39,7 % | nein |

75.816 Trades, jede Indexaktie, 60 Handelstage:

| Stop | Netto je Trade | Schlechteste 5 % | Gewinner | Stop ausgelöst | Tage gehalten |
| --- | --- | --- | --- | --- | --- |
| fest 8 % | +0,74 % | -9,5 % | 42 % | 79 % | 30,4 |
| 4,8-mal übliche Tagesschwankung | +0,82 % | -12,4 % | 40 % | 86 % | 27,1 |
| ohne Stop | +2,81 % | -27,8 % | 59 % | 0 % | 60,0 |

Beide Stops begrenzen große Verluste und kosten viel Ertrag, auch je gehaltenem Tag gerechnet (vor Kosten 0,036 % am Tag mit festem Stop, 0,053 % ohne). Der
angepasste Stop half beim unruhigsten Drittel (+1,04 % statt +0,36 %) und schadete beim ruhigsten (+0,65 % statt +1,09 %). Bei der Bot-Regel mit knapp
drei Tagen Haltedauer löst der feste Stop nur in 5 % der 44.402 Trades aus und ändert wenig (-0,16 % mit, -0,10 % ohne Stop je Trade).

## Quartalszahlen (29.12.2026)

Stand `6db30ff`, ein vollständiger Durchlauf auf dem Mac. Ein früherer Start brach durch einen Neustart des Rechners ab, bevor ein Ergebnis da war.
593 von 630 Aktien sind einer Firma zugeordnet, 36.205 Berichte. Test vom 01.04.2015 bis 21.12.2026 mit 574 Aktien und 60 Handelstagen Haltedauer.

**Frage 1, Rangliste aus Firmenzahlen: nicht bestanden**

| Prüfung | Ergebnis | Bestanden |
| --- | --- | --- |
| Alpha nach Kosten über null mit t ≥ 2,7 | -1,3 % pro Jahr, t = -0,37 | nein |
| Sharpe Ratio höher als SPY und einfache Rangliste | 0,56 gegen 0,79 und 0,58 | nein |
| Beide Hälften und mindestens 60 % der Jahre positiv | +0,1 % und -3,0 %, 6 von 12 Jahren | nein |
| Alpha auch bei doppelten Kosten über null | -2,2 % pro Jahr | nein |

| Depot nach Kosten | Rendite pro Jahr | Schwankung | Größter Rückgang |
| --- | --- | --- | --- |
| Modell, 20 Aktien | +11,0 % | 23,8 % | -39,0 % |
| Durchschnitt derselben Aktien | +11,4 % | 18,0 % | -39,0 % |
| Einfache Rangliste nach Kursanstieg | +13,2 % | 28,9 % | -46,5 % |
| SPY | +13,3 % | 17,7 % | -33,7 % |

Die Rangkorrelation mit der Rendite nach 60 Tagen beträgt 0,016 (t = 1,31). Mit vermischten Ergebnissen kamen bis zu 0,013 heraus, der Unterschied zum
Zufall ist also klein. Von 16 einzelnen Kennzahlen hat nur eine einen t-Wert über 2: Firmen mit wenig Eigenkapital liefen etwas besser (t = -2,24). Bei
16 Versuchen ist ein solcher Wert zu erwarten.

**Frage 2, Berichtstage: alle drei Aussagen bestanden** (21.433 Berichte seit 2015)

| Aussage | Ergebnis |
| --- | --- |
| Termin aus dem Vorjahr plus 364 Tage | 84 % auf fünf Handelstage genau, in der Mitte 1 Tag daneben |
| Unruhe rund um den Bericht | 3,21-fache Bewegung zweier gewöhnlicher Tage, t = 34,0 |
| Sprunggröße je Aktie | wer bisher stark sprang, springt wieder stärker: Zusammenhang 0,236, t = 23,8 |

| Sprung bei den letzten acht Berichten | Bewegung beim nächsten Bericht |
| --- | --- |
| wenig | 2,40-fach |
| mittel | 3,17-fach |
| viel | 4,05-fach |

Über die Richtung sagt das nichts. Es taugt als Warnung: Ein enger Stop über einen Bericht hinweg kann übersprungen werden.

**Bekannte Schwächen**
- Das Handelsvolumen traf den Berichtstag in 69 % der Fälle, verlangt waren 70 %. Wie vorab festgelegt zählt deshalb der Tag der Einreichung. Nur bei
  45 % der Berichte liegt er höchstens einen Tag neben dem Geschäftsergebnis, die Kursreaktion ist also oft unscharf gemessen.
- Bei Google fehlt der Split von 2022, der Börsenwert ist deshalb bis Herbst 2015 falsch. Einzelne Firmen melden die Aktienzahl in falscher Einheit.
  Bei der Bewertung wird das ausgefiltert, bei der Veränderung der Aktienzahl nicht.

## Grenzen

- Für 348 von 1.040 Indexaktien seit 2005 hat Yahoo keine oder zu wenige Kurse. 15 weitere haben höchstens 260 Handelstage, 35 fielen wegen
  falscher oder lückenhafter Kurse weg. Übrig bleiben 642, davon 592 in den Testjahren. 2012 sind 64 % der
  Indexmitglieder abgedeckt, 2026 97 %. Der Durchschnitt der getesteten Aktien liegt dadurch 1,0 % pro Jahr über dem Fonds RSP.
- Geprüft sind Tageskurse großer US-Aktien und eine Haltedauer von 20 Handelstagen. Über kürzere Zeiträume, kleine Aktien oder andere Daten sagt
  der Test nichts.
- Versuche bisher: Rangliste, ähnliche Lagen, Stop-Abstand, Ordergröße, Rangliste aus Firmenzahlen, drei Aussagen zu Berichtstagen. Jeder weitere zählt dazu.
