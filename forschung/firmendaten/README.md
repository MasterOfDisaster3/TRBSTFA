# Strategien aus Firmendaten

Kurse allein haben keine Regel ergeben, die mehr bringt als sie kostet (`../timeframes`, `../rangliste`, `../lernen`). Hier kommt neue Information
dazu: Zahlen aus den Berichten, Käufe von Vorständen und Aufsichtsräten, Pflichtmeldungen. Gehalten wird etwa drei Monate. Getrennt vom laufenden Bot.

## Prüfplan (festgelegt am 29.12.2026, bevor eine Rendite mit diesen Regeln gerechnet war)

**Gemeinsame Regeln**
- Aktien, die am jeweiligen Tag im S&P 500 waren, Tageskurse und Firmenzahlen aus `../rangliste`.
- Eine Information zählt erst am Handelstag nach ihrer Veröffentlichung, gekauft wird zum Schlusskurs dieses Tages oder später.
- Haltedauer 60 Handelstage, Kosten 0,17 % je Kauf und je Verkauf.
- Maßstab ist immer der gleich gewichtete Durchschnitt der Aktien, die zur Wahl standen, dazu der SPY.
- Die Einstellungen stehen fest und werden nicht an den Ergebnissen gedreht. Jede spätere Variante zählt als weiterer Versuch.

**Zwei Stufen**
- **Belegt:** hält auch dann, wenn man alle Versuche mitzählt. Mit den acht Aussagen der Rangliste sind es höchstens 18, deshalb gilt t ≥ 3,0.
- **Kandidat:** t ≥ 2,0 und in beiden Hälften nach Kosten im Plus. Das ist kein Beweis, reicht aber für einen Versuch im Paper-Trading.

### Teil 1: Fünf Körbe aus Firmenzahlen (2012 bis 2026, Hälften 2012 bis 2018 und 2019 bis 2026)

Ohne Training, nur Ränge. Gekauft werden die 50 besten Aktien. Wer gehalten wird, bleibt, solange er unter den besten 100 ist.

| Korb | Rang aus |
| --- | --- |
| Ertragskraft | Bruttogewinn zu Vermögen, und wenig neue Aktien im letzten Jahr |
| Auszahlung | Dividendenrendite der letzten zwölf Monate plus Rückgang der Aktienzahl |
| Ruhig und zahlend | nur die ruhigere Hälfte nach Schwankung über 36 Monate, darin Kursanstieg (12 Monate ohne den letzten) und Auszahlung |
| Gewinndynamik | Gewinnüberraschung gegen die eigene Vergangenheit und Kursreaktion auf den letzten Bericht |
| Alle vier | Mittel der vier Ränge, mindestens drei müssen vorliegen |

Fehlt eine Angabe, steht die Aktie im betreffenden Korb nicht zur Wahl. Dividendenrenditen über 15 % gelten als Abspaltung und zählen nicht.
Eine Aktienzahl, die sich in einem Jahr mehr als halbiert oder verdreifacht, gilt als Datenfehler. (Die obere Grenze kam am 29.12.2026 dazu, nach dem
Lauf der Rangliste und vor dem ersten Lauf der Körbe, weil einige Firmen die Aktienzahl in falscher Einheit melden.)

Belegt, wenn alle Punkte erfüllt sind:
1. Alpha gegen den Durchschnitt derselben Aktien nach Kosten über null, t ≥ 3,0
2. Alpha in beiden Hälften über null, und in mindestens 60 % der Jahre vor dem Durchschnitt
3. Alpha auch bei doppelten Kosten über null
4. Sharpe Ratio höher als beim SPY

Kandidat, wenn die Rangkorrelation mit der Rendite nach 60 Tagen t ≥ 2,0 hat und das Alpha nach Kosten in beiden Hälften über null liegt.

### Teil 2: Käufe von Vorständen und Aufsichtsräten (2006 bis 2026, Hälften bis 2015 und ab 2016)

Eine einzige Regel: Innerhalb von 30 Kalendertagen kaufen mindestens drei verschiedene Vorstände oder Aufsichtsräte Aktien der eigenen Firma an
der Börse, jeder für mindestens 10.000 Dollar und nicht nach einem vorab festgelegten Plan. Gekauft wird am Handelstag, nachdem die dritte Meldung
öffentlich war.

Gezählt werden Formulare 4 und 5 ohne spätere Korrekturen, Aktien ohne Optionen, zu Preisen von 1 bis 10.000 Dollar. Eine gemeinsame Meldung mehrerer
Personen gilt als eine Person. Steht derselbe Kauf in mehreren Meldungen, zählt die früheste. Ob ein Kauf einem Plan folgte, ist erst seit 2023
gekennzeichnet, davor bleibt es offen. Reine Großaktionäre zählen nicht.

Erwartung: eher nein. Zwei Auswertungen finden bei großen US-Aktien seit 2010 keinen Vorteil
([Quanterlab](https://quanterlab.com/research/insider-buying-strategy-tested-apart-investment-manipulation-protection),
[Arkanum Data](https://arkanumdata.com/research/framework)).

### Teil 3: Pflichtmeldungen nach Art (8-K)

Zwischen 2005 und 2014 wird gesucht, ab 2015 bestätigt.
- Geprüft wird jede Art von Meldung mit mindestens 200 Fällen, etwa Wechsel im Vorstand, Übernahme, neuer Vertrag, Abschreibung, Wechsel des Prüfers.
- Meldungen rund um Quartalszahlen (Punkt 2.02 am selben Tag oder höchstens zwei Handelstage daneben) zählen nicht, ebenso reine Anhänge (9.01).
- In die Bestätigung kommen höchstens vier Arten: die mit den größten t-Werten, positiv oder negativ, ab 2,0.
- Eine positive Art muss nach Kosten bestehen. Eine negative dient nur als Warnung, solche Aktien nicht zu kaufen, dafür zählen keine Kosten.

### Messung in Teil 2 und 3

Alle laufenden Fälle liegen gleich gewichtet in einem Depot. Sind es weniger als zehn, steckt der Rest im Durchschnitt aller Indexaktien. Gemessen wird
das Alpha der täglichen Rendite gegen diesen Durchschnitt, der t-Wert berücksichtigt Überlappungen über 60 Tage. Läuft eine Aktie schon, zählt ein
weiterer Fall derselben Art nicht. Belegt heißt t ≥ 3,0 und beide Hälften über null, in Teil 3 t ≥ 3,0 ab 2015 mit demselben Vorzeichen wie davor.
Kandidat heißt dasselbe mit t ≥ 2,0.

### Teil 4: Kauf kurz vor einem Bericht (ergänzt am 29.12.2026, vor jedem Ergebnis der Teile 1 bis 4)

Rund um Quartalszahlen bewegt sich eine Aktie etwa dreimal so stark wie sonst, der Termin lässt sich aus dem Vorjahr vorhersagen (`../rangliste`).
Soll der Bot kurz davor nicht kaufen? Geprüft wird das an seinen eigenen Trades: Stop, Ziel und die Grundregel 2:1 rechnet `trbstfa.levels`.
- Als Kaufsignal gilt jeder fünfte Handelstag bei jeder Indexaktie, damit das Ergebnis nicht an einer Strategie hängt.
- „Kurz davor“ heißt: Der erwartete Bericht (Vorjahrestermin plus 364 Tage) liegt ein bis fünf Handelstage nach dem Kauf. Verglichen wird mit den
  anderen Käufen desselben Tages, 2006 bis 2026, Hälften bis 2015 und ab 2016. Ein Tag zählt ab fünf Käufen kurz vor einem Bericht.
- **Sperre:** belegt, wenn Käufe kurz davor nach Kosten schlechter ausgehen, t ≤ -3,0 und in beiden Hälften. Kandidat bei t ≤ -2,0.
- **Übersprungener Stop:** belegt, wenn der Verlust am Stop, gemessen am geplanten Verlust, bei diesen Käufen größer ist, t ≥ 3,0 und in beiden Hälften.

Damit sind es höchstens 20 Aussagen. Die Hürde läge genau gerechnet bei 3,02, es bleibt bei 3,0.

### Teil 5: Kauf kurz vor dem Bericht als Strategie (festgelegt am 29.12.2026 nach Teil 4, vor dem ersten Blick auf die neuen Aktien)

Teil 4 suchte einen Nachteil und fand eher das Gegenteil: Käufe ein bis fünf Handelstage vor dem erwarteten Bericht brachten 0,48 % je Trade mehr als
andere Käufe desselben Tages (t = 2,40). Diese Richtung war nicht vorhergesagt, deshalb zählt sie nicht als Beleg. Sie passt aber zu einem bekannten
Befund, der Berichtsprämie: Wer das Risiko rund um den Bericht trägt, wird dafür im Mittel etwas besser bezahlt. Bei großen Aktien gilt sie nach
Marktwert gewichtet als verschwunden (`../marktanteil`).

**Bestätigung an Aktien, die hier noch niemand gerechnet hat:** 1.000 zufällig gezogene US-Firmen, die nie im verwendeten S&P-500-Bestand waren, seit
2005 mindestens 40 Quartalsergebnisse gemeldet haben und heute noch ein Kürzel haben. Eine Aktie zählt an Tagen, vor denen im Mittel der letzten 60 Tage
mindestens 10 Mio. Dollar am Tag umgesetzt wurden (Median).

Gerechnet wird wie in Teil 4, mit denselben Trades des Bots und denselben Kosten. Zwei Fragen:
- **Besser als andere Käufe desselben Tages?** Netto je Trade, Hälften bis 2015 und ab 2016.
- **Besser als einfaches Halten?** Netto je Trade minus Rendite des gleich gewichteten Durchschnitts aller zugelassenen Aktien in genau denselben Tagen. Das
  ist der Maßstab, nach dem auch der Bot seine Strategien beurteilt.

Belegt, wenn beide Unterschiede über null liegen, je t ≥ 3,0 und in beiden Hälften. Kandidat, wenn beide je t ≥ 2,0 erreichen und in beiden Hälften über
null liegen. Zum Vergleich wird die zweite Frage auch für die S&P-500-Aktien ausgegeben, das entscheidet nichts.

Es fehlen Firmen, die es nicht mehr gibt. Das hebt alle Renditen, beim Vergleich am selben Tag gleicht sich das meiste aus. Ganz weg ist es nicht: Auch die
schlechten Berichte späterer Pleitefirmen fehlen, das kann den Vorteil etwas schönen.

### Teil 6: Nachlauf nach dem Bericht bei mittleren und kleineren Aktien (festgelegt am 29.12.2026, bevor ein Ergebnis aus Teil 5 da war)

Nach überraschend guten Quartalszahlen steigen Aktien oft wochenlang weiter. Bei den größten ist das seit etwa 2006 verschwunden (`../marktanteil`), und auch der
Korb „Gewinndynamik“ aus Teil 1 fand bei S&P-500-Aktien nichts. Bei kleineren Firmen, die weniger beobachtet werden, könnte es noch gelten. Geprüft wird an den
neuen Aktien aus Teil 5, die S&P-500-Aktien stehen nur zum Vergleich daneben.
- **Reaktion:** Bewegung gegen den Durchschnitt über die zwei Handelstage bis zum Schluss des ersten Tages, an dem der Bericht wirken konnte, geteilt durch die
  übliche Bewegung an zwei Tagen (Uhrzeit der Meldung an die Börsenaufsicht, nach 16 Uhr New York zählt der nächste Tag).
- **Kaufen:** Reaktion ab +2. Kauf zum Schluss des nächsten Tages, 60 Handelstage halten, gemessen wie in Teil 2 und 3 nach Kosten.
- **Meiden:** Reaktion ab -2, dieselbe Rechnung ohne Kosten. Das wäre nur eine Warnung.

Belegt ab t = 3,1 (inzwischen höchstens 27 Aussagen) mit gleicher Richtung in beiden Hälften (bis 2015 und ab 2016), Kandidat ab t = 2,0. Fehlende Firmen, die es
heute nicht mehr gibt, machen vor allem „Meiden“ harmloser, als es war.

### Teil 7: Was hat sich am Text geändert? (festgelegt am 29.12.2026)

Firmen schreiben ihre Quartals- und Jahresberichte meist fast wortgleich fort. Ändern sie den Text stark, stecken dahinter oft schlechte Nachrichten, die der
Markt erst spät bemerkt ([Cohen, Malloy, Nguyen 2020](https://doi.org/10.1111/jofi.12885), US-Aktien 1995 bis 2014). Geprüft wird, ob das bei S&P-500-Aktien
noch gilt.
- **Text:** nur Lagebericht (Management's Discussion) und Risikofaktoren aus 10-K und 10-Q. Ohne auffindbaren Lagebericht zählt ein Bericht nicht.
- **Ähnlichkeit:** Kosinus der Worthäufigkeiten zwischen einem Bericht und dem der gleichen Art, der 330 bis 400 Tage davor eingereicht wurde, gemittelt über
  die Abschnitte, die es in beiden gibt. Gezählt werden Wörter ab drei Buchstaben, keine Zahlen.
- **Wertung:** Rang der Ähnlichkeit unter allen Berichten derselben Art aus den zwölf Monaten davor. Sie zählt ab dem Handelstag nach der Einreichung,
  höchstens 200 Tage. Wochen mit weniger als 100 bewerteten Aktien fallen aus.
- **Kaufen:** die 50 Aktien mit den am wenigsten geänderten Berichten, gerechnet wie die Körbe in Teil 1, 2006 bis 2026, Hälften bis 2015 und ab 2016.
- **Meiden:** das am stärksten geänderte Fünftel der Berichte, gemessen wie in Teil 3 ohne Kosten. Das wäre nur eine Warnung.

Belegt ab t = 3,1 (höchstens 29 Aussagen), sonst dieselben Bedingungen wie in Teil 1 und 3. Kandidat ab t = 2,0.

Der erste Plan (Commit 81e94f1) nahm den ganzen Text. Nach dem Laden, aber vor jeder Rechnung mit Kursen, zeigte sich: Seit 2019 fehlen in dieser Sammlung
Bilanz und Anhang, weil beim Umwandeln alle markierten Datenfelder verloren gingen. Ein Vergleich des ganzen Textes hätte diese Umstellung gemessen. Außerdem
fehlen alle Berichte vom 13.07. bis 31.12.2019 und vom 14.07. bis 31.12.2022, also auch die Vergleiche ein Jahr danach. Vor dem Test wird ohne Renditen
geprüft, ob die Abschnitte gefunden werden und ob die Ähnlichkeit um 2019 einen Sprung macht. Die Texte gibt es nur für Firmen, die heute noch groß sind (494
unserer Aktien, 84 % der Indextage bis 2015). Das hebt alle Renditen und kann „Meiden“ harmloser erscheinen lassen, als es war.

## Was der Test nicht kann

- **Kleine Vorteile bleiben unsichtbar.** Ein Korb aus 50 Aktien weicht im Jahr um etwa 4 bis 5 % vom Durchschnitt ab. Über 15 Jahre fällt erst ein
  Vorteil von rund 3 bis 4 % pro Jahr mit t = 3 auf. Aus der Forschung zu erwarten sind höchstens 1 %. „Nicht belegt“ heißt also nicht „wirkungslos“.
- **Verschwundene Firmen fehlen zum Teil.** Yahoo hat für viele übernommene oder pleitegegangene Firmen keine Kurse mehr. Das hebt Körbe und Maßstab
  ähnlich stark, schlechte Nachrichten wirken dadurch aber harmloser, als sie waren.
- **Kein Stop.** Die Körbe haben kein Kursziel und keinen Stop. Der Bot kauft nur mit mindestens 2:1 Gewinnziel zu möglichem Verlust. Was hier
  besteht, wäre deshalb eine Vorauswahl von Aktien für ihn, keine fertige Strategie.

## Daten

Alles liegt nur auf dem eigenen Rechner, im Repo stehen weder Kurse noch Meldungen.
- Kurse, Indexzugehörigkeit und Firmenzahlen: siehe `../rangliste`
- Käufe: Hugging Face `austin-starks/sec-ownership-disclosures` (MIT), Tabellen `insider_transactions` und `insider_filings`, 2006 bis 2026
- Pflichtmeldungen: Hugging Face `ZipLime/earnings-calendar` (Apache-2.0), Tabelle `events`. Die Uhrzeit fehlt meist, deshalb gilt der Tag der Einreichung.

## Ablauf

```bash
python -m pytest forschung/firmendaten          # Selbsttests mit künstlichen Kursen
python koerbe.py ORDNER                         # Teil 1, ORDNER/koerbe.md
python ereignisse.py ORDNER vorstand            # Teil 2, ORDNER/vorstand.md
python ereignisse.py ORDNER meldungen           # Teil 3, ORDNER/meldungen.md
python berichtssperre.py ORDNER                 # Teil 4, ORDNER/berichtssperre.md
python vorbericht.py ORDNER laden               # Teil 5, neue Aktien nach ORDNER/kurse-neu
python vorbericht.py ORDNER                     # Teil 5, ORDNER/vorbericht.md
python nachlauf.py ORDNER                       # Teil 6, ORDNER/nachlauf.md
python textwandel.py ORDNER                     # Teil 7, ORDNER/textwandel.md
```
