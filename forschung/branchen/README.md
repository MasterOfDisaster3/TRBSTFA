# Wettbewerber: Fiel nur diese Aktie oder ihre ganze Branche?

Die KI kann eine Aktie jetzt mit den anderen Firmen ihrer Branche vergleichen, nicht nur mit dem ganzen Markt:

| Größe | Bedeutung |
| --- | --- |
| `branche_veraenderung_pct` | wie sich die Wettbewerber über n Kerzen bewegt haben, im Mittel |
| `gegen_branche_pct` | die Aktie minus ihre Wettbewerber |
| `branchenberichte_pct` | wie die Kurse der Wettbewerber zuletzt auf deren Quartalszahlen reagierten |

## Anlegen

```bash
python forschung/branchen/bauen.py LISTE ZIEL KURSE [KURSE ...]
```

`LISTE` ist `equities.parquet` der [FinanceDatabase](https://github.com/JerBouma/FinanceDatabase) (MIT), `ZIEL` die private Datei `data/branchen.json` des Bots,
`KURSE` die Ordner `data/gegenprobe` und `data/werkstatt`. Die Berichte der Wettbewerber kommen aus `data/meldungen.json` ([meldungen](../meldungen/README.md)).

## Regeln

Festgelegt am 29.12.2026, bevor die KI damit zum ersten Mal gerechnet hat:

- Branche ist die `industry_group`, 25 Gruppen auf 233 Aktien. Als Wettbewerber zählen alle anderen Aktien der Gruppe, für die Kurse da sind, aus den eigenen
  und den 200 der Gegenprobe zusammen, Indexaktien erst ab ihrer Aufnahme. Unter drei Wettbewerbern an einem Tag bleibt jede der drei Größen unbekannt.
- Die Reaktion auf einen Bericht reicht vom Schluss des Tages davor bis zum Schluss des Tages danach, gegen den Markt. Sie zählt erst ab diesem Tag danach.
- Für einen Treffer gilt dieselbe Regel wie bei den [Meldungen](../meldungen/README.md): gleiche Haltedauer, neue Aktien und Abstand zur Kontrolle dort je
  mit p unter 0,05. Danach folgt eine Prüfung mit vorher eingechecktem Plan auf anderen Aktien.
- Der Bot sieht die Wettbewerber beim Handeln noch nicht und lehnt Regeln damit ab.

## Grenzen

Auch auf den 200 Aktien der Gegenprobe zählen die eigenen als Wettbewerber mit, und die sind mit dem Wissen von heute ausgesucht (NVDA, AMD, AVGO).
Es ist die Branche von heute. Firmen, die sie gewechselt haben, stehen für die alten Jahre falsch. Dass sich große US-Aktien nach einem Rückstand auf ihre Branche
wieder annähern, ist lange bekannt, ein Vorteil nach Kosten ist deshalb nicht zu erwarten, nur zu prüfen.
