# Erholung nach einem schnellen Fall

Die Werkstatt fand auf 35 Aktien (11/2017 bis 12/2023) unter 26 geprüften Lagen eine Spur: Nach einem Fall von über 5 % in drei Tagen lag der Kurs
fünf Tage später 0,75 % besser als sonst, vor Kosten. Hier wird genau diese eine Vermutung auf anderen Aktien nachgemessen.

## Prüfplan (festgelegt am 29.12.2026, vor dem ersten Ergebnis)

- **Daten:** Tageskurse der S&P-500-Mitglieder von `forschung/rangliste/laden.py`, ohne die Aktien, auf denen die Spur gefunden wurde
  (`paper_runner.DEFAULT_WATCHLIST`, `study.STUDY_UNIVERSE`). Nur Trades, die bis Ende 2023 verkauft sind. Die Jahre danach bleiben zu.
- **Signal:** Schluss mehr als 5 % unter dem Schluss drei Tage davor, am Vortag noch nicht. Die Aktie ist an Signal- und Kauftag im Index.
- **Trade:** Kauf zum Schluss des nächsten Tages, Verkauf zum Schluss fünf Handelstage später, 0,34 % Kosten. Je Aktie nur ein Trade zur Zeit.
- **`ohne_stop`** ist diese Regel. **`mit_stop`** kauft nur, wenn `levels.plan_trade` den Kauf erlaubt (Stop höchstens 8 % entfernt, Ziel mindestens
  2:1), und verkauft früher, wenn der Stop erreicht wird. Kurslücke: Verkauf zur Eröffnung. Das Ziel wird nicht benutzt.
- **Vorsprung:** Ergebnis nach Kosten minus Rendite aller Indexaktien, gleich gewichtet, in denselben Tagen.
- **t-Wert:** Trades desselben Quartals gelten zusammen als ein Fall.
- **Bestätigt** nur, wenn der Vorsprung über null liegt, t mindestens 3 ist und beide Hälften (bis 2013, ab 2014) positiv sind.
- Nur zur Einordnung, ohne Einfluss auf das Urteil: die Jahre vor 11/2017. An den Tagen danach fielen Fund- und Prüfaktien oft gemeinsam, sie
  sind also nur halb neu.

```bash
python test_ruecksetzer.py       # Selbsttest mit künstlichen Kursen
python ruecksetzer.py ORDNER     # ORDNER mit kurse/ und mitglieder.json
```
