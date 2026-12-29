# Prüfplan: Zwei Spuren aus der ersten Reihe mit Meldungen

Eingecheckt am 29.12.2026 vor der Rechnung. Ergebnis: ERGEBNIS.md, sobald gerechnet ist.

## Woher die Spuren kommen

Die KI hat 24 Vermutungen mit Meldungen gemessen. Fünf erfüllten auf den 200 Aktien der Gegenprobe die Trefferregel aus [README.md](README.md). Bei so
vielen Versuchen sind Zufallstreffer zu erwarten: Dieselbe Regel schlug in früheren Reihen bei 7 von 48 Vermutungen an, und keine davon hielt. Zwei Spuren
gehen in diese Prüfung, weil die Haltedauer zur vorher genannten passt und der Grund einleuchtet:

| | Sturz ohne Meldung | Rücksetzer nach guten Zahlen |
| --- | --- | --- |
| Kennung im Versuchsbuch | f2ab57 | 778672 |
| Grund | Fällt eine Aktie ohne Meldung, hat jemand verkaufen müssen, und der Preis erholt sich. Mit Meldung hat sich der Wert geändert | Der Markt nahm die Zahlen gut auf, der Rückgang danach ist Gewinnmitnahme |
| Lage | an einem Tag mindestens 5 Punkte schwächer als der Markt, seit über 3 Handelstagen keine Meldung und kein Bericht | 10 Handelstage nach den Quartalszahlen: zuerst mindestens +4 Punkte gegen den Markt in 2 Tagen, in den 9 Tagen danach mindestens -3 |
| Kontrolle | derselbe Sturz, letzte Meldung höchstens 1 Handelstag her | derselbe Rückgang nach Zahlen, die der Markt mit 0 Punkten oder weniger aufnahm |
| Haltedauer | 5 Tage | 20 Tage |
| Vorsprung vor dem Markt auf den 200 Aktien | +0,78 %, 2.503 Fälle | +0,82 %, 401 Fälle |
| Abstand zur Kontrolle dort | +0,57 %, p 0,030 | +0,95 %, p 0,049 |

Die genauen Bedingungen stehen in `pruefen.py`, der Selbsttest vergleicht sie mit dem Wortlaut der KI.

## Daten

946 US-Firmen außerhalb des S&P 500, ausgelost für [vorbericht.py](../firmendaten/vorbericht.py). Für Fragen nach Kursbewegungen ohne Meldung wurden sie noch
nie benutzt, wohl aber für zwei andere Fragen rund um Quartalszahlen. Gerechnet wird bis Ende 2023, die Jahre danach bleiben zu.

- **Umsatz:** Ein Tag zählt nur, wenn der Median der 60 Tagesumsätze bis zum Vortag mindestens 10 Mio. $ betrug. Darunter kann eine „Erholung“ bloß der
  Sprung zwischen Geld- und Briefkurs sein. Rund 470 Firmen bleiben. Dieselbe Grenze gilt für den Markt, der hier das Mittel dieser Firmen ist.
- Kurse, die sich an einem Tag um mehr als das 2,7-Fache ändern, und Reihen mit über 5 % Lücken fallen weg, wie in der Gegenprobe.
- Nach über 130 Handelstagen ohne Meldung gilt sie als unbekannt (README, Nachtrag).
- Gekauft wird zum Schlusskurs des Folgetags, wie in allen Rechnungen der Werkstatt.

## Entscheidung

Für jede der beiden Spuren genau eine Haltedauer. Weil es zwei Prüfungen sind, liegt die Grenze bei p 0,025 statt 0,05.

1. **Bestätigt,** wenn der Abstand zur Kontrolle über null liegt mit p höchstens 0,025 **und** der Vorsprung vor dem Markt über null mit p höchstens 0,025.
2. **Einen Handelstest wert,** wenn dazu der Vorsprung über 0,34 % liegt, auch in den Jahren ab 2014 für sich. So viel kosten Kauf und Verkauf.

Gerechnet wird einmal. Andere Haltedauern, die Hälften bis 2013 und ab 2014, die Jahre ohne 2008, 2009 und 2020 sowie der Sturz bei ruhigem Markt (f5f131)
stehen nur zur Ansicht dabei und entscheiden nichts.

**Besteht eine Spur,** folgt ein eigener Plan als Handelsregel mit Stop, Ziel und der Grundregel 2:1, und es ist zu klären, woher der Bot beim Handeln
Meldungen bekommt. Vorher handelt er nicht danach. **Besteht sie nicht,** kommt der Satz ins Wissen der KI, und niemand verbiegt die Schwellen, bis es passt.

## Grenzen, vorher bekannt

- **Alle 946 Firmen gibt es heute noch.** Wer nach dem Sturz pleiteging, fehlt. Der Vorsprung vor dem Markt sieht deshalb zu gut aus und genügt allein nie.
  Der Abstand zur Kontrolle ist robuster, denn dort fehlen dieselben Firmen, eher mehr davon. Ganz frei davon ist er nicht.
- Der Markt besteht hier aus kleineren Firmen als bei der Suche. 5 Punkte Rückstand kommen dort häufiger vor und bedeuten weniger.
- „Ohne Meldung“ heißt „noch ohne“: Bei der Suche kam sie in rund jedem vierten Fall 1 bis 4 Werktage später. Das ist kein Blick in die Zukunft, beim Handeln
  wüsste man es auch nicht.
- Bliebe die Streuung so groß wie auf den 200 Aktien, würde ein gleich großer Abstand nur mit rund 47 % (Sturz) und 38 % (Rücksetzer) Wahrscheinlichkeit
  bestätigt. Es gibt hier mehr Fälle, wie viel das hilft, ist offen. Durchfallen heißt also nicht widerlegt, nur nicht belegt.
