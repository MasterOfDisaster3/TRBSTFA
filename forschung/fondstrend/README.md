# Trendregeln für Fonds: Aktien, Anleihen, Gold, Rohstoffe, Dollar

## Warum diese Frage

Bei einzelnen großen US-Aktien war kein Vorteil zu belegen (`../timeframes`, `../rangliste`, `../lernen`, `../firmendaten`). Für Trends quer über
ganz verschiedene Anlagen gibt es dagegen lange Belege aus der Forschung
([Moskowitz, Ooi, Pedersen 2012](https://doi.org/10.1016/j.jfineco.2011.11.003), [Asness, Moskowitz, Pedersen 2013](https://doi.org/10.1111/jofi.12021)).
Dort wird aber mit Terminkontrakten, Kredit und fallenden Kursen gehandelt. Hier zählt nur, was der Bot könnte: Fonds kaufen oder Geld liegen lassen.
Es geht auch darum, was er in Phasen kaufen kann, in denen Aktien fallen.

## Prüfplan (festgelegt am 29.12.2026, bevor eine dieser Regeln gerechnet war)

**Drei Regeln, ohne Einstellungen zum Drehen.** Entschieden wird am letzten Handelstag des Monats, gehandelt zum Schluss des nächsten Tages.
- `staerkste`: das Drittel der Fonds mit der höchsten Rendite der letzten zwölf Monate, gleich gewichtet.
- `trend`: jeder Fonds bekommt einen gleichen Anteil, aber nur, wenn er über dem Mittel seiner letzten zehn Monatsschlüsse liegt. Der Rest bleibt Geld.
- `beides`: das stärkste Drittel, davon nur Fonds über ihrem Mittel. Der Rest bleibt Geld.

**Drei Gruppen von Fonds**
- **Anlagen (entscheidet):** SPY, IWM (US-Aktien), EFA, EEM (Aktien der übrigen Welt), VNQ (Immobilien), TLT, IEF, LQD, HYG (Anleihen), GLD (Gold), DBC
  (Rohstoffe), UUP (Dollar).
- **Länder (Wiederholung):** EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWT EWU EWW EWY EWZ.
- **US-Branchen (Wiederholung):** XLB XLE XLF XLI XLK XLP XLU XLV XLY.

Ein Fonds zählt ab zwölf vollen Monaten Geschichte, eine Gruppe ab dem Monat, in dem mindestens zwei Drittel ihrer Fonds so weit sind.

**Rechnung:** Kurse mit Ausschüttungen (Yahoo). Geld bringt den Zins dreimonatiger US-Staatspapiere. Kosten 0,17 % je Kauf und je Verkauf.

**Maßstab:** alle Fonds der Gruppe gleich gewichtet, monatlich ausgeglichen, ohne Kosten. Gemessen wird das Alpha über dem Geldzins, so zählt es nicht als
Können, wenn eine Regel nur weniger oder mehr investiert ist. t-Wert nach Newey-West über 63 Handelstage. Hälften: Mitte des jeweiligen Zeitraums.

**Zwei Stufen** wie in `../firmendaten`
- **Belegt:** Anlagen mit Alpha nach Kosten t ≥ 3,0 und in beiden Hälften über null, dazu Alpha über null in Ländern und Branchen.
- **Kandidat fürs Paper-Trading:** Anlagen mit t ≥ 2,0 und beiden Hälften über null, dazu im Mittel aus Ländern und Branchen über null.

Bestehen mehrere, zählt die mit den wenigsten Trades. Jede weitere Variante wäre ein neuer Versuch.

## Was schon bekannt ist

- `trend` war beim SPY und bei den 20 Ländern einzeln schon geprüft (`../marktanteil`) und dort nicht besser als eine feste Mischung. Neu ist die Mischung
  sehr verschiedener Anlagen, neu sind `staerkste` und `beides`.
- Die Jahre 2008, 2020 und 2022 sind bekannt. In zwei davon stiegen Anleihen oder der Dollar, während Aktien fielen. Ein Bestehen ist deshalb weniger
  wert als bei unbekannten Jahren.
- Die Reihe der Anlagen beginnt erst um 2008. Bei etwa 18 Jahren und 6 % jährlicher Abweichung fällt mit t = 3 erst ein Vorteil von rund 4 % pro Jahr auf,
  mit t = 2 einer von rund 3 %.

## Ablauf

```bash
python -m pytest forschung/fondstrend       # Selbsttests mit künstlichen Kursen
python fondstrend.py ORDNER laden           # Kurse nach ORDNER/fonds, nur auf dem eigenen Rechner
python fondstrend.py ORDNER pruefen         # Zeitraum, Lücken, große Sprünge, ohne Ergebnis
python fondstrend.py ORDNER                 # ORDNER/fondstrend.md
```
