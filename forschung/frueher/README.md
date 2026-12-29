# Frühere Jahre: 49 US-Branchen, 1946 bis 2002

Die KI entwickelt auf Kursen ab 2017 und rechnet auf anderen Aktien ab 2003 nach. Andere Aktien helfen aber wenig, wenn etwas alle zugleich trifft, etwa ein
Kalendertag oder ein fallender Markt. Dann braucht es andere Jahre (Lehre aus [jahreswechsel](../jahreswechsel/ERGEBNIS.md)). Deshalb rechnet
`bedingung_pruefen` jede Vermutung, die mit Schlusskursen auskommt, zusätzlich auf 57 früheren Jahren nach.

## Anlegen

```bash
python forschung/frueher/bauen.py QUELLE ZIEL
```

`QUELLE` ist `49_Industry_Portfolios_Daily.csv` aus der [Datenbibliothek von Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html),
`ZIEL` der private Ordner `data/frueher` des Bots. Die Daten gehören nicht ins Repo. Ohne den Ordner forscht die KI wie bisher.

## Regeln

Festgelegt am 29.12.2026, bevor die KI damit zum ersten Mal gerechnet hat:

- Jede Branche zählt wie eine Aktie, der Markt ist das Mittel der anderen Branchen. Gerechnet wird wie in der Gegenprobe, vor Kosten.
- **Auch dort zu sehen:** bei der Haltedauer, die hier am auffälligsten war, Vorsprung über null und p höchstens 0,05. Gibt es eine Kontrolle, muss auch der
  Abstand zu ihr über null liegen, mit p höchstens 0,05.
- Das Ergebnis steht im Urteil und im Versuchsbuch, sperrt aber nichts. Ein Grund, der nur einzelne Firmen betrifft, muss sich in Branchen nicht zeigen.
- 1946, weil Weltwirtschaftskrise und Krieg um ein Vielfaches stärker schwankten und alles andere überdeckt hätten. Bis 2002, weil danach die
  Gegenprobe beginnt.

## Grenzen

Verschwundene Firmen sind dabei, das ist der Vorteil dieser Daten. Dafür gibt es nur Schlusskurse: Umsatz, Eröffnung, Nacht und Sitzung sind dort nicht
messbar, Hoch und Tief sind die der Schlusskurse. Eine Branche schwankt weniger als eine Aktie, feste Schwellen wie „minus 30 %“ kommen seltener vor. Und
Branchen laufen kurzfristig eher weiter, einzelne Aktien kehren eher um, auch weil kleine Firmen damals nicht jeden Tag gehandelt wurden.
