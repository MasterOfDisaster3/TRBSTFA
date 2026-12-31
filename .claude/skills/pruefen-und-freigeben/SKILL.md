---
name: pruefen-und-freigeben
description: Eine Änderung an TRB-STFA prüfen und als Pull Request vorlegen; eingespielt wird sie nur vom Einspieldienst.
---
# Prüfen und freigeben

1. `python -m pytest -q -n 4` und `python -m pyflakes src tests`. Für jeden gefundenen Fehler zuerst ein Test, der ihn zeigt.
2. Nach dem Zusammenführen zweier Zweige auch Stellen ansehen, die git ohne Konflikt übernommen hat. Eine alte Zeile kann eine neue Regel
   aushebeln, ohne dass ein Test anschlägt.
3. Oberfläche ansehen, nicht nur testen: App hell und dunkel, breit und schmal, leeres Depot, fehlende Kurse.
4. Vor dem Push: `git diff origin/main` nach Schlüsseln, Namen, Kontodaten und fremden Daten durchsehen. Alles darin ist für immer öffentlich.
5. Pull Request mit dem, was sich für den Anwender ändert, was geprüft ist und was nicht. Zusammenführen darf nur Infinitary (AGENTS.md,
   „Wer ändert was“). Claude und Codex öffnen den Pull Request und hören dort auf.
6. Nicht selbst einspielen: Kein `git pull` und kein Neustart im Ordner des Bots. Das macht der Einspieldienst (docs/ARCHITEKTUR.md,
   „Einspielen“), täglich außerhalb der Handelszeit. Schlägt er fehl, steht der Grund in `data/einspielen.log`, die Ursache wird mit einem
   neuen Pull Request behoben. Hat sich `mac/Fenster.swift` oder `macapp.py` geändert, sagt das Protokoll, dass `trading-bot einrichten` fällig ist.
7. Im Bericht trennen: eingerichtet, tatsächlich ausgeführt, überprüft.
