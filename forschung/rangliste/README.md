# Ranglisten-Modell: erster Test auf kostenlosen Kursdaten

Eigenständige Forschung. Der laufende Bot verwendet nichts aus diesem Ordner.

**Frage:** Kann ein kleines Modell (Entscheidungsbäume) aus Kursen und Indikatoren abschätzen, welche
Aktien des S&P 500 in den nächsten 20 Handelstagen besser laufen als der Durchschnitt, und bleibt
davon nach Kosten etwas übrig?

## Prüfplan (festgelegt am 23.12.2026, vor dem ersten Blick auf echte Ergebnisse)

**Daten**
- Tageskurse von Yahoo ab 2003, bereinigt um Splits und Dividenden.
- Aktien: wer am jeweiligen Tag im S&P 500 war (Liste: github.com/fja05680/sp500, MIT-Lizenz).
  So kommen keine Aktien hinein, die erst später durch starke Kursgewinne in den Index gelangten.
- Schwäche: Yahoo fehlen viele Aktien, die es nicht mehr gibt. Der Lader zählt sie je Jahr. Wie stark das
  schönt, zeigt der Vergleich mit dem Fonds RSP (S&P 500 gleichgewichtet).
- Falsche Firmen (ergänzt am 23.12.2026 nach der Datenprüfung, vor dem ersten Training): Yahoo vergibt alte Kürzel neu. Wo die Kurse zu
  einer anderen Firma gehören oder kaputt sind, zählt die Aktie nicht mit (`FALSE_FIRMS` in `modell.py`; seit
  30.12.2026 auch WM, MNST, TT und T in ihren alten Indexjahren, alle Ergebnisse davor enthalten sie noch; in `../trader` waren das 0,14 % der Käufe, am Urteil änderte sich nichts). Ebenso fällt eine
  Indexzeit weg, wenn für mehr als 5 % ihrer Tage Kurse fehlen, denn dann begann dort meist eine andere Firma.
- Stichtag (ergänzt nach allen Rechnungen, frühere Ergebnisse sind damit nicht neu gerechnet): Die 5 % zählen nur noch bis zum jeweiligen Tag.
  Kurssprünge, Kurslücken und die Tage der Ranglisten verwenden nichts von später (`../trader/README.md`, Nachtrag 15).

**Modell**
- Ziel: Rang der Rendite von Tag t+1 bis t+21 unter allen Aktien desselben Tages.
- Eine Zeile je Aktie und Woche. Alle Kennzahlen stammen aus Kursen bis einschließlich Tag t.
- Feste Einstellungen, keine Suche nach besseren Werten (siehe `modell.py`, `PARAMETER`).
- Für jedes Testjahr von 2012 bis 2026 wird nur mit Daten trainiert, deren Ergebnis vor Jahresbeginn feststand.

**Depot**
- Die 20 bestplatzierten Aktien gleich gewichtet, alle 20 Handelstage neu, gekauft zum Schlusskurs des Folgetags.
- Vier zeitversetzte Depots, gemittelt, damit der Starttag keine Rolle spielt.
- Kosten je Kauf und je Verkauf: 0,17 % (0,10 % Spread und Slippage, 0,07 % Provision bei 500 $ je Order).

**Bestanden, wenn alle vier Punkte erfüllt sind**
1. Das Modelldepot schlägt den gleichgewichteten Durchschnitt derselben Aktien nach Kosten, auch bereinigt um
   höheres Marktrisiko (Alpha > 0, t-Wert ≥ 2).
2. Seine Sharpe Ratio nach Kosten ist höher als die von SPY und die einer einfachen Rangliste nach Kursanstieg (12 Monate
   ohne den letzten).
3. Der Vorsprung ist in beiden Hälften (2012 bis 2018, 2019 bis 2026) und in mindestens 60 % der Jahre positiv.
4. Bei doppelten Kosten bleibt das Alpha positiv.

**Zusatzfrage zum Bot:** Sind Käufe der Regel `trend_rsi(2, 10, 50, 200)` besser, wenn die Aktie im oberen Drittel der
Rangliste steht? Ja heißt: höhere Überrendite je Trade als beim Rest, t-Wert ≥ 2 (nach Monaten gebündelt).

**Gegenproben**
- Vermischte Ergebnisse im Training, fünf Läufe: Der Zusammenhang muss um null streuen und klar unter dem echten
  liegen, sonst sieht das Modell in die Zukunft.
- Fibonacci: Modell ohne Marken, mit echten Marken und mit gleich vielen erfundenen Marken.
- 500 zufällige Ranglisten als Maßstab dafür, was Glück leistet.

## Stops und Ordergrößen nach Schwankung: Prüfplan (festgelegt am 23.12.2026, vor dem ersten Ergebnis dazu)

Der Bot setzt bei jeder Aktie denselben Trailing-Stop von 8 %. `stops.py` prüft, ob die belegte Schwankungsformel das besser kann.

**Frage 1, Stop-Abstand:** fester Abstand von 8 % gegen ein festes Vielfaches der erwarteten Tagesschwankung.
- Das Vielfache wird einmal aus den Jahren vor 2012 bestimmt, sodass der mittlere Abstand dort ebenfalls 8 % beträgt. Es wird nichts gesucht.
- Trades: jede Indexaktie, alle 20 Handelstage gekauft und 60 Handelstage gehalten, außer der Stop löst vorher aus. Dazu die Käufe der Bot-Regel
  `trend_rsi(2, 10, 50, 200)` mit ihrem eigenen Verkaufssignal.
- Der Stop liegt unter dem höchsten Kurs seit dem Kauf, Stand Vortag. Löst er aus, gilt der Stop-Kurs, bei tieferer Eröffnung der Eröffnungskurs. Kosten wie oben.
- Bestanden, wenn bei den 60-Tage-Trades der Nettoertrag je Trade höher ist (t-Wert ≥ 2, beide Hälften positiv) und der Durchschnitt der schlechtesten 5 % der
  Trades um höchstens einen Prozentpunkt schlechter ist. Die Käufe der Bot-Regel und „ganz ohne Stop“ werden nur berichtet.

**Frage 2, Ordergröße:** alle Indexaktien mit gleichem Betrag gegen Beträge, die mit steigender erwarteter Schwankung sinken (Betrag geteilt durch Schwankung),
alle 20 Handelstage angepasst. Bestanden, wenn nach Kosten das Alpha gegen die gleichen Beträge > 0 ist (t-Wert ≥ 2, beide Hälften positiv) und der größte
Rückgang kleiner ausfällt.

## Quartalszahlen: Prüfplan (festgelegt am 23.12.2026, bevor eine Firmenzahl geladen war)

Kurse allein reichten nicht. Der zweite Versuch gibt dem Modell neue Information: die Zahlen aus den Quartals- und Jahresberichten.

**Daten**
- Sammeldateien der US-Börsenaufsicht SEC (`companyfacts.zip`, `submissions.zip`), Splits von Yahoo. `berichte_laden.py` bereitet sie auf.
- Jede Zahl gilt erst ab dem Handelstag nach ihrer Einreichung und so, wie sie damals gemeldet war. Spätere Korrekturen zählen erst ab ihrem Datum.
- Die Berichte liegen ab 2009 bis 2011 maschinenlesbar vor. Testjahre sind deshalb 2015 bis 2026, Hälften 2015 bis 2020 und 2021 bis 2026.

**Frage 1, Rangliste aus Firmenzahlen:** gleiches Verfahren, gleiche feste Einstellungen und gleiche Kosten wie oben, mit zwei Änderungen: Ziel und Haltedauer sind
60 statt 20 Handelstage (zwölf zeitversetzte Depots), und die Kennzahlen kommen aus den Berichten (Gewinn- und Umsatzüberraschung, Kursreaktion auf den letzten
Bericht, Bewertung, Ertragskraft, Wachstum, Verschuldung, Aktienrückkäufe). Dazu nur Kursanstieg über 12 Monate, Schwankung und Branche.
Bestanden, wenn die vier Punkte von oben erfüllt sind, mit einer höheren Hürde beim ersten.

**Frage 2, Termine:** Was kann der Berater über den nächsten Bericht sagen? Berichtstage sind 8-K-Meldungen mit Punkt 2.02 (Geschäftsergebnis).
- **Termin:** Vorjahrestermin plus 364 Tage trifft den nächsten Bericht in mindestens 80 % der Fälle auf fünf Handelstage genau.
- **Unruhe:** Rund um den Bericht (Schluss vom Vortag bis Schluss des Folgetags) ist die Bewegung mindestens 1,5-mal so groß wie an zwei gewöhnlichen Tagen.
- **Sprunggröße je Aktie:** Wer bei den letzten acht Berichten stärker sprang als üblich, springt auch beim nächsten stärker. Gemessen in üblichen Tagesschwankungen, als
  Rangkorrelation je Quartal.

**Höhere Hürde:** Das sind mit den vier früheren Versuchen acht geprüfte Aussagen. Bei so vielen Versuchen gilt ein t-Wert erst ab 2,7 als gesichert (Bonferroni, 5 %).
Das gilt für alle t-Werte in diesem Abschnitt.

**Datenquelle, geändert am 29.12.2026 vor dem ersten Lauf:** Die SEC gibt die Sammeldateien nur mit Kontaktangabe heraus. Stattdessen dienen frei
zugängliche Kopien derselben Daten (`berichte_kopie.py`). In 300 zufälligen Berichten stimmten Gewinn, Bilanzsumme und Meldetag mit einer zweiten
Kopie überein. Fragen, Verfahren und Hürden bleiben, drei Einzelheiten ändern sich:
- **Reaktion auf den letzten Bericht (Frage 1):** Die Liste der Berichtstage bittet darum, sie nicht zum Training zu verwenden. Sie dient nur Frage 2,
  dort wird nichts trainiert. Frage 1 erkennt den Tag am Handelsvolumen: der Tag mit dem ungewöhnlichsten Volumen zwischen einer Woche nach Quartalsende
  und dem Tag nach der Einreichung. Verwendet wird er erst nach diesem Tag. Trifft das in weniger als 70 % der Fälle den gemeldeten Berichtstag (auf
  einen Handelstag genau), zählt stattdessen der Tag der Einreichung.
- **Splits** kommen aus den Berichten selbst statt von Yahoo: Nach einem Split melden Firmen auch alte Aktienzahlen im neuen Maßstab.
- **Zuordnung:** Ein Kürzel gehört nur dann zu einer Firma, wenn sie in ihrer Indexzeit auch berichtet hat. Zweitaktien (GOOG, FOX, NWS) fehlen.
  Bei zehn Firmen, die nach einem Konzernumbau unter neuer Nummer berichten (Google, Disney, BlackRock und andere), kommen die Zahlen der alten Nummer
  dazu. Die Zahlen reichen bis zum 02.10.2026.

## Weitere Versuche

Jede weitere Variante, die nach dem ersten Ergebnis gerechnet wird, zählt als zusätzlicher Versuch und steht im Bericht.

## Berater: Prüfplan für die übrigen Aussagen (festgelegt am 23.12.2026, ebenfalls vor echten Ergebnissen)

Das mathematische System soll das Entscheidungsmodell beraten und nichts selbst entscheiden. `berater.py` rechnet einmal am
Tag für jede Aktie vier Aussagen aus und legt sie in `berater.json` ab. Dort schlägt das Entscheidungsmodell sie ohne Wartezeit
nach. Jede Aussage trägt das Feld `geprueft`. Es ist nur dann `true`, wenn sie diese Prüfung an ungesehenen Jahren besteht:

1. **Rangliste:** besteht den Prüfplan oben.
2. **Schwankung der nächsten 20 Handelstage** (für Stops und Ordergrößen): genauer als die Fortschreibung der letzten 20 Tage, in
   mindestens 80 % der Jahre und mit t-Wert ≥ 2.
3. **Ähnliche frühere Lagen:** Das mittlere Ergebnis der 200 ähnlichsten Fälle hängt mit dem späteren Ergebnis zusammen, t-Wert ≥ 2, beide
   Hälften positiv.
4. **Auffälliger Tag** (Bewegung ab dem 4-Fachen der üblichen Tagesschwankung bei mindestens 3-fachem Volumen): Die Schwankung ist in
   den Tagen danach mindestens 1,25-mal so hoch wie sonst, t-Wert ≥ 2. Ob der Kurs danach eher steigt oder fällt, wird nur berichtet.

Manipulation lässt sich aus Tageskursen nicht beweisen. Der Berater meldet nur Auffälligkeiten, die Erklärung (Nachricht,
Quartalszahlen) muss das Entscheidungsmodell suchen.

**Einstellungen je Aktie:** In `ORDNER/einstellungen.json` kann ein Sprachmodell festlegen, wonach „ähnlich“ beurteilt wird (Gewichte für
Trend, Rücksetzer, Schwankung, Volumen, Wellen, Branche, Markt), wie viele Fälle zählen, ob nur die eigene Vergangenheit der Aktie
zählt und ab wann ein Tag auffällt. Werte außerhalb der Grenzen werden abgelehnt. Ähnliche Lagen mit eigenen Einstellungen gelten als
nicht belegt, bis sie selbst geprüft sind.

## Ablauf

```bash
python3 -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python -m unittest test_rangliste      # Selbsttests mit künstlichen Kursen
venv/bin/python laden.py ORDNER                 # Kurse laden, nur lokal speichern
venv/bin/python modell.py ORDNER                # Training, Test, Bericht in ORDNER/bericht.md
venv/bin/python berater.py ORDNER pruefen       # Aussagen des Beraters prüfen, ORDNER/berater.md
venv/bin/python berater.py ORDNER               # Rat für alle Aktien, ORDNER/berater.json
venv/bin/python stops.py ORDNER                 # Stops und Ordergrößen prüfen, ORDNER/stops.md
venv/bin/python berichte_kopie.py ORDNER        # Firmenzahlen aufbereiten (ORDNER/sec-kopie), siehe Kopf der Datei
venv/bin/python quartal.py ORDNER               # Quartalszahlen prüfen, ORDNER/quartal.md
```

Kursdaten gehören Yahoo und den Börsen. Sie bleiben lokal und kommen nie ins Repo.
