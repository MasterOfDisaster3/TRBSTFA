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
10. **Eine App, und darin das Gespräch:** Der Befehl `trading-bot` öffnet Übersicht, Portfolio, Chart, Verlauf, Plan, Einstellungen und Chat in
    einem Fenster. Wünsche des Anwenders laufen über das Gespräch, nicht über immer mehr Schalter. Terminal und App nutzen dieselben Daten.
11. **Grundregel 2:1** (23.12.2026): Kein Kauf, dessen Ziel weniger als das Doppelte des möglichen Verlusts bringt.
12. **Schlüssel** liegen im Schlüsselbund des Macs, sonst in einer Datei, die nur der eigene Benutzer lesen kann. Die KI kommt nicht heran.

Ausführliche Recherche: https://claude.ai/artifact/4Rx6tEn6jNUFxkvyY7CPr3 (Claude Doc der Projektmitglieder)
