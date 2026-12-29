# Meldungen: Hatte die Kursbewegung einen bekannten Grund?

Aus Kurs und Umsatz allein fand die KI in über hundert Vermutungen nichts, was auf neuen Aktien hielt. Ob ein Kurssturz auf eine Meldung folgte oder aus
dem Nichts kam, steht aber nicht im Kurs. Deshalb bekommt sie weitere Größen zum Messen (Inhalt und Andrang seit der neunten Reihe, Vorschlag der KIs):

| Größe | Bedeutung |
| --- | --- |
| `tage_seit_bericht` | Handelstage seit den letzten Quartalszahlen (8-K, Punkt 2.02) |
| `tage_seit_meldung` | Handelstage seit der letzten Pflichtmeldung (8-K), auf Wunsch nur von einem Inhalt: Vertrag, Übernahme, Schulden, Umbau, Spitze, Zweifel, Mitteilung |
| `berichtsandrang_pct` | wie viele Firmen an diesem Tag Quartalszahlen melden, als Rang unter den letzten 250 Handelstagen |
| `vorstand_kaeufe` | verschiedene Vorstände und Aufsichtsräte, deren Käufe ab 10.000 $ in den letzten n Kerzen gemeldet wurden |

## Anlegen

```bash
python forschung/meldungen/bauen.py ORDNER ZIEL
```

`ORDNER` ist derselbe wie in [firmendaten](../firmendaten/README.md), `ZIEL` die private Datei `data/meldungen.json` des Bots. Braucht pandas und duckdb. Die
Daten gehören nicht ins Repo, Namen von Personen stehen auch in der Datei nicht. Ohne sie sagt das Werkzeug, dass es hier keine Meldungen gibt.

## Regeln

Festgelegt am 29.12.2026, bevor die KI damit zum ersten Mal gerechnet hat:

- Ein Treffer braucht dasselbe wie bisher, bei derselben Haltedauer: Vorsprung auf den 200 neuen Aktien mit p unter 0,05 und Abstand zur Kontrolle dort mit
  p unter 0,05. In den Branchen vor 2003 ist das nicht messbar, dieser Schutz fehlt also.
- Was so auffällt, ist noch kein Beleg. Es folgt eine Prüfung mit vorher eingechecktem Plan auf Aktien, die bis dahin niemand dafür benutzt hat.
- Der Bot bekommt Meldungen beim Handeln noch nicht. Eine Regel, die sie braucht, lehnt er ab. Gebaut wird das erst, wenn sich etwas belegen lässt.

Zwei Spuren aus der ersten Reihe wurden so geprüft ([PRUEFPLAN.md](PRUEFPLAN.md)) und nicht bestätigt ([ERGEBNIS.md](ERGEBNIS.md)).

## Kein Blick in die Zukunft

Eine Meldung zählt ab dem Tag, an dem sie bei der Börsenaufsicht einging, am Wochenende ab dem nächsten Handelstag. Oft ist das nach Börsenschluss. Gekauft
wird in allen Rechnungen erst zum Schlusskurs des Tages danach, bis dahin war sie bekannt. Der Kurssprung auf eine Meldung vom Abend fällt aber auf den
nächsten Tag, eine Bedingung für „Sprung wegen einer Meldung“ muss deshalb 0 oder 1 Handelstag zulassen.

Unbekannt ist nicht dasselbe wie „keine Meldung“: Vor der ersten Meldung einer Aktie, vor 2006 (Käufe) und bei Firmen ohne Zuordnung bleibt die Größe
leer, und die Bedingung trifft nicht zu, auch nicht verneint. Ebenso nach mehr als 130 Handelstagen Stille: Dann hat die Firma meist eine neue Nummer bei
der Börsenaufsicht (Nachtrag vom 29.12.2026 nach der Prüfung der Daten, vor jedem Ergebnis; für die achte Reihe noch ohne, betrifft 0,4 % der Aktientage). Die Daten zu 8-K mit Punkten beginnen im August 2004.

## Was schon geprüft ist

Meldungen für sich allein brachten nichts (elf Arten von 8-K, Cluster von Käufen, starke Quartalszahlen, Kauf vor dem Bericht), siehe
[firmendaten/ERGEBNIS.md](../firmendaten/ERGEBNIS.md). Offen war, ob sie ändern, was nach einer Kursbewegung kommt.
