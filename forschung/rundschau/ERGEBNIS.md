# Ergebnis: 26 bekannte Vermutungen über Aktienkurse

Lauf vom 29.12.2026 auf dem Rechner des Anwenders, 35 Aktien, 11/2017 bis 12/2023 (Jahre ab 2024 bleiben für Schlussprüfungen zu). Gerechnet mit
`rundschau.py` aus Commit 25691068, eine Zeile mit eigenem Code nachgerechnet (Fallzahl und Vorsprung stimmen).

Diese Fassung ersetzt die vom Vormittag. Die verglich eine Aktie nur mit sich selbst in anderen Wochen und hielt deshalb Erholungen des ganzen
Markts für ein Muster der Aktie. Jetzt zählt der Markt in denselben Tagen.

**Lesart:** „Vorsprung“ links ist die Kursänderung nach der Lage gegenüber den anderen Aktien in denselben Tagen, abzüglich dessen, was die Aktie ihnen sonst voraushat, ohne Kosten, gezeigt ist der beste
von vier Zeiträumen (5, 10, 20, 60 Tage). Rechts stehen echte Trades nach Kosten mit Ziel im doppelten Abstand des Stops, in Klammern ihre
Zahl. p ist die Wahrscheinlichkeit, dass so ein Vorsprung reiner Zufall ist. Bei 26 Lagen mal vier Zeiträumen sind rund fünf Werte unter 0,05
auch ohne jeden Vorteil zu erwarten.

| Lage | Fälle | Tage danach | Vorsprung | p | Stop des Bots | 2 Spannen | 3 Spannen | 4 Spannen |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| drei Tage über 5 % gefallen | 1334 | 5 | 0,35 % | 0,007 | 0,12 % (330) | 0,03 % (656) | -0,61 % (302) | -0,07 % (91) |
| neues Jahrestief | 476 | 60 | 1,94 % | 0,026 | 0,26 % (159) | -0,58 % (212) | 0,07 % (115) | 0,56 % (80) |
| Durchschnitt 50 kreuzt 200 nach oben | 144 | 60 | 2,34 % | 0,041 | -2,19 % (31) | -0,12 % (139) | -0,79 % (119) | -1,66 % (86) |
| Jahresgewinn über 20 %, Rücksetzer im letzten Monat | 515 | 10 | 0,47 % | 0,055 | -0,33 % (75) | -0,44 % (232) | -1,39 % (128) | -2,81 % (44) |
| Panik (Schwankung verdoppelt) | 244 | 60 | 1,15 % | 0,070 | 0,96 % (54) | -0,06 % (202) | -0,32 % (131) | 1,11 % (65) |
| RSI 14 unter 30 | 609 | 60 | 0,86 % | 0,101 | 0,20 % (196) | 0,17 % (421) | -0,17 % (254) | -0,25 % (138) |
| Halbjahr über 30 % gestiegen | 368 | 60 | 1,29 % | 0,107 | -0,01 % (74) | 0,29 % (210) | -0,33 % (131) | -1,54 % (71) |
| MACD kreuzt Signallinie nach oben | 2087 | 20 | 0,21 % | 0,110 | -0,22 % (299) | -0,06 % (1297) | 0,06 % (746) | -0,47 % (432) |
| RSI 2 unter 10 im Aufwärtstrend | 1559 | 5 | 0,09 % | 0,136 | -0,30 % (281) | -0,26 % (852) | -0,56 % (551) | -0,59 % (331) |
| Volumen dreifach, Kurs steigt | 172 | 10 | 0,97 % | 0,147 | 2,17 % (21) | 0,32 % (160) | -1,43 % (111) | -0,79 % (69) |
| neues Jahreshoch | 1118 | 20 | 0,41 % | 0,170 | 0,80 % (234) | -0,25 % (492) | 0,08 % (337) | -0,08 % (223) |
| drei Tage über 5 % gefallen, Volumen hoch | 564 | 5 | 0,19 % | 0,198 | 0,17 % (151) | 0,15 % (367) | -0,57 % (187) | -0,22 % (64) |
| unter dem unteren Bollinger-Band | 1471 | 60 | 0,38 % | 0,213 | 0,15 % (328) | -0,21 % (939) | -0,48 % (556) | -1,00 % (293) |
| Kurslücke nach oben über 3 % | 664 | 10 | 0,32 % | 0,245 | -0,11 % (91) | -0,08 % (282) | 0,67 % (108) | 1,38 % (39) |
| ruhige Phase (Schwankung halbiert) | 209 | 60 | 0,67 % | 0,261 | -0,74 % (38) | -1,58 % (141) | -1,32 % (103) | -1,25 % (78) |
| neues 20-Tage-Hoch | 2923 | 20 | 0,11 % | 0,290 | 0,21 % (312) | -0,28 % (1213) | -0,40 % (764) | -0,50 % (452) |
| RSI 2 unter 10 | 3152 | 5 | 0,03 % | 0,342 | -0,02 % (641) | -0,25 % (1502) | -0,36 % (855) | -0,50 % (472) |
| Volumen dreifach, Kurs fällt | 213 | 10 | 0,17 % | 0,399 | -0,29 % (53) | -0,73 % (186) | 0,03 % (125) | -0,32 % (66) |
| ein Tag über 5 % Plus | 695 | 10 | 0,05 % | 0,426 | 0,37 % (56) | 0,64 % (248) | 0,25 % (84) | 1,79 % (26) |
| Rücksetzer auf Fibonacci 0,618 im Aufwärtstrend | 774 | 10 | 0,04 % | 0,431 | -0,12 % (77) | -0,46 % (336) | -0,43 % (225) | -1,36 % (128) |
| RSI 2 unter 10 im Abwärtstrend | 1714 | 20 | 0,03 % | 0,446 | 0,23 % (381) | -0,15 % (820) | -0,07 % (442) | 0,07 % (226) |
| Kurs kreuzt Durchschnitt 50 nach oben | 1904 | 10 | 0,02 % | 0,457 | -0,74 % (75) | -0,53 % (927) | -0,43 % (504) | -0,33 % (283) |
| Kurslücke nach unten über 3 % | 644 | 5 | 0,01 % | 0,493 | -0,38 % (157) | 0,03 % (250) | -0,48 % (108) | 0,60 % (30) |
| Durchschnitt 50 kreuzt 200 nach unten | 159 | 20 | -0,24 % | 0,698 | -1,13 % (33) | -1,03 % (132) | -0,75 % (101) | -1,40 % (60) |
| Kurs steigt über die Ichimoku-Wolke | 957 | 5 | -0,07 % | 0,700 | -1,54 % (42) | -0,58 % (498) | -0,74 % (325) | -0,32 % (186) |
| ein Tag über 5 % Minus | 614 | 5 | -0,23 % | 0,895 | -1,15 % (147) | -0,72 % (194) | -1,38 % (64) | -0,42 % (12) |

| Alle Lagen zusammen | Trades | Vorsprung je Trade | Lagen über null |
| --- | ---: | ---: | ---: |
| Stop des Bots (knapp unter dem 10-Tage-Tief) | 4.336 | -0,01 % | 11 von 26 |
| 2 Tagesspannen | 12.908 | -0,22 % | 7 von 26 |
| 3 Tagesspannen | 7.476 | -0,37 % | 6 von 26 |
| 4 Tagesspannen | 4.045 | -0,48 % | 6 von 26 |

## Was das heißt

1. **Keine der 104 Kombinationen aus Lage und Stop ist belegt.** Das kleinste p ist 0,085, keines liegt unter 0,05. Der mittlere Trade schneidet
   ungefähr um seine Kosten schlechter ab als der Markt, wie in [../lernen/ERGEBNIS.md](../lernen/ERGEBNIS.md).
2. **Der Stop bleibt, wie er ist.** Je weiter der Stop, desto schlechter der mittlere Trade. Vermutlich liegt das auch an der Grenze von 8 %: Weite
   Stops sind dann nur in ruhigen Zeiten erlaubt. Getrennt geprüft ist das nicht.
3. **Ohne Stop liegen vier von 104 Werten unter 0,05,** rund fünf wären durch Zufall zu erwarten. Der deutlichste, ein Fall von über 5 % in drei
   Tagen, wurde auf 585 anderen Aktien nachgemessen und ist widerlegt: [../ruecksetzer/ERGEBNIS.md](../ruecksetzer/ERGEBNIS.md).

Die KI fängt deshalb nicht bei diesen Mustern an, sondern bei Vermutungen mit einem Grund, und misst jede sofort auf neuen Aktien nach
([../gegenprobe](../gegenprobe/README.md)).

## Grenzen

Die 35 Aktien sind heute bekannt und groß. Firmen, die nach einem Absturz nicht wiederkamen, fehlen. Käufe nach Kursstürzen sehen dadurch zu gut
aus.
