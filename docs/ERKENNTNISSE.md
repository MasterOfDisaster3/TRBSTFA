# Erkenntnisse aus Backtests

## Länder, kleine Firmen, Leerverkäufer und Firmentermine (29. bis 31.12.2026, netto)

**Auch hier ist keine Kaufregel belegt.** Pläne standen vorher fest, jedes Programm lief je Frage einmal und wurde mit einem zweiten nachgerechnet.

| Idee | Ergebnis | Einzelheiten |
| --- | --- | --- |
| 153 veröffentlichte Signale in 14 Ländern, nur Kaufseite | im Schnitt vor Kosten rund +1 % pro Jahr, danach nichts | [landkarte](../forschung/landkarte/ERGEBNIS.md) |
| Stark gestiegene kleine Firmen in Europa | +3,1 % pro Jahr (t 2,44) mit rund 270 Aktien, -4,1 % mit den 20 stärksten | [nebenwerte](../forschung/nebenwerte/ERGEBNIS.md) |
| Dieselbe Regel in Australien und Kanada, höchstens hundert Aktien | +0,6 % pro Jahr (t 0,20), lohnt sich bei keiner Depotgröße | [uebersee](../forschung/uebersee/ERGEBNIS.md) |
| Aktien mit Leerverkäufern meiden (Frankreich, Schweden, Niederlande) | sie liefen 3,8 % pro Jahr schlechter, t -2,51, nicht belegt | [leerverkaeufer](../forschung/leerverkaeufer/ERGEBNIS.md) |
| Führungskräften in Schweden nachkaufen | -2,1 bis +1,0 % pro Jahr, vom Zufall nicht zu trennen | [insider](../forschung/insider/ERGEBNIS.md) |
| Einen Monat vor der Dividende kaufen (USA, Europa) | Kurs steigt 0,1 bis 0,2 % mehr, der Handel kostet 0,3 bis 1 % | [dividenden](../forschung/dividenden/ERGEBNIS.md) |

1. **Das Muster bei kleinen Firmen ist das bisher beste:** Vor Kosten hielt es auch in Europa vor 2006 und in Asien-Pazifik. Mit einzelnen
   Aktien in Australien und Kanada blieb davon nach Kosten nichts Nachweisbares übrig. In Europa lässt es sich nur breit gestreut handeln. Bei hundert Aktien
   kosten allein die Mindestgebühren rund 4 Punkte pro Jahr mit 10.000 Euro und 1,4 Punkte mit 25.000 Euro.
2. **Viele bekannte Vorteile gibt es wirklich, sie sind nur kleiner als die Handelskosten.** Regeln, die jeden Monat umschichten, haben es deshalb schwer.
3. **Yahoo-Kurse haben Fehler, die wie Gewinne oder Stürze aussehen:** Londoner Dividenden sind hundertmal zu klein, Kapitalerhöhungen werden seit 2024 einige
   Tage zu früh umgerechnet, von verschwundenen Firmen fehlen fast alle Kurse. Berichtigungen stehen in `forschung/nebenwerte/nebenwerte.py`.

## Vorteile aus Firmendaten, Fondstrends und eigenem Modell (23. bis 29.12.2026, große US-Aktien, Tageskurse, netto)

**Keine Kaufregel ist belegt.** Jeder Plan stand vor seinem Ergebnis fest, jedes Programm lief genau einmal. Verglichen wird mit dem Durchschnitt derselben Aktien.

| Idee | Ergebnis | Einzelheiten |
| --- | --- | --- |
| Rangliste aus 43 Kennzahlen des Kurses (Modell) | -5,8 % pro Jahr | [rangliste](../forschung/rangliste/ERGEBNIS.md) |
| Rangliste aus Quartalszahlen (Modell) | -1,3 % pro Jahr, t = -0,37 | ebenso |
| Fünf Körbe: Ertragskraft, Auszahlung, ruhige Zahler, Gewinndynamik, alles zusammen | höchstens +2,2 % pro Jahr, t = 1,74, seit 2019 noch +0,6 % | [firmendaten](../forschung/firmendaten/ERGEBNIS.md) |
| Käufe von Vorständen nachmachen | -2,6 % pro Jahr | ebenso |
| Elf Arten von Pflichtmeldungen (8-K) | keine auffällig | ebenso |
| Kauf 1 bis 5 Tage vor dem Quartalsbericht | beim S&P 500 +0,48 % je Trade, an 648 anderen Aktien nichts davon übrig | ebenso |
| Kauf nach starken Quartalszahlen | -1,8 % pro Jahr | ebenso |
| Kaum geänderter Text in Jahres- und Quartalsberichten | -0,1 % pro Jahr | ebenso |
| Trendregeln für Fonds (Anlageklassen, Länder, Branchen) | größter Rückgang nur ein Drittel bis die Hälfte, aber weniger Rendite | [fondstrend](../forschung/fondstrend/ERGEBNIS.md) |
| Investierten Anteil nach Schwankung oder Trend des Markts steuern | Trend hilft in 10 von 20 Ländern und schadet seit 2012, Schwankung bringt seit 2012 nichts | [marktanteil](../forschung/marktanteil/ERGEBNIS.md) |
| 14 Regeln bekannter Trader (Turtles, O'Neil, Minervini, Weinstein, Clenow und andere) | bester +2,5 % pro Jahr, t = 0,94, seit Mitte 2014 -0,6 %. Kurze Haltedauer verliert belegt | [trader](../forschung/trader/ERGEBNIS.md) |
| 8 kurzfristige Regeln für Indexfonds (Connors, Williams) | höchstens +0,7 % pro Jahr, t = 0,49 | ebenso |
| Nachkaufen, was Buffett, Ackman, Einhorn und andere melden | die zehn größten Positionen -3,1 % pro Jahr, t = -1,42 | ebenso |
| Den zuletzt besten von 3.497 US-Verwaltern folgen, dazu Aktien mit größter Überzeugung oder den meisten neuen Haltern | -1,6 % bis -3,3 % pro Jahr gegen den S&P 500. Wer vorn lag, blieb es nicht | ebenso |
| 13 bekannte Fondsdepots (All Weather, Permanent Portfolio, Faber, Antonacci, Keller, 3-fach gehebelt), erst ab ihrem Erscheinen | zusammen -0,6 % pro Jahr, t = -0,34. Einziger Kandidat Permanent Portfolio, 1988 bis 2004 nicht bestätigt | ebenso |
| 7 bekannte Kalenderregeln (Sell in May, Monatswechsel, Januar-Barometer und andere), erst ab ihrem Erscheinen | nur die Weihnachtsrallye hält: Japan, Asien-Pazifik und Europa zusammen +1,2 % pro Jahr, t = 3,02 in Euro. Bei US-Aktien seit 1999 nichts, t = 0,10 | ebenso |
| 3 bekannte Daytrading-Strategien (Beat the Market, Ausbruch der ersten fünf Minuten, VWAP von Zarattini und Aziz), nur mit Kursen nach ihren Studien | bei 0,02 % je Order -7,0 %, -5,1 % und -77,1 % pro Jahr. Fast ohne Kosten leicht im Plus, keine belegt | ebenso |
| 9 bekannte Marktsignale (Coppock, Zweig, O'Neil, Zinskurve, Notenbank, Shiller-KGV, Sahm-Regel und andere), erst ab ihrem Erscheinen | zusammen -0,1 % pro Jahr, t = -0,16. Am besten Coppock mit +2,2 %, t = 1,99, seit 2010 -0,4 %. Weniger Rückgang nur gegen weniger Rendite | ebenso |
| Den Fonds des „Fondsmanagers des Jahres“ kaufen (Morningstar, 47 Jahrgänge seit 1987) und 53 weitere Fonds (Optionsprämien, geringe Schwankung, Dividenden, Übernahmen, KI wählt aus und andere) | in den USA vor dem Preis +7,2 % pro Jahr, danach -0,7 %. 3 von 53 Fonds vor dem S&P 500, keine der neun Gruppen mit Vorteil | ebenso |
| Geldregeln berühmter Trader (Stop nachziehen, verbilligen, Gewinner aufstocken, 8/20 von O'Neil) | keine belegt besser als Halten, eng nachgezogener Stop -4,2 % pro Jahr (t -6,0), vor allem Kosten | ebenso |
| „Sell in May“ und Monatswechsel in Europa, Japan und Asien-Pazifik, ab ihrem Erscheinen | Sell in May +1,4 % in Euro (t 0,88), offen. Monatswechsel -0,7 % (t -0,45), verschwunden | ebenso |
| Boden und Bruch von Trendkanälen, Käufe auf 5 Minuten bis 1 Stunde | nicht besser als zufällige Tage, verliert nach Kosten | [timeframes](../forschung/timeframes/ERGEBNIS.md) |

Die Zeilen mit [trader](../forschung/trader/ERGEBNIS.md) und „ebenso“ darunter heißen: In den untersuchten US-Tests kein belastbarer Vorteil für den Bot. Ihre Zahlen sind
vor der Korrektur auf Wissen des Stichtags gerechnet und nicht neu gerechnet.

Belegt sind nur Aussagen über Unruhe, nicht über die Richtung:

1. **Die Schwankung der nächsten 20 Handelstage** lässt sich mit einer Formel aus sechs Zahlen besser schätzen als durch Fortschreiben (`advisor.py`).
2. **Der nächste Berichtstag** ist der vom Vorjahr plus 364 Tage, in 84 % der Fälle auf fünf Handelstage genau. Rund um den Bericht bewegt sich der Kurs 3,2-mal
   so stark wie sonst.
3. **Kurz vor dem Bericht ist der Verlust am Stop größer:** im Schnitt 14 % mehr als geplant, sonst 7 %. Eine Kaufsperre ist trotzdem nicht nötig.

Für neue Versuche heißt das: Ein auffälliges Ergebnis zählt erst, wenn es sich an anderen Aktien wiederholt. Und der Maßstab muss dieselben Aktien enthalten wie die Regel.

## Bekannte Kursmuster (2026-12-29, 35 Aktien, 2017 bis 2023)

Einzelheiten: [forschung/rundschau/ERGEBNIS.md](../forschung/rundschau/ERGEBNIS.md)

1. **Keines von 26 bekannten Mustern bringt mit Stop, Ziel und Kosten einen belegten Vorsprung,** auch nicht mit weiteren Stops.
2. **Die einzige Spur hielt nicht.** Nach über 5 % Minus in drei Tagen schienen sich Aktien fünf Tage lang stärker zu erholen als sonst. Auf 585
   anderen Aktien (2003 bis 2023) lag der Kauf nach Kosten 0,21 % je Trade hinter dem Markt: [forschung/ruecksetzer](../forschung/ruecksetzer/ERGEBNIS.md).
   Auch 20 oder 60 Tage zu halten hilft nicht belegbar (301 weitere Aktien): [forschung/haltedauer](../forschung/haltedauer/ERGEBNIS.md).
   Hoher Umsatz beim Ausverkauf, die stärkste Spur der KI, macht es nicht belegbar besser: [forschung/umsatz](../forschung/umsatz/ERGEBNIS.md).
   Auch ein Verlust am Freitag erholt sich nicht belegbar besser als an anderen Tagen: [forschung/freitag](../forschung/freitag/ERGEBNIS.md).
   → Folge: Der Denker misst seine Ideen jetzt am Markt in denselben Tagen. Vorher hielt er Erholungen des ganzen Markts für ein Muster. Außerdem
   rechnet er jede Idee sofort auf 200 anderen Aktien nach ([forschung/gegenprobe](../forschung/gegenprobe/README.md)).

## Jahreswechsel (2026-12-29, 1927 bis 2026)

Einzelheiten: [forschung/jahreswechsel/ERGEBNIS.md](../forschung/jahreswechsel/ERGEBNIS.md)

1. **Stark gefallene große US-Aktien erholen sich in den ersten Tagen um Neujahr,** nach fünf Tagen rund 1 % mehr als an anderen Monatsenden. Belegt auf 76
   anderen Jahren und 301 anderen Aktien, der Grund sind vermutlich Steuerverkäufe im Dezember.
2. **Eine Handelsregel wird daraus nicht.** In den drei Jahreswechseln ab 2023/24 lag sie mit 20 Tagen Haltedauer 0,76 % hinter dem Markt.
   → Folge: Der Bot kauft nicht danach. Ob die Erholung 2026/27 wieder kommt, zeigen die Daten im Frühjahr 2027.

## Lernt das Labor? (2026-12-29, 613 Aktien, 2003 bis 2026, 669.416 Trades)

Einzelheiten: [forschung/lernen/ERGEBNIS.md](../forschung/lernen/ERGEBNIS.md)

1. **Keine Regel, nach der man Strategien aussucht, war im Folgejahr besser als der Markt.** Auch das bisherige Labor nicht (-0,45 % je Trade).
2. **Die besten und die schlechtesten Strategien der Vergangenheit schnitten danach gleich ab.**
3. **140 von 228 Kombinationen aus Strategie und Marktlage waren nachweislich schlechter als der Markt, keine war nachweislich besser.**
   → Folge im Bot: Die schlechteren sind aussortiert, alle anderen gelten als unbewiesen und werden ab dem Start gegen den Markt beobachtet
   (`lernen.py`). Das ersetzt die Punkte 1 und 3 der Studie vom 20.12.: Auch der RSI-Rücksetzer schlägt den Markt nicht.

## Studie 2026-12-20 (33 Aktien und ETFs, 63 Kandidaten, Tageskerzen, ca. 5 Jahre)

Bericht: Branch `paper-state`, Datei `study_report.md`.

1. **Overfitting ist das Hauptproblem.** Nur 23–28 % der Trainingssieger bestanden den
   ungesehenen Testzeitraum. Die Rangkorrelation zwischen Training und Test lag je Marktlage
   zwischen -0,12 und +0,09, also nahe Zufall.
   → Folge im Labor: Kandidaten werden nach ihrem Abschneiden über alle Aktien zusammen
   gereiht, nicht nach dem Einzelsieger einer Aktie.
2. **Kaufen-und-Halten ist schwer zu schlagen.** Ohne Marktlagen-Filter lag jede Familie im
   Median unter Kaufen-und-Halten (RSI-Rücksetzer -2,2, SMA-Trend -4,2, Ausbruch -6,0 Prozentpunkte).
3. **Rücksetzer kaufen (kurzer RSI, 2–5 Tage) ist am robustesten**, vor allem aufwärts und
   seitwärts. Mit 200-Tage-Trendfilter gehören diese Varianten zu den stabilsten Parameter-Sätzen.
4. **Ausbruchsstrategien waren in allen Marktlagen am schwächsten**, Trendfolge per SMA war
   seitwärts klar negativ.
   → Folge im Labor: Ausbruch überall und SMA-Trend seitwärts ausgeschlossen.
5. **Kosten sind bei Tagesstrategien nicht das Problem**: im Median 0,26 Prozentpunkte Rendite
   im Testzeitraum. Der fehlende Vorsprung ist es.

Offene Ideen: Walk-Forward mit mehreren Testfenstern, Kombination mehrerer Strategien je
Marktlage, News und KI-Gehirn als zusätzlicher Filter, Intraday-Daten.

## Timeframe-Studie (2026-12-20, 10 US-Werte)

**A. Zeitraster der Strategie** (alle Kandidaten, 70/30 Training/Test, netto):

| Zeitraster | bestanden | Median Test netto | Ø Kosten im Test |
| --- | --- | --- | --- |
| Tag | 26 % | +1,91 % | 1,97 % |
| Stunde | 15 % | −4,37 % | 6,12 % |
| 15 Minuten | 24 % | −1,33 % | 1,61 % |
| 5 Minuten | 16 % | −3,37 % | 5,39 % |

Strategien auf Intraday-Kerzen verlieren nach Gebühren meist. Die Strategien bleiben deshalb auf Tageskerzen.

**B. Prüfintervall** (Tagesstrategien des Repertoires, letzte ca. 60 Tage, 9 Werte):

| Entscheidung | Ø netto | Ø Trades je Aktie | Ø Kosten |
| --- | --- | --- | --- |
| einmal täglich | +0,38 % | 4,0 | 38 $ |
| stündlich | +3,09 % | 6,1 | 61 $ |
| alle 15 Minuten | +1,91 % | 11,2 | 110 $ |
| alle 5 Minuten | +0,92 % | 16,6 | 161 $ |

Stündliches Nachprüfen der Tagesstrategie mit dem aktuellen Kurs war am besten. Häufiger erzeugt mehr Hin und Her, und die Gebühren fressen den Vorteil. Die Stichprobe ist klein (60 Tage). Stop-Loss, Trailing-Stop und Kursziel sind deshalb stehende Orders und werden alle 5 Minuten gegen Hoch und Tief der Minutenkerzen geprüft.

## Setzt sich fort, was vorn liegt? (2026-12-29, 554 Aktien, 2003 bis 2023)

Nein. 726 Regeln, 300 davon frei gewürfelt, die Hälfte geschärfte Fassungen anderer, 3,9 Mio. Trades: Die vorderen der letzten fünf Jahre waren im Folgejahr nicht
besser als die hinteren (-0,01 % je Trade), geschärfte Fassungen der vorderen nicht besser als andere (-0,10 %), behaltene nicht besser als
verworfene. Im Schnitt fehlen gegen den Markt 0,38 % je Trade, ungefähr die Kosten. Einzelheiten: `forschung/testbetrieb/ERGEBNIS.md`.

Nebenbei zeigte sich: Die Grundregel 2:1 erlaubt bei einer Aktie nur an rund jedem fünften Tag einen Kauf (35 Aktien, gut vier Jahre), meist weil das
nächste Zwischenhoch zu nah liegt.
