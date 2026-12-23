# Ranglisten-Modell: erster Test auf kostenlosen Kursdaten

Eigenständige Forschung. Der laufende Bot verwendet nichts aus diesem Ordner.

**Frage:** Kann ein kleines Modell (Entscheidungsbäume) aus Kursen und Indikatoren abschätzen, welche
Aktien des S&P 500 in den nächsten 20 Handelstagen besser laufen als der Durchschnitt, und bleibt
davon nach Kosten etwas übrig?

## Prüfplan (festgelegt am 23.12.2026, vor dem ersten Blick auf echte Ergebnisse)

**Daten**
- Tageskurse von Yahoo ab 2003, bereinigt um Splits und Dividenden.
- Aktien: wer am jeweiligen Tag im S&P 500 war (Liste: github.com/fja05680/sp500, MIT-Lizenz).
  So kommen keine Aktien hinein, die erst später durch starke Kursgewinne in den Index gelangten.
- Schwäche: Yahoo fehlen viele Aktien, die es nicht mehr gibt. Der Lader zählt sie je Jahr. Wie stark das
  schönt, zeigt der Vergleich mit dem Fonds RSP (S&P 500 gleichgewichtet).

**Modell**
- Ziel: Rang der Rendite von Tag t+1 bis t+21 unter allen Aktien desselben Tages.
- Eine Zeile je Aktie und Woche. Alle Kennzahlen stammen aus Kursen bis einschließlich Tag t.
- Feste Einstellungen, keine Suche nach besseren Werten (siehe `modell.py`, `PARAMETER`).
- Für jedes Testjahr von 2012 bis 2026 wird nur mit Daten trainiert, deren Ergebnis vor Jahresbeginn feststand.

**Depot**
- Die 20 bestplatzierten Aktien gleich gewichtet, alle 20 Handelstage neu, gekauft zum Schlusskurs des Folgetags.
- Vier zeitversetzte Depots, gemittelt, damit der Starttag keine Rolle spielt.
- Kosten je Kauf und je Verkauf: 0,17 % (0,10 % Spread und Slippage, 0,07 % Provision bei 500 $ je Order).

**Bestanden, wenn alle vier Punkte erfüllt sind**
1. Das Modelldepot schlägt den gleichgewichteten Durchschnitt derselben Aktien nach Kosten, auch bereinigt um
   höheres Marktrisiko (Alpha > 0, t-Wert ≥ 2).
2. Seine Sharpe Ratio nach Kosten ist höher als die von SPY und die einer einfachen Rangliste nach Kursanstieg (12 Monate
   ohne den letzten).
3. Der Vorsprung ist in beiden Hälften (2012 bis 2018, 2019 bis 2026) und in mindestens 60 % der Jahre positiv.
4. Bei doppelten Kosten bleibt das Alpha positiv.

**Zusatzfrage zum Bot:** Sind Käufe der Regel `trend_rsi(2, 10, 50, 200)` besser, wenn die Aktie im oberen Drittel der
Rangliste steht? Ja heißt: höhere Überrendite je Trade als beim Rest, t-Wert ≥ 2 (nach Monaten gebündelt).

**Gegenproben**
- Vermischte Ergebnisse im Training, fünf Läufe: Der Zusammenhang muss um null streuen und klar unter dem echten
  liegen, sonst sieht das Modell in die Zukunft.
- Fibonacci: Modell ohne Marken, mit echten Marken und mit gleich vielen erfundenen Marken.
- 500 zufällige Ranglisten als Maßstab dafür, was Glück leistet.

Jede weitere Variante, die nach dem ersten Ergebnis gerechnet wird, zählt als zusätzlicher Versuch und steht im Bericht.

## Ablauf

```bash
python3 -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python -m unittest test_rangliste      # Selbsttests mit künstlichen Kursen
venv/bin/python laden.py ORDNER                 # Kurse laden, nur lokal speichern
venv/bin/python modell.py ORDNER                # Training, Test, Bericht in ORDNER/bericht.md
```

Kursdaten gehören Yahoo und den Börsen. Sie bleiben lokal und kommen nie ins Repo.
