---
name: strategie-entwickeln
description: Eine Handelsidee für TRB-STFA von der Vermutung bis ins Paper-Trading bringen, oder einen neuen Strategie-Baustein, ein Signal oder einen Zeitrahmen ergänzen.
---
# Strategie entwickeln

Lies zuerst `docs/ERKENNTNISSE.md` und die Ergebnisse in `forschung/`. Vieles ist schon getestet und verworfen.

1. **Vermutung in einem Satz**, dazu die Bedingung, ab der sie als widerlegt gilt. Beides steht fest, bevor gerechnet wird. `versuchsbuch` zeigt,
   was schon versucht wurde, `bedingung_pruefen` misst eine Vermutung in Sekunden nach, bevor jemand eine Regel daraus baut.
2. **Passt sie in einen vorhandenen Baustein?** (`strategies.py`: `rsi_reversion`, `trend_rsi`, `sma_cross`, `breakout`) Dann reicht das Werkzeug
   `strategie_testen` (mit `varianten` auch mehrere auf einmal), danach `strategie_vormerken`. Das öffnet einmal die Jahre ab 2024, am selben
   Abend prüft sie das Labor an allen Aktien. Ohne Beweis geht nur der Weg über `experiment_starten`, also Ausprobieren mit Spielgeld.
   **Sonst als eigene Regel:** Dieselben Werkzeuge nehmen unter `regel` eine freie Verknüpfung aus Kursen, Durchschnitten, RSI, Ichimoku,
   Fibonacci und mehr. `regel_bausteine` zeigt, was es gibt und wie eine Regel aussieht (`rules.py`). Das Labor übernimmt sie nur mit
   bestandener Gegenprobe auf älteren Jahren, danach handelt sie der Bot wie jeden Baustein.
3. **Neuer Baustein,** nur wenn die Regeln etwas nicht ausdrücken können: Funktion in `strategies.py`, die aus Schlusskursen Signale 1/0 macht, Eintrag in `FAMILIES`, Raster in `candidate_grid`,
   Grenzen in `ideas.LIMITS`, Text in `explain.strategy_text`, Name in `assistant/present.STRATEGY`.
4. **Rechnen wie der Bot:** Signale immer durch `levels.Planner` (Stop, Ziel, 2:1), Gebühren aus `FeeModel`, Entscheidung mit dem Schluss von
   Tag t, Kauf frühestens danach. Kein Wert aus der Zukunft.
5. **Fair vergleichen:** Entwickeln nur vor `werkstatt.GRENZE`, gegen den Markt in denselben Tagen und gegen Kaufen und Halten, über
   viele Aktien. Die Zahl der Versuche mitschreiben. Wer hundert Varianten probiert, findet zufällig eine gute.
6. **Ergebnis festhalten,** auch wenn es schlecht ist: Ordner in `forschung/` mit Skript und `ERGEBNIS.md` (Datum, Daten, Zahl der Versuche,
   Netto-Ergebnis, was es nicht beweist). Kursdaten nicht einchecken. War es eine Prüfung mit festem Plan zu einer Idee aus dem Versuchsbuch, kommt das Ergebnis
   dort dazu: `versuchsbuch.nachpruefen(home.versuche, kennung, bestanden, "ein einfacher Satz")`. Sonst bleibt sie in der App offen.
7. **Paper-Trading entscheidet.** Erst wer dort hält, was der Test versprach, bleibt.
