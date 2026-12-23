# Strategien auf Stunden- und 5-Minuten-Kerzen

Eigenständige Forschung. Der laufende Bot verwendet nichts aus diesem Ordner. Tageskerzen über viele Jahre prüft
`forschung/gewinnziel` (Zweig `claude/entscheider`), hier geht es um kleine Timeframes.

**Anlass:** Beim Apple-Trade kaufte der Bot weit über dem Boden des Trendkanals und verkaufte nach zwei Tagen, obwohl der Kurs
weiter stieg. Fabians Regeln: Gewinnziel mindestens 2:1 zum Risiko (unterste Toleranz 1,5:1), Kauf am Boden des Trendkanals,
kein früher Ausstieg, Test an vielen Aktien und auf mehreren Timeframes.

## Prüfplan (festgelegt am 23.12.2026, vor dem ersten Ergebnis)

**Kurse und Zeitabschnitte** (geändert am 23.12.2026, noch vor dem ersten Ergebnis: Die Vorrunde läuft sofort mit Yahoo, die langen Kurse
kommen später)

| Stufe | Quelle | Timeframes | Entwicklung: anpassen, so oft wie nötig | Prüfung: einmal, nur die beste Variante je Timeframe |
| --- | --- | --- | --- | --- |
| Vorrunde | Yahoo | Stunde und Tag | 20.01.2025 bis 31.12.2025 | ab 01.01.2026 |
| Vorrunde | Yahoo | 5 und 15 Minuten | 28.10. bis 27.11.2026 | ab 28.11.2026 |
| Hauptrunde | Alpaca oder gleichwertig | alle | 01.01.2021 bis 19.12.2024 | 01.04.2016 bis 31.12.2020 |

- Die Hauptrunde nutzt nur Jahre, die in der Vorrunde nicht vorkamen. Erst sie kann eine Strategie belegen. Die Vorrunde zeigt, was sich zu
  verfolgen lohnt. Bei 5 und 15 Minuten umfasst sie nur rund 40 Handelstage, also eine einzige Marktlage.
- Aktien der Vorrunde: Mitglieder des S&P 500 am 20.12.2024. Aktien der Hauptrunde: Mitglieder am 04.01.2016, auch wenn sie später
  ausschieden. So sind spätere Gewinner nicht bevorzugt.
- Stundenkerzen beginnen mit dem Börsenbeginn. Tageskerzen gehen für den Kanal weiter zurück, gehandelt wird nur im Abschnitt.
- 5 und 15 Minuten in der Hauptrunde: die 100 Aktien mit dem höchsten Dollarumsatz im ersten Quartal 2016. Gehandelt wird erst danach.
- Yahoo-Aktien, deren letzter Kurs des Tages im Mittel mehr als 0,5 % vom Tagesschluss abweicht, fallen heraus.
- Liefert Alpaca nur Kurse einer einzelnen Börse, wird die Hauptrunde vor ihrem ersten Ergebnis neu geplant.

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

**Verkauf:** Der Stop liegt 1 ATR unter der unteren Linie.
- `oberkante`: Ziel ist die obere Linie, sie wandert mit. Gekauft wird nur, wenn das Verhältnis passt.
- `ziel`: Ziel ist genau das verlangte Vielfache des Risikos.
- `laufen`: kein Ziel. Sobald das verlangte Vielfache erreicht ist, folgt der Stop im Abstand von einem Risiko.
- `kanal`: kein Ziel. Der Stop steigt mit der unteren Linie, verkauft wird also beim Bruch des Kanals. Gekauft wird nur, wenn das Verhältnis
  bis zur oberen Linie passt.
- `frueh`: Verkauf, sobald der RSI(5) über 70 steigt, wie beim Apple-Trade.
- Spätestens nach 240 Kerzen wird verkauft.

**Gewinnziel 2:1 heißt nach Kosten:** (Ziel − Kauf − Kosten) geteilt durch (Kauf − Stop + Kosten).

**Ausführung:** Berührt eine Kerze Stop und Ziel, zählt der Stop. Eröffnet der Kurs unter dem Stop, gilt der Eröffnungskurs. Bei
Limit-Käufen zählt ein Ziel erst ab der nächsten Kerze, ein Stop sofort. Je Aktie läuft höchstens ein Trade.

**Kosten:** 0,17 % je Kauf und je Verkauf, wie in den anderen Tests (Order um 500 $). Zusätzlich gerechnet mit 0,05 % für große
Orders in sehr liquiden Aktien. Das Urteil gilt für 0,17 %.

**Runden:** Runde 1 vergleicht 4 Timeframes × 3 Kanalgrößen × 4 Käufe × 5 Verkäufe (ohne `ausbruch` im kleinen Kanal, dort gibt es keinen
kleineren) plus die Bot-Regel, zusammen 224 Varianten. Weitere Runden ändern nur, was die Entwicklungsjahre nahelegen, zum Beispiel den
Abstand des Stops, die Grenze für den Bruch, das Verhältnis ab 1,5:1 oder einen Filter für den großen Trend. Jede Variante steht mit
Ergebnis in `versuche.csv` und zählt als Versuch. Gewählt wird je Timeframe die Variante mit dem höchsten t-Wert ab 300 Trades,
ohne `bot` und `frueh`.

**Bestanden, wenn in der Prüfung der Hauptrunde alle vier Punkte erfüllt sind**
1. Durchschnitt je Trade nach Kosten über null, t ≥ 2,5 (nach Kalenderwochen gebündelt; vier Timeframes werden geprüft; in der Vorrunde bei 5 und 15 Minuten nach Tagen).
2. Besser als Zufallskäufe derselben Aktie im selben Quartal mit gleichem Stop, Ziel und gleicher Höchstdauer, t ≥ 2.
3. Im Plus in mindestens drei der fünf Jahre.
4. Ein Depot mit zehn gleich großen Plätzen schlägt den Durchschnitt derselben Aktien, bereinigt um das Marktrisiko (Alpha > 0).

Fehlt Punkt 4, ist die Regel zwar besser als Zufall, aber schlechter, als die Aktien einfach zu halten.

## Ablauf

```bash
python test_versuche.py                                  # Selbsttest mit künstlichen Kursen
python kurse_yahoo.py ORDNER TAGESORDNER                 # Vorrunde: Kurse von Yahoo
python kurse_laden.py ORDNER TAGESORDNER SCHLUESSELDATEI # Hauptrunde: Kurse von Alpaca, in einen eigenen Ordner
python versuche.py ORDNER runde1                         # Entwicklung, schreibt versuche.csv
python versuche.py ORDNER runde2.json                    # weitere Runden: Liste von Varianten
python versuche.py ORDNER auswahl                        # Prüfung der Vorrunde, einmal
python versuche.py ORDNER schluss                        # Prüfung der Hauptrunde, einmal
```

Die Kurse gehören Yahoo, Alpaca und den Börsen. Sie bleiben lokal und kommen nie ins Repo.
