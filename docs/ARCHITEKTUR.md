# Architekturentscheidungen

Stand: 2026-12-20, entschieden von Fabian und Stanislaus.

1. **Einzelanwender zuerst.** Jeder betreibt den Bot mit eigenem Konto und eigenem Geld.
   Ein gemeinsamer Topf mit Geld Dritter ist erst später ein Thema und in Österreich
   konzessionspflichtig (FMA).
2. **Aktien zuerst**, Broker-Empfehlung Interactive Brokers (API, Paper-Konto, niedrige Gebühren;
   in Österreich nicht steuereinfach, daher eigener Steuerbericht).
3. **KI als Gehirn, Bot als Ausführer.** Die KI des Anwenders (anbieterunabhängig) liefert
   Vorschläge; Ausführung nur deterministisch nach Risikoprüfung.
4. **Stufen:** Backtest → Paper-Trading → Live erst nach ausdrücklicher Freigabe durch den Anwender.
5. **Netto zählt:** Gebühren, Spread und Slippage werden vor jedem Trade geprüft.
6. **Buchführung und Steuerbericht** für Österreich sind Teil des Bots.
7. **Betriebsmodi:** Einzelaktien, Portfolio, Fondsmodus. Reihenfolge: erst Portfolio und Einzelaktien.
8. **Lizenz:** PolyForm Noncommercial 1.0.0.
9. **Vier Ebenen** (23.12.2026): Auftraggeber (Mensch oder eine KI in seinem Auftrag), Denker (starkes Modell, läuft ab und
   zu), Entscheider (günstiges Modell fürs Tagesgeschäft), Mathematik. Der Denker darf Strategien, Stellschrauben und
   Anweisungen selbst ändern. Risikostufe, Verlustgrenze und Konto bleiben beim Menschen.
10. **Eine App, und darin das Gespräch:** Der Befehl `trading-bot` öffnet Übersicht, Portfolio, Chart, Verlauf, Strategie, Einstellungen und Chat in
    einem Fenster. Wünsche des Anwenders laufen über das Gespräch, nicht über immer mehr Schalter. Terminal und App nutzen dieselben Daten.
    Auf dem Mac ist das Fenster eine eigene kleine App (`macapp.py`, `mac/Fenster.swift`), die nur anzeigt und meldet. Sie gehört zu genau einem
    Ordner des Bots, damit Kopien und Probeläufe den Anwender nicht mit erfundenen Zahlen erschrecken.
11. **Grundregel 2:1** (23.12.2026): Kein Kauf, dessen Ziel weniger als das Doppelte des möglichen Verlusts bringt.
12. **Schlüssel** liegen im Schlüsselbund des Macs, sonst in einer Datei, die nur der eigene Benutzer lesen kann. Die KI kommt nicht heran.
13. **Broker wechselbar** (23.12.2026): Jeder Broker steckt hinter derselben Schnittstelle und hat sein eigenes Konto. Welcher gilt, steht nur in
    `config.toml`, wechseln kann nur der Mensch.

Ausführliche Recherche: https://claude.ai/artifact/4Rx6tEn6jNUFxkvyY7CPr3 (Claude Doc der Projektmitglieder)

## Vier Ebenen: wer was tut

| Ebene | Aufgabe | Läuft | Code | Darf nicht |
| --- | --- | --- | --- | --- |
| Auftraggeber | Mensch oder KI wie Claude Code und Codex sagt, was er will | bei Bedarf | Oberfläche | – |
| Denker | starkes Sprachmodell, entwickelt Strategien, stellt Entscheider und Bot ein, kontrolliert | ab und zu | `assistant/`, `tuning.py` | Risikostufe, Verlustgrenze oder Echtgeld selbst ändern |
| Entscheider | kleines lokales Entscheidungsmodell, wählt bei neuen Nachrichten eine von acht Antworten | bei jeder neuen Nachricht | `decider.py`, `shadow.py` | Text erfinden, ohne zweite Quelle auf eine Nachricht handeln |
| Berater | Mathematik: übliche Schwankung, auffällige Tage | vor jeder Entscheidung | `advisor.py` | Richtung vorhersagen (im Test durchgefallen) |

Darunter führt der Bot aus (`engine.py`, `risk.py`, `broker/`): Er hält sich stur an die Regeln, prüft jede Order auf Risiko und Kosten und
schreibt alles mit.

**Broker** (`broker/`): Alle führen dasselbe Buch (`base.py`), nur die Herkunft der Ausführungen unterscheidet sich. `paper.py` rechnet sie aus,
`ibkr.py` übernimmt sie von Interactive Brokers. Der Broker ergibt sich aus dem Ordner des Kontos (`paths.py`): `state` ist Paper Trading und
öffentlich, `data/konten/<Broker>` ist privat. Getrennte Journale passen auch zur Steuer, der gleitende Durchschnittspreis gilt je Depot. Ist ein
Broker nicht erreichbar, fällt nur der Durchlauf aus. Ein neuer Broker braucht ein Profil (`profiles.py`: Gebühren, Steuer, was er nicht darf), eine
Klasse mit `update_price` und `place_order` und eine Zeile in `accounts.open_broker`.

**Wie der Denker Strategien entwickelt** (`werkstatt.py`, `gegenprobe.py`, `assistant/forschung.py`, `assistant/versuchsbuch.py`): Vermutung aufschreiben, mit
`bedingung_pruefen` nachmessen, Regel bauen und in Varianten rechnen, vormerken, Lehre festhalten. Damit er sich dabei nicht selbst täuscht, gilt:
- Er sieht beim Entwickeln nur Kurse vor 2024. Die Jahre danach öffnet jede Strategie genau einmal, in der Schlussprüfung beim Vormerken. Das Datum
  steht fest, eine mitwandernde Grenze würde Prüftage nach und nach verbrauchen.
- Verglichen wird mit dem Markt in denselben Tagen (alle anderen Aktien im Mittel), dazu dem üblichen Abstand der Aktie zum Markt. Sonst sähe im
  steigenden Markt jede Regel gut aus und jede Erholung nach einem Einbruch wie ein Fund.
- Jeder Versuch wird sofort auf 200 Aktien nachgerechnet, auf denen niemand entwickelt (`gegenprobe.py`). Was dort nicht hält, war Zufall und kommt
  nicht in die Schlussprüfung. Was dort nach Kosten belegt hinter dem Markt liegt, wird auch kein Experiment.
- Ein Experiment startet nur, wenn reines Glück höchstens in einem von vier Fällen so gut wäre, auf den eigenen und auf den neuen Aktien (`MAX_GLUECK`,
  Vorgabe des Anwenders). Das ist der Einlass zum Ausprobieren, kein Beleg.
- Vermutungen, die mit Schlusskursen auskommen, werden zusätzlich auf 49 Branchen von 1946 bis 2002 gerechnet (`data/frueher`): andere Jahre statt nur
  anderer Aktien. Das steht im Urteil, sperrt aber nichts.
- Neben dem Kurs kann er messen, wann eine Firma etwas gemeldet hat und ob Vorstände kaufen (`data/meldungen.json`, angelegt mit
  `forschung/meldungen`), und die Aktie mit ihren Wettbewerbern vergleichen (`data/branchen.json`, `forschung/branchen`). Der Bot selbst bekommt das beim
  Handeln noch nicht, solche Regeln lehnt er deshalb ab.
- Zu einer Vermutung gehört eine Kontrolle: dieselbe Lage ohne den vermuteten Grund, etwa derselbe Kursverlust an anderen Tagen. Ist der Abstand
  zwischen beiden nicht größer als Zufall, trägt der Grund nichts bei. Hier zählt jedes Jahr einmal. Eine zweite Kontrolle zur selben Bedingung zählt als
  neuer Versuch, sonst ließe sich eine passende suchen.
- Trades desselben Quartals zählen zusammen als ein Fall, weil Aktien gemeinsam fallen und steigen.
- Alle Versuche stehen privat in `data/versuche.jsonl`. Ihre Zahl verschärft jedes weitere Urteil und geht mit der Idee ans Labor.
- Was nur einleuchtet, geht als Experiment ins Paper-Trading (`experiment_starten`), auf Wunsch nur in einer Marktlage. Dort zählen Kurse, die
  noch niemand kennt. Die Schlussprüfung bleibt dafür zu, ein Experiment verbraucht sie nicht. Es muss oft genug kaufen, sonst endet es ohne
  Ergebnis. Bis zum Start am Abend kann der Denker es zurückziehen (`idee_zurueckziehen`).
- Das Versuchsbuch zeigt jeden Versuch in einer Zeile und passt immer ganz in eine Antwort (`PLATZ`). Einzelheiten holt `suche`.
- Zu jedem Versuch gehören zwei Sätze: die Lehre für die nächste Idee der KI und dieselbe in Alltagssprache für den Menschen. Vergisst die KI sie, fragt die
  Forschungsrunde nach. Ältere trägt `trbstfa think lehren` nach.

Welche KI forscht, entscheidet `assistant/forscher.py`: Jeder Versuch merkt sich, von wem er stammt. Zuerst bekommen alle Abos gleich viele Runden,
danach forscht meist die KI, deren Strategien auf den neuen Aktien mehr taugten. Der Anwender kann mit `--mit` selbst wählen.

An 100 Märkten aus reinen Zufallskursen schlug die 5-%-Schwelle bei Bedingungen in 5,2 % der Fälle an, bei
Strategien samt Kosten in 2 %. `tests/test_werkstatt.py` prüft das in klein mit.

Eine Nachricht nimmt diesen Weg: neue Schlagzeile, Vorfilter nach Firmenname, Entscheider mit Terminen und Rat des Beraters, bei Bedarf
Suche nach weiteren Meldungen, feste Schranken, Mitschrift. **Der Entscheider läuft zuerst im Schatten:** Seine Antwort wird neben die der heutigen
Nachrichtenprüfung geschrieben, ausgeführt wird sie nicht. Nach 1, 5 und 20 Handelstagen trägt der Bot nach, was der Kurs machte.

**Weltnachrichten** (`world.py`) nennen oft keine Firma und treffen trotzdem viele Aktien. Der Entscheider sortiert sie in Sekunden und sagt
für jede Aktie des Bots: leidet, profitiert oder nicht betroffen. Wichtige Ereignisse gehen als Auftrag an den Denker. Er prüft die Folgen beim
nächsten Rundgang weiter, auch für Aktien, die der Bot noch gar nicht beobachtet. Welches Ereignis welche Branche trifft, steht absichtlich
nirgends im Code. Auch das läuft zuerst im Schatten. Die Schlagzeilen kommen von Google News und aus der offenen
Artikelliste des [GDELT Project](https://www.gdeltproject.org) (`gdelt.py`), aus der nur zählt, was mehrere Häuser gleichzeitig melden.

## Wie der Bot lernt

Der Bot lernt nicht aus einzelnen eigenen Trades, dafür sind es zu wenige. Jeden Abend rechnet `lernen.py` alle Strategien seit dem Start auf
allen überwachten Aktien nach und vergleicht jeden Trade mit dem S&P 500 in denselben Tagen. `wissen.json` bringt dasselbe für 2003 bis 2026 als
Vorwissen mit. Daraus folgt je Strategie und Marktlage der Stand: `erprobung` (unbewiesen), `bewaehrt` oder `pausiert` (nachweislich schlechter).
Das Labor nimmt keine pausierten auf, der Bot kauft damit nicht. Beobachtet werden sie weiter, damit sie das Gegenteil beweisen können.
Solange nichts bewährt ist, läuft der Testbetrieb (`testbetrieb.py`): Er entwirft je Marktlage Versuche, wandelt vorhandene ab und wirft
schwache hinaus. Der Bot kauft im Paper-Trading reihum danach, immer mit Grundregel 2:1 und Risikoprüfung, nie mit Echtgeld (`Broker.spielgeld`).
Hinein kommt nur, was die Glücksgrenze hält (`glueck.py`): In den Jahren vor 2024 darf das Ergebnis zu höchstens 25 % auch Zufall sein
(`werkstatt.MAX_GLUECK`), gemessen wie in der Werkstatt. Dasselbe gilt fürs Repertoire. Die Zahl gilt je Strategie. Da der Bot Hunderte
Entwürfe durchsieht, sind unter den bestandenen trotzdem viele Glückstreffer, die Grenze ist kein Beweis. Die Zahlen merkt sich `data/glueck.json`.
Weil unter Hunderten Versuchen immer einer gut aussieht, zählt für „bewährt“ nur, was nach dem Start eines Versuchs geschah.
`learn.gelernt` macht daraus Sätze mit Beleg für App, Terminal und KI. In `state/lernbuch.json` stehen nur Mittelwerte und Prozentwerte, keine Kurse.

## Einspielen

`einspielen.py` bringt eine neue Fassung von `origin/main` zum laufenden Bot, ohne KI. Er braucht zwei getrennte Ordner: den **Ordner des
Bots** mit `state`, `data`, `config.toml` und `logs`, und den **Programmordner**, den nur dieser Dienst anfasst:

```
<Programmordner>/
  quelle/               Klon zum Holen, daraus läuft nichts
  fassungen/<Commit>/   eine Fassung samt eigener .venv, nach dem Bau unverändert
  aktuell  -> fassungen/<Commit>   daraus läuft der Bot
  dienst   -> fassungen/<Commit>   daraus läuft der Einspieldienst: die zuletzt bestätigte Fassung
```

Ein Lauf: nur vorwärts, neue Fassung samt Paketen in ihren Ordner bauen, Tests in einer Wegwerfkopie ohne Zugänge. Erst dann, nur
außerhalb der Handelszeit, **steht der Bot kurz**: Er hält während jedes Durchlaufs eine Sperre, der Dienst wartet auf sie (höchstens
10 Minuten) und der Bot danach auf ihn. In dieser Pause sichert der Dienst (`rsync --link-dest`, ohne `.venv` und `data/app.json`, höchstens
10 Minuten, Bücher und Journale müssen in der Kopie lesbar sein), vergleicht Portfolios und Einstellungen, liest die Uhr noch einmal, setzt
`aktuell` um und startet den Dienst neu. Dann höchstens 150 s auf einen Durchlauf warten, den der neue Bot selbst mit geprüften Kursen
gebucht hat, und Portfolios aller Konten und Einstellungen vergleichen. Die zweite Kopie läuft erst danach.

- **Rückweg:** Geht nach dem Umstellen etwas schief, zeigt `aktuell` wieder auf die letzte bestätigte Fassung, und die fehlgeschlagene wird
  erst mit einer neueren erneut versucht. Läuft auch die alte nicht sauber, steht `BOT PRÜFEN` im Protokoll, und jeder weitere Lauf versucht
  zuerst sie wieder, ebenso nach einem abgebrochenen Wechsel. Nur `sichern` startet nichts neu, sondern meldet den offenen Wechsel. Alte
  Fassungen bleiben mit ihren Paketen liegen, der Rückweg braucht kein Netz. Der Dienst ändert und löscht in ihnen nichts, auch keine
  Änderungen von Hand. Die Daten spielt er nie zurück und Sicherungen löscht er nie.
- **Zeit:** Zwischen 15:30 und 22:45 Uhr an Werktagen (und solange die US-Börse offen ist) rührt er den Bot nicht an.
- **GitHub:** Der Zweig `betrieb` steht auf der bestätigten Fassung. Lässt er sich nicht setzen, endet der Lauf mit Fehler und jeder
  weitere holt es nach. Die Vertretung klont ihn, solange es ihn nicht gibt `main`.
- **Platz:** Jede Fassung belegt ihren eigenen Ordner samt Paketen. Nicht mehr benötigte löscht der Mensch.

Alles, was der Dienst tut, steht in `data/einspielen.log`.

### Einrichten

1. `einrichten` aus einem beliebigen Klon mit dieser Datei aufrufen, am besten mit dem Python der bisherigen Umgebung, dann bekommt die neue
   dieselben Zusätze (Sprache, IBKR). Der laufende Bot bleibt dabei unberührt.
2. Den alten Bot-Dienst anhalten (`launchctl bootout gui/$(id -u)/at.trbstfa.watch`): Er kennt die Pause noch nicht.
3. In seiner plist das Programm auf `<Programmordner>/aktuell/.venv/bin/python -m trbstfa watch …` setzen, Arbeitsordner und `--state`
   bleiben im Ordner des Bots. Einmal `lauf --modus sichern`.
4. Wieder laden: `launchctl bootstrap gui/$(id -u) <Datei>`.

```bash
P=<Programmordner>; B=<Ordner des Bots>
PYTHONPATH=<Klon>/src <bisheriges Python> -m trbstfa.einspielen --programm "$P" --bot "$B" einrichten <Adresse des Repositorys>
# danach immer aus `dienst`
einspielen() { "$P/dienst/.venv/bin/python" -m trbstfa.einspielen --programm "$P" --bot "$B" "$@"; }
einspielen lauf --modus abends     # oder samstags, oder sichern (nur Sicherung)
einspielen zurueck                 # Rückweg von Hand, auch mit Commit und ohne GitHub; nach einem Abbruch zur letzten bestätigten
```

Sicherungen liegen in `<Ordner des Bots>-Sicherungen` (sonst `--sicherungen`). `--privat-ziel <Ordner>` legt nach jedem Lauf zusätzlich
Gespräche, Gedächtnis, Versuchsbuch, Trainingsdaten und eigene Vorgaben aus `data` dort ab, sonst nichts: keine Konten, Zugänge, Dashboard,
`config.toml` oder den Namen aus dem Profil. Mit einem Brokerkonto bleiben auch die Trainingsdaten hier, weil dessen Depot darin steht. Der
tägliche Start um 22:50 Uhr steht als launchd-Vorlage in `src/trbstfa/mac/einspielen.plist`. Nach einem Rückweg von Hand bleiben die
verlassene Fassung und der damalige `main` gesperrt, bis `main` weitergeht. Ohne neue Tests geht er nur auf Fassungen, die schon bestätigt
liefen.
