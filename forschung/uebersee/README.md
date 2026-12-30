# Kleine Firmen in Australien und Kanada: Reichen hundert Aktien?

Festgelegt am 30.12.2026, bevor ein Kurs dafür geladen war. Getrennt vom Bot.

In Europa lief die Regel „kaufe die stärksten unter den kleinen Firmen" nach Kosten 3,1 % pro Jahr besser als ihr Vergleich, aber nur mit im Mittel 269 Aktien
im Depot. Mit den 20 stärksten lag sie 4,1 % zurück ([Ergebnis](../nebenwerte/ERGEBNIS.md)). So viele Aktien kann kaum jemand halten. Deshalb die Frage:
**Bleibt mit hundert Aktien etwas übrig, und ab welcher Depotgröße?** Die europäischen Kurse sind für diese Frage verbraucht. Geprüft wird in Australien und
Kanada, wo hier noch niemand einzelne Aktien getestet hat.

## Stufe 1: Auswahl der hundert, entwickelt in Europa

Meist erfüllen mehr als hundert Aktien die Regel. Vier Arten, die Plätze zu vergeben, laufen auf den europäischen Kursen:

1. **Zufall:** hundert Depots, jedes mit eigener, fester Zufallsreihenfolge der Aktien
2. die stärksten zuerst
3. die schwächsten unter den stärksten 20 % zuerst (die am wenigsten überhitzten)
4. die mit dem höchsten Tagesumsatz zuerst (am leichtesten zu handeln)

Genommen wird der Zufall, außer eine der drei anderen schlägt mindestens 95 der 100 Zufallsdepots. Schaffen das mehrere, zählt die beste. Danach steht die
Regel fest und wird hier eingetragen, bevor Kurse aus Australien und Kanada da sind.

## Stufe 2: der Test

- **Aktien:** Börsen Australien (ASX), Toronto (TSX) und TSX Venture. Liste: [FinanceDatabase](https://github.com/JerBouma/FinanceDatabase) (MIT), nur Firmen
  mit Sitz im Land der Börse, je Firma eine Aktie, ohne Fonds, Beteiligungsgesellschaften, Vorzugsaktien, Optionsscheine und leere Firmenmäntel. Kurse von
  Yahoo, alles in Euro.
- **Klein** heißt wie in Europa: üblicher Tagesumsatz der letzten sechs Monate (Median) zwischen 50.000 und 1 Million Euro, an mindestens 90 % der Tage
  gehandelt, zwölf Monate Vorgeschichte.
- **Mindestkurs 50 Cent** in Landeswährung, und zwar der Kurs, der an dem Tag wirklich an der Börse stand. Bei 10 Cent macht der kleinste Kursschritt schon 5
  % aus. Yahoo rechnet alte Kurse nach Zusammenlegungen um, deshalb wird das mit den mitgeladenen Splits zurückgerechnet. In Europa ging das nicht. Sind so im
  Mittel weniger als 300 Aktien zulässig, gelten 20 Cent. Das entscheidet die Zählung, bevor eine Rendite gerechnet ist.
- **Regel:** wie in Europa. Am Monatsende nach dem Kursanstieg der letzten zwölf Monate ohne den jüngsten ordnen, beide Länder zusammen. Kaufen, was unter den
  besten 20 % liegt, halten, bis es nicht mehr zur besseren Hälfte gehört. **Höchstens hundert Aktien,** freie Plätze nach der Auswahl aus Stufe 1.
- **Ausführung:** Schlusskurs des ersten Handelstags im neuen Monat. Neue Aktien bekommen gleiche Beträge, höchstens das Eineinhalbfache eines Platzes. Bleibt
  mehr als ein halber Platz übrig, werden die kleinsten Positionen aufgestockt, die noch unter den besten 20 % liegen, höchstens auf einen ganzen Platz. Der
  Rest liegt als Geld zum Geldmarktzins. Eine Position über dem Dreifachen eines Platzes wird gekürzt.
- **Ausgesetzte Aktien** können nicht verkauft werden. Sie bleiben liegen und gelten nach zwölf Monaten ohne Handel als wertlos, außer die Liste führt sie als
  verschwunden. Dann zählt der letzte Kurs, denn das sind meist Übernahmen.
- **Kosten je Order:** halbe Spanne von 0,8 % oder, wenn höher, ein halber kleinster Kursschritt. Dazu Gebühren nach der Preisliste eines großen Brokers
  ([Australien](https://interactivebrokers.ie/en/pricing/commissions-stocks-asia-pacific.php?re=apac) 0,08 %, mindestens 6 australische Dollar;
  [Kanada](https://interactivebrokers.ie/en/pricing/commissions-stocks.php?region=americas) 1 Cent je Aktie, höchstens 0,5 %, mindestens 1 kanadischer
  Dollar). Kaufsteuern gibt es in beiden Ländern nicht.
- **Vergleich:** alle zulässigen Aktien, genauso gekauft und gehalten, ohne Kosten.
- **Zeitraum:** Januar 2006 bis November 2026, Hälften bis 2015 und ab 2016.
- **Abschlag für fehlende Pleiten:** wie in Europa. Die strenge Regel (jeden Monat die besten 20 %, vor Kosten) wird mit den Zahlen von Kenneth French für
  Asien-Pazifik ohne Japan verglichen, wo auch verschwundene Firmen zählen. Ist sie hier besser, wird der Unterschied überall abgezogen. In Australien ist das
  besonders wichtig: Eine [Studie](https://pure.bond.edu.au/ws/files/27740886/Survivorship_Bias_and_Alternative_Explanations_of_Momentum_Effect.pdf) führt den
  dort oft gemessenen Vorsprung starker Aktien (300 größte Firmen, bis 2008) ganz auf fehlende verschwundene Firmen zurück.

**Eine Aussage:** hundert Aktien, beide Länder zusammen, nach Kosten, für ein Depot, bei dem die Mindestgebühr keine Rolle spielt. Bei Zufallsauswahl zählt
das mittlere von hundert Depots.

**Ab welcher Depotgröße:** Dasselbe Depot wird mit Mindestgebühren für 5.000, 10.000, 25.000, 50.000, 100.000, 250.000, 500.000 und 1 Million Euro gerechnet.
*Lohnend* ist es ab der kleinsten Größe, ab der mindestens 1 % pro Jahr übrig bleibt. Nach oben begrenzt der Handel: Gezeigt wird, ab welcher Größe jede
zehnte Order mehr als 10 % eines üblichen Tagesumsatzes wäre.

Nur gezeigt: beide Länder einzeln, 50 und 200 Aktien, alle Aktien der Regel, Kauf eine Woche später, doppelte Spanne, Monatsgewinne auf 100 % gekappt.

## Wann es zählt

- **Belegt:** t ab 3,5 geht hier nicht, dafür fehlen Pleiten. Ab da heißt es *auffällig*.
- **Reif für einen Versuch im Paper-Trading:** t ab 2,0 nach Kosten und Abschlag. Beide Hälften, die Zeit ab 2019, beide Länder und der Kauf eine Woche später
  im Plus. Bei Zufallsauswahl liegen außerdem mindestens 80 von 100 Depots vor dem Vergleich.
- Alles andere: verworfen. Es gibt keinen zweiten Anlauf mit denselben Kursen.

## Bekannte Schwächen

- **Der Test ist nicht besonders scharf.** Wäre der wahre Vorsprung so groß wie in Europa (3 % pro Jahr), schwankt ein Depot aus hundert so kleinen Aktien so
  stark, dass t = 2,0 nur in ungefähr jedem dritten Fall erreicht würde. Ein Nein heißt also „nicht nachgewiesen", nicht „es gibt nichts".
- **Ganz unberührt sind die Länder nicht.** Kanada und Australien steckten in der Landkarte (ganzer Markt, nicht nur kleine Firmen) und Australien in Teil A
  des europäischen Tests. Einzelne Aktien hat hier noch niemand angesehen.
- Für Kanada gibt es keine Vergleichszahlen mit allen Pleiten. Der Abschlag stammt nur aus Asien-Pazifik.
- Viele dieser Firmen suchen Rohstoffe. Das Muster kann ein Rohstoffmuster sein. Gezeigt wird das nicht, weil Yahoo keine früheren Branchen kennt.
- Steuern auf Kursgewinne und Quellensteuern auf Dividenden fehlen. Wer oft verkauft, zahlt früher als jemand, der hält.
- Fehler in den Kursen werden wie in Europa berichtigt ([Einzelheiten](../nebenwerte/README.md)).
