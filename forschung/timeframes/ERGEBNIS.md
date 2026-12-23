# Ergebnisse

## Trendkanäle auf Tageskerzen: Bruch und Boden (23.12.2026)

658 Reihen (647 Aktien, 11 Fonds), Tageskerzen ab 2003, Rechnung aus `kanal.py`, Regeln in `bruch.py` vor dem Lauf festgelegt. Verglichen
wird mit zufälligen Tagen derselben Aktie im selben Jahr mit gleich weit entfernten Marken.

**Kein Vorteil belegt, weder für den Bruch noch für den Boden.** Ab 2016 erreicht keine der 42 Einstellungen einen t-Wert von 2.

| Mittlerer Kanal, Grenze 0,5 ATR | Kanal bis 2015 | Zufall | t | Kanal ab 2016 | Zufall | t |
| --- | --- | --- | --- | --- | --- | --- |
| Boden berührt: Kurs erreicht die Mitte, bevor er gleich weit fällt | 61,8 % | 59,8 % | 1,1 | 58,4 % | 58,7 % | -0,1 |
| Nach dem Bruch nach unten: Kurs erreicht trotzdem die Mitte zuerst | 65,6 % | 60,4 % | 3,8 | 60,6 % | 59,5 % | 0,4 |

- **Boden:** Bei kleinen Kanälen erreicht der Kurs die Mitte ab 2016 sogar 0,8 bis 1,8 Punkte seltener als an zufälligen Tagen, bei mittleren
  liegt der Unterschied zwischen -0,6 und +1,5 Punkten. Beides ist Zufallsschwankung. Der Boden allein ist auf Tageskerzen kein Kaufgrund.
- **Bruch:** Bis 2015 kehrte der Kurs nach dem Bruch mittlerer Kanäle 3 bis 5 Punkte öfter zur Mitte zurück als an zufälligen Tagen, seit 2016
  nicht mehr. Ein Bruch sagt also nicht, dass es weiter fällt. Keine Grenze zwischen 0 und 2 ATR ist nachweislich besser, 0,5 ATR bleibt.
- **Große Kanäle** kommen auf Tageskerzen zu selten vor (178 bis 626 Fälle je Einstellung), ihre Werte sind nicht zu deuten.
- **Grenzen:** Gemessen wird ab dem Schluss der Kerze, nicht ab einer Limit-Order auf der Linie. Kosten sind nicht enthalten. Viele
  verschwundene Aktien fehlen bei Yahoo. Über Stunden- und Minutenkerzen sagt der Test nichts.

## Stunden- und 5-Minuten-Kerzen

Noch nicht gerechnet, die Kurse fehlen noch.
