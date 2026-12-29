---
name: pruefen-und-freigeben
description: Eine Änderung an TRB-STFA prüfen, als Pull Request vorlegen und auf dem Rechner des Anwenders einspielen.
---
# Prüfen und freigeben

1. `python -m pytest -q -n 4` und `python -m pyflakes src tests`. Für jeden gefundenen Fehler zuerst ein Test, der ihn zeigt.
2. Nach dem Zusammenführen zweier Zweige auch Stellen ansehen, die git ohne Konflikt übernommen hat. Eine alte Zeile kann eine neue Regel
   aushebeln, ohne dass ein Test anschlägt.
3. Oberfläche ansehen, nicht nur testen: App hell und dunkel, breit und schmal, leeres Depot, fehlende Kurse.
4. Vor dem Push: `git diff origin/main` nach Schlüsseln, Namen, Kontodaten und fremden Daten durchsehen. Alles darin ist für immer öffentlich.
5. Pull Request mit dem, was sich für den Anwender ändert, was geprüft ist und was nicht. Zusammengeführt wird mit seiner Zustimmung.
6. Einspielen: Im Ordner des Bots `git pull --ff-only`, bei neuen Paketen `pip install -e ".[cli]"`, dann den Dienst neu starten. Danach im Log
   prüfen, dass der nächste Durchlauf klappt und Portfolio und Einstellungen unverändert sind. Das Fenster holt sich die neue Fassung selbst.
   Hat sich `mac/Fenster.swift` oder `macapp.py` geändert, zusätzlich `trading-bot einrichten`.
7. Im Bericht trennen: eingerichtet, tatsächlich ausgeführt, überprüft.
