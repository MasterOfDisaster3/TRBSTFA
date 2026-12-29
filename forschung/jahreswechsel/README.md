# Jahreswechsel: Erholen sich tief gefallene Aktien nach den Steuerverkäufen Ende Dezember?

Die beste Spur der vierten Forschungsreihe vom 29.12.2026. Die Vermutung von Claude: In den USA verkaufen Anleger Ende Dezember ihre Verlierer, um Steuern
zu sparen. Danach fällt der Druck weg, und der Kurs erholt sich. Auf den 200 Aktien der Gegenprobe lagen Aktien, die in den letzten Dezembertagen über 30 %
unter ihrem Jahreshoch standen, nach 5, 10 und 20 Tagen 1,16, 1,43 und 2,74 % vor dem Markt (341 Fälle, p 0,007, 0,089, 0,029, vor Kosten). An anderen
Monatsenden waren es 0,23, 0,50 und 0,37 %.

Der Haken: Das sind nur 18 Jahreswechsel, und es war die beste von 39 Vermutungen. Andere Aktien allein helfen da wenig, denn sie erleben dieselben
Jahreswechsel. Es braucht andere Jahre.

## Prüfplan, festgelegt vor dem ersten Lauf

**Teil A, andere Jahre (entscheidend).** Tägliche Renditen der 25 Gruppen nach Größe und Kursverlauf der letzten zwölf Monate aus der Datenbibliothek von
Kenneth French, 1927 bis 2002, alle US-Aktien samt den verschwundenen.

- **Gruppe:** das Fünftel der größten Verlierer unter den großen und zweitgrößten Firmen (Größenfünftel 4 und 5), zu gleichen Teilen. Das kommt dem S&P 500 am
  nächsten. Sortiert wird dort nach der Rendite der Tage -250 bis -21, nicht nach dem Abstand zum Hoch, und ein Fünftel ist milder als „30 % unter dem
  Hoch“: Ein echter Effekt fällt hier also kleiner aus. Gewichtet nach Börsenwert, der Korb wird täglich neu gebildet.
- **Zeitpunkt wie in der Vermutung:** Signal am ersten Handelstag mit höchstens fünf verbleibenden Wochentagen im Monat, Kauf zum Schluss des Folgetags,
  gemessen nach 5, 10 und 20 Handelstagen.
- **Maß:** Rendite über dem, was die Gruppe bei ihrer Marktabhängigkeit ohnehin gebracht hätte (Beta der 250 Tage davor). Je Jahr zählt eine Zahl: der
  Jahreswechsel minus das Mittel der elf anderen Monatsenden desselben Jahres.
- **Bestanden,** wenn der Abstand über 1927 bis 2002 positiv ist mit p höchstens 0,05 geteilt durch drei, und wenn er bei derselben Haltedauer auch in den
  Jahren 1983 bis 2002 größer ist als die Kosten von 0,34 %. Der Januareffekt wurde an Kursen der Jahre davor beschrieben, vor allem bei kleinen Firmen. Ein
  Treffer dort allein wäre also eine Wiederholung. Entscheidend ist, was nach der Veröffentlichung und bei großen Firmen übrig blieb.
- **Nur zur Ansicht:** 2003 bis 2023, die Gewinner statt der Verlierer, kleine Firmen, jedes einzelne Monatsende. Jahre ab 2024 bleiben zu.

**Teil B, andere Aktien.** Die 301 aus `../haltedauer`, 2003 bis 2023, mit der unveränderten Regel: Dezember, höchstens fünf Wochentage bis Monatsende, über
30 % unter dem höchsten Kurs der letzten 250 Tage. Gegenstück: dasselbe an den Monatsenden Januar bis November.

- **Frage 1, steckt eine Information darin?** Gegen ähnlich schwankende Aktien am selben Tag, Verkauf nach 5, 10 oder 20 Tagen ohne Stop, je Jahr der
  Jahreswechsel minus die anderen Monatsenden. Bestanden ab p höchstens 0,05 geteilt durch drei.
- **Frage 2, lässt es sich handeln?** Wie in `../haltedauer`: gegen den Markt nach Kosten, Ausstieg wie der Bot sowie 10 und 20 Tage mit Stop 8 % und Ziel
  16 %, p höchstens 0,05 geteilt durch zwei.

**Was daraus folgt.** Bestehen A und Frage 1 bei derselben Haltedauer, gilt der Effekt als belegt, und der Bot probiert ihn im Paper-Trading aus, auch wenn
Frage 2 offen bleibt. Besteht nur eins von beiden, erfährt die KI das als Spur, gehandelt wird es nicht. Besteht keins, ist die Idee erledigt.

## Nachtrag, festgelegt nach Teil A und B und vor seiner eigenen Rechnung

Teil A und Frage 1 sind beide bei 5 Tagen bestanden (Zahlen in ERGEBNIS.md, sobald alles gerechnet ist). Zwei Fragen bleiben, bevor der Bot danach handelt.

- **Schlussprüfung.** Die Jahre ab 2024 öffnet jede Strategie einmal, hier die Jahreswechsel 2023/24 bis 2025/26. Bestanden, wenn im Mittel dieser drei der
  Abstand der großen Verlierer nach 5 Tagen (Teil A) positiv ist und die unveränderte Regel auf allen Indexaktien nach Kosten vor dem Markt liegt, mit 10 und
  mit 20 Tagen Haltedauer samt Stop. Drei Jahre können nichts belegen, nur widersprechen: Fällt sie durch, handelt der Bot nicht danach.
- **Später Einstieg.** Für dieses Jahr begann das Signal am 24.12., der Bot kauft aber nur frische Signale. Geht es auch mit höchstens zwei statt fünf
  verbleibenden Wochentagen, also mit Kauf am vorletzten oder letzten Handelstag? Das ist eine Abwandlung und braucht einen eigenen Beleg, nur nach 5 Tagen:
  Teil A 1927 bis 2002 mit p höchstens 0,05 und 1983 bis 2002 über 0,34 %, Frage 1 auf den 301 Aktien mit p höchstens 0,05.
- **Nur zur Ansicht:** der Verlauf Tag für Tag um Neujahr.

Sind beide bestanden, probiert der Bot die späte Regel noch diesen Jahreswechsel im Paper-Trading aus. Ob der Effekt 2026/27 eintrat, zeigt im Frühjahr 2027
die neue Fassung der Datei aus Teil A, ohne jede Auswahl von Aktien.

## Laufen lassen

```bash
python forschung/jahreswechsel/jahreswechsel.py jahre FRENCH ergebnis-jahre.json
python forschung/jahreswechsel/jahreswechsel.py aktien QUELLE data/gegenprobe ergebnis-aktien.json
python forschung/jahreswechsel/jahreswechsel.py nachtrag FRENCH QUELLE data/gegenprobe ergebnis-nachtrag.json
```

FRENCH ist ein Ordner mit den ausgepackten Dateien „25 Portfolios Formed on Size and Momentum [Daily]“ und „Fama/French 3 Factors [Daily]“. Die Daten bleiben
privat. `test_jahreswechsel.py` prüft beide Teile an erfundenen Kursen: Auf 200 Zufallsmärkten ohne Effekt besteht Teil A in
fünf (2,5 %).
