# Lernt der Bot das Richtige? Test der Auswahlregel

Eigenständige Forschung. Geprüft wird nicht eine Strategie, sondern die Regel, mit der der Bot Strategien auswählt.

**Anlass:** Bis zum 29.12.2026 hat das Labor jeden Tag aus rund 70 Kandidaten je Aktie und Marktlage den ausgewählt, der auf den letzten
30 % der Kurse am besten aussah. Dieser Teil sollte ungesehen sein, wird aber täglich zum Aussuchen benutzt. Oft reichen dafür zwei Trades.
Aus den Trades im Paper-Handel lernt das Labor nur, wenn eine Strategie viel verliert.

## Prüfplan (festgelegt am 29.12.2026, vor dem ersten Ergebnis)

**Daten:** Tageskurse der S&P-500-Mitglieder von `forschung/rangliste/laden.py`, nur Tage, an denen die Aktie im Index war.

**Trades:** Jeder Kandidat aus `candidate_grid()` kauft bei einem neuen Signal, das in seiner Marktlage entsteht. Stop, Ziel und die Bedingung
2:1 rechnet `levels.Planner`, wie im Bot, mit höchstens 8 % Stop-Abstand. Kosten 0,34 % je Kauf und Verkauf zusammen.

**Vorsprung:** Ergebnis eines Trades nach Kosten minus die Rendite aller Indexaktien (gleich gewichtet) in genau denselben Tagen. So zählt nur,
was der Trade gegenüber einfachem Halten bringt, nicht der steigende Markt.

Zuerst war der Vergleich mit allen am selben Tag möglichen Käufen geplant. Der Selbsttest auf Zufallskursen zeigte vor dem Lauf auf echten
Kursen, dass dieser Maßstab falsch misst: Nach einem Rücksetzer liegen Stop und Ziel näher, der Trade ist kürzer investiert und nimmt weniger
vom steigenden Markt mit. Er sah deshalb ohne jeden Unterschied 0,7 % schlechter aus.

**Ablauf:** Jedes Jahr am ersten Handelstag wählt jede Regel neu, nur mit Trades, die bis dahin verkauft waren. Gezählt werden die Trades der
folgenden zwölf Monate. Erste Auswahl 2010, letzte 2025.

**Regeln**
- `labor`: das heutige Labor, `lab.research_symbol` samt `pooled_ranking`, mit den letzten fünf Jahren je Aktie. Aus Rechenzeit auf 60
  zufällig gezogenen Aktien je Jahr (Startwert 2026).
- `gesamt`: je Marktlage die Strategien, deren Vorsprung über alle Aktien der letzten fünf Jahre bei t ≥ 2 liegt, höchstens fünf. Der t-Wert
  rechnet mit Monatsmitteln, weil Trades desselben Monats zusammenhängen. Gibt es keine, wird nicht gekauft.
- `gesamt_lang`: dasselbe mit allen Jahren seit Beginn.
- `beste`: je Marktlage immer die fünf mit dem höchsten t-Wert, auch wenn er unter 2 liegt.
- `alle`: alle Kandidaten, ohne Auswahl.
- `letzte_verlierer`: die fünf mit dem niedrigsten t-Wert. Gegenprobe: Taugt die Bewertung etwas, müssen sie schlechter sein.

**Urteil**
- Eine Regel lernt nachweislich, wenn ihre gewählten Trades im Folgejahr einen Vorsprung mit t ≥ 2,5 haben und er in beiden Hälften (bis 2017,
  ab 2018) positiv ist.
- `gesamt` oder `gesamt_lang` ersetzt das Labor im Bot, wenn der Vorsprung im Folgejahr größer ist als bei `labor`, auf denselben 60 Aktien.
- Liegt keine Regel nachweislich über null, wird das dem Anwender gesagt. Der Bot behandelt dann jede Strategie als unbewiesen.

**Grenzen:** Kurse ausgeschiedener Aktien fehlen teilweise. Der Baukasten selbst wurde schon früher auf diesen Jahren angesehen, neu ist nur
die Frage nach der Auswahl.

## Ablauf

```bash
python test_auswahl.py       # Selbsttest mit künstlichen Kursen
python auswahl.py ORDNER     # ORDNER mit kurse/ und mitglieder.json
```
