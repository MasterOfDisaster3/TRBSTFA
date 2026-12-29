# Führungskräfte kaufen Aktien der eigenen Firma, Schweden

Bei großen US-Firmen brachten solche Käufe nichts (`../firmendaten`, -2,6 % pro Jahr). Bei kleinen Firmen, über die kaum jemand berichtet, wüssten
Führungskräfte eher etwas, das der Kurs noch nicht zeigt. Schweden eignet sich dafür: viele kleine börsennotierte Firmen und ein offenes Register seit Juli
2016.

Quelle der Meldungen: Finansinspektionen, Insynsregistret, abgerufen am 29.12.2026 ([Bedingungen](https://www.fi.se/en/about-fi/about-fi.se/open-data/)).
Meldungen, Kurse und Namen liegen nur auf dem Rechner, nicht hier.

## Prüfplan (festgelegt am 29.12.2026, bevor eine Rendite nach solchen Käufen gerechnet war)

**Erwartung: eher nein.** Für Europa insgesamt fand eine [große
Auswertung](https://research-information.bris.ac.uk/en/publications/profitability-of-insider-trading-in-europe-a-performance-evaluati/) in den meisten Ländern
keinen verlässlichen Vorteil, in [Norwegen](https://www.hec.edu/sites/default/files/documents/FBR_2021_11_05.pdf) hatten öffentlich gemeldete Käufe der Spitze
keinen. Für Schweden finden [Abschlussarbeiten](https://lup.lub.lu.se/student-papers/record/9095485) einen, bei kleinen Firmen größer, aber gemessen über
wenige Tage rund um das Geschäft und ohne Kosten.

**Zwei Fälle**
- **Drei kaufen:** Mindestens drei verschiedene Führungskräfte kaufen binnen 30 Kalendertagen an einem Handelsplatz, jede für mindestens 50.000 Kronen.
- **Großer Kauf:** Eine Führungskraft kauft binnen 30 Tagen für mindestens 1 Million Kronen.

Käufe nahestehender Personen und eigener Gesellschaften zählen zur Führungskraft. Es zählen nur Erwerbe von Aktien an einem Handelsplatz, nicht aus
Aktienprogrammen, mit Preis und Menge über null. Der Fall gilt ab der Veröffentlichung der Meldung, die ihn vollständig macht, in ihrer ersten Fassung.

**Nicht gezählt werden**
- Fälle, in denen mindestens drei Personen am selben Tag zum selben Preis kauften (vermutlich eine Emission)
- Vorzugsaktien
- Fälle, in denen Führungskräfte derselben Firma laut den bis dahin veröffentlichten Meldungen in denselben 30 Tagen für mindestens ein Viertel der Kaufsumme
  verkauften

**Handel**
- Kauf zum Schlusskurs des ersten Handelstags nach dem Tag der Veröffentlichung, Verkauf nach 126 Handelstagen (rund ein halbes Jahr). Liegt eine Aktie wegen
  eines Falls derselben Art schon im Depot, zählt ein weiterer nicht. Verschwindet sie, wird zum letzten Kurs verkauft.
- Wird die Aktie am Tag des Kaufs nicht gehandelt, gilt der nächste Tag mit Handel, höchstens vier Tage später. Sonst kein Kauf.
- Größenklassen und Kosten je Order wie in `../nebenwerte`, nach dem Median des Tagesumsatzes der letzten 126 Handelstage: klein 50.000 bis 1 Mio. Euro (1,0
  %), mittel 1 bis 10 Mio. (0,4 %), groß darüber (0,2 %). Weniger gehandelte Aktien scheiden aus, ebenso solche, die an über 10 % der Tage nicht gehandelt
  wurden, und Firmen, die noch kein halbes Jahr (126 Handelstage) an der Börse sind. Auch die Berichtigung der Kurse kommt von dort.

**Vergleich:** Für jeden Fall alle schwedisch notierten Aktien, die am Tag des Kaufs in derselben Größenklasse lagen, solange sie nicht selbst in einem Fall
derselben Art stecken, über genau dieselben Tage und ohne Kosten. Gemessen wird je Woche der Durchschnitt aller laufenden Fälle gegen den Durchschnitt ihrer
Vergleiche, ab zehn laufenden Fällen und mit mindestens zehn Vergleichsaktien je Fall, daraus das Alpha pro Jahr (Newey-West, 8 Wochen).

**Vier Aussagen:** jeder der zwei Fälle, einmal über alle Größen und einmal nur bei kleinen Firmen. Die zwei Fälle überschneiden sich, sie sind also nicht
unabhängig.

| Urteil | nach Kosten |
| --- | --- |
| belegt | t ≥ 3,5, beide Zeiträume (bis 2021 und ab 2022) über null, Puffer für fehlende Firmen mindestens 30 % |
| reif für einen Versuch | t ≥ 2,0, beide Zeiträume über null, Puffer mindestens 15 % |
| nein | sonst |

**Puffer für fehlende Firmen:** Für etwa jeden sechsten Fall gibt es keine Kurse, an Wachstumsmärkten für mehr als jeden vierten, oft weil die Firma
verschwunden ist. Der Puffer sagt, um wie viel diese Fälle im halben Jahr im Schnitt schlechter als der Vergleich hätten laufen müssen, damit vom Vorteil
nichts bleibt. Bei den Aussagen zu kleinen Firmen gilt der Anteil an Wachstumsmärkten, wenn er höher ist (ergänzt am 29.12.2026 nach der Zählung und vor jeder
Rendite).

**Was der Test erkennen kann:** Bei rund 70 laufenden Fällen schwankt der Abstand zum Vergleich um etwa 7 % pro Jahr. In zehn Jahren fällt ein Vorteil erst ab
etwa 4,5 % pro Jahr nach Kosten auf (t 2,0), bei kleinen Firmen also ab etwa 8,5 % vor Kosten. Kleinere Vorteile blieben unentdeckt.

**Nur gezeigt, ohne Urteil**
- vor Kosten, und Verlauf vor Kosten nach 1, 3, 6 und 12 Monaten
- Vergleich nur mit Aktien, die im halben Jahr davor ähnlich gelaufen waren (oberes, mittleres, unteres Drittel der Klasse). Führungskräfte kaufen gern nach
  Kursstürzen
- Kauf eine Woche später
- Depot aus höchstens 20 Fällen, wer zuerst kommt
- ohne Käufe von Februar bis April 2020, dem stärksten Monat und seinen Nachbarn
- Wachstumsmärkte (First North, Spotlight, NGM und ähnliche) und Hauptmarkt getrennt

Gerechnet wird einmal. Danach rechnet ein zweites, unabhängig geschriebenes Programm nach. Jede spätere Variante zählt als weiterer Versuch.

```bash
python insider.py ORDNER abdeckung      # zählt nur, zeigt keine Rendite
python insider.py ORDNER                # ORDNER/insider.md
```

`ORDNER/insider-se/faelle.csv` enthält eine Zeile je Firma, Art und Tag, an dem ein neuer Kauf veröffentlicht wurde und die Bedingung erfüllt ist: `firma`
(laufende Nummer), `kuerzel` (leer, wenn unbekannt), `art` (`drei` oder `gross`), `tag`, `markt` (`wachstum` oder `haupt`) und mit 0 oder 1 `gleichpreis`,
`vorzug`, `verkauf`, jeweils nach dem, was an diesem Tag veröffentlicht war. Wann wirklich gekauft wird, entscheidet das Programm.
