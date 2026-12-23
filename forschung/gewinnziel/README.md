# Gewinnziel mindestens doppelt so hoch wie der mögliche Verlust

Eigenständige Forschung, der laufende Bot verwendet nichts aus diesem Ordner.

**Anlass:** Der Bot kaufte Apple zu 337,93 $ und verkaufte zwei Handelstage später zu 341,84 $. Der mögliche Verlust bis zum Stop war
27,19 $ je Aktie, der Gewinn 3,91 $. Die Regel: Das Gewinnziel muss mindestens das Doppelte des möglichen Verlusts sein.

## Prüfplan (festgelegt am 23.12.2026, vor dem ersten Ergebnis)

**Daten:** Tageskurse der S&P-500-Mitglieder von `forschung/rangliste/laden.py`, um Splits und Dividenden bereinigt. Gekauft wird
nur, wer an dem Tag im Index war. Zeitraum 2006 bis 2026.

**Einstiege** (nicht gesucht, sondern aus dem Repertoire des Bots genommen): `rsi_reversion(5, 20, 70)`, `trend_rsi(5, 20, 50, 80)`,
`trend_rsi(2, 10, 50, 200)`, `sma_cross(20, 50)`. Dazu der Vorschlag „Boden des Trendkanals“: steigende Regressionsgerade über 60 Tage,
Kurs an einem der letzten drei Tage im untersten Fünftel des Kanals (zwei Standardabweichungen), heute wieder gestiegen.
Gekauft wird zum Schlusskurs des Folgetags.

**Ausstiege**
- `heute`: Verkaufssignal der Strategie, Trailing-Stop 8 %, Gewinnziel 30 %. So handelt der Bot jetzt.
- `ziel_8_16`: Stop 8 %, Ziel 16 %, kein Verkaufssignal. Das ist die Regel 2:1.
- `ziel_4_8`: Stop 4 %, Ziel 8 %, kein Verkaufssignal.
- `laufen`: nur Trailing-Stop 8 %, kein Ziel und kein Verkaufssignal. Gewinne laufen lassen.
- `gegenprobe_16_8`: Stop 16 %, Ziel 8 %, also das umgekehrte Verhältnis 1:2.
- `chart_alle`: Stop unter dem Tief der letzten zehn Tage, Ziel am nächsten Zwischenhoch über dem Kaufkurs, kein Verkaufssignal.
  Gibt es keines, gilt das Doppelte des Risikos als Ziel. `chart_ab_2_zu_1`: nur Käufe, bei denen das ein Verhältnis ab 2:1 ergibt.
  So würde die Regel als Bedingung vor dem Kauf wirken.
- Trendkanal: Stop knapp unter dem Kanal, Ziel oberer Kanalrand; einmal alle Käufe, einmal nur mit Verhältnis ab 2:1 beim Kauf.

Höchstens 250 Handelstage. Stops und Ziele gelten innerhalb des Tages. Werden am selben Tag beide berührt, zählt der Stop. Eröffnet
der Kurs unter dem Stop, gilt der Eröffnungskurs. Kosten 0,17 % je Kauf und je Verkauf.

**Maßstab:** Depot mit zehn gleich großen Plätzen; gibt es mehr Signale als Plätze, entscheidet das Los (20 Ziehungen, gemittelt).

**Urteil über die Regel**, für jeden Einstieg gegen `heute`, für `ziel_8_16` und `chart_ab_2_zu_1`: Unterschied der täglichen Depotrendite, bereinigt um das Marktrisiko.
- Sie hilft bei t ≥ 2 und Vorsprung in beiden Hälften (bis 2015, ab 2016).
- Sie schadet bei t ≤ -2.
- Sonst ist kein Unterschied belegt.

**Gegenprobe:** Der Selbsttest auf Zufallskursen zeigte vor dem Lauf auf echten Kursen, dass jede Variante mit weniger Trades schon
wegen der gesparten Kosten besser aussieht. Ob das Verhältnis selbst etwas bringt, zeigt deshalb nur der Vergleich mit
`gegenprobe_16_8`: gleich lange Haltedauer und gleich viele Trades auf Zufallskursen, nur das Verhältnis ist umgedreht.

Schadet sie bei mindestens zwei der vier Einstiege, erfährt der Anwender das vor dem Einbau. Beim Trendkanal wird genauso verglichen: Käufe
ab 2:1 gegen alle Käufe.

## Ablauf

```bash
python test_gewinnziel.py             # Selbsttest mit künstlichen Kursen
python gewinnziel.py ORDNER           # ORDNER mit kurse/ und mitglieder.json, schreibt gewinnziel.md dorthin
```
