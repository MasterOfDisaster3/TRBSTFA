# Ergebnis: Lernt der Bot das Richtige?

Lauf vom 29.12.2026 auf 613 Aktien, 2003 bis 2026, 669.416 Trades. Prüfplan und Urteilsregeln in [README.md](README.md), gerechnet mit
Commit 908460c9 (Labor in der Fassung davor). Alle Zahlen je Trade, nach 0,34 % Kosten. Vorsprung = Trade minus alle Indexaktien in denselben Tagen.

| Regel | Trades | Ergebnis | Vorsprung | t | bis 2017 | ab 2018 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| gesamt | 67 | -0,73 % | -1,78 % | -2,7 | -1,50 % | -2,67 % |
| gesamt_lang | 0 | – | – | – | – | – |
| beste | 19.088 | +0,61 % | -0,25 % | -2,4 | -0,58 % | -0,10 % |
| alle | 505.444 | +0,41 % | -0,35 % | -8,3 | -0,43 % | -0,30 % |
| letzte_verlierer | 64.298 | +0,43 % | -0,28 % | -5,5 | -0,40 % | -0,20 % |
| **labor**, 60 Aktien | 701 | +0,52 % | -0,45 % | -2,1 | -0,54 % | -0,34 % |
| gesamt, 60 Aktien | 10 | -1,50 % | -3,06 % | – | -1,68 % | -6,29 % |
| beste, 60 Aktien | 2.747 | +0,62 % | -0,21 % | -1,1 | -0,49 % | -0,04 % |
| alle, 60 Aktien | 75.012 | +0,52 % | -0,27 % | -3,2 | -0,51 % | -0,03 % |
| letzte_verlierer, 60 Aktien | 9.609 | +0,69 % | -0,15 % | -1,2 | -0,45 % | +0,11 % |

## Was das heißt

1. **Keine Auswahlregel lernt nachweislich.** Nach dem vorher festgelegten Urteil ersetzt keine das Labor, und jede Strategie gilt als unbewiesen.
2. **Das bisherige Labor hatte kein Geschick.** Seine Auswahl war nicht besser als alle Kandidaten zusammen.
3. **Gute Vergangenheit sagt nichts über das Folgejahr.** Die besten fünf und die schlechtesten fünf schneiden gleich ab.
4. **Der Baukasten verliert gegen einfaches Halten ungefähr seine Kosten.** Vor Kosten bewegt er sich mit dem Markt, danach fehlen rund 0,35 % je Trade.

Je Strategie und Marktlage (`python auswahl.py ORDNER tabelle`, Ergebnis in `src/trbstfa/wissen.json`): Von 228 Kombinationen mit mindestens
30 Trades liegen 8 über null, keine davon mit t ≥ 2. Bei 140 ist t ≤ -2.

## Was sich im Bot ändert

- **Aussortieren statt Aussuchen.** Belegt ist nur, was nicht taugt. Diese 140 Kombinationen und Varianten schwacher Bausteine kommen nicht mehr
  ins Repertoire, auch wenn sie auf einer einzelnen Aktie glänzen.
- **Beobachten.** Alle Strategien des Baukastens und neue Ideen laufen ab dem Start auf dem Papier mit, gemessen am S&P 500 in denselben Tagen
  (`lernen.py`, `lernbuch.json`). Erst das beweist etwas, weil diese Kurse bei der Auswahl niemand kannte.
- **Bewährt** heißt mindestens 100 beobachtete Trades über vier Quartale mit weniger als 1 zu 1.000 Wahrscheinlichkeit für Zufall. Das dauert
  mindestens rund ein Jahr. Schneller geht es nicht ehrlich.
- **Strengeres Labor.** Mindestens drei abgeschlossene Trades im Training und im Test, auch im Training Gewinn, kein Nachrücken nach
  verfehlter Gegenprobe.

## Grenzen

Kurse ausgeschiedener Aktien fehlen teilweise, die echten Ergebnisse wären also eher schlechter. Der Vergleich gilt für Tageskerzen und diesen
Baukasten. Über Nachrichten, Quartalszahlen oder ganz andere Regeln sagt er nichts. Die strengeren Laborregeln sind nicht eigens auf ihr
Folgejahr geprüft, sie lassen nur weniger Zufallstreffer durch.
