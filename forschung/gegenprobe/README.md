# Gegenprobe: neue Aktien für die Ideen der KI

Die KI entwickelt Strategien auf 35 bekannten Aktien ab 2017. Wer dort lange genug sucht, findet immer etwas, das nur dort stimmt. Deshalb rechnet
der Bot jede Vermutung und jede Strategie sofort auf 200 anderen Aktien des S&P 500 nach, von 2003 bis 2023 (`src/trbstfa/gegenprobe.py`).

## Anlegen

```bash
python forschung/gegenprobe/bauen.py QUELLE ZIEL
```

`QUELLE` ist der Ordner von `laden.py` mit `kurse/` und `mitglieder.json`, `ZIEL` der private Ordner `data/gegenprobe` des Bots. Kurse gehören nicht ins
Repo. Gebraucht wird numpy. Ohne den Ordner forscht die KI wie bisher, nur ohne Gegenprobe.

Gezogen wird zufällig mit festem Startwert. Eine Aktie zählt nur, solange sie im Index war. Der Anstieg vor der Aufnahme ist bloß Vorlauf.

## Regeln

- **Hält auch auf neuen Aktien:** Vorsprung nach Kosten über null und p höchstens 0,05, in der Werkstatt und hier.
- **Nicht bestätigt:** in der Werkstatt auffällig, hier nicht. Dann bleibt auch die Schlussprüfung zu, wenn der Vorsprung hier nicht über null liegt.
- **Nach Kosten belegt hinter dem Markt** (p ab 0,95): wird kein Experiment im Paper-Trading, das Ergebnis steht ja schon fest.
- **Zu selten:** Ein Experiment, das in 60 Tagen keine 5 Trades erwarten lässt, startet nicht. Der Testbetrieb würfe es ohne Ergebnis hinaus.

## Welche KI forscht besser?

Festgelegt am 29.12.2026, vor der ersten Runde:

- **Maß:** Vorsprung je Trade der Strategien einer KI auf den neuen Aktien, nach Kosten, jede Strategie einmal, ab 30 Trades. Was die KI selbst über
  ihre Arbeit schreibt, zählt nicht.
- **Ablauf:** Claude Code und Codex forschen abwechselnd, jede mindestens drei Runden, im selben Versuchsbuch und mit denselben Werkzeugen.
- **Danach** wählt der Bot selbst (`assistant/forscher.py`): meist die bessere, je nach Unsicherheit auch wieder die andere.
- **Ein Unterschied gilt erst als belegt,** wenn er größer ist als das Doppelte seines Standardfehlers. Sonst steht im Ergebnis „kein Unterschied
  nachweisbar“.

Nachtrag vom 29.12.2026, nach vier von sechs Runden. Am Maß ändert sich nichts, nur an der Zählung:

- Eine Strategie zählt für die KI, die sie zuerst gerechnet hat. Claude hatte eine Idee nachgerechnet, die Codex am Mittag ohne Vermerk eingetragen
  hatte, und bekam deren Verlust angeschrieben (-0,18 % statt -0,01 % im Schnitt, bei vier und drei Strategien).
- Das Versuchsbuch passte nicht mehr in eine Antwort, ältere Versuche fehlten darin. Die ersten sechs Runden liefen für beide unter denselben
  Bedingungen zu Ende. Runden danach nutzen das neue Werkzeug und werden im Bericht getrennt genannt.

Nachtrag vom 29.12.2026, nach 18 Runden: Jede Strategie zählt jetzt nach ihrer Genauigkeit statt gleich viel. Anlass war eine seltene Regel von Codex mit
+1,71 % aus 184 Trades, die im einfachen Mittel so viel wog wie eine mit 3.000 Trades. Mit ihr lag Codex bei +0,16 % und Claude bei -0,05 %, ohne sie Codex
bei +0,04 %. Wer eng filtert, bekommt stärker streuende Ergebnisse und läge damit öfter durch Glück vorn. Belegt war und ist kein Unterschied.

## Grenzen

Für rund 350 frühere Indexfirmen fehlen Kurse, vor allem für ausgeschiedene. Käufe nach Abstürzen sehen dadurch auch hier etwas zu gut aus. Je mehr
Versuche gegen dieselben 200 Aktien laufen, desto eher besteht einer durch Glück. Deshalb bleiben die Jahre ab 2024 als letzte Prüfung zu.

Was alle Aktien zugleich trifft, wiederholt sich auf anderen Aktien fast von selbst. Dafür gibt es [frühere Jahre](../frueher/README.md).
