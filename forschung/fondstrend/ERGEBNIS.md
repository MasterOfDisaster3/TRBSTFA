# Ergebnis vom 29.12.2026: keine Trendregel bestanden

Gerechnet nach dem Prüfplan in `README.md`, Stand `60b3b27`, ein Durchlauf. Kurse mit Ausschüttungen bis 28.12.2026, alles nach Kosten von 0,17 % je Kauf und
Verkauf. Große Tagessprünge wurden vorher geprüft, Datenfehler fanden sich nicht.

## Anlagen (03.10.2005 bis 28.12.2026), entscheidet

| Regel | Alpha pro Jahr | t | Hälften | Rendite pro Jahr | Schwankung | Sharpe Ratio | Größter Rückgang | investiert |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| staerkste | +1,4 % | 0,64 | +3,0 % und -0,4 % | +6,5 % | 13,3 % | 0,54 | -20,7 % | 100 % |
| trend | +1,1 % | 1,18 | +1,4 % und +0,7 % | +4,9 % | 6,5 % | 0,77 | -9,7 % | 68 % |
| beides | +2,0 % | 0,95 | +2,8 % und +1,0 % | +6,4 % | 12,3 % | 0,56 | -20,4 % | 90 % |
| alle gleich gewichtet | | | | +6,6 % | 10,6 % | 0,66 | -32,2 % | 100 % |
| SPY | | | | +10,8 % | 19,2 % | 0,63 | -55,2 % | 100 % |

## Wiederholung

| Gruppe | Regel | Alpha pro Jahr | t | Hälften | Rendite pro Jahr | Größter Rückgang | alle gleich gewichtet |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Länder (ab 1997) | staerkste | -0,4 % | -0,28 | +0,8 % und -1,6 % | +6,9 % | -63,1 % | +7,7 %, Rückgang -62,2 % |
| | trend | +1,8 % | 1,17 | +3,9 % und -0,5 % | +6,5 % | -27,2 % | |
| | beides | +2,0 % | 0,95 | +5,2 % und -1,4 % | +7,3 % | -38,8 % | |
| Branchen (ab 2000) | staerkste | -0,3 % | -0,24 | -1,4 % und +0,4 % | +7,7 % | -46,3 % | +9,0 %, Rückgang -53,3 % |
| | trend | +2,0 % | 1,55 | +2,1 % und +1,2 % | +7,0 % | -18,1 % | |
| | beides | +0,6 % | 0,33 | -0,1 % und +0,2 % | +6,4 % | -35,8 % | |

**Urteil:** `staerkste` nein, `trend` nein, `beides` nein. Für einen Versuch im Paper-Trading wäre t = 2,0 nötig gewesen.

## Was daraus folgt

- Die zuletzt stärksten Fonds zu kaufen bringt nichts, weder bei Anlageklassen noch bei Ländern oder Branchen.
- `trend` liegt in allen drei Gruppen leicht vorn (Alpha +1,1 bis +2,0 % pro Jahr) und verkleinert den größten Rückgang auf ein Drittel bis die Hälfte. Belegt ist das nicht,
  und die Rendite ist überall kleiner als beim Halten aller Fonds, weil im Schnitt nur etwa zwei Drittel investiert sind. Die drei Gruppen hängen zusammen, sie
  zählen nicht als drei unabhängige Belege.
- Wer mit weniger Schwankung leben will, bekommt das auch mit einer kleineren, gleich bleibenden Investition. Das deckt sich mit `../marktanteil`.
- Die Reihe der Anlagen beginnt 2005 statt wie erwartet um 2008. Gold, Rohstoffe, Dollar und HYG kommen erst danach dazu.
