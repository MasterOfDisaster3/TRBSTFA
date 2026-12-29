# Erkenntnisse aus Backtests

## Bekannte Kursmuster (2026-12-29, 35 Aktien, 2017 bis 2023)

Einzelheiten: [forschung/rundschau/ERGEBNIS.md](../forschung/rundschau/ERGEBNIS.md)

1. **Keines von 26 bekannten Mustern bringt mit Stop, Ziel und Kosten einen belegten Vorsprung,** auch nicht mit weiteren Stops.
2. **Die einzige Spur hielt nicht.** Nach über 5 % Minus in drei Tagen schienen sich Aktien fünf Tage lang stärker zu erholen als sonst. Auf 585
   anderen Aktien (2003 bis 2023) lag der Kauf nach Kosten 0,21 % je Trade hinter dem Markt: [forschung/ruecksetzer](../forschung/ruecksetzer/ERGEBNIS.md).
   Auch 20 oder 60 Tage zu halten hilft nicht belegbar (301 weitere Aktien): [forschung/haltedauer](../forschung/haltedauer/ERGEBNIS.md).
   → Folge: Der Denker misst seine Ideen jetzt am Markt in denselben Tagen. Vorher hielt er Erholungen des ganzen Markts für ein Muster. Außerdem
   rechnet er jede Idee sofort auf 200 anderen Aktien nach ([forschung/gegenprobe](../forschung/gegenprobe/README.md)).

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
