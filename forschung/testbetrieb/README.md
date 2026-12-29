# Lernt der Testbetrieb? Test an Hunderten frei zusammengesetzter Regeln

Eigenständige Forschung. `forschung/lernen` hat gezeigt, dass bei den festen Bausteinen Vergangenheit nichts über das Folgejahr sagt. Der Testbetrieb
(`src/trbstfa/testbetrieb.py`) arbeitet aber mit frei zusammengesetzten Regeln, schärft die vorderen weiter und wirft nach 30 Trades hinaus,
was hinter dem Markt liegt. Ob das etwas bringt, ist ungeprüft.

## Prüfplan (festgelegt am 29.12.2026, vor dem ersten Ergebnis)

**Daten:** Tageskurse der S&P-500-Mitglieder wie in `forschung/lernen`, Käufe nur, solange die Aktie im Index war, 2003 bis Ende 2023.
Spätere Jahre werden nicht gerechnet.

**Regeln:** Alle festen Bausteine und 300 mit `testbetrieb.fresh` gewürfelte Regeln (Startwert 2026) sind die Eltern. Jede bekommt ein mit
`testbetrieb.sharpen` geschärftes Kind. Die Kinder stehen also vorher fest, niemand wählt sie nach dem Ergebnis aus.

**Trades und Vorsprung:** Wie im Bot, `levels.Planner` mit 2:1, höchstens 8 % Stop-Abstand, 0,34 % Kosten. Vorsprung = Ergebnis nach Kosten minus alle
Indexaktien in denselben Tagen. Gemessen je Regel und Marktlage.

**Vergleich zweier Gruppen:** Je Quartal und Marktlage der Unterschied im Vorsprung je Trade, dann über die Quartale gemittelt. Der t-Wert
rechnet mit Quartalen. „Bestätigt“ heißt immer: Unterschied über null, t ≥ 3 und beide Hälften (2008 bis 2015, 2016 bis 2023) über null.

**Frage 1, Fortsetzung:** Jedes Jahr ab 2008 werden die Regeln je Marktlage nach dem Vorsprung der fünf Jahre davor geordnet (nur bis dahin
verkaufte Trades, mindestens 100). Schneidet das vordere Zehntel im Folgejahr besser ab als das hintere, und besser als alle?

**Frage 2, Schärfen:** Sind die Kinder der acht vorderen Eltern im Folgejahr besser als die Kinder aller Eltern?
Falls nicht, bevorzugt der Bot die vorderen Eltern nicht mehr.

**Frage 3, Aussortieren:** Die Aktien werden zufällig in Gruppen zu 17 geteilt, so viele überwacht der Bot. Jede Gruppe beobachtet ein Jahr
lang. Sind Regeln, die danach bei mindestens 30 Trades vor dem Markt liegen, im Folgejahr auf den übrigen Aktien besser als die dahinter?
Dieselbe Rechnung mit allen Aktien. Nur wenn sie mit allen klappt und mit 17 nicht, lohnt es sich, mehr Aktien zu beobachten.

**Nebenbei, ohne Urteil:** Was verdient das vordere Zehntel im Folgejahr nach Kosten gegen den Markt?

**Grenzen:** Kurse ausgeschiedener Aktien fehlen teilweise. Die festen Bausteine wurden auf diesen Jahren schon angesehen, die gewürfelten nicht.

## Ablauf

```bash
python test_versuche.py      # Selbsttest mit künstlichen Kursen
python versuche.py ORDNER    # ORDNER mit kurse/ und mitglieder.json, rund eine halbe Stunde
```
