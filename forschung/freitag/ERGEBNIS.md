# Ergebnis: Der Freitag bringt nichts

Gerechnet am 29.12.2026 nach dem [Prüfplan](PRUEFPLAN.md), ein Lauf, 532 Firmen, Fälle von 2003 bis 2023. Ein zweites Programm ohne Code aus diesem Repo kam bei allen
Zahlen auf dasselbe.

| 10 Handelstage nach einem Tagesverlust über 3 % | Freitag | Montag bis Donnerstag |
| --- | --- | --- |
| Fälle | 14.805 | 58.527 |
| Vorsprung vor dem Markt | +0,31 %, p 0,008 | +0,14 % |
| **Abstand, je Jahr** | **+0,08 %, p 0,29, 11 von 21 Jahren im Plus** | |

**Nicht bestätigt.** Aktien erholen sich nach einem Verlusttag etwas, aber nach einem Freitag nicht belegbar mehr als nach einem anderen Tag. Der vermutete Grund,
Verkaufsdruck vor dem Wochenende, trägt also nicht. Die Erholung selbst belegt nichts: Alle Firmen in diesen Daten gibt es heute noch, wer pleiteging, fehlt.

**Die Strategie** verliert hier gegen den Markt: 4.074 Trades, -0,27 % je Trade, p 0,82, in allen vier Zeitfenstern im Minus. Es gibt keinen Versuch mit Spielgeld.

Zur Ansicht: Nach 5, 20 und 60 Tagen beträgt der Abstand +0,12, +0,05 und +0,39 % (p 0,16, 0,40 und 0,10). Ab 2014 liegt der Freitag vorn (+0,36 gegen +0,13 %), bis
2013 nicht (+0,17 gegen +0,18 %). Daraus folgt nichts.

## Abweichung vom Plan

Der Plan sagt „Stop und Ziel wie beim Bot“, das Skript rechnete aber ohne die Grenze, wie weit ein Stop höchstens entfernt sein darf. Aufgefallen ist das vor der
Rechnung, der Lauf blieb unverändert. Mit 11 % als Grenze (Risikostufe 8, zweites Programm) sind es 3.761 Trades mit -0,59 %, belegt schlechter als der Markt. Am Urteil
ändert das nichts. `Neu` und `laden` in `../meldungen/pruefen.py` nehmen dafür jetzt `max_stop`.

## Lehre

Damit sind alle drei Strategien, die auf beiden Aktiengruppen unter 25 % Zufall lagen, auf weiteren Aktien durchgefallen, bei einer davon die Vermutung dahinter. Unter 25 %
heißt: darf mit Spielgeld probieren. Es heißt nicht, dass etwas daran ist.
