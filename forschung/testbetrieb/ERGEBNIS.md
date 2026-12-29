# Ergebnis: Lernt der Testbetrieb?

Lauf vom 29.12.2026, Commit c7b92751: 554 Aktien, 726 Regeln (63 feste Bausteine, 300 gewürfelte, je ein geschärftes Kind), 2003 bis 2023,
3.904.256 Trades. Alle Zahlen je Trade nach 0,34 % Kosten. Prüfplan und Bedingungen in [README.md](README.md).

| Frage | Unterschied | t | 2008 bis 2015 | ab 2016 | Urteil |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 Vordere gegen hintere Regeln, im Folgejahr | -0,01 % | -0,1 | +0,17 % | -0,15 % | nicht bestätigt |
| 1 Vordere gegen alle Regeln | -0,01 % | -0,3 | +0,04 % | -0,08 % | nicht bestätigt |
| 2 Geschärfte Kinder der vorderen gegen alle Kinder | -0,10 % | -1,6 | -0,08 % | -0,13 % | nicht bestätigt |
| 3 Behaltene gegen verworfene, 17 Aktien beobachtet | +0,01 % | 0,7 | -0,05 % | +0,04 % | nicht bestätigt |
| 3 Behaltene gegen verworfene, alle Aktien beobachtet | -0,03 % | -0,4 | -0,07 % | 0,00 % | nicht bestätigt |

Vorsprung gegen den Markt im Folgejahr: vordere -0,46 % (t -6,3), hintere -0,34 %, alle -0,38 %, geschärfte Kinder der vorderen -0,48 %.

## Was das heißt

1. **Wer vorn liegt, bleibt nicht vorn.** Fünf gute Jahre sagen auch bei frei zusammengesetzten Regeln nichts über das nächste.
2. **Schärfen hilft nicht.** Fassungen der vorderen Regeln sind danach nicht besser als Fassungen beliebiger Regeln.
3. **Aussortieren schafft Platz, mehr nicht.** Auch wer alle Aktien beobachtet, behält nicht die besseren Regeln.
4. **Im Schnitt fehlen ungefähr die Kosten.** Vor Kosten laufen diese Regeln mit dem Markt.

Die Rechnung hätte einen echten Vorteil gefunden: Im Selbsttest mit eingebauter Erholung lagen die vorderen Regeln klar vorn (t 8,5), auf Zufallskursen nicht.
Nur bei 17 beobachteten Aktien schlug auch der Selbsttest kaum an (t 2,2), dort sagt „nicht bestätigt“ wenig.

## Was sich im Bot ändert

- Vordere Versuche werden beim Schärfen nicht mehr bevorzugt. Vielfalt bringt genauso viel und probiert mehr aus.
- Weiter gilt: Ein Versuch ist erst nach den strengen Regeln in `lernen.py` bewährt, nie weil er gerade vorn liegt.
- Kein neuer Aufwand für mehr beobachtete Aktien, um Versuche besser zu beurteilen. Das trägt nach Frage 3 nichts bei.

## Grenzen

Kurse ausgeschiedener Aktien fehlen teilweise. Geprüft sind Regeln aus Kurs und Volumen auf Tageskerzen mit dem Ausstieg des Bots (Stop oder 2:1-Ziel).
Über Quartalszahlen, Nachrichten oder andere Ausstiege sagt das nichts.
