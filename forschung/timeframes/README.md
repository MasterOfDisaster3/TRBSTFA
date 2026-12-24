# Strategien auf Stunden- und 5-Minuten-Kerzen

Eigenständige Forschung. Der laufende Bot verwendet nichts aus diesem Ordner. Tageskerzen über viele Jahre prüft
`forschung/gewinnziel` (Zweig `claude/entscheider`), hier geht es um kleine Timeframes.

**Anlass:** Beim Apple-Trade kaufte der Bot weit über dem Boden des Trendkanals und verkaufte nach zwei Tagen, obwohl der Kurs
weiter stieg. Fabians Regeln: Gewinnziel mindestens 2:1 zum Risiko (unterste Toleranz 1,5:1), Kauf am Boden des Trendkanals,
kein früher Ausstieg, Test an vielen Aktien und auf mehreren Timeframes.

## Prüfplan (festgelegt am 23.12.2026, vor dem ersten Ergebnis)

**Kurse und Zeitabschnitte** (neu gefasst am 23.12.2026 vor dem ersten Ergebnis auf Stunden- und Minutenkerzen, weil Yahoo den Abruf
ablehnte. Auf Tageskerzen des Jahres 2025 waren da schon 56 Varianten gerechnet, keine davon mit belegtem Gewinn.)

| Timeframes | Entwicklung: anpassen, so oft wie nötig | Schlussprüfung: einmal, nur die beste Variante je Timeframe |
| --- | --- | --- |
| Stunde und Tag | 01.09.2020 bis 31.12.2023 | ab 01.01.2024 |
| 5 und 15 Minuten | 11.07.2022 bis 30.06.2023 | 13.01.2025 bis 31.12.2025 |

- Quelle: Twelve Data, Gratistarif. Stundenkerzen gibt es dort ab 2019, sauber beschriftet erst ab Juli 2020.
- Aktien: zuerst 64 zufällig gezogene Mitglieder des S&P 500 vom 01.07.2020 (Startwert 2020), die ersten 32 davon auch mit 5-Minuten-Kerzen.
  An den Feiertagen folgen die übrigen in derselben zufälligen Reihenfolge, denn der Hinweis aus Runde 2 braucht mehrere hundert Aktien. Aktien ohne Tageskurse bei Yahoo fehlen, das schönt das Ergebnis etwas.
- Für den Vergleich der Timeframes laufen Stunde und Tag zusätzlich auf denselben 32 Aktien und Zeiten wie 5 und 15 Minuten.
- Splits und Dividenden werden mit den Tageskursen bereinigt, auch wenn Twelve Data einen Split vergessen hat (gefunden bei APH). Weicht der
  letzte Kurs des Tages im Mittel mehr als 0,5 % oder an mehr als einem von hundert Tagen über 2 % vom Tagesschluss ab, fällt die Aktie heraus.
- Stundenkerzen beginnen mit dem Börsenbeginn. Tageskerzen gehen für den Kanal weiter zurück, gehandelt wird nur im Abschnitt.
- Besteht eine Strategie, wird sie auf den Jahren 2016 bis Juni 2020 bestätigt, sobald dafür Kurse vorliegen (`kurse_laden.py`, Alpaca).

**Trendkanal** (`kanal.py`, dieselbe Rechnung wie im Chart)
- Er entsteht aus Wendepunkten: zwei steigende Tiefs und das Hoch dazwischen, abwärts gespiegelt. Ein Wendepunkt zählt erst, wenn sich der
  Kurs um 2,5 ATR (klein), 6 ATR (mittel) oder 14 ATR (groß) entfernt hat. Die drei Größen laufen gleichzeitig.
- Gebrochen ist er, sobald eine Kerze mehr als 0,5 ATR außerhalb schließt. Der nächste beginnt frühestens am Wendepunkt, von dem die neue
  Bewegung ausging. Wird eine Linie zu lange nicht berührt, gilt der Kanal als veraltet.
- Verwendet werden nur Kerzen, die beim Kauf schon abgeschlossen waren. Der Selbsttest prüft das.

**Kauf** nur in einem Aufwärtskanal mit mindestens zwei Berührungen unten und einer oben
- `boden`: Limit-Order auf der unteren Linie, gültig für die nächste Kerze.
- `dreh`: Der Boden wurde in den letzten drei Kerzen berührt und der Schluss liegt über dem Hoch der Vorkerze.
- `ausbruch`: Ein kleiner Abwärtskanal führte zum Boden des größeren und wird nach oben gebrochen.
- `spaet`: Nach der Berührung wird erst gekauft, wenn der Kurs die Mitte des Kanals überschreitet.
- `bot`: Regel `rsi_reversion(5, 20, 70)` mit 8 % Trailing-Stop und Ziel 30 %, so entstand der Apple-Trade. Zum Vergleich.
- Aus veröffentlichten Studien, ohne Kanal, Stop im Abstand von 1, 2, 4 oder 8 ATR, Kauf zur nächsten Eröffnung:
  - `rueckgang`: RSI(2) unter 10, nur über dem Durchschnitt der letzten 200 Handelstage.
  - `hoch`: erster Schluss über dem höchsten Tagesschluss der letzten 252 Handelstage.
  - `sturz`: Der Kurs fällt innerhalb einer Stunde um mehr als eine übliche Tagesspanne. Nicht auf Tageskerzen.

**Verkauf:** Der Stop liegt 1 ATR unter der unteren Linie.
- `oberkante`: Ziel ist die obere Linie nach dem jeweils letzten Stand des Kanals. Gekauft wird nur, wenn das Verhältnis passt.
- `ziel`: Ziel ist genau das verlangte Vielfache des Risikos.
- `laufen`: kein Ziel. Sobald das verlangte Vielfache erreicht ist, folgt der Stop im Abstand von einem Risiko.
- `kanal`: kein Ziel. Der Stop steigt mit der unteren Linie, und nach dem Ende des Kanals wird zur nächsten Eröffnung verkauft. Gekauft wird
  nur, wenn das Verhältnis bis zur oberen Linie passt.
- `frueh`: Verkauf, sobald der RSI(5) über 70 steigt, wie beim Apple-Trade.
- Spätestens nach 240 Kerzen wird verkauft.

**Gewinnziel 2:1 heißt nach Kosten:** (Ziel − Kauf − Kosten) geteilt durch (Kauf − Stop + Kosten). Bei der Limit-Order zählt das
Limit, nicht der spätere Kaufkurs.

**Ausführung:** Berührt eine Kerze Stop und Ziel, zählt der Stop. Eröffnet der Kurs unter dem Stop, gilt der Eröffnungskurs. Bei
Limit-Käufen zählt ein Ziel erst ab der nächsten Kerze, ein Stop sofort. Je Aktie läuft höchstens ein Trade.

**Kosten:** 0,17 % je Kauf und je Verkauf, wie in den anderen Tests (Order um 500 $). Zusätzlich gerechnet mit 0,05 % für große
Orders in sehr liquiden Aktien. Das Urteil gilt für 0,17 %.

**Runden:** Runde 1 vergleicht 4 Timeframes × 3 Kanalgrößen × 4 Käufe × 5 Verkäufe (ohne `ausbruch` im kleinen Kanal, dort gibt es keinen
kleineren) plus die Bot-Regel, zusammen 224 Varianten. Weitere Runden ändern nur, was die Entwicklungsjahre nahelegen, zum Beispiel den
Abstand des Stops, die Grenze für den Bruch, das Verhältnis ab 1,5:1 oder einen Filter für den großen Trend. Jede Variante steht mit
Ergebnis in `versuche.csv` und zählt als Versuch. Gewählt wird je Timeframe die Variante mit dem höchsten t-Wert ab 300 Trades,
ohne `bot` und `frueh`. Liegt in einem Timeframe keine Variante im Plus, bleibt die Schlussprüfung dort ungeöffnet.
Ergänzt am 24.12.: Sie bleibt auch zu, wenn sich die besten Varianten auf neuen Aktien der Entwicklungsjahre nicht wiederholen.

Runde 2 (`runde2`, 900 Varianten) ändert an 18 Kanalstrategien je Timeframe immer nur eine Eigenschaft. Runde 3 (432 Varianten) kombiniert
Stop und Bruchgrenze mit dem kleinen Abwärtskanal zum Boden, der einzigen Änderung, die in Runde 2 auf Stundenkerzen durchgehend half.

Weil der Mac am 23.12. nicht erreichbar war, liefen die Runden zuerst auf einer zweiten Ziehung: 64 der 410 Aktien, die im Juli 2020 und heute
im S&P 500 sind, nur mit Kursen bis Ende 2023. Am 24.12. folgten als Wiederholung die nächsten 136 Aktien dieser Ziehung, nur mit Stundenkerzen.

**Bestanden, wenn in der Schlussprüfung alle vier Punkte erfüllt sind**
1. Durchschnitt je Trade nach Kosten über null, t ≥ 2,5, denn vier Timeframes werden geprüft. Der t-Wert berücksichtigt, dass Trades mit
   überlappender Haltedauer dieselbe Marktbewegung teilen (Newey-West über das Doppelte der längeren Haltedauern). Reicht der Zeitraum nicht
   für acht solche Abstände, zählt er als 0.
2. Besser als Zufallskäufe derselben Aktie in den 63 Handelstagen ab dem Kauf mit gleichem Stop, Ziel und gleicher Höchstdauer (zehn je
   Trade), t ≥ 2. Frühere Tage scheiden aus: Dass danach ein Kanal entstand, wüsste man dort noch nicht.
3. Im Plus in jedem Jahr bis auf höchstens eines, bei 5 und 15 Minuten in beiden Halbjahren.
4. Ein Depot mit zehn gleich großen Plätzen schlägt den Durchschnitt derselben Aktien, bereinigt um das Marktrisiko (Alpha > 0).

Fehlt Punkt 4, ist die Regel zwar besser als Zufall, aber schlechter, als die Aktien einfach zu halten.

**Unabhängige Prüfung des Codes** (23.12.2026, vor dem ersten Ergebnis auf kleinen Timeframes): kein Zugriff auf spätere Kurse gefunden.
Behoben wurden ein verzerrter Zufallsvergleich, zu hohe t-Werte bei langen Haltedauern, die Verhältnisprüfung bei Limit-Orders und Linien, die
nach dem Kauf nicht mehr nachgezogen wurden. Auf 300 Zufallsreihen liegt danach jede Regel bei den Kosten und beim Zufall.

## Ablauf

```bash
python test_versuche.py                                  # Selbsttest mit künstlichen Kursen
python kurse_twelve.py plan ORDNER TAGESORDNER           # Aktien ziehen, Abrufe festlegen
python kurse_twelve.py laden ORDNER 700                  # fehlende Abrufe holen, mit dem Schlüssel des Bots
python kurse_twelve.py einlesen ORDNER TAGESORDNER       # Kerzen daraus machen
python versuche.py ORDNER runde1                         # Entwicklung, schreibt versuche.csv
python versuche.py ORDNER literatur                      # Entwicklung, Regeln aus Studien (112 Varianten)
python versuche.py ORDNER runde2                         # Entwicklung, je eine Änderung
python versuche.py ORDNER runde3.json                    # weitere Runden: Liste von Varianten
python versuche.py ORDNER schluss                        # Schlussprüfung, einmal
```

Die Kurse gehören Twelve Data, Yahoo und den Börsen. Sie bleiben lokal und kommen nie ins Repo.
