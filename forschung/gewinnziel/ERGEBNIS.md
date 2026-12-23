# Ergebnis: Gewinnziel mindestens doppelt so groß wie der mögliche Verlust

Ein Lauf am 23.12.2026 mit der festgelegten Fassung 72231f3: 613 Aktien, 2006 bis 2026, Tageskerzen, nach Kosten. Selbsttest 9/9 bestanden.

## Regel als Bedingung vor dem Kauf (`chart_ab_2_zu_1`)

Unterschied der Depotrendite pro Jahr, bereinigt um das Marktrisiko. Belegt ist er ab t = 2.

| Einstieg | gegen `heute` | t | gegen alle Chart-Trades | t |
| --- | --- | --- | --- | --- |
| rsi_reversion(5,20,70) | +2,3 % | 0,94 | +5,7 % | 4,48 |
| trend_rsi(5,20,50,80) | +7,0 % | 3,57 | +4,5 % | 3,64 |
| trend_rsi(2,10,50,200) | +16,7 % | 7,47 | +6,7 % | 4,90 |
| sma_cross(20,50) | +0,4 % | 0,18 | +1,6 % | 1,07 |

Die Regel hilft bei zwei von vier Einstiegen und schadet bei keinem. Deshalb ist sie eingebaut.

## Was sie nicht leistet

- **Das Verhältnis allein bringt nichts Belegtes.** Stop 8 % und Ziel 16 % gegen das umgekehrte Verhältnis: t = 1,38, 0,90, -0,90, -1,73.
  Der Vorteil kommt aus der Auswahl der Trades und daraus, dass weniger gehandelt und länger gehalten wird.
- **Keine Variante schlägt einfaches Halten.** Alle Indexaktien gleich gewichtet halten: +11,8 % pro Jahr. Beste Varianten: 7 bis 8,7 %.
- **Je Trade liegt jede Variante hinter dem Markt**, zwischen -0,15 % und -0,53 %.
- Kauf am Boden des Trendkanals: Filter ab 2:1 nicht belegt (t = 0,25), gerechnet mit einem einfachen Kanal.
  Mit der neuen Kanalerkennung wird das nicht wiederholt: `forschung/timeframes` hat damit gemessen, dass der Boden auf Tageskerzen seit 2016
  nicht öfter hält als ein beliebiger Kurs derselben Aktie (58,4 % gegen 58,7 %). Stop, Ziel und Kosten machen daraus keinen Vorteil.
- Nur ein Trailing-Stop von 8 %, ohne Ziel: besser als `heute` bei drei Einstiegen (t = 2,26, 4,44, 8,31), beim vierten nicht belegt (1,57).

Alle Zahlen sind eher zu gut, weil Kurse ausgeschiedener Indexaktien fehlen.
