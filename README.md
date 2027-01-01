# TRBSTFA – Trading-Bot für Aktien

TRBSTFA ist ein automatisierter Aktien-Trading-Bot für Einzelanwender. Jeder lädt
ihn selbst herunter und betreibt ihn mit eigenem Broker-Konto und eigener KI.

> **Risikohinweis:** Handel mit Wertpapieren kann zum Totalverlust führen. Dieser
> Bot verspricht keine Gewinne. Er ist keine Anlageberatung. Nutzung auf eigene
> Verantwortung. Der aktuelle Stand unterstützt nur Backtest und Paper-Trading.

## Grundprinzip: KI denkt, Bot handelt

```
Marktdaten + News ──> KI-Gehirn (Claude, OpenAI, lokal …) ──> Vorschlag (JSON)
                                                                  │
                     Journal <── Ausführung (Broker) <── Risikoprüfung (feste Regeln)
                        │
                        └──> Steuerbericht Österreich (E1kv)
```

- **KI-Gehirn** (`src/trbstfa/brain/`): austauschbar über Adapter. Die KI liefert
  nur Vorschläge in einem festen Format und hat nie Zugriff auf das Konto.
- **Risikoprüfung** (`risk.py`): Positionsgröße, Pflicht-Stop-Loss,
  Tagesverlustgrenze, Mindestzuversicht und Gebührenregel (erwarteter Gewinn
  muss ein Vielfaches der Gesamtkosten sein).
- **Ausführung** (`broker/`): Paper Trading mit Gebühren und Slippage oder das
  Papierkonto von Interactive Brokers. Jederzeit wechselbar, siehe [Broker](#broker).
- **Journal** (`journal.py`): jede Ausführung mit Gebühren und EUR-Tageskurs.
- **Steuerbericht** (`tax_at.py`): gleitender Durchschnittspreis, Gebühren nicht
  steuerwirksam, Summen für E1kv-Kennzahlen 994, 892, 863, 998. Vorlage für den
  Steuerberater, keine Steuerberatung.

## Betriebsmodi

| Modus | Ziel |
| --- | --- |
| `single_stock` | Einzelaktien-Trading, kurzfristig |
| `portfolio` | Langfristiger Portfolioaufbau |
| `fund` | Fondsmodus im Hedgefonds-Stil mit eigenem Geld (folgt) |

## Schnellstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
cp config.example.toml config.toml        # config.toml wird nie eingecheckt
trbstfa check-config
pip install pytest && python -m pytest -q tests
```

Welcher Zugang wofür reicht (lokales Modell, ChatGPT-Abo, Claude Code, API-Schlüssel),
steht unter [Sprachmodell anbinden](#sprachmodell-anbinden). Wohin ein Schlüssel kommt, steht unter [Schlüssel](#schlüssel).

## Die App

```bash
pip install -e ".[cli]"
trading-bot
```

`trading-bot` öffnet ein Fenster mit Übersicht, Portfolio, Chart, Verlauf, Strategie und dem Gespräch mit dem Denker. Das
Terminal kann danach zu, die App läuft im Hintergrund weiter. `trading-bot stop` beendet sie, der Handel läuft in seinem
eigenen Dienst weiter. Sie ist nur auf diesem Rechner erreichbar.

**Auf dem Mac ohne Terminal:** `trading-bot einrichten` legt TRB-STFA einmalig als richtige App in die Programme, mit eigenem Fenster und Symbol.
Danach genügt ein Klick. Auch die Mitteilungen des Bots kommen dann von ihr, und ein Klick darauf öffnet sie in der App. Gebaut wird sie auf deinem
Rechner, dafür braucht es die Entwicklerwerkzeuge von Apple (`xcode-select --install`).

Im Gespräch sagst du in eigenen Worten, was du vorhast: Betrag, Ziel, Zeit, wie viel Verlust du verkraftest. Der Denker
rechnet nach, was realistisch ist, und legt dir passende Einstellungen vor. Wirksam werden sie erst, wenn du zustimmst,
ab Stufe 7 mit einer zweiten Bestätigung. Notizen aus dem Chart beantwortet er, solange die App läuft.

Diktieren statt tippen: Liegt auf dem Mac schon ein mlx-whisper mit Modell, benutzt die App es ohne Einrichtung. Sonst geht
es nach `pip install -e ".[sprache]"` und einmal `python -m trbstfa.assistant.transcribe`, das ein Sprachmodell lädt (rund
1,6 GB). Die Aufnahmen bleiben auf dem Rechner.

`trading-bot chat` zeigt dieselben Bereiche direkt im Terminal: Tab wechselt den Bereich, `/` zeigt alle Befehle.
Alle Befehle gehen mit `trading-bot` und mit `trbstfa`.

### Vier Ebenen

1. **Auftraggeber:** du, oder eine KI wie Claude Code oder Codex in deinem Auftrag.
2. **Denker:** ein starkes Modell. Es entwickelt Strategien, stellt die Mathematik je Aktie ein (Positionsgröße, Stop,
   Kursziel), schreibt die Anweisungen der kleineren Modelle und kontrolliert die Ergebnisse. Was es ändert, steht mit
   Grund im Verlauf.
3. **Entscheider:** ein schnelles, günstiges Modell fürs Tagesgeschäft (folgt).
4. **Mathematik:** Indikatoren, Backtest, Risikoprüfung. Der Bot führt nur aus.

Verlustgrenzen, Risikostufe und Konto kann keine KI ändern. Sie kann es vorschlagen, bestätigen muss ein Mensch.

Mit `trbstfa think` schickst du den Denker auf einen Rundgang: Er sieht sich alles an, testet Ideen, stellt nach und
berichtet. Mit `trbstfa think forschen` (in der App „Strategie entwickeln“) entwickelt er eine Strategie: Er stellt eine Vermutung auf, misst sie
an Kursen vieler Aktien nach, rechnet sie auf Aktien gegen, die er beim Entwickeln nie sieht, und hält jede Lehre in seinem Versuchsbuch fest.
Welche KI dabei forscht, wählt der Bot nach ihren bisherigen Ergebnissen, oder du mit `--mit claude` oder `--mit codex`. Neue Regeln müssen einmal auf den
Jahren ab 2024 bestehen, die beim Entwickeln verdeckt sind, und danach im Labor. Soll beides täglich nach dem Tagesabschluss von selbst laufen,
setze in `config.toml`:

```toml
[thinker]
enabled = true
```

Damit erlaubst du ihm, dein Sprachmodell einmal am Tag ohne dein Zutun zu benutzen.

### Sprachmodell anbinden

In der App unter KI, Anbieter. Dort schaltest du jeden Zugang an oder aus, legst die Reihenfolge fest und wählst das Modell,
getrennt für Gespräch und schnelle Entscheidungen. Es antwortet der oberste, der eingeschaltet und bereit ist. Ist sein
Kontingent aufgebraucht oder ist er nicht erreichbar, macht der nächste im selben Gespräch weiter. Im Terminal geht die
Auswahl mit `/modell`.

| Zugang | Gespräch | Täglicher Rundgang | Kosten | Anfangs |
| --- | --- | --- | --- | --- |
| Claude Code | ja | nein | zählt auf dein Claude-Abo | an |
| Codex | ja | ja | zählt auf dein ChatGPT-Abo | an |
| ChatGPT ohne Codex | ja | ja | zählt auf dein ChatGPT-Abo | an |
| Lokales Modell (Ollama) | ja | ja | keine | an |
| Claude oder OpenAI über die API | ja | ja | nach Verbrauch | aus |

- Claude Code und Codex installiert die App auf Knopfdruck und sucht einmal am Tag nach Updates. Sind sie schon da, nimmt
  sie die vorhandenen, auch das Codex aus der ChatGPT-App.
- Du meldest dich im Programm des Anbieters an, nicht bei TRB-STFA. Die App liest keine Anmeldedaten anderer Programme. Sie
  startet das unveränderte Programm, mit eigener Beschreibung und nur den Werkzeugen des Bots. So verlangen es die
  [Regeln von Anthropic](https://code.claude.com/docs/en/legal-and-compliance).
- Wer lieber direkt im Programm des Anbieters arbeitet: `trbstfa agent claude` oder `trbstfa agent codex`.
- Claude über die API: `ant auth login` oder ein [Schlüssel](#schlüssel) für Claude, `ant` installieren:
  https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart. Claude Opus 5.6 setzt voraus, dass Anthropic die
  Daten 30 Tage aufbewahren darf.
- Der Abschnitt `[brain]` in `config.toml` (Nachrichten und Ideen im Dauerbetrieb) braucht weiterhin ein lokales Modell
  oder einen API-Schlüssel. Er nimmt den Schlüssel, dessen Namen `api_key_env` nennt, für Claude also
  `api_key_env = "ANTHROPIC_API_KEY"`. Andere Namen gehen nur als Umgebungsvariable.

### Schlüssel

Schlüssel trägst du in der App unter Profil und Einstellungen ein: für Claude, OpenAI, OpenRouter, Twelve Data und ntfy.

- Auf dem Mac liegen sie im Schlüsselbund. Sonst liegen sie in der Datei `~/.config/trbstfa/schluessel.json`, die nur
  dein Benutzer lesen kann.
- Umgebungsvariablen gehen weiterhin und haben Vorrang (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`,
  `TRBSTFA_TWELVEDATA_KEY`, `TRBSTFA_NTFY_TOPIC`).
- Das Programm schreibt sie nie ins Repository, in den Ordner `state` oder in die `config.toml`. Die KI kommt nicht an
  sie heran.
- Schreib keinen Schlüssel ins Gespräch. Sieht eine Eingabe nach einem Schlüssel aus, schickt die App sie nicht ab.

### Von einer anderen KI bedienen lassen

Alles geht auch ohne Oberfläche:

```bash
trbstfa tool                                  # alle Werkzeuge mit Schema als JSON
trbstfa tool depot                            # eines aufrufen
trbstfa tool kurse '{"symbol": "AAPL"}'
trbstfa ask --json "Was würdest du ändern?"   # den Denker fragen
trbstfa mcp                                   # Werkzeuge über MCP bereitstellen
trbstfa confirm                               # wartenden Vorschlag bestätigen, nur ein Mensch am Terminal
```

Gedächtnis, Notizen, Ideen und die Berichte des Denkers liegen lokal im Ordner `data` neben `state` und werden nie nach GitHub geschoben.

## Strategie-Labor und Paper-Trading

```bash
trbstfa lab --state state          # Repertoire entwickeln, prüfen, verbessern
trbstfa paper-step --state state   # einen Handelstag mit Spielgeld verarbeiten
```

- **Marktlagen:** aufwärts, abwärts, seitwärts, volatil (`regime.py`). Für jede Lage
  sucht das Labor eine eigene Strategie, sodass ein Repertoire entsteht.
- **Entwickeln und prüfen:** Rund 60 Kandidaten aus vier Familien (Trendfolge,
  RSI-Rücksetzer, Ausbruch, RSI mit Trendfilter) werden auf 70 % der Historie
  bewertet und auf den letzten 30 % geprüft. Die Reihenfolge der Kandidaten ergibt
  sich aus ihrem Abschneiden über alle Aktien zusammen, nicht über eine einzelne
  (die Backtest-Studie zeigte, dass Einzelsieger im Test kaum besser als Zufall sind). Übernommen wird nur, was dort netto
  im Plus ist und ein spürbar besseres Rendite-Risiko-Verhältnis als
  Kaufen-und-Halten hat (Gleichstand reicht nicht).
- **Eigene Regeln der KI:** Im Gespräch kann die KI Kurse, Durchschnitte, RSI, Ichimoku, Fibonacci und mehr frei
  verknüpfen (`rules.py`), auch Kalender, Bewegung über Nacht und Schwankung. Den Vergleich mit dem Gesamtmarkt kann sie messen,
  der Bot handelt ihn noch nicht. Solche Regeln übernimmt das Labor nur, wenn sie auch auf älteren Jahren bestehen, weil bei
  vielen Versuchen sonst irgendwann eine zufällig gut aussieht. Danach handelt der Bot sie wie jede andere.
- **Verbessern:** Vom Gewinner werden Varianten getestet. Eine Variante ersetzt
  ihn nur, wenn sie im Training und im Test besser ist.
- **Falsche Kurse:** Ein Kurssprung, der nach Aktiensplit oder falsch eingerechneter Kapitalmaßnahme aussieht, löst keinen Verkauf aus
  (`spruenge.py`). Ein echter Split ändert Stückzahl, Stop und Ziel im Papierdepot.
- **Verwerfen:** Jede Strategie wird bei jedem Laborlauf neu geprüft und fliegt
  raus, wenn sie nicht mehr besteht oder im Paper-Trading mehr als 5 % ihres
  Budgets verliert.
- **Lernen:** Alle Strategien laufen auf dem Papier mit, auf jeder überwachten Aktie, gemessen am S&P 500 in denselben Tagen
  (`lernen.py`). Was über viele Aktien nachweislich schlechter war als der Markt, kommt nicht ins Repertoire. Bisher ist keine
  Strategie nachweislich besser (`forschung/lernen/ERGEBNIS.md`).
- **Testbetrieb:** Solange nichts bewährt ist, probiert der Bot im Paper-Trading Versuche aus (`testbetrieb.py`), je Marktlage bis zu 24:
  vorhandene Strategien mit einer Zusatzbedingung und ganz neue Regeln, dazu die Ideen der KI. Schwache fallen heraus, neue rücken nach.
  Gehandelt wird nur, was in den Jahren vor 2024 zu höchstens 25 % auch Glück gewesen sein kann, ebenso im Repertoire (`glueck.py`).
  Damit genug Gelegenheiten zusammenkommen, prüft er nach Börsenschluss 26 weitere große Aktien. Wer dort ein Kaufsignal hat, wird am nächsten
  Tag live mit überwacht. Dass ein Versuch vorn liegt, sagt nichts über das nächste Jahr (`forschung/testbetrieb/ERGEBNIS.md`).
- **Dauerbetrieb:** `.github/workflows/paper-trading.yml` läuft Mo–Fr nach
  US-Börsenschluss auf GitHub-Servern, das Labor montags. Der Zustand (Repertoire,
  Paper-Konto, Journal, Berichte) liegt im Branch `paper-state`. Er ist öffentlich und enthält weder Schlagzeilen noch Kursreihen; das Dashboard liegt deshalb in `data/`.
- **Kursdaten:** Twelve Data, sobald ein [Schlüssel](#schlüssel) dafür da ist (in GitHub Actions das Repository-Secret
  `TRBSTFA_TWELVEDATA_KEY`). Der kostenlose Zugang mit 800 Abrufen am Tag reicht: Der Bot speichert Kurse zwischen und fragt zur
  Börsenzeit zuerst für Aktien im Portfolio. Rohstoffe, Volatilitätsindex und europäische Aktien fehlen dort. Ohne Schlüssel
  nutzt der Bot vorläufig die inoffizielle Schnittstelle von Yahoo Finance, deren Bedingungen automatische Abrufe nur mit
  Erlaubnis zulassen.

## Fahrplan

1. Grundgerüst: Konfiguration, KI-Adapter, Risiko, Paper-Broker, Journal, Steuerbericht ✔
2. Kursdaten, Backtest, Strategie-Labor mit Repertoire je Marktlage, Paper-Trading-Dauerlauf ✔
3. News und mehrere Timeframes (Event-Datenbank für historische News-Reaktionen), KI-Gehirn im Labor
4. Broker wechselbar ✔, Interactive Brokers im Papierkonto gebaut, mit einem echten Konto noch nicht erprobt
5. Strategie-Labor: Strategien automatisch erzeugen, im Backtest und Paper-Trading prüfen
6. Fondsmodus

Hintergrund und Recherche: siehe `docs/`.

## Sicherheit

- Keine Zugangsdaten im Repository. `config.toml`, `.env`, Journale und Berichte
  stehen in `.gitignore`.
- Live-Handel ist in dieser Version gesperrt (`trading_stage = "live"` wird abgelehnt).

## Einrichten

```bash
trbstfa setup     # fragt Startkapital, Risikostufe, Anlagehorizont und Sprachmodell ab, schreibt config.toml
```

## Broker

```bash
trbstfa broker                       # welcher Broker ist ausgewählt, welche gibt es
trbstfa broker vorschlag             # rechnet nach, welcher passt (--orders, --betrag, --absicherung …)
trbstfa broker pruefen               # Verbindung zu Interactive Brokers testen, ohne eine Order
trbstfa broker wechseln ibkr         # wechseln, zurück mit `wechseln paper`
```

In der App geht der Wechsel im Profil unter Handelsplattformen. Zu Interactive Brokers wechselt der Bot nur, wenn die Verbindung steht.

Jeder Broker hat sein eigenes Konto mit Portfolio, Journal und Verlauf. Beim Wechsel nimmt der Bot mit, was er gelernt hat, und rechnet alle
Strategien zuerst mit den Gebühren des neuen Brokers durch. Beim alten Broker kauft er nichts mehr. Was dort liegt, läuft bis zum Stop oder
Ziel weiter, mit `--verkaufen` verkauft er es, sobald die Börse offen ist. Paper Trading bleibt im Ordner `state`, alle anderen Konten liegen
privat in `data/konten`.

**Interactive Brokers, vorerst nur das Papierkonto.** Ein echtes Konto lehnt der Bot ab.

1. Konto bei Interactive Brokers eröffnen, dort das Papierkonto freischalten. Das macht jeder selbst.
2. IB Gateway ab Version 10.51 auf demselben Rechner installieren und mit „Paper Trading“ anmelden. Es muss dauernd laufen.
3. Unter Configure, Settings, API, Settings das Häkchen bei „Read-Only API“ entfernen. Der Port ist 4002.
4. Im Ordner des Bots `pip install -e ".[ibkr]"`, dann `trbstfa broker pruefen` und `trbstfa broker wechseln ibkr`.

Stop und Ziel liegen als Orders bei Interactive Brokers und gelten auch, wenn der Bot nicht läuft. Bitte dort nicht von Hand mit denselben Aktien
handeln, sonst pausiert der Bot diese Aktie. Er kauft nur in USD, tauscht keine Euro und arbeitet mit höchstens dem Startkapital aus den
Einstellungen. US-Fonds wie SH und PSQ darf er dort nicht kaufen, weil ihnen das Informationsblatt für die EU fehlt. Dividenden, Zinsen und Aktiensplits
stehen noch nicht im Buch des Bots.

## Lagebild, Nachkauf und fallende Kurse

- **Lagebild:** Das Sprachmodell nennt je Aktie, was es verfolgen will (Zulieferer, Kunden, Rohstoffe, geopolitische Themen). Der Bot holt dazu Kurse und Schlagzeilen (Yahoo, Google News), das Modell bewertet die Lage (positiv, neutral, negativ). „Negativ“ sperrt neue Käufe. Makrolage: Öl, Weizen, Gold, Erdgas, VIX, Zinsen, Euro.
- **Nachkauf bei Panik** (ab Stufe 6): Fällt eine Aktie ungewöhnlich stark ohne negative Meldung, kauft der Bot begrenzt nach: höchstens einmal je Position, höchstens die Hälfte der Cash-Reserve, Position höchstens 1,5-fach der normalen Grenze.
- **Fallende Kurse:** Vorerst nur Spot-Konten, deshalb inverse ETFs (SH, PSQ; für echten Handel aus der EU UCITS-Varianten nötig). Leerverkauf über Margin ist technisch vorbereitet, aber abgeschaltet.

## Risikoregler 1–10

In `config.toml` legt jeder Anwender `risk_level` fest. 1 ist sehr defensiv („Sparbuch“: nur ruhige Titel, kleine Positionen, enge Stops), 5 der Standard, 10 sehr spekulativ (auch hochvolatile Titel, große Positionen, weite Stops). Das Ziel bleibt auf jeder Stufe gleich: möglichst wenig Verlust bei möglichst hoher Rendite. Strategien werden deshalb nach Rendite je Prozent größtem Rückgang bewertet.

> **Risikohinweis:** Je höher die Stufe, desto wahrscheinlicher sind große Verluste bis hin zum Totalverlust des eingesetzten Geldes. Backtests und Paper-Trading garantieren keine künftigen Gewinne.

## Meldungen

Der Bot meldet Meilensteine (+5 %, +10 %, +15 % …) und ehrlich auch Verlustschwellen (−3 %, −5 %, −10 % …): als Mitteilung auf dem Mac, nachzulesen in der App, und optional als Push aufs Handy über die kostenlose App ntfy (ein langer, zufälliger Themenname, eingetragen wie ein [Schlüssel](#schlüssel)).

## Dauerbetrieb auf dem eigenen Rechner

```bash
trbstfa watch --state state --config config.toml --interval 300 --decide-minutes 60
```

- Mo–Fr 08:00–22:00 (Wien): alle 5 Minuten Kurs, stehende Orders (Stop-Loss und Kursziel) gegen Hoch und Tief seit der letzten Prüfung und neue Nachrichten. Stündlich entscheidet er neu über die Strategie.
- Jeder Kauf braucht ein Ziel von mindestens dem Doppelten des möglichen Verlusts. Der Stop liegt knapp unter dem Tief der letzten zehn Tage, das Ziel am nächsten Widerstand. Reicht der Platz nicht, kauft der Bot nicht und schreibt den Grund in den Bericht. Verkauft wird am Stop oder am Ziel (`levels.py`). Das Strategielabor prüft die Strategien mit genau diesen Trades.
- Ab 22:15 Tagesabschluss mit offiziellem Schlusskurs, danach Strategie-Labor mit Backtest-Gegenprüfung und, falls ein Sprachmodell angebunden ist, dessen Strategie-Ideen.
- Nachrichten: Der Bot fragt das Sprachmodell nur, wenn eine neue Schlagzeile die Firma im Titel nennt, und gibt Strategie, Zeitrahmen (Tageskerzen) und Bestand mit. „Neu prüfen“ wird nur vorgemerkt; das Labor rechnet die Aktie mit der nächsten Tageskerze zum Tagesabschluss neu. Sofort wirken nur Kaufsperre und Verkauf sowie ein Neustart nach einer Widerlegung. Widerlegungsschwellen ändern sich höchstens einmal je neuer Kerze, „Nachkaufen“ gilt nur für Aktien im Portfolio. Das Dashboard zeigt je Strategie die nächste Prüfung.
- Sprachmodell optional und kostenlos lokal, z. B. Ollama (`provider = "openai_compatible"`, `base_url = "http://localhost:11434/v1"`). Ohne Modell entscheidet eine Stichwortregel über Nachrichten.
- Liegt `state` in einem Git-Worktree des Branches `paper-state`, wird jeder Durchlauf gepusht. GitHub Actions springt nur ein, wenn der Rechner länger als 30 Minuten schweigt. Ein solcher Lauf prüft dann alle 15 Minuten, bis der Rechner eine Stunde durchgehend arbeitet oder die Börse schließt. Pünktlich ist GitHub nicht: Viele geplante Starts fallen aus, es kann Stunden dauern. Von Hand startet die Vertretung über den Workflow mit der Option `live`. Nach einer Pause von bis zu fünf Handelstagen holt der Bot die Prüfung von Stop und Ziel nach.
- Neue Fassungen kann ein Einspieldienst bringen (macOS): Er testet in einer Kopie, sichert, startet den Bot neu und geht bei einem Fehler zurück, siehe [docs/ARCHITEKTUR.md](docs/ARCHITEKTUR.md#einspielen). Die GitHub-Vertretung nimmt dann dieselbe Fassung (Zweig `betrieb`).

## Chart mit Trades, Zonen und KI-Modus

```bash
trbstfa chart --state state --symbol AAPL             # öffnet den Chart im Browser, läuft bis Strg+C
trbstfa chart --state state --export chart.html       # Datei ohne Server, z. B. fürs Handy
```

- **Trades:** Jeder Kauf und Verkauf steht als X auf dem genauen Ausführungskurs. Beim Heranzoomen kommen Hoch, Tief, Eröffnung und Schluss der Kerze dazu, darunter zeigt ein Balken, wo in der Tagesspanne ausgeführt wurde. Zeitrahmen: 1 Tag, 1 Stunde, 5 Minuten.
- **Automatisch eingezeichnet** (`zones.py`, feste Rechenregeln, keine KI): Widerstände und Unterstützungen, Fibonacci an der passenden Welle samt Retracement-Zone, Volumenprofil, Swings und Wellen, Trendkanal, Gefahrenzonen (Kurslücken, wenig Volumen unter dem Kurs, Abprallgefahr) und RSI. Weicht die RSI-Einstellung der Strategie vom üblichen RSI 14 ab, liegt der Standard gestrichelt daneben und der Grund steht dabei. Elliott-Wellen sind nur als Deutung markiert, weil sie sich nicht eindeutig berechnen lassen.
- **KI-Modus:** Striche führen von der Stelle im Chart zu aufklappbaren Feldern neben dem Bild: warum gekauft oder verkauft wurde, was als Nächstes geplant ist (`plan.py`), Nachrichten, Labor und Lagebild. Je näher man heranzoomt, desto mehr Felder.
- **Notizen:** Im KI-Modus in den Chart klicken und eine Frage hinterlassen. Sie landet mit Kerze, Zonen, RSI und Trades dieser Stelle in `data/notizen.jsonl` neben dem `state`-Ordner, nie auf GitHub. Antworten erscheinen im selben Feld.
- Der Server läuft nur auf dem eigenen Rechner (127.0.0.1) und verlangt ein zufälliges Token. Das Dashboard enthält denselben Chart, dort nur mit Tageskerzen und ohne Verbindung zur KI.

## Trainingsdaten für ein eigenes Modell

Im Dauerbetrieb schreibt der Bot mit, was er bei jeder Strategieentscheidung wusste: Kurs, Marktlage, Indikatoren (RSI, Durchschnitte, MACD, Bollinger, ATR, Fibonacci-Rücksetzer, Ichimoku), Strategie, Depot, Lagebild und Nachrichten, auch wenn er nicht handelt. Dazu kommen alle Schlagzeilen, die Rohantworten des Sprachmodells, Tages- und Minutenkerzen, Splits und Dividenden, jede im Labor getestete Strategie (auch die verworfenen) und später das Ergebnis nach 1, 5 und 20 Handelstagen. Eingaben und Ergebnisse liegen getrennt, damit beim Training kein Wissen aus der Zukunft einfließt.

Die Dateien bleiben lokal unter `data/training` (änderbar mit `TRBSTFA_DATA_DIR`) und werden nie nach GitHub geschoben. Umfang anzeigen: `trbstfa data-status`. Aufbau der Dateien: `src/trbstfa/record.py`. Die GitHub-Sicherung schreibt keine Trainingsdaten.

## Lizenz

**PolyForm Noncommercial License 1.0.0** – siehe [LICENSE](LICENSE) und [NOTICE](NOTICE).
Nicht kommerzielle Nutzung ist mit Namensnennung erlaubt. Für kommerzielle
Nutzung braucht es die schriftliche Erlaubnis der Urheber.

Urheber: Fabian ([MasterOfDisaster3](https://github.com/MasterOfDisaster3)) und
Stanislaus ([Teydra](https://github.com/Teydra)).
