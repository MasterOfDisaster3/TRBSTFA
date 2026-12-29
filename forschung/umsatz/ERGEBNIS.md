# Ergebnis: Der hohe Umsatz macht aus einem Ausverkauf keinen belegten Kauf

Ein Lauf am 29.12.2026 mit der festgelegten Fassung bcac8e7, 301 Aktien, 11/2003 bis 12/2023, 3.008 Signale. Selbsttest bestanden, Kontrolle unauffällig
(3 von 30 Werten unter 0,05). Eine Zeile mit getrenntem Code nachgerechnet, alle Zahlen gleich.

**Kein Wert erreicht die Schwelle von p 0,0167, weder gegen ähnliche Aktien (Frage 1) noch gegen den Markt nach Kosten (Frage 2).** Nach dem Prüfplan wird
nichts gebaut, und die KI sucht woanders.

„Ähnliche“ und „Markt“ sind Vorsprünge in Prozent je Kauf, beide nach Kosten. Es zählen nur die fetten Felder.

| Lage | Ausstieg | Käufe | Tage | Ähnliche | p | Markt | p | ohne Krisen (ähnliche) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| hoher Umsatz | 5 Tage | 2681 | 5,0 | **0,51** | **0,038** | 0,35 | 0,105 | 0,19 |
| | 10 Tage | 2466 | 10,0 | **0,77** | **0,057** | 0,37 | 0,124 | 0,35 |
| | 20 Tage | 2276 | 19,9 | **0,62** | **0,114** | 0,28 | 0,154 | 0,32 |
| | wie der Bot | 1012 | 13,9 | 0,09 | 0,390 | **0,05** | **0,433** | -0,26 |
| | 10 Tage mit Stop | 2780 | 7,3 | 0,45 | 0,006 | **0,18** | **0,312** | 0,32 |
| | 20 Tage mit Stop | 2718 | 12,3 | 0,39 | 0,041 | **0,11** | **0,388** | 0,22 |
| ohne hohen Umsatz (zur Ansicht) | 5 Tage | 4529 | 5,0 | 0,27 | 0,020 | 0,12 | 0,245 | 0,17 |
| | 10 Tage | 3951 | 10,0 | 0,11 | 0,105 | -0,01 | 0,535 | 0,08 |
| | 20 Tage | 3345 | 20,0 | 0,22 | 0,104 | 0,09 | 0,340 | 0,21 |
| | wie der Bot | 1630 | 13,1 | 0,31 | 0,183 | 0,17 | 0,186 | 0,04 |
| | 10 Tage mit Stop | 4407 | 7,6 | 0,29 | 0,014 | 0,04 | 0,431 | 0,09 |
| | 20 Tage mit Stop | 4108 | 12,7 | 0,30 | 0,029 | 0,02 | 0,472 | 0,16 |

## Was das heißt

1. **Die Richtung stimmt, der Beleg fehlt.** Verkauft man ohne Stop, ist der Vorsprung bei hohem Umsatz größer als bei niedrigem, aber er stammt zum großen Teil aus den Krisen
   2008/09 und 2020. Ohne sie bleibt etwa die Hälfte oder weniger.
2. **Handeln lässt es sich nicht.** Mit dem Ausstieg des Bots bleiben gegen den Markt 0,05 %.
3. **„10 Tage mit Stop“ gegen ähnliche Aktien (p 0,006) zählt nicht.** Der Plan sah diesen Vergleich nur ohne Stop vor, und ohne hohen Umsatz sieht er fast
   genauso aus. Am Umsatz liegt es also nicht.
4. **Auf den 200 Aktien, auf denen die Spur auffiel, trägt sie gegen ähnliche Aktien auch nicht** (5 Tage 0,08 %, 10 Tage 0,13 %, 20 Tage 0,51 %, p 0,08).

Gegen ähnliche Aktien liegen fast alle Käufe nach Ausverkäufen leicht vorn. Das passt zu `../haltedauer`: Es gibt wohl eine kleine Gegenbewegung, aber sie
ist zu klein, um nach Kosten mehr zu bringen als der Markt.
