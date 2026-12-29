# Haltedauer: Verkauft der Bot zu früh?

Claude und Codex haben in den Runden vom 29.12.2026 unabhängig voneinander dasselbe vermutet: Nach manchen Kursverlusten liegen Aktien erst nach 20 bis
60 Tagen vorn, der Bot steigt aber oft nach wenigen Tagen am Stop oder am Ziel aus. Zwei andere Erklärungen sind möglich, und beide hätten nichts mit
einer guten Idee zu tun:

- **Schwankung:** Gefallene Aktien schwanken stärker. In einem steigenden Markt steigen sie schon deshalb mehr.
- **Auswahl:** Die Lagen fielen unter 18 Lagen mal vier Zeiträumen auf denselben 200 Aktien auf. Etwas liegt immer vorn.

## Prüfplan, festgelegt vor dem ersten Lauf

- **Aktien:** alle früheren und heutigen Mitglieder des S&P 500 mit brauchbaren Kursen, die weder in der Werkstatt noch unter den 200 Aktien der
  Gegenprobe sind, 2003 bis 2023, je nur solange sie im Index waren. Nur diese entscheiden. Die 200 Aktien stehen zum Vergleich daneben.
- **Lagen:** die vier, die auf den 200 Aktien nach 20 oder 60 Tagen mit p unter 0,05 vorn lagen und nach Verlusten kaufen. Keine weiteren.
- **Ausstiege:** wie der Bot, nach 20 oder 60 Tagen ohne Stop, nach 20 oder 60 Tagen mit Stop 8 % und Ziel 16 % (passt zur Grundregel 2:1).
- **Frage 1, steckt in der Lage eine Information?** Jeder Kauf wird mit den Käufen von bis zu zehn Aktien verglichen, die am selben Tag ähnlich
  stark schwankten (gleich viele ruhigere wie wildere) und das Signal seit 20 Tagen nicht hatten, mit demselben Ausstieg und denselben Kosten. Damit fallen Markt, Schwankung, Haltedauer und Kosten heraus.
- **Frage 2, lässt sie sich handeln?** Vorsprung vor dem Markt in denselben Tagen, nach Kosten, gerechnet wie in der Werkstatt.
- **Belegt** ist etwas erst ab p höchstens 0,05 geteilt durch acht (vier Lagen, zwei Haltedauern), bei Frage 1 ohne Stop, bei Frage 2 mit Stop und
  Ziel. Käufe desselben Halbjahrs zählen zusammen als ein Fall.
- **Kontrolle:** Dieselben Tage, aber jeweils eine zufällige ähnliche Aktie ohne Signal. Dort darf nichts herauskommen.
- **Nur zur Ansicht:** erste und zweite Hälfte der Jahre, ohne die Krisen 10/2008 bis 6/2009 und 1/2020 bis 6/2020, heutige Mitglieder und ausgeschiedene.

Was belegt ist, wird ein neuer Ausstieg für Strategien der KI. Was nicht belegt ist, wird nicht gebaut, und die KI bekommt das Ergebnis als bekannt.

## Laufen lassen

```bash
python forschung/haltedauer/haltedauer.py QUELLE data/gegenprobe lagen.json ergebnis.json
```

`QUELLE` ist der Ordner von `laden.py` wie bei der Gegenprobe. Gebraucht wird numpy. Der Selbsttest ohne echte Kurse: `test_haltedauer.py`.

## Grenzen

Für rund 350 frühere Indexfirmen fehlen Kurse, vor allem für ausgeschiedene. Die neuen Aktien erlebten dieselben Jahre wie die 200, sie sind also neu,
aber nicht unabhängig davon.
