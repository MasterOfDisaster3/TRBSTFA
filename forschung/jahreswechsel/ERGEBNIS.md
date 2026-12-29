# Ergebnis vom 29.12.2026: Der Effekt ist echt, aber zu klein und zu selten, um danach zu handeln

Gerechnet nach dem Prüfplan in `README.md`: Teil A und B aus Stand 98b3552, der Nachtrag aus d4a3640, je einmal. Beide Pläne waren vor ihrer Rechnung
eingecheckt. Je Teil sind Zahlen mit eigenem Code aus den Rohdaten nachgerechnet und stimmen, die Aktienzahlen der Schlussprüfung nicht.

**Stark gefallene große US-Aktien erholen sich in den ersten Januartagen.** Nach 5 Tagen liegen sie rund ein Prozent besser als an anderen Monatsenden, vor
Kosten. Das gilt auf 76 anderen Jahren und auf 301 anderen Aktien. **Die Schlussprüfung ab 2024 hat die Handelsregel nicht bestanden.** Der Bot handelt
deshalb nicht danach.

## Steckt eine Information darin? Ja, in den ersten fünf Tagen

Abstand: Jahreswechsel minus die anderen Monatsenden desselben Jahres, in Prozent, vor Kosten.

| Wo | Jahre | 5 Tage | 10 Tage | 20 Tage |
| --- | --- | --- | --- | --- |
| Teil A, große Verlierer | 1927 bis 2002 | **+0,96** (p unter 0,0001, 59 von 76 im Plus) | **+1,88** | **+2,09** |
| davon nach der Veröffentlichung | 1983 bis 2002 | +1,54 (p 0,0004) | folgt | folgt |
| nur zur Ansicht | ab 2003 | +1,01 (p 0,012) | folgt | folgt |
| Teil B, 301 Aktien, unveränderte Regel | 2003 bis 2022 | **+1,22** (p 0,0007, 16 von 20 im Plus) | +1,27 (p 0,035) | +1,36 (p 0,184) |

Fett: bestanden nach Plan. „folgt“: Zahl wird gerade mit der Ergebnisdatei abgeglichen. Die Gewinner des Jahres machen das Gegenteil, sie bleiben um Neujahr zurück (1927 bis 2002 nach 5 Tagen -0,69). Bei kleinen
Firmen war der Effekt bis 2002 drei- bis viermal so groß (+3,42 nach 5 Tagen).

Tag für Tag gesehen steckt das meiste im letzten Handelstag des Jahres und den ersten drei des neuen. Danach ist kein stetiger Vorsprung mehr zu sehen.

## Lässt es sich handeln? Nicht belegt

| Regel mit Stop 8 % und Ziel 16 %, gegen den Markt nach Kosten | 2003 bis 2023 | 2023/24 | 2024/25 | 2025/26 | Mittel ab 2024 |
| --- | --- | --- | --- | --- | --- |
| 10 Tage | +1,28 (p 0,014) | -2,18 | +2,89 | -0,09 | +0,21 |
| 20 Tage | +2,16 (p 0,002) | -3,19 | +1,70 | -0,78 | **-0,76** |
| Käufe | 530 | 17 | 53 | 56 | |

Verlangt war, dass beide im Mittel über null liegen. Drei Jahre widerlegen den Effekt nicht: Die Verlierergruppe aus Teil A lag nach 5 Tagen auch in diesen
drei Jahren vorn (+1,58, +0,19, +1,45). Der Plan sagt aber vorher, was dann gilt, und dabei bleibt es.

Der späte Einstieg am vorletzten oder letzten Handelstag hat seinen eigenen Test bestanden (Teil A +1,71 und seit 1983 +1,85, 301 Aktien +1,28 mit p 0,0105).
Er ändert an der Schlussprüfung nichts.

## Grenzen

- Bei Firmen, die später aus dem Index fielen, ist wenig zu sehen: mit Stop -0,34 und -0,18 % gegen ähnliche Aktien (85 Käufe). Die Höhe in Teil B ist
  also vermutlich zu schön. In Teil A sind alle Firmen dabei.
- 2003 bis 2022 sind in beiden Teilen dieselben Jahre. An den Kursen vor 1983 wurde der Januareffekt beschrieben, sie sind eine Wiederholung.
- Mit der Grundregel 2:1 des Bots bleibt von den Käufen rund ein Drittel übrig. Am 29.12.2026 lagen 7 seiner 42 Aktien über 30 % unter dem Jahreshoch, bei
  keiner wäre das Ziel weit genug weg gewesen.

## Wie es weitergeht

Die Jahre ab 2024 sind für diese Regel verbraucht. Der nächste echte Test ist der laufende Jahreswechsel: Sobald die Datei aus Teil A den Januar 2027 enthält,
zeigt sie, ob die Verlierer nach 5 Tagen wieder vorn lagen. Wer daraus eine Handelsregel machen will, braucht einen kürzeren Ausstieg nach drei bis fünf Tagen,
viele Aktien statt weniger und einen neuen Plan.
