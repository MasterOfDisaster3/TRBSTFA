# Ergebnis vom 30.12.2026: Bei kleinen europäischen Firmen bleibt nach Kosten etwas übrig, aber nur mit Hunderten Aktien

**Urteil nach dem Prüfplan: nicht reif für einen Versuch.** Teil B hat einzelne Aktien gehandelt, mit Kosten (Stand `f55bb01`, ein Lauf, mit eigenem Programm
nachgerechnet, höchstens 0,2 Prozentpunkte Abweichung). 3.971 Aktien aus 15 Ländern, 2006 bis November 2026. Gekauft wird monatlich, was in zwölf Monaten am
stärksten gestiegen ist (beste 20 % seiner Größe), gehalten, bis es unter die Mitte fällt.

| Firmen | Alpha pro Jahr nach Kosten | t | bis 2015 und ab 2016 | ab 2019 (t) | vor Kosten | Rendite | Vergleich | größter Rückgang | Urteil |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| klein | +3,1 % | 2,44 | +3,4 % und +3,0 % | +5,2 % (2,56) | +4,9 % | +11,9 % | +8,8 % | -57 % | nein |
| mittel | +1,8 % | 1,28 | +1,5 % und +2,1 % | +3,2 % (1,13) | +2,6 % | +10,3 % | +9,0 % | -59 % | nein |
| groß | +2,0 % | 1,36 | +2,3 % und +1,9 % | +3,1 % (1,03) | +2,5 % | +9,3 % | +7,7 % | -57 % | nein |

**Woran es scheitert:** Ein Depot aus 20 Aktien liegt bei -4,1 % pro Jahr (t -1,10). Alle übrigen Bedingungen sind erfüllt.

| kleine Firmen, nur gezeigt | Alpha pro Jahr | t |
| --- | --- | --- |
| deutschsprachig | +2,2 % | 1,33 |
| Norden | +3,4 % | 1,85 |
| Großbritannien und Irland | +1,3 % | 0,58 |
| Süden und Westen | +5,2 % | 4,21 |
| Kauf eine Woche später | +3,0 % | 2,31 |
| Monatsgewinne auf 100 % gekappt | +3,1 % | 2,40 |
| Depot aus 20 Aktien, immer die stärksten | -4,1 % | -1,10 |

- **Der Vorsprung ist breit:** Ohne einzelne Aktien, Länder oder Monate bleibt er bei 2,7 bis 4,0 %. Ohne die zehn besten Aktien zusammen sind es noch 2,3 %
  (t 1,93).
- **Er braucht aber Breite:** Im Mittel liegen 269 Aktien im Depot (100 bis 432). Wer nur die 20 stärksten nimmt, landet bei den überhitzten Aktien.
- **Er schwankt:** 15 von 21 Jahren im Plus, 2009 lag er 20 Punkte zurück, 2020 20 Punkte vorn.
- **Fehlende Pleiten:** Von 1.725 verschwundenen Firmen haben nur 59 Kurse. Bei French, wo alle mitzählen, ist dieselbe strenge Regel vor Kosten sogar etwas
  besser (+7,2 % gegen +6,3 %). Der Vorsprung ist also nicht geschönt, Rendite und Vergleich für sich sind vermutlich zu hoch.
- Belegt wäre es selbst breit gestreut nicht (t 2,44, nötig 3,5).

**Für den Bot folgt daraus vorerst nichts.** Bei 10.000 Dollar wären es rund 40 Dollar je Aktie, da fressen Mindestgebühren alles auf. Interessant würde es
für ein großes Depot. Ein neuer Versuch, etwa mit 50 oder 100 Aktien, bräuchte einen neuen Plan und andere Daten, diese Kurse sind dafür verbraucht.

## Teil A vom 29.12.2026: Das Muster ist echt, zumindest vor Kosten

Gerechnet nach dem Prüfplan in `README.md`, Stand `a9b97b8`, ein Lauf, danach mit eigenem Code aus den Rohdaten bestätigt. Kauf der stärksten 20 % gegen den
Durchschnitt gleich großer Firmen, vor Kosten.

| Region | Firmen | Zeitraum | Alpha pro Jahr | t | erste und zweite Hälfte | Kosten je Order, die alles aufzehren | Urteil |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Europa | kleinste | 11.1990 bis 12.2005 | +13,0 % | 3,70 | +11,1 % und +15,0 % | 1,6 % | belegt |
| Europa | klein | 11.1990 bis 12.2005 | +9,8 % | 3,42 | +9,2 % und +10,3 % | 1,2 % | Spur |
| Asien-Pazifik ohne Japan | kleinste | 11.1990 bis 10.2026 | +5,4 % | 3,19 | +5,2 % und +5,6 % | 0,7 % | Spur |
| Asien-Pazifik ohne Japan | klein | 11.1990 bis 10.2026 | +6,7 % | 3,86 | +6,3 % und +7,1 % | 0,8 % | belegt |
| Japan | kleinste | 11.1990 bis 10.2026 | -1,5 % | -0,93 | -1,5 % und -2,8 % | | nein |
| Japan | klein | 11.1990 bis 10.2026 | +0,3 % | 0,21 | -0,1 % und -0,4 % | | nein |

Starke kleine Firmen liefen in Europa also auch in den 15 Jahren weiter, die vorher niemand hier angesehen hatte, und in Asien-Pazifik über 36 Jahre. Japan
ist die bekannte Ausnahme, dort gibt es das Muster auch bei großen Firmen nicht. In den USA war es bei kleinen Firmen seit 2006 weg
([Landkarte](../landkarte/ERGEBNIS.md)).

**Es ist damit das erste Kaufmuster dieser Forschung, das auf unberührten Daten gehalten hat.** Noch ist es keine Strategie: Bei vierfachem Umschlag im Jahr
zehren in Asien schon 0,7 bis 0,8 % Kosten je Order alles auf, in Europa 1,2 bis 1,6 %. Ob beim Handeln einzelner Aktien etwas übrig bleibt, prüft Teil B.

Die kleinsten Firmen Europas sind im Schnitt 161 Millionen Dollar wert (2026, 3.770 Firmen), die kleinen 1,8 Milliarden (452 Firmen).
