# Mitbauen an TRB-STFA

Für jede KI und jeden Menschen, der hier Code ändert. Was das Programm tut, steht in [README.md](README.md), warum es so gebaut ist, in
[docs/ARCHITEKTUR.md](docs/ARCHITEKTUR.md), Fachwörter in [docs/GLOSSAR.md](docs/GLOSSAR.md).

## Feste Regeln

- **Das Repo ist öffentlich, der Ordner `state` auch** (Branch `paper-state`). Schlüssel, Kontodaten, Namen, Notizen, Gespräche und gekaufte
  oder fremde Daten (Kurse, Schlagzeilen) kommen in keins von beiden. Privates liegt in `data/` neben `state`.
- **Schlüssel nur über `vault.py`.** Nie direkt aus `os.environ`, nie in Meldungen, Logs, Tests oder an ein Sprachmodell.
- **Eine KI gibt keine Orders auf.** Sie entwickelt Ideen und stellt Dinge ein, der Bot führt nach Risikoprüfung aus. Risikostufe,
  Verlustgrenze, Zugänge und Echtgeld entscheidet nur der Mensch. Live-Handel ist gesperrt.
- **Grundregel 2:1.** Kein Kauf, dessen Ziel weniger als das Doppelte des möglichen Verlusts bringt (`levels.py`). Backtest, Labor und Bot
  rechnen mit derselben Funktion.
- **Nichts nach außen senden,** was den Anwender erkennbar macht, auch nicht in einem User-Agent.
- **Den Anwender nicht erschrecken.** Mitteilungen verschickt nur der Dauerbetrieb für das echte Depot (`notify.fuer`). Tests, Probeläufe und
  Kopien des Bots melden nichts, denn ihre Depots sind erfunden.
- **Offen statt festverdrahtet.** Wünsche des Anwenders (Branchen, Ausschlüsse, Stil) sagt er der KI im Gespräch, sie merkt sie sich. Dafür
  baut niemand Schalter oder Filter. Keine Methode (Fibonacci, RSI, Ichimoku) ist bevorzugt, entscheiden soll der Test.

## Wer ändert was

| Wer | Darf | Darf nicht |
| --- | --- | --- |
| Infinitary | den Code ändern und Pull Requests zusammenführen | den Bot selbst einspielen |
| Claude und Codex | prüfen, forschen, Pull Requests öffnen | zusammenführen oder einspielen |
| Denker im Bot | `data` ändern | den Code oder `state` von Hand ändern |
| Einspieldienst (`einspielen.py`) | den Bot einspielen und zurückholen, den Zweig `betrieb` setzen | Daten zurückspielen oder Sicherungen löschen |

Im Programmordner legt nur der Einspieldienst Fassungen an und schaltet um, darin ändert niemand etwas von Hand.

## Wo was liegt

| Bereich | Dateien |
| --- | --- |
| Einspielen: prüfen, sichern, neu starten, Rückweg | `einspielen.py`, Vorlage `mac/einspielen.plist` |
| Bot im Dauerbetrieb | `monitor.py`, `paper_runner.py`, `engine.py`, `risk.py`, `levels.py`, `spruenge.py` (Splits und falsche Kurssprünge), `betrieb.py` (welcher Bot läuft, und nur einer) |
| Broker: Schnittstelle, Profile, Konten, Wechsel | `broker/`, `paths.py` (welcher Ordner öffentlich ist und welcher privat) |
| Labor und Strategien | `lab.py`, `backtest.py`, `strategies.py`, `rules.py` (eigene Regeln der KI), `ideas.py`, `regime.py`, `lernen.py` (was taugt, was wird aussortiert), `testbetrieb.py` (Versuche im Paper-Trading, solange nichts bewährt ist), `glueck.py` (höchstens ein Viertel Glück), `learn.py` (Nachbetrachtung, Erkenntnisse in Sätzen) |
| Forschung des Denkers: Vermutungen messen, auf neuen Aktien nachrechnen, Versuchsbuch, welche KI forscht | `werkstatt.py`, `gegenprobe.py`, `assistant/forschung.py`, `assistant/versuchsbuch.py`, `assistant/forscher.py` |
| Denker: Gespräch, Werkzeuge, Modelle | `assistant/` (`tools.py`, `session.py`, `providers.py`, `prompt.py`, `thinker.py`) |
| KI-Anbieter: an und aus, Reihenfolge, Wechsel, Claude Code und Codex | `assistant/anbieter.py`, `assistant/programs.py`, `assistant/program_provider.py` |
| Entscheider: schnelle Einordnung von Nachrichten, läuft im Schatten | `decider.py`, `shadow.py`, `world.py`, `advisor.py`, `decider_report.py` |
| Stellschrauben, die der Denker drehen darf | `tuning.py` |
| Aktienauswahl, die der Denker ändern darf | `universe.py` |
| Einstellungen, Profil, Zugänge | `settings.py`, `account.py`, `vault.py` |
| Daten zum Anzeigen, für jede Oberfläche gleich | `view.py`, `plan.py`, `strategien.py`, `klartext.py` (Strategien in einem Satz ohne Fachwörter), `trades.py`, `mitteilungen.py`, `assistant/present.py` |
| App im Browser | `app.py`, `chart.py`, `assets/`, gestartet von `launcher.py` |
| Eigenes Fenster und Mitteilungen auf dem Mac | `macapp.py`, `mac/Fenster.swift`, `notify.py` |
| Oberfläche im Terminal | `tui/` |
| Versuche und ihre Ergebnisse | `forschung/`, `docs/ERKENNTNISSE.md` |

Zahlen und Texte rechnet `view.py` und Co. einmal aus. App, Terminal und Werkzeuge der KI zeigen sie nur an, damit nirgends etwas anderes steht.

## Stil

- Deutsch in Oberfläche, Texten, Kommentaren und Commits. Korrekte Börsenbegriffe: Gehaltene Aktien sind das Portfolio, Kauf und Verkauf sind
  Trades, „offen“ ist nur eine nicht ausgeführte Order.
- Der Kern läuft ohne Zusatzpakete (`dependencies = []`). Was mehr braucht, gehört in ein Extra und meldet verständlich, wenn es fehlt.
- Kurze Funktionen, Kommentare nur für das Warum. Oberfläche: selbsterklärende Symbole, wenig Text, Linien nur dort, wo ein Trader sie braucht.
- Zahlen über Erfolg immer netto nach Gebühren und mit dem Vergleich Kaufen und Halten.

## Arbeiten

```bash
pip install -e ".[cli]" pytest pytest-xdist
python -m pytest -q -n 4
```

Jede Änderung kommt als Pull Request, nicht direkt nach `main`. Auf dem Rechner des Anwenders läuft die Fassung, die der Einspieldienst
zuletzt eingespielt hat (Zweig `betrieb`), nicht von selbst der neueste `main`.

Anleitungen für wiederkehrende Arbeiten, auch ohne Claude Code lesbar:
[Werkzeug für die KI](.claude/skills/werkzeug-fuer-die-ki/SKILL.md),
[Strategie entwickeln](.claude/skills/strategie-entwickeln/SKILL.md),
[Prüfen und freigeben](.claude/skills/pruefen-und-freigeben/SKILL.md).
