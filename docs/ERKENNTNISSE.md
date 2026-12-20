# Erkenntnisse aus Backtests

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
