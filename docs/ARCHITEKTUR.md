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

Ausführliche Recherche: https://claude.ai/artifact/4Rx6tEn6jNUFxkvyY7CPr3 (Claude Doc der Projektmitglieder)
