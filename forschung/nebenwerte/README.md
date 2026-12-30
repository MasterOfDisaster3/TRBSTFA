# Kleine europäische Firmen: Lohnt es sich, die stärksten zu kaufen?

Festgelegt am 29.12.2026, bevor ein Kurs dafür geladen war. Getrennt vom Bot.

Anlass ist ein Fund der [Landkarte](../landkarte/ERGEBNIS.md): Unter den kleinsten Firmen Europas liefen die 20 % mit dem stärksten Kursanstieg der letzten
zwölf Monate von 2006 bis 2026 deutlich besser als ihre Gruppe, vor Kosten rund 8 % pro Jahr. Für Deutschland kommt eine [Studie bis
2014](https://ideas.repec.org/a/kap/fmktpm/v31y2017i2d10.1007_s11408-017-0288-x.html) zum selben Schluss, auch nur mit Käufen und nach Kosten. In den USA gibt
es das Muster bei kleinen Firmen seit 2006 nicht. Große Fonds können so kleine Firmen kaum handeln. Das könnte erklären, warum der Vorsprung noch da ist, und
ein kleines Depot hätte hier einen echten Vorteil.

Fertige Indizes aus der Forschung sind aber keine Trades. Dieser Test rechnet mit einzelnen Aktien, Kosten und einem Kauf erst am Tag danach.

## Teil A: Gibt es das Muster auch anderswo und früher?

Daten: Kenneth French, 25 Gruppen nach Größe und Kursanstieg, Kauf der stärksten 20 % gegen den Durchschnitt gleich großer Firmen, vor Kosten. Drei
Ausschnitte, die noch niemand hier angesehen hat, je für die kleinsten und die kleinen Firmen, zusammen sechs Aussagen:

1. Europa von 1991 bis 2005
2. Japan von 1991 bis heute
3. Asien-Pazifik ohne Japan von 1991 bis heute

Dazu gezeigt: wie groß diese Firmen in Europa sind und welche Kosten je Order den Vorsprung aufzehren.

## Teil B: Einzelne Aktien

- **Aktien:** Heimatbörsen in Deutschland, Österreich, der Schweiz, Schweden, Norwegen, Dänemark, Finnland, Großbritannien, Frankreich, den Niederlanden,
  Belgien, Italien, Spanien, Portugal und Irland. Liste: [FinanceDatabase](https://github.com/JerBouma/FinanceDatabase) (MIT), nur Firmen mit Sitz im Land der
  Börse, je Firma eine Aktie, ohne Fonds, Vorzugsaktien und in London ohne die ganze Branche Kapitalmärkte (fast nur Fonds). Kurse von Yahoo, alles in Euro.
- **Größe:** nach dem üblichen Tagesumsatz der letzten sechs Monate (Median). *Klein* 50.000 bis 1 Million Euro, *mittel* bis 10 Millionen, *groß* darüber.
  Das ist zu jedem Zeitpunkt bekannt und sagt zugleich, was handelbar ist.
- **Zulässig:** an mindestens 90 % der Tage gehandelt, zwölf Monate Vorgeschichte. Ein Mindestkurs war geplant und fiel vor dem Laden weg: Yahoo rechnet alte
  Kurse nach Zusammenlegungen und Kapitalerhöhungen um, ein Filter darauf wüsste, wer später in Not kam.
- **Regel:** Am Monatsende nach dem Kursanstieg der letzten zwölf Monate ohne den jüngsten Monat ordnen. Kaufen, was unter den besten 20 % seiner Größe liegt.
  Halten, bis es nicht mehr zur besseren Hälfte gehört. Bestehendes wird nicht umgeschichtet, nur eine Position über dem Dreifachen des Durchschnitts wird
  gekürzt.
- **Ausführung:** Schlusskurs des ersten Handelstags im neuen Monat. Wer in den ersten sieben Tagen nicht gehandelt wird, kann nicht gekauft werden.
- **Kosten je Order:** klein 1,0 %, mittel 0,4 %, groß 0,2 %, beim Kauf zusätzlich Steuer in Großbritannien (0,5 %) und Irland (1 %, ergänzt am 29.12.2026 vor
  der ersten Rendite). Zum Einordnen: Die französische Aufsicht nennt für kleine Firmen eine Spanne von [rund 0,8
  %](https://www.amf-france.org/sites/institutionnel/files/contenu_simple/lettre_ou_cahier/risques_tendances/MiFID%20II%20Impact%20of%20the%20new%20tick%20size%20regime%20after%20several%20months%20of%20implementation.pdf)
  zwischen Kauf- und Verkaufskurs, also 0,4 % je Order, dazu kommen Gebühren. Die Spanne wird außerdem aus Hoch, Tief und Schluss geschätzt (Abdi und Ranaldo)
  und gezeigt.
- **Vergleich:** alle zulässigen Aktien derselben Größe, genauso gekauft und gehalten, ohne Kosten. Dazu als einfache Alternative ein Fonds auf die 600
  größten Firmen Europas.
- **Zeitraum:** Januar 2006 bis November 2026, Hälften bis 2015 und ab 2016.

**Abschlag für fehlende Pleiten** (ergänzt am 29.12., bevor Kurse geladen waren): Yahoo hat von verschwundenen Firmen fast keine Kurse mehr, in einer
Stichprobe von 21 nur eine. Um wie viel das den Vorsprung schönt, zeigt ein Vergleich mit French, wo alle Pleiten mitzählen: Dieselbe strenge Regel (jeden
Monat die stärksten 20 %, vor Kosten) wird hier und dort über dieselben Monate gerechnet. Ist sie hier besser, wird der Unterschied von jedem Ergebnis
abgezogen.

**Drei Aussagen,** eine je Größe. Die kleinen Firmen entscheiden.

Nur gezeigt: vier Ländergruppen einzeln (deutschsprachig, Norden, Großbritannien und Irland, Süden und Westen), ein Depot aus nur 20 Aktien, Kauf erst eine
Woche später, und ein Abschlag von 30 % auf jede Aktie, die von der Börse verschwindet.

## Wann es zählt

- **Belegt** wird hier nichts, dafür fehlen zu viele Pleiten. Ab t = 3,5 (rund 200 Aussagen samt allen bisherigen) heißt es *auffällig*.
- **Reif für einen Versuch im Paper-Trading:** kleine Firmen mit t ab 2,0 nach Kosten, beide Hälften, die Zeit ab 2019 und mindestens drei von vier
  Ländergruppen im Plus, und das Depot aus 20 Aktien vor dem Vergleich.
- Alles andere: verworfen.

## Bekannte Schwächen

- Teil B ist **keine unabhängige Bestätigung.** Er nutzt dieselben Jahre und zum Teil dieselben Firmen wie der Fund. Er prüft, ob davon beim Handeln etwas
  übrig bleibt. Unabhängig ist nur Teil A.
- **Pleiten fehlen.** Yahoo führt fast nur Firmen, die es noch gibt. Die Aktienliste kennt 1.855 verschwundene, aber vor etwa 2019 kaum eine (Carillion,
  Praktiker oder Imtech fehlen ganz). Sie fehlen in der Regel und im Vergleich. Trotzdem gilt die Zeit bis 2018 als unsicher, deshalb muss auch die Zeit ab
  2019 für sich im Plus liegen.
- Kurse kleiner Firmen enthalten Fehler. Sprünge über 150 % oder unter -75 %, die binnen fünf Tagen zurückgehen, werden entfernt. Ein bleibender Tagessprung
  über 300 % oder unter -95 % ist fast immer eine vergessene Umrechnung und zählt als Rendite null. Nach Abspaltungen verrechnet Yahoo alte Dividenden falsch
  und erfindet Gewinne. Fällt der Kurs bei einer Ausschüttung über 8 % nicht einmal halb so stark wie nötig, zählt nur die Bewegung des Kurses. Seit 2024
  rechnet Yahoo Kapitalerhöhungen einige Tage zu früh ein und erfindet einen Sturz. Der Wechsel von echten zu krummen Kursen verrät den Tag, er zählt null.
  Nach oben bleibt ein Sprung stehen, wenn an dem Tag mindestens zehnmal so viel gehandelt wurde wie sonst (ergänzt am 29.12.2026 vor der ersten Rendite, weil
  bei US-Firmen auch echte Kurssprünge verschwunden waren). Direkt nach einem überbrückten Sturz gilt das zehn Tage lang nicht.
- Bei Londoner Aktien verrechnet Yahoo die Dividende hundertmal zu klein (Pfund statt Pence). Reihen in Pence, deren mittlere Ausschüttung unter 0,3 % liegt,
  werden neu verrechnet (gefunden am 30.12.2026 bei der Zählung, vor der ersten Rendite).
- Von 1.725 verschwundenen Firmen der Liste haben 1.666 keine Kurse. Der Abschlag von 30 % greift deshalb fast nie, es bleibt der Vergleich mit French. Dazu
  gezeigt wird ein Lauf, in dem kein Monatsgewinn über 100 % zählt, weil Datenfehler vor allem dort stecken. Alles wird gezählt. Kleine falsche Ausschüttungen
  bleiben und schönen die Renditen aller Aktien um geschätzt 0,2 % pro Jahr.
