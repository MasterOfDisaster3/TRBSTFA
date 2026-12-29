# Ergebnis: Länger halten hilft nicht belegbar

Ein Lauf am 29.12.2026 mit der festgelegten Fassung dac6e414, 301 Aktien, die weder die Werkstatt noch die Gegenprobe kannte, 11/2003 bis 12/2023.
Selbsttest bestanden, Kontrolle unauffällig (4 von 80 Werten unter 0,05). Eine Zeile mit getrenntem Code nachgerechnet, alle Zahlen gleich.

**Keine der vier Lagen erreicht die Schwelle von p 0,00625, weder als Information noch als handelbarer Vorteil.** Nach dem Prüfplan bleibt der Ausstieg des
Bots, wie er ist.

**Lesart:** „Ähnliche“ ist der Vorsprung gegen Aktien mit gleicher Schwankung am selben Tag, mit gleichem Ausstieg und gleichen Kosten. „Markt“ ist der
Vorsprung gegen den Markt in denselben Tagen, nach Kosten. Alles in Prozent je Kauf. Mit Stop heißt Stop 8 %, Ziel 16 %.

| Lage | Ausstieg | Käufe | Tage | Ähnliche | p | Markt | p | heutige Mitglieder | ausgeschiedene |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| schneller Fall, dann Wende | wie der Bot | 931 | 20,8 | 0,13 | 0,403 | -0,44 | 0,890 | 0,45 | -1,17 |
| | 20 Tage | 2037 | 19,9 | 0,83 | 0,045 | -0,02 | 0,523 | 1,19 | -0,41 |
| | 60 Tage | 1531 | 59,5 | 0,95 | 0,063 | -0,73 | 0,850 | 1,61 | -1,48 |
| | 20 Tage mit Stop | 2786 | 9,0 | 0,40 | 0,173 | -0,14 | 0,789 | 0,42 | 0,35 |
| | 60 Tage mit Stop | 2782 | 13,0 | 0,52 | 0,106 | -0,16 | 0,842 | 0,72 | -0,15 |
| langsamer Fall, dann Wende | wie der Bot | 1644 | 17,5 | 0,72 | 0,032 | -0,01 | 0,508 | 0,62 | 1,08 |
| | 20 Tage | 3705 | 19,9 | 0,49 | 0,117 | 0,08 | 0,406 | 0,76 | -0,47 |
| | 60 Tage | 2268 | 59,4 | 0,60 | 0,081 | -0,13 | 0,594 | 1,23 | -1,75 |
| | 20 Tage mit Stop | 5138 | 11,4 | 0,29 | 0,028 | -0,14 | 0,811 | 0,51 | -0,48 |
| | 60 Tage mit Stop | 4781 | 17,0 | 0,19 | 0,135 | -0,11 | 0,702 | 0,50 | -0,88 |
| Verluste während der Sitzung | wie der Bot | 6792 | 9,5 | -0,12 | 0,805 | -0,08 | 0,827 | -0,05 | -0,53 |
| | 20 Tage | 15110 | 19,9 | 0,09 | 0,167 | -0,16 | 0,935 | 0,25 | -0,85 |
| | 60 Tage | 8632 | 59,6 | -0,05 | 0,578 | -0,28 | 0,938 | 0,36 | -2,63 |
| | 20 Tage mit Stop | 18742 | 14,2 | 0,06 | 0,298 | -0,20 | 0,972 | 0,12 | -0,30 |
| | 60 Tage mit Stop | 15620 | 25,9 | 0,08 | 0,335 | -0,16 | 0,894 | 0,22 | -0,66 |
| Wochenverlust nach Halbjahresgewinn | wie der Bot | 1045 | 7,2 | -0,06 | 0,556 | -0,09 | 0,702 | 0,05 | -0,48 |
| | 20 Tage | 2807 | 20,0 | 0,38 | 0,069 | 0,04 | 0,442 | 0,66 | -1,00 |
| | 60 Tage | 1959 | 59,8 | 0,49 | 0,172 | 0,15 | 0,366 | 0,81 | -1,23 |
| | 20 Tage mit Stop | 3214 | 14,9 | 0,26 | 0,112 | -0,11 | 0,703 | 0,41 | -0,43 |
| | 60 Tage mit Stop | 2823 | 27,0 | 0,02 | 0,465 | -0,33 | 0,908 | 0,26 | -1,04 |

## Was das heißt

1. **Der späte Vorteil war zum Teil Auswahl.** Der Wochenverlust nach einem starken Halbjahr kam auf den 200 Aktien, auf denen er auffiel, auf 0,84 % nach
   20 Tagen (p 0,001). Auf den neuen Aktien bleiben 0,38 % (p 0,069).
2. **Den Rest tragen die Überlebenden.** Ohne Stop liegen in allen acht Messungen die heutigen Mitglieder vorn und die ausgeschiedenen hinten. Wer nach einem
   Fall kauft, weiß vorher nicht, zu welcher Gruppe die Aktie gehört. Weil gerade für Ausgeschiedene Kurse fehlen, sind die Zahlen eher zu gut.
3. **Handeln lässt sich davon nichts.** Gegen den Markt und nach Kosten ist der beste Wert 0,15 % (p 0,366).
4. **Der Bot verkauft nicht grundsätzlich nach wenigen Tagen.** Im Schnitt hielt er hier 7 bis 21 Handelstage. Die 3 bis 6 Tage in den Berichten der KIs sind
   der Median: Viele kurze Trades am Stop stehen wenigen langen am Ziel gegenüber.

Der leichte Vorsprung vor ähnlichen Aktien (17 von 20 Werten über null) ist zu klein, um ihn zu handeln. Weiter an Stop, Ziel oder Haltedauer von Käufen
nach Verlusten zu drehen, lohnt sich nicht.
