# Marktanteil: Wie viel Geld soll gerade im Markt sein?

Festgelegt am 29.12.2026, bevor ein Ergebnis berechnet wurde. Getrennt vom laufenden Bot.

## Warum diese Frage

Über 1.600 Einstiegsregeln auf Einzelaktien haben Halten nicht geschlagen (`forschung/timeframes`, `forschung/rangliste`, `forschung/gewinnziel`).
Belegt ist nur eine Vorhersage: wie stark der Markt in den nächsten Wochen schwankt. Eine Richtung sagt sie nicht voraus. Nützen kann sie
trotzdem, wenn der Bot damit steuert, welcher Anteil des Geldes investiert ist.

Andere Ideen, vorher verworfen, weil der Vorteil bei großen US-Aktien laut Literatur kleiner ist als die Kosten von 0,34 % je Kauf und Verkauf:

| Idee | Befund |
| --- | --- |
| Kauf nach überraschend guten Quartalszahlen | bei großen Aktien seit 2006 nicht mehr nachweisbar ([Martineau](https://cfr.ivo-welch.org/forthcoming/papers/martineau2021rest.pdf)) |
| Halten rund um den Berichtstermin | nach Marktwert gewichtet 2005 bis 2016 nicht belegt ([Studie](https://www.iimb.ac.in/ARC2020/Papers/The_Disappearing_Earnings_Announcement_Premium.pdf)) |
| Kauf vor Sitzungen der US-Notenbank | rund 0,20 % je Sitzung, 8 Sitzungen im Jahr ([Fed](https://www.federalreserve.gov/econres/feds/files/2026023pap.pdf)) |
| Monatswechsel, Feiertage, über Nacht halten | verschwunden oder nie über den Kosten ([NY Fed](https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/)) |
| Käufe von Vorständen | kein Beleg für große Aktien nach 2015 gefunden, Daten nur bei der SEC |

Auch gegen die zwei geprüften Regeln gibt es ernste Einwände: Nach Kosten und an ungesehenen Jahren verschwindet der Vorteil der
Schwankungssteuerung in mehreren Studien ([Cederburg u. a.](https://www.lehigh.edu/~xuy219/research/COWY.pdf)). Erwartet wird deshalb höchstens
weniger Verlust, nicht mehr Rendite.

## Regeln, ohne Einstellungen zum Drehen

Alle Schwellen stammen aus der Literatur oder aus der Reihe selbst. Es wird nichts angepasst.

- `schwankung`: Anteil = kleinerer Wert aus 1 und (übliche Schwankung / Schwankung der letzten 20 Handelstage). Üblich ist der Durchschnitt
  aller bisherigen 20-Tage-Werte der Reihe, frühestens nach drei Jahren.
- `trend`: Anteil 1, wenn der Kurs über dem Mittel der letzten zehn Monatsschlüsse liegt, sonst 0 (Faber).
- `beide`: Produkt aus beiden Anteilen.

Jede Regel einmal mit Entscheidung am Monatsende, einmal am Wochenende: 6 Versuche. Entschieden wird nach Handelsschluss, umgeschichtet zum
Schluss des nächsten Handelstags, nur wenn der Anteil um mehr als 10 Prozentpunkte abweicht. Kosten 0,17 % des umgeschichteten Betrags,
zum Vergleich 0,05 %. Kein Kredit, kein Leerverkauf.

## Märkte

Fonds aus dem Gratiszugang von Twelve Data, Tageskurse ab 1996 oder ab Auflage, bis 24.12.2026:

- **Hauptmarkt:** SPY (S&P 500).
- **Wiederholung Länder (20):** EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWT EWU EWW EWY EWZ.
- **Nur zur Ansicht:** QQQ, IWM, neun US-Branchen (XLB XLE XLF XLI XLK XLP XLU XLV XLY), andere Anlagen (IEF TLT LQD GLD DBC VNQ).

Die Kurse enthalten keine Ausschüttungen, Bargeld bringt hier keine Zinsen. Beides trifft Regel und Vergleich gleich, weil beide im Mittel gleich
viel investiert haben. Absolute Renditen sind deshalb zu niedrig und werden nicht als Ergebnis ausgegeben.

Vor dem ersten Lauf an den Kursen geprüft: Drei Tage (EWD 24.08.2000, EWM 21.12.2015, EWT 13.12.2022) sehen nach einer Sonderausschüttung aus,
dort zählt nur die Bewegung von der Eröffnung bis zum Schluss. EWA, EWC und DBC beginnen bei Twelve Data erst 2008.

## Vergleich

Der Gegner ist die **feste Mischung**: derselbe durchschnittliche Anteil, aber immer gleich hoch und ohne Kosten. Nur so zeigt sich, ob der
Zeitpunkt etwas bringt. Wer einfach weniger investiert, verliert natürlich auch weniger.

- **Zeitgewinn:** Rendite der Regel minus Rendite der festen Mischung, pro Jahr nach Kosten. t-Wert nach Newey-West mit 63 Handelstagen.
- **Rückgang:** größter Rückgang der Regel geteilt durch den der festen Mischung. Unter 1 ist besser.
- **Zufallsprobe:** Die Anteile werden 2.000-mal um eine zufällige Zeitspanne (mindestens ein Jahr) gegen die Kurse verschoben, für alle Märkte
  gleich. So bleiben Höhe, Wechsel und Kosten erhalten, nur der Zeitpunkt wird zufällig. p ist der Anteil der Proben, die mindestens so gut sind,
  gemessen am Mittel der logarithmierten Rückgangsverhältnisse (Frage 1) und am mittleren Zeitgewinn (Frage 2) aller Länder.

## Bestanden, wenn alles zutrifft

**Frage 1, weniger Verlust:**
1. SPY: größter Rückgang höchstens das 0,85-Fache der festen Mischung.
2. Länder: mittleres Verhältnis (Median) höchstens 0,85 und in mindestens 15 von 20 Ländern unter 1.
3. Länder: Median unter 1 sowohl vor als auch ab 2012.
4. Zufallsprobe über alle Länder: p höchstens 0,008 (0,05 geteilt durch 6 Versuche).
5. Zeitgewinn im Mittel aller Länder nach Kosten nicht schlechter als -0,5 % pro Jahr.

**Frage 2, mehr Rendite:** Zeitgewinn im Mittel aller Länder über 0 mit t ab 2,7 und p höchstens 0,008, SPY ebenfalls über 0.

Bestehen mehrere, zählt die mit den wenigsten Umschichtungen. Besteht keine, wird nicht nachgebessert.

## Was schon bekannt ist

Die Einbrüche 2000, 2008, 2020 und 2022 sind bekannt, und beide Regeln wurden an ihnen beschrieben. Ein Bestehen am SPY allein beweist deshalb
wenig. Die Länderfonds hat hier noch niemand gerechnet, sie hängen aber mit dem US-Markt zusammen.

# Zweite Frage: Was kostet das Geld, das nur herumliegt?

Festgelegt am 29.12.2026 nach dem Ergebnis der ersten Frage und bevor zu dieser etwas berechnet wurde. Es ist keine Vorhersage, sondern eine
Rechnung: Der Bot kauft selten. Was zwischen den Trades auf dem Konto liegt, verdient nichts.

**Depot des Bots, nachgespielt 2010 bis 2025:** Zu Beginn jedes Jahres wählt das heutige Labor Strategien nur mit Kursen davor, danach laufen sie
ein Jahr (`forschung/lernen/auswahl.py`). Je Jahr 13 zufällige Indexaktien, so viele wie die feste Liste des Bots, 20 Ziehungen. Höchstens
10 % je Aktie, 10 % bleiben frei (Risikostufe 5), Kosten 0,17 % je Order, Kurse einschließlich Ausschüttungen.

| Depot | Freies Geld |
| --- | --- |
| heute | liegt auf dem Konto, ohne Zinsen |
| mit Grundbestand | liegt bis auf die 10 % Reserve im SPY. Für jeden Kauf wird SPY verkauft, nach jedem Verkauf wieder gekauft, je 0,17 % |
| nur Grundbestand | 90 % SPY, keine Trades |

Ausgegeben werden der investierte Anteil, Trades je Jahr, Rendite pro Jahr und größter Rückgang, im Mittel und als Spanne der 20 Ziehungen,
für beide Hälften getrennt.

**Urteil, vorher festgelegt:** Ein Grundbestand wird empfohlen, wenn er in beiden Hälften und in mindestens 19 von 20 Ziehungen mehr bringt als das
Depot von heute und der größte Rückgang nicht über dem von 90 % SPY plus 5 Prozentpunkten liegt. Die Trades selbst lohnen sich nur, wenn das Depot mit
Grundbestand in mindestens 19 von 20 Ziehungen mehr bringt als der Grundbestand allein.
