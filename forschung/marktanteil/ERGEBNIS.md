# Ergebnis vom 29.12.2026

## Frage 1: Wie viel Geld soll gerade im Markt sein? Nicht bestanden

Gerechnet nach dem Prüfplan in [README.md](README.md), ein Durchlauf, nichts nachträglich geändert. Verhältnis = größter Rückgang der Regel
geteilt durch den der festen Mischung mit gleichem durchschnittlichem Anteil, unter 1 ist besser. Zeitgewinn nach 0,17 % Kosten je Umschichtung.

| Regel | Entscheidung | SPY | Länder (Median) | besser in | bis 2011 | ab 2012 | Zeitgewinn Länder | t | Frage 1 | Frage 2 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Schwankung | Monat | 0,91 | 0,94 | 15/20 | 0,88 | 1,01 | -0,41 % | -0,5 | 2/5 | 0/3 |
| Schwankung | Woche | 0,96 | 0,91 | 17/20 | 0,87 | 0,99 | -1,05 % | -1,3 | 2/5 | 0/3 |
| Trend | Monat | 0,63 | 1,00 | 10/20 | 0,76 | 1,20 | +0,78 % | 0,5 | 3/5 | 1/3 |
| Trend | Woche | 0,47 | 0,96 | 11/20 | 0,85 | 1,17 | +0,25 % | 0,1 | 3/5 | 0/3 |
| beide | Monat | 0,55 | 0,98 | 10/20 | 0,72 | 1,21 | +0,59 % | 0,4 | 3/5 | 1/3 |
| beide | Woche | 0,47 | 0,93 | 11/20 | 0,80 | 1,19 | -0,08 % | -0,1 | 3/5 | 0/3 |

**Was das heißt**

1. **Beim S&P 500 sieht die Trendregel verlockend aus.** Monatlich entschieden, sinkt der größte Rückgang seit 1999 von 56 % auf 29 %. Fast der
   ganze Vorteil stammt aber aus den Einbrüchen 2000 und 2008. Seit 2012 brachte dieselbe Regel 5,6 Prozentpunkte pro Jahr weniger als Halten
   (ohne Zinsen auf das freie Geld), bei 29 % statt 34 % Rückgang.
2. **In anderen Ländern hält sie nicht.** Dort hilft sie in 10 von 20 Fällen, seit 2012 ist der Rückgang sogar um ein Fünftel größer als bei der festen
   Mischung.
3. **Ganz zufällig ist der Zeitpunkt nicht.** Die Zufallsprobe liefert für den Rückgang p-Werte von 0,0005 bis 0,003: Zufällig verschobene Anteile
   schneiden noch schlechter ab. Der Vorteil reicht aber nicht, um eine schlichte feste Mischung zu schlagen.
4. **Mehr Rendite bringt keine Regel** (t höchstens 0,5).

**Für den Bot:** Er soll nicht wegen Schwankung oder Trend des Gesamtmarkts aus- und einsteigen. Wer weniger Rückgang will, investiert dauerhaft
einen kleineren Anteil, das ist billiger und verlässlicher. Die Risikostufe sollte deshalb den Anteil festlegen, nicht die Marktlage.

**Grenzen:** Kurse ohne Ausschüttungen, Bargeld ohne Zinsen, drei Tage mit vermuteter Sonderausschüttung bereinigt. EWA, EWC und DBC beginnen
erst 2008. Die Branchen- und Anlagefonds dienten nur zur Ansicht: Bei neun US-Branchen lag die Trendregel im Median bei 0,71, bei Anleihen, Gold,
Rohstoffen und Immobilien bei 1,27.

# Frage 2: Was kostet das Geld, das nur herumliegt? Fast den ganzen Ertrag

Nachgespielt 2010 bis 2025 mit dem Labor vom 29.12.2026 (Stand 7e99b36), 20 Ziehungen zu je 13 Aktien. Nach Kosten, mit Ausschüttungen, freies Geld
ohne Zinsen, vor Steuern.

| Depot | Rendite pro Jahr | Spanne | größter Rückgang | bis 2017 | ab 2018 |
| --- | ---: | ---: | ---: | ---: | ---: |
| heute, freies Geld auf dem Konto | +0,1 % | -0,3 bis +0,5 % | 4,4 % | -0,1 % | +0,4 % |
| mit Grundbestand im SPY | +12,9 % | +12,4 bis +13,3 % | 32,6 % | +12,2 % | +13,1 % |
| nur Grundbestand, keine Trades | +13,3 % | – | 32,7 % | +12,7 % | +13,2 % |
| 100 % SPY | +13,9 % | – | 33,7 % | +13,6 % | +14,2 % |

**Was das heißt**

1. **Der Bot ist fast nie investiert.** Im Mittel stecken 2,2 % des Depots in Aktien, bei rund drei Käufen im Jahr. Das strengere Labor lässt wenig
   durch, und das ist nach `forschung/lernen` richtig so.
2. **Grundbestand empfohlen.** Er war in 20 von 20 Ziehungen und in beiden Hälften besser, der größte Rückgang liegt nicht über dem von 90 % SPY.
3. **Die Trades lohnen sich nicht.** Nur in 1 von 20 Ziehungen schnitt das Depot mit Trades besser ab als der Grundbestand allein, ab 2018 in 8 von 20.
   Der Ertrag kommt vom Markt.

**Wie groß der Grundbestand sein soll,** ist keine Rechen-, sondern eine Risikofrage. SPY mit festem Anteil, monatlich zurückgesetzt, nur Kurse ohne
Ausschüttungen:

| Anteil | 2010 bis 2025 pro Jahr | größter Rückgang | ab 2000 pro Jahr | größter Rückgang |
| --- | ---: | ---: | ---: | ---: |
| 30 % | +3,7 % | 11 % | +2,1 % | 21 % |
| 50 % | +6,1 % | 18 % | +3,4 % | 33 % |
| 70 % | +8,5 % | 25 % | +4,6 % | 44 % |
| 90 % | +10,9 % | 31 % | +5,7 % | 53 % |

**Entscheidung des Anwenders vom 29.12.2026:** kein Grundbestand. Solange keine Strategie bewährt ist, probiert der Bot im Paper-Trading möglichst
verschiedene Strategien aus. Die Zahlen oben bleiben der Maßstab, an dem sich diese Versuche messen.

**Grenzen:** 2010 bis 2025 war eine sehr gute Zeit für US-Aktien, die Spalte ab 2000 zeigt die schlechtere Seite. Nachgespielt ist nur das Labor, nicht
die Ideen der KI, Börsengänge oder inverse Fonds. Ein Grundbestand hat weder Stop noch Kursziel, er wäre also eine Ausnahme von der Grundregel 2:1.
Für echten Handel aus der EU braucht es statt SPY einen Fonds mit EU-Zulassung (UCITS).
