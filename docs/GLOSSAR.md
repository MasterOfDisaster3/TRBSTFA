# Glossar (verbindliche Begriffe in Bot, Berichten und Dashboard)

| Begriff | Bedeutung im Bot |
| --- | --- |
| Depot | Das Konto beim Broker: Portfolio plus Liquidität |
| Papierkonto | Übungskonto mit Spielgeld bei einem echten Broker. Paper Trading braucht dagegen gar keinen Broker |
| Auslauf | Früheres Konto nach einem Brokerwechsel: keine Käufe mehr, Stop und Ziel gelten weiter |
| Portfolio | Die gehaltenen Wertpapiere (aus ausgeführten Kauforders) |
| Liquidität (Cash) | Nicht investiertes Guthaben auf dem Verrechnungskonto |
| Depotwert gesamt | Marktwert Portfolio + Liquidität |
| Startkapital | Einzahlung bei Eröffnung des Depots |
| Performance | Veränderung des Depotwerts gegenüber dem Startkapital in % |
| Order | Auftrag an den Broker (Kauf oder Verkauf) |
| Offene Order | Erteilt, aber noch nicht ausgeführt, z. B. Stop-Loss-Order oder Take-Profit-Order |
| Ausgeführte Order / Transaktion / Trade | Tatsächlich zustande gekommener Kauf oder Verkauf; jeder Kauf und jeder Verkauf ist ein Trade |
| Stop-Loss-Order | Verkaufsorder, die bei Erreichen oder Unterschreiten eines Kurses ausgelöst wird, um Verluste zu begrenzen |
| Take-Profit-Order | Limit-Verkaufsorder, die bei Erreichen eines Zielkurses Gewinne sichert |
| Einstandskurs | Durchschnittlicher Kaufkurs einer Portfolio-Position |
| Ausführungskurs | Kurs, zu dem eine Order ausgeführt wurde |
| Kurswert | Stückzahl × Ausführungskurs |
| Marktwert | Stückzahl × aktueller Kurs |
| Position | Ein Wertpapier im Portfolio mit seiner Stückzahl |
| Geschlossene Position | Vollständig wieder verkaufte Position |
| Unrealisierter Gewinn/Verlust (Buchgewinn) | Marktwert minus Einstand einer gehaltenen Position |
| Realisierter Gewinn/Verlust | Ergebnis einer geschlossenen Position nach Gebühren |
| Swing (Hoch/Tief) | Wendepunkt im Kurs. HH/HL = höheres Hoch/Tief, LH/LL = tieferes Hoch/Tief |
| Welle | Strecke zwischen zwei größeren Wendepunkten |
| Widerstand / Unterstützung | Kursbereich über / unter dem aktuellen Kurs, an dem der Kurs mehrfach gedreht hat |
| Retracement-Zone | Bereich, in dem 50 bis 61,8 % einer Welle zurückgenommen sind (Fibonacci) |
| Volumenprofil | Wie viel Volumen auf welchem Kursniveau gehandelt wurde |
| Trendkanal | Zwei parallele Linien, zwischen denen der Kurs läuft |
| Gefahrenzone | Bereich mit erhöhtem Risiko, z. B. offene Kurslücke, wenig Volumen unter dem Kurs oder Abprallgefahr am Widerstand |
| Divergenz | Kurs und RSI laufen auseinander, möglicher Hinweis auf eine Wende |
| Marktlage | Vom Bot erkannte Phase: aufwärts, abwärts, seitwärts, volatil |
| Strategie-Repertoire | Je Wertpapier und Marktlage die aktuell beste geprüfte Strategie |
| Backtest | Prüfung einer Strategie an historischen Kursen |
| Paper-Trading | Handel mit Spielgeld zu echten Kursen, keine echten Orders |
| Denker | Starkes Sprachmodell, das Strategien entwickelt, den Bot einstellt und kontrolliert |
| Rundgang | Ein Durchlauf des Denkers ohne Gespräch: ansehen, testen, einstellen, berichten |
| Forschungsrunde | Der Denker entwickelt ohne Gespräch eine Strategie: Vermutung, Messung, Regel, Lehre |
| Versuchsbuch | Alles, was der Denker je geprüft hat, mit Ergebnis und Lehre, auch das Gescheiterte |
| Schlussprüfung | Einmaliger Test einer neuen Strategie auf den Jahren ab 2024, die beim Entwickeln verdeckt sind |
| Experiment | Unbewiesene Strategie, die der Bot im Paper-Trading ausprobiert, solange keine bewährte dran ist |
| Vorsprung | Was ein Trade nach Kosten mehr brachte als der Markt in denselben Tagen. In der App: „0,31 % besser“ |
| Könnte es bloß Glück sein? | Wie oft eine Idee ohne echten Vorteil genauso gut abgeschnitten hätte (`zufall_p`). Klein ist gut. Bis 5 von 100 ist es ein gutes Zeichen, über 25 startet kein Versuch |
| Fazit | Steht in der App bei jeder Idee der KI: ob sie funktioniert und woran es liegt. Dazu, was die KI gelernt hat und ob der Bot die Idee verwendet |
| Kontrolle | Dieselbe Lage ohne den vermuteten Grund. Läuft es dort genauso gut, war es nicht der Grund |
| Entscheider | Schnelles, günstiges Modell für das Tagesgeschäft |
| Stellschraube | Wert oder Anweisung, die der Denker selbst ändern darf, für alle Aktien oder für eine |
| Einstellungen | Risikostufe, Horizont, Verlustgrenze, Ziel. Ändern sich nur mit Bestätigung durch einen Menschen |
