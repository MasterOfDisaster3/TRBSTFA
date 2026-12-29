# Ergebnis: 26 bekannte Vermutungen über Aktienkurse

Lauf vom 29.12.2026 auf dem Rechner des Anwenders, 35 Aktien, 11/2017 bis 12/2023 (Jahre ab 2024 bleiben für Schlussprüfungen zu). Gerechnet mit
`rundschau.py` aus Commit c69129c, eine Zeile mit eigenem Code nachgerechnet (Fallzahl und Kursänderung stimmen).

**Lesart:** „Vorsprung“ links ist die Kursänderung nach der Lage gegenüber derselben Aktie in gleich vielen Tagen, ohne Kosten, gezeigt ist der beste
von vier Zeiträumen (5, 10, 20, 60 Tage). Rechts stehen echte Trades nach Kosten mit Ziel im doppelten Abstand des Stops, in Klammern ihre
Zahl. p ist die Wahrscheinlichkeit, dass so ein Vorsprung reiner Zufall ist. Bei 26 Lagen mal vier Zeiträumen sind rund fünf Werte unter 0,05
auch ohne jeden Vorteil zu erwarten.

| Lage | Fälle | Tage danach | Vorsprung | p | Stop des Bots | 2 Spannen | 3 Spannen | 4 Spannen |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| drei Tage über 5 % gefallen | 1334 | 5 | 0,75 % | < 0,001 | 0,70 % (330) | -0,08 % (656) | -1,36 % (302) | -2,11 % (91) |
| RSI 14 unter 30 | 609 | 60 | 2,13 % | 0,011 | 0,02 % (196) | 0,25 % (421) | -0,60 % (254) | -1,60 % (138) |
| neues Jahrestief | 496 | 20 | 1,49 % | 0,016 | -0,05 % (159) | -0,56 % (212) | 0,22 % (115) | 0,54 % (80) |
| ruhige Phase (Schwankung halbiert) | 209 | 60 | 4,84 % | 0,023 | -0,25 % (38) | 0,17 % (141) | 0,18 % (103) | -0,49 % (78) |
| Kurslücke nach unten über 3 % | 640 | 20 | 1,10 % | 0,030 | -0,86 % (157) | -0,93 % (250) | -2,60 % (108) | -1,70 % (30) |
| Kurslücke nach oben über 3 % | 655 | 60 | 6,19 % | 0,030 | 0,82 % (91) | 0,50 % (282) | 0,47 % (108) | -1,42 % (39) |
| ein Tag über 5 % Plus | 695 | 10 | 1,27 % | 0,037 | 1,31 % (56) | 0,70 % (248) | 0,01 % (84) | 0,55 % (26) |
| Durchschnitt 50 kreuzt 200 nach oben | 144 | 60 | 2,41 % | 0,046 | -3,58 % (31) | -0,36 % (139) | -1,83 % (119) | -2,53 % (86) |
| drei Tage über 5 % gefallen, Volumen hoch | 548 | 60 | 2,12 % | 0,064 | 0,58 % (151) | 0,34 % (367) | -1,48 % (187) | -2,58 % (64) |
| unter dem unteren Bollinger-Band | 1471 | 60 | 1,51 % | 0,064 | -0,22 % (328) | -0,15 % (939) | -0,44 % (556) | -1,14 % (293) |
| Halbjahr über 30 % gestiegen | 368 | 60 | 2,30 % | 0,088 | -0,99 % (74) | 0,29 % (210) | -0,67 % (131) | -2,58 % (71) |
| ein Tag über 5 % Minus | 601 | 60 | 4,42 % | 0,121 | -1,45 % (147) | -1,07 % (194) | -1,76 % (64) | -3,06 % (12) |
| Jahresgewinn über 20 %, Rücksetzer im letzten Monat | 515 | 10 | 0,48 % | 0,131 | -0,60 % (75) | -0,81 % (232) | -1,33 % (128) | -3,99 % (44) |
| MACD kreuzt Signallinie nach oben | 2087 | 20 | 0,20 % | 0,199 | -0,65 % (299) | -0,26 % (1297) | -0,20 % (746) | -0,83 % (432) |
| Durchschnitt 50 kreuzt 200 nach unten | 159 | 20 | 0,61 % | 0,318 | -0,72 % (33) | -1,60 % (132) | -1,07 % (101) | -1,54 % (60) |
| Volumen dreifach, Kurs steigt | 172 | 10 | 0,21 % | 0,318 | 0,79 % (21) | 0,33 % (160) | -1,60 % (111) | -1,30 % (69) |
| RSI 2 unter 10 | 3056 | 60 | 0,21 % | 0,325 | -0,18 % (641) | -0,34 % (1502) | -0,70 % (855) | -1,17 % (472) |
| RSI 2 unter 10 im Abwärtstrend | 1666 | 60 | 0,31 % | 0,350 | 0,12 % (381) | -0,11 % (820) | -0,28 % (442) | -0,61 % (226) |
| Kurs kreuzt Durchschnitt 50 nach oben | 1900 | 20 | 0,06 % | 0,396 | -1,24 % (75) | -0,64 % (927) | -0,77 % (504) | -0,57 % (283) |
| Panik (Schwankung verdoppelt) | 244 | 60 | 0,33 % | 0,407 | -1,10 % (54) | -0,79 % (202) | -2,43 % (131) | -3,34 % (65) |
| RSI 2 unter 10 im Aufwärtstrend | 1519 | 60 | 0,12 % | 0,442 | -0,51 % (281) | -0,41 % (852) | -1,07 % (551) | -1,42 % (331) |
| Rücksetzer auf Fibonacci 0,618 im Aufwärtstrend | 775 | 5 | 0,00 % | 0,501 | 0,06 % (77) | -0,60 % (336) | -0,60 % (225) | -2,00 % (128) |
| neues 20-Tage-Hoch | 2961 | 10 | -0,09 % | 0,692 | -0,77 % (312) | -0,44 % (1213) | -0,87 % (764) | -1,39 % (452) |
| Kurs steigt über die Ichimoku-Wolke | 931 | 60 | -0,40 % | 0,731 | -1,43 % (42) | -0,72 % (498) | -1,13 % (325) | -1,00 % (186) |
| neues Jahreshoch | 1134 | 5 | -0,14 % | 0,761 | -0,67 % (234) | -0,42 % (492) | -0,64 % (337) | -1,36 % (223) |
| Volumen dreifach, Kurs fällt | 210 | 20 | -0,59 % | 0,805 | -0,66 % (53) | -0,79 % (186) | -0,70 % (125) | -2,03 % (66) |

| Alle Lagen zusammen | Trades | Vorsprung je Trade | Lagen über null |
| --- | ---: | ---: | ---: |
| Stop des Bots (knapp unter dem 10-Tage-Tief) | 4.336 | -0,29 % | 8 von 26 |
| 2 Tagesspannen | 12.908 | -0,31 % | 7 von 26 |
| 3 Tagesspannen | 7.476 | -0,77 % | 4 von 26 |
| 4 Tagesspannen | 4.045 | -1,29 % | 2 von 26 |

## Was das heißt

1. **Keine der 104 Kombinationen aus Lage und Stop ist belegt.** Das kleinste p ist 0,062 bei 56 Trades. Der mittlere Trade verliert gegen
   einfaches Halten ungefähr seine Kosten, wie in [../lernen/ERGEBNIS.md](../lernen/ERGEBNIS.md).
2. **Der Stop bleibt, wie er ist.** Ein Stop nach Tagesspanne kauft öfter, ist aber nicht besser, und weiter ist schlechter. Vermutlich liegt
   das auch an der Grenze von 8 %: Weite Stops sind dann nur in ruhigen Zeiten erlaubt. Getrennt geprüft ist das nicht.
3. **Eine Spur:** Nach einem Fall von über 5 % in drei Tagen lief der Kurs in den nächsten fünf Tagen 0,75 % besser als sonst. Auch
   gemessen an 104 Vergleichen ist das auffällig. Stop und Ziel holen davon nichts Belegbares ab, weil der Rückprall kurz ist und ein Ziel im doppelten
   Abstand meist länger braucht.

## Wie es weitergeht

Die Spur wurde auf diesen 35 Aktien gefunden und beweist sich hier nicht selbst. Vorher festgelegt: Kauf zum Schluss des nächsten Tages, Verkauf
fünf Handelstage später, 0,34 % Kosten, gemessen am Index in denselben Tagen, auf den übrigen Aktien des S&P 500 bis Ende 2023. Bestätigt ist sie
nur mit Vorsprung nach Kosten über null, t mindestens 3 und beiden Hälften über null.

## Grenzen

Die 35 Aktien sind heute bekannt und groß. Firmen, die nach einem Absturz nicht wiederkamen, fehlen. Käufe nach Kursstürzen sehen dadurch zu gut
aus.
