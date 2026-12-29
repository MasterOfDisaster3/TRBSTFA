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
| Teil A, große Verlierer | 1927 bis 2002 | **+0,96** (p unter 0,0001, 59 von 76 im Plus) | **+1,88** (p unter 0,0001) | **+2,09** (p unter 0,0001) |
| davon nach der Veröffentlichung | 1983 bis 2002 | +1,54 (p 0,0004) | +1,84 (p 0,020) | +2,29 (p 0,030) |
| nur zur Ansicht | 2003/04 bis 2022/23 | +1,01 (p 0,012) | +1,00 (p 0,103) | +1,56 (p 0,090) |
| Teil B, 301 Aktien, unveränderte Regel | 2003/04 bis 2022/23 | **+1,22** (p 0,0007, 16 von 20 im Plus) | +1,27 (p 0,035) | +1,36 (p 0,184) |

Fett: bestanden nach Plan. Die Gewinner des Jahres machen das Gegenteil, sie bleiben um Neujahr zurück (1927 bis 2002 nach 5 Tagen -0,69). Bei kleinen
Firmen war der Effekt bis 2002 drei- bis viermal so groß (+3,42 nach 5 Tagen), seither ist davon ein Drittel übrig (+1,20, p 0,031).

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

- Bei Firmen, die später aus dem Index fielen, ist nichts zu sehen: mit Stop -0,34 % (10 Tage) und -0,18 % (20 Tage) gegen ähnliche Aktien bei 85 Käufen. Bei
  heutigen Mitgliedern sind es +2,22 und +3,01 % bei 331 Käufen. Für rund 350 frühere Mitglieder fehlen die Kurse ganz. Die Höhe in Teil B ist also vermutlich
  zu schön. In Teil A sind die verschwundenen Firmen dabei.
- Die Jahreswechsel ab 2003/04 sind in beiden Teilen dieselben. An den Kursen vor 1983 wurde der Januareffekt beschrieben, sie sind eine Wiederholung.
- Mit der Grundregel 2:1 des Bots bleibt von den Käufen rund ein Drittel übrig (188 von 530). Am 29.12.2026 lagen 7 seiner 42 Aktien über 30 % unter dem Jahreshoch, bei
  keiner wäre das Ziel weit genug weg gewesen.

## Wie es weitergeht

Die Jahre ab 2024 sind für diese Regel verbraucht. Der nächste echte Test ist der laufende Jahreswechsel: Sobald die Datei aus Teil A den Januar 2027 enthält,
zeigt sie, ob die Verlierer nach 5 Tagen wieder vorn lagen. Wer daraus eine Handelsregel machen will, braucht einen kürzeren Ausstieg nach drei bis fünf Tagen,
viele Aktien statt weniger und einen neuen Plan.
