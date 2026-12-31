# Bekannte Trader-Regeln: In den untersuchten US-Tests kein belastbarer Vorteil für den Bot

**Vorbehalt, ergänzt nach einer Prüfung der Rechnung:** Alle Zahlen hier stammen aus dem Programmstand mit späterem Wissen in Auswahl und Bereinigung. Das ist behoben
([README.md](README.md), Nachtrag 15), die Zahlen sind aber **nicht neu gerechnet**. Dazu fehlen viele verschwundene Firmen. Die Studie zeigt, dass hier kein Vorteil belegt
wurde, nicht, dass keine dieser Regeln je besser als Kaufen und Halten sein kann.

Gerechnet am 29.12.2026 nach dem Prüfplan in [README.md](README.md), Stand `dfe2b09`, jedes Programm genau einmal, Selbsttests 11 von 11 bestanden.

**Keine der 22 Regeln ist belegt, keine erreicht die Vorstufe „Kandidat“.** Von 44 Fonds, die bekannte Strategien mit echtem Geld umsetzen, schlugen 6 den S&P 500.
Die Wiederholung auf anderen Aktien und die Jahre ab 2024 blieben deshalb zu.

**Von 13 Fondsdepots und 7 Kalenderregeln hielt eine:** Die Weihnachtsrallye ist in Japan und Asien-Pazifik belegt, auch in Euro. Bei US-Aktien ist sie seit 1999 nicht mehr zu erkennen, dem Bot nützt sie also nicht.

**Drei bekannte Daytrading-Strategien verlieren seit ihrem Erscheinen**, sobald man 0,02 % je Order rechnet.

**Neun berühmte Marktsignale (Coppock, Zweig, O'Neil, Zinskurve, Shiller und andere) sagen nicht belegbar, wann man aussteigen soll.** Manche dämpfen Einbrüche, kosten dafür aber Rendite.

**Fondsmanagern des Jahres zu folgen bringt nichts.** Vor dem Preis lagen ihre Fonds im Schnitt 7,2 Punkte pro Jahr vorn, danach 0,7 zurück. Von 53 weiteren Fonds mit bekannter Strategie schlugen 3 den S&P 500.

**Bei keiner der sechs berühmten Geldregeln ist belegt, dass sie schlichtes Halten schlägt.** Der eng nachgezogene Stop schadet belegt, weil er ständig neue Kosten auslöst. Für Nachkaufen ist kein Vorteil belegt, weder bei Verlierern noch bei Gewinnern.

## 1. Regeln auf Aktien des S&P 500, 2005 bis 2023

586 Aktien, Kosten 0,17 % je Kauf und je Verkauf. Alpha gegen den Durchschnitt derselben Aktien. „Depot“: höchstens 20 Aktien zu je 5 %.

| Regel | Käufe | Gewinner | Gewinn zu Verlust | Alpha pro Jahr (t) | bis und ab Mitte 2014 | Depot pro Jahr | größter Rückgang |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Clenow, Rangliste nach Trend | 1.824 | | | +2,5 % (0,94) | +5,3 % und -0,6 % | +8,2 % | -31,3 % |
| Minervini, Trendvorlage | 4.233 | 43 % | 2,9 : 1 | +1,1 % (0,55) | +2,4 % und -0,5 % | +10,3 % | -41,8 % |
| O'Neil, Ausbruch aus der Basis | 413 | 39 % | 2,2 : 1 | +0,6 % (0,53) | +2,3 % und -1,3 % | +3,3 % | -12,4 % |
| Weinstein, Phase 2 | 597 | 45 % | 2,2 : 1 | +0,8 % (0,44) | +1,4 % und -0,1 % | +4,4 % | -24,6 % |
| Wilcox und Crittenden, Allzeithoch | 2.307 | 53 % | 2,8 : 1 | +0,4 % (0,20) | +0,5 % und -0,0 % | +7,0 % | -45,2 % |
| George und Hwang, Nähe zum Jahreshoch | 3.668 | | | -1,5 % (-0,89) | -1,7 % und -1,5 % | +6,4 % | -46,4 % |
| Minervini, enge Pause und Ausbruch | 1.865 | 34 % | 1,9 : 1 | -2,6 % (-1,46) | +0,3 % und -5,7 % | +1,1 % | -22,6 % |
| Darvas, Boxen | 6.403 | 37 % | 1,7 : 1 | -3,1 % (-1,59) | +0,0 % und -6,5 % | +1,5 % | -31,5 % |
| Kullamägi, Ausbruch | 1.077 | 40 % | 1,1 : 1 | -2,3 % (-3,03) | -1,7 % und -2,8 % | -0,5 % | -24,0 % |
| Connors, RSI(2) | 23.064 | 61 % | 0,7 : 1 | -5,9 % (-3,17) | -1,2 % und -10,9 % | +0,9 % | -30,5 % |
| Turtles, 55 Tage | 25.793 | 22 % | 2,3 : 1 | -8,7 % (-4,06) | -10,3 % und -7,0 % | +1,3 % | -42,6 % |
| Raschke, „Holy Grail“ | 4.993 | 50 % | 0,9 : 1 | -4,9 % (-4,54) | -4,0 % und -6,0 % | -1,8 % | -37,5 % |
| Turtles, 20 Tage | 40.625 | 26 % | 1,7 : 1 | -15,0 % (-6,90) | -17,5 % und -12,4 % | -1,1 % | -56,0 % |
| Raschke und Connors, „Turtle Soup“ | 16.884 | 28 % | 2,0 : 1 | -18,8 % (-8,65) | -18,3 % und -19,5 % | -8,5 % | -82,8 % |

Zum Vergleich: alle Aktien gleich gewichtet halten +11,6 % pro Jahr (größter Rückgang -56,1 %), SPY +9,6 % (-55,2 %).

## 2. Kurzfristige Regeln auf SPY, QQQ, IWM, DIA und MDY, 2010 bis 2023

Kosten 0,05 % je Kauf und je Verkauf, in Klammern das Alpha bei 0,17 %.

| Regel | Käufe | Gewinner | Gewinn zu Verlust | Alpha pro Jahr | t | Branchen, Alpha (t) | Länder, Alpha (t) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Connors, kumulierter RSI | 577 | 70 % | 0,7 : 1 | +0,7 % (-1,3 %) | 0,49 | +0,4 % (0,48) | +0,5 % (0,65) |
| Connors, R3 | 229 | 68 % | 0,9 : 1 | +0,5 % (-0,3 %) | 0,43 | +0,2 % (0,25) | +0,3 % (0,70) |
| Connors, RSI(2) | 300 | 67 % | 0,7 : 1 | -0,5 % (-1,5 %) | -0,38 | -0,4 % (-0,50) | +0,2 % (0,47) |
| Connors, mehrere Tage runter | 581 | 66 % | 0,7 : 1 | -0,5 % (-2,5 %) | -0,38 | -0,1 % (-0,14) | -0,2 % (-0,34) |
| Connors, drei tiefere Hochs und Tiefs | 398 | 65 % | 0,7 : 1 | -0,6 % (-2,0 %) | -0,47 | -0,6 % (-0,58) | -0,3 % (-0,48) |
| Connors, Double 7 | 717 | 71 % | 0,6 : 1 | -1,1 % (-3,6 %) | -0,66 | -0,8 % (-0,66) | -1,1 % (-0,73) |
| Williams, „Oops“ | 1.740 | 61 % | 0,6 : 1 | -4,0 % (-10,1 %) | -2,88 | -1,1 % (-1,07) | -2,0 % (-2,56) |
| Williams, Ausbruch nach Spanne | 5.082 | 63 % | 0,5 : 1 | -7,3 % (-24,6 %) | -4,06 | -5,9 % (-4,10) | -5,8 % (-4,01) |

## 3. Fonds mit echtem Geld, vom ersten Tag bis 30.11.2026

| Gruppe | Fonds | vor dem S&P 500 | alle zusammen pro Jahr | S&P 500 | Alpha (t) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Regeln bekannter Trader und Autoren, seit 2005 | 23 | 2 | +8,4 % | +10,6 % | -1,0 % (-1,14) |
| Terminmarkt-Trendfolge, Erben der Turtles, seit 2010 | 7 | 0 | +3,5 % | +13,7 % | +1,8 % (0,81) |
| Käufe anderer nachmachen, seit 2006 | 5 | 1 | +10,2 % | +10,6 % | -0,3 % (-0,27) |
| Bekannte Investoren selbst, seit 2005 | 9 | 3 | +10,4 % | +10,6 % | +0,5 % (0,23) |

Vorn lagen SPMO (Momentum im S&P 500, +2,8 Punkte pro Jahr), MTUM (hauchdünn), NANC (Käufe demokratischer Abgeordneter, +0,7), TMFC (Motley Fool, +3,4), Fairholme (+1,5) und
Berkshire Hathaway (+0,9). Bei keinem ist das Alpha belegt, das höchste t ist 1,65 und gehört Harry Brownes Permanent Portfolio, das weniger brachte, aber viel ruhiger lief. O'Neils Methode
als Fonds (FFTY) brachte seit 2015 +1,9 % pro Jahr gegen +13,2 %, mit t = -2,38.

**Berichtigt:** Der erste Lauf ging bis 28.12.2026 und zählte 7 Fonds. Danach fiel auf, dass Yahoo im Dezember 2026 Ausschüttungen fehlen. Mit Ende November liegt GVIP knapp hinter statt knapp vor
dem S&P 500 (-0,1 statt +0,1 Punkte). TFPN, CTA, GMOM und KMLM liegen 0,7 bis 5 Punkte pro Jahr weniger weit zurück. Die Aussage bleibt.

## 4. Nachkaufen, was bekannte Investoren melden (Nachtrag 2 des Prüfplans)

Berkshire Hathaway, Greenlight, Lone Pine, Paulson, Pershing Square und Third Point, 15.11.2013 bis Ende 2023, Stand `c28973b`, ein Lauf, Selbsttests 8 von 8 bestanden.
Gekauft am Handelstag nach der Meldung, Kosten 0,17 % je Kauf und je Verkauf.

| Nachgekauft | mit Kursen | pro Jahr | S&P 500 | Alpha (t) | bis und ab 2019 | größter Rückgang | Urteil |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| die zehn größten Positionen | 84 % | +9,0 % | +12,2 % | -3,1 % (-1,42) | -6,0 % und -0,2 % | -38,4 % | nein |
| nur die größte Position | 88 % | +12,6 % | +12,2 % | +0,8 % (0,20) | -2,7 % und +4,9 % | -50,7 % | nein |
| neue Käufe ab 2 % des Depots, ein Jahr gehalten (218 Käufe) | 69 % | +9,2 % | +12,2 % | -2,5 % (-0,78) | -3,2 % und -1,9 % | -47,0 % | nein |

Ein neuer Kauf lag nach einem Jahr im Schnitt 0,7 Punkte hinter dem S&P 500, 51 % lagen davor. Mit SPY an der Stelle fehlender Kurse ändert sich nichts (Alpha -2,6 %, +1,4 % und
-2,7 %, t höchstens 0,34).

Zur Ansicht, die zehn größten Positionen je Verwalter, Alpha pro Jahr: AQR +0,7 %, Third Point -0,4 %, Greenlight -0,6 %, Bridgewater -1,0 %, Lone Pine -1,7 %, Pershing Square -1,9 %,
Berkshire -4,4 %, ARK -5,8 %, Paulson -9,6 %. Kein Wert ist belegt, auch die schlechten nicht.

- **Mehr Lücken als geplant:** Im Prüfplan stand jede zehnte Position, das galt für alle neun Verwalter bis 2026. Bei den sechs entscheidenden fehlt bis 2023 jede sechste, bei Paulson 40 %.
  Von 316 neuen Käufen haben 98 keinen Kurs, für 36 davon wurde nie gesucht. Diese Regel ist am schwächsten geprüft.
- **Kursfehler:** Yahoo verrechnet bei Danaher die Abspaltung vom 05.07.2016 doppelt (+61 % an einem Tag). Das macht die erste Regel überschlagen um 0,1 Punkte pro Jahr zu gut.
- Berkshires Meldung zum 30.09.2023 fällt weg, weil im Datensatz der Tag der Nachmeldung steht.
- Nachgekauft ist nicht nachgemacht: Der Verwalter kaufte bis zu viereinhalb Monate früher, dazu fehlen Leerverkäufe, Geldbestand und ganze Firmen, wie sie Berkshire besitzt.

## 5. Den zuletzt besten Verwaltern folgen (Nachtrag 3 des Prüfplans)

3.497 US-Verwalter mit Auswahl, 23.744 Wertpapiere, bis Ende 2023, Stand `c9fb8e3`, ein Lauf, Selbsttests 6 von 6 bestanden. Kosten 0,17 % je Kauf und je Verkauf, alles ohne Dividenden, auch der S&P 500.

| Regel | seit | pro Jahr | S&P 500 | Durchschnitt ohne Auswahl | Alpha gegen S&P 500 (t) | Hälften | Alpha gegen Durchschnitt (t) | Urteil |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| den 20 zuletzt besten Verwaltern folgen | 12/2015 | +9,8 % | +11,6 % | +9,9 % | -1,6 % (-0,64) | -2,9 % und -1,9 % | +1,0 % (0,48) | nein |
| 50 Aktien, von denen ihre Halter am meisten überzeugt sind | 03/2014 | +7,2 % | +9,9 % | +6,3 % | -3,3 % (-1,17) | -2,3 % und -3,9 % | +1,1 % (0,60) | nein |
| 50 Aktien, die am meisten Verwalter neu gekauft haben | 03/2014 | +7,6 % | +9,9 % | +6,4 % | -2,8 % (-1,38) | -2,9 % und -3,3 % | +1,8 % (1,11) | nein |

**Die Guten bleiben nicht gut.** Vorsprung vor dem S&P 500 im nächsten Quartal, aufs Jahr gerechnet, ohne Kosten:

| bestes Fünftel der letzten zwei Jahre | zweites | drittes | viertes | schlechtestes | bestes minus schlechtestes (t) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| -1,4 % | -1,0 % | -1,7 % | -1,3 % | +0,0 % | -1,4 % (-0,42) |

- Das gilt für das Nachkaufen aus Meldungen, gekauft drei Monate nach dem Stichtag. Was die Verwalter selbst verdienen, mit früheren Käufen und Verkäufen, zeigt es nicht.
- Vor dem Lauf fielen zwei Datenfehler auf (tausendfach falsche Kurse, übersehene Zusammenlegungen). Sie wurden behoben, bevor ein Ergebnis zu sehen war.
- Einzelne Fehler blieben: Fusionen unter alter Nummer und ein übersehener Split. Überschlagen wäre die zweite Regel damit 0,4 Punkte pro Jahr besser und die dritte 0,2 schlechter.
  Abspaltungen zählen als Verlust, das kostet Aktienkörbe grob 0,2 Punkte pro Jahr. Für ein anderes Urteil ist alles zu klein.

## 6. Vier Regeln als Versuch fürs Paper-Trading eingereicht, alle abgelehnt

Der Bot prüft jeden Versuch vorher auf 200 anderen Aktien (2003 bis 2023) mit seinem eigenen Ausstieg: Stop und Ziel 2:1. „Vorsprung“ ist gegen den Markt in denselben Tagen, nach Kosten.

| Regel aus `bot_regeln.json` | Trades | Vorsprung je Trade | erwartete Trades in 60 Tagen | abgelehnt, weil |
| --- | ---: | ---: | ---: | --- |
| Wilcox und Crittenden | 447 | +0,02 % | 1,5 | zu selten |
| Weinstein | 531 | -0,35 % | 1,3 | zu selten |
| Minervini | 529 | -0,42 % | 1,8 | zu selten |
| O'Neil | 1.023 | -0,77 % | | belegt hinter dem Markt (p = 0,979) |

Langsame Trendregeln kaufen auf den Aktien des Bots so selten, dass ein Versuch nichts zeigen könnte. Verlangt sind mindestens fünf Trades in 60 Tagen.

## 7. Bekannte Fondsdepots, jedes erst ab seinem Erscheinen (Nachtrag 5 des Prüfplans)

Bis 30.11.2026, Stand `b94c324`, ein Lauf, Selbsttests bestanden. Kosten 0,05 % je Kauf und je Verkauf. Permanent Portfolio und All Weather wurden mit eigenem Code nachgerechnet und stimmen überein.

| Regel | geprüft ab | pro Jahr | S&P 500 | 60/40 | größter Rückgang | S&P 500 | Alpha gegen S&P 500 (t) | Hälften | Alpha gegen 60/40 (t) | Urteil |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Permanent Portfolio (Browne) | 01/2005 | +7,0 % | +10,6 % | +8,0 % | -18,4 % | -55,2 % | +3,5 % (2,52) | +4,7 % und +2,0 % | +2,6 % (2,11) | **Kandidat** |
| GTAA 5 (Faber) | 07/2007 | +4,5 % | +10,5 % | +8,0 % | -14,5 % | -55,2 % | +0,8 % (0,58) | +0,8 % und +0,8 % | +0,3 % (0,22) | nein |
| drei stärkste Branchen (Faber) | 01/2011 | +7,7 % | +13,6 % | +9,3 % | -21,0 % | -33,7 % | +0,1 % (0,05) | -3,3 % und +2,4 % | +0,0 % (0,00) | nein |
| Global Equities Momentum (Antonacci) | 01/2015 | +6,7 % | +13,1 % | +8,5 % | -33,7 % | -33,7 % | -3,9 % (-1,88) | -6,9 % und -0,9 % | -3,3 % (-1,34) | nein |
| All Weather (Dalio) | 01/2015 | +5,3 % | +13,1 % | +8,5 % | -23,0 % | -33,7 % | +0,5 % (0,26) | +4,5 % und -3,6 % | -0,3 % (-0,22) | nein |
| doppelter S&P 500 über dem 200-Tage-Schnitt | 04/2016 | +15,2 % | +14,4 % | +9,1 % | -42,2 % | -33,7 % | +3,0 % (0,54) | +9,0 % und -3,1 % | +4,1 % (0,75) | nein |
| VAA-G4 (Keller) | 08/2017 | +4,0 % | +14,1 % | +9,0 % | -21,1 % | -33,7 % | -0,1 % (-0,02) | +4,0 % und -3,7 % | -0,3 % (-0,10) | nein |
| Accelerating Dual Momentum | 06/2018 | +11,3 % | +14,1 % | +9,2 % | -32,1 % | -33,7 % | +4,4 % (0,94) | +9,6 % und -2,4 % | +4,0 % (0,96) | nein |
| DAA-G12 (Keller) | 08/2018 | +6,3 % | +13,9 % | +9,2 % | -19,9 % | -33,7 % | +1,0 % (0,34) | +3,1 % und -2,8 % | +0,8 % (0,30) | nein |
| 55 % dreifacher S&P 500, 45 % dreifache Anleihen | 09/2019 | +1,5 % | +15,3 % | +9,1 % | -70,9 % | -33,7 % | -12,9 % (-1,64) | -14,5 % und -14,4 % | -12,4 % (-2,49) | nein |
| BAA-G12 (Keller) | 08/2022 | +4,5 % | +15,9 % | +9,5 % | -11,1 % | -18,8 % | -3,0 % (-0,89) | -6,7 % und +0,8 % | -1,9 % (-0,56) | nein |
| BAA-G4 (Keller) | 08/2022 | +0,9 % | +15,9 % | +9,5 % | -18,8 % | -18,8 % | -7,6 % (-1,61) | -5,2 % und -9,5 % | -5,9 % (-1,24) | nein |
| HAA (Keller) | 03/2023 | +9,0 % | +19,5 % | +12,7 % | -14,6 % | -18,8 % | -3,3 % (-0,96) | -10,4 % und +4,2 % | -2,3 % (-0,63) | nein |

- **Eine von 13 brachte mehr als der S&P 500,** der doppelte S&P 500 mit Trendfilter, und der mit einem Rückgang von 42 %. Zwei brachten mehr als die schlichte Mischung aus 60 % Aktien und 40 % Anleihen.
- **Alle zusammen seit 2015:** Alpha -0,6 % pro Jahr (t = -0,34). Was in den Rückrechnungen der Erfinder glänzte, war nach dem Erscheinen im Mittel weg.
- **Permanent Portfolio:** Je Einheit Risiko das beste, aber mit weniger Rendite als beide Maßstäbe. Bei 13 Versuchen kommt ein t von 2,1 leicht durch Zufall zustande. Deshalb folgt die Wiederholung auf anderen
  Jahren (Nachtrag 6).

## 8. Permanent Portfolio auf älteren Jahren: nicht bestätigt (Nachtrag 6 des Prüfplans)

Stand `1139c5d`, ein Lauf, Selbsttests 4 von 4 bestanden, mit eigenem Code nachgerechnet. Die Eichung ab 2005 traf mit +7,4 % pro Jahr die Indexfonds (+7,0 %) innerhalb der erlaubten 0,5 Punkte.

| Zeitraum | pro Jahr | US-Aktien | 60/40 | größter Rückgang | US-Aktien | 60/40 | Alpha gegen Aktien (t) | Hälften | Alpha gegen 60/40 (t) | Urteil |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1978 bis 1987, zur Ansicht | +12,7 % | +15,3 % | +13,6 % | -11,9 % | -29,8 % | -17,4 % | +1,2 % (0,41) | +2,5 % und -0,0 % | +1,2 % (0,40) | |
| **1988 bis 2004, entscheidet** | +7,1 % | +12,3 % | +11,1 % | -5,2 % | -44,7 % | -20,4 % | +0,5 % (0,48) | -1,2 % und +1,6 % | -0,4 % (-0,51) | **nicht bestätigt** |
| 2005 bis 10/2026, Eichung | +7,4 % | +11,2 % | +8,1 % | -15,8 % | -50,2 % | -28,8 % | +3,6 % (2,45) | +4,9 % und +1,9 % | +2,7 % (2,29) | |

Was die Bausteine im Mittel über dem Geldzins brachten, pro Jahr:

| Zeitraum | US-Aktien | lange Staatsanleihen | Gold |
| --- | ---: | ---: | ---: |
| 1978 bis 1987 | +7,2 % | +1,6 % | +5,5 % |
| 1988 bis 2004 | +8,3 % | +5,8 % | -4,4 % |
| 2005 bis 10/2026 | +10,0 % | +2,0 % | +9,6 % |

**Der Unterschied ist vor allem das Gold.** Seit 2005 stieg es fast so stark wie Aktien, davor verlor es 17 Jahre lang gegen den Geldzins. Der Vorteil aus Abschnitt 7 ist also keine Regel, auf die man bauen kann. Was
in jedem Zeitraum blieb, ist der kleinere Rückgang. Den bezahlt man mit weniger Rendite.

## 9. Bekannte Kalenderregeln, jede erst ab ihrem Erscheinen (Nachtrag 7 des Prüfplans)

US-Aktienmarkt bis 30.10.2026, Stand `4a35713`, ein Lauf, Selbsttests 5 von 5 bestanden. Monatswechsel und Sell in May wurden mit eigenem Code nachgerechnet und stimmen überein. Nach 0,05 % je Kauf und je Verkauf.

| Regel | geprüft ab | Zeit im Markt | pro Jahr | Markt | Alpha (t) | Hälften | Alpha vor dem Erscheinen (t) | Alpha ohne Kosten (t) | Urteil |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Weihnachtsrallye | 1973 | 3 % | +5,5 % | +11,1 % | +0,9 % (2,60) | +1,4 % und +0,4 % | +1,3 % (3,80) | +1,0 % (2,85) | **Kandidat** |
| Januar-Barometer | 1973 | 66 % | +10,5 % | +11,1 % | +2,1 % (1,70) | +2,2 % und +1,4 % | +0,8 % (0,59) | +2,1 % (1,73) | nein |
| nur im Jahr vor der US-Präsidentenwahl | 1973 | 24 % | +8,0 % | +11,1 % | +2,0 % (1,93) | +1,9 % und +1,9 % | +1,2 % (1,05) | +2,1 % (1,95) | nein |
| ohne Montag | 1981 | 81 % | +7,2 % | +11,7 % | -2,4 % (-2,09) | -1,4 % und -3,4 % | +4,9 % (5,47) | +2,3 % (2,02) | nein |
| Monatswechsel | 1989 | 19 % | +5,4 % | +11,4 % | +1,0 % (0,85) | +2,6 % und -0,7 % | +4,7 % (6,28) | +2,2 % (1,92) | nein |
| nur am Tag vor Feiertagen | 1991 | 3 % | +2,8 % | +11,5 % | -0,0 % (-0,02) | -0,5 % und +0,5 % | +1,9 % (6,46) | +0,9 % (2,05) | nein |
| Sell in May (nur November bis April) | 2003 | 49 % | +7,5 % | +11,8 % | +0,4 % (0,19) | +2,3 % und -1,8 % | +2,3 % (2,22) | +0,5 % (0,24) | nein |

- **Nach dem Erscheinen blieb meist wenig übrig.** Fünf der sieben Regeln waren vorher stärker als danach. Monatswechsel, Montag und Feiertage hatten vorher t-Werte von 5 bis 6, danach bleibt nach Kosten nichts Belegbares.
- **Sell in May kostet Rendite:** +7,5 % statt +11,8 % pro Jahr, das Alpha ist nicht von null zu unterscheiden.
- **Weihnachtsrallye:** An den sieben Tagen stieg der Markt im Mittel um 0,17 % je Tag, sonst um 0,03 %. Das sind rund 1 % im Jahr, zuletzt eher die Hälfte. Bei sieben Regeln und 53 Jahreswechseln ist das ein Hinweis, kein
  Beleg. Deshalb folgt die Wiederholung in anderen Ländern (Nachtrag 8).

## 10. Weihnachtsrallye außerhalb der USA: bestätigt (Nachtrag 8 des Prüfplans)

Juli 1990 bis Oktober 2026, 36 Jahreswechsel, Stand `bb83255`, ein Lauf, Selbsttests 6 von 6 bestanden, mit eigenem Code nachgerechnet. In Dollar, nach 0,05 % je Kauf und je Verkauf.

| Region | davon im Plus | Punkte je Tag: Weihnachten | andere Monatswechsel | übrige Tage | Alpha (t) | Hälften |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Europa | 30 | 16,2 | 6,9 | 2,0 | +1,2 % (3,09) | +1,5 % und +0,8 % |
| Japan | 27 | 13,4 | 6,1 | 0,7 | +1,0 % (2,58) | +0,9 % und +1,1 % |
| Asien-Pazifik ohne Japan | 28 | 22,8 | 8,2 | 2,0 | +1,7 % (3,88) | +1,5 % und +1,9 % |
| **alle drei, entscheidet** | 30 | 17,5 | 7,0 | 1,5 | **+1,3 % (4,04)** | +1,3 % und +1,3 % |

Punkte je Tag sind hundertstel Prozent über dem Geldzins, ohne Kosten.

- **Das ist die erste bekannte Regel, die eine Wiederholung besteht.** Ein Weihnachtsfenster brachte im Mittel 1,5 % über dem Geldzins, mehr als die elf anderen Monatswechsel (t = 2,96). Mit nur einem Wert je
  Jahreswechsel gerechnet bleibt t bei 4,75, ohne die drei besten Jahre bei 4,23.
- **Kein unabhängiger zweiter Beweis:** Börsen bewegen sich weltweit gemeinsam. In den USA selbst ist der Effekt schwächer geworden, ohne die drei besten Jahre sinkt dort t auf 1,82.
- **Alles in Dollar:** Fällt der Dollar um den Jahreswechsel, sieht das hier wie ein Aktiengewinn aus. Deshalb folgt die Rechnung in Euro (Nachtrag 9).
- Die Fenster enthalten auch Feiertage, an denen viele Börsen zu sind. Das drückt die Punkte je Tag, nicht das Alpha pro Jahr. Bemerkt vor dem Ergebnis.

## 11. Weihnachtsrallye in Euro: bestätigt, aber nicht bei US-Aktien (Nachtrag 9 des Prüfplans)

06.01.1999 bis 30.10.2026, 27 volle Jahreswechsel, Stand `5c3a492`, ein Lauf, Selbsttests 7 von 7 bestanden, mit eigenem Code nachgerechnet. Nach 0,05 % je Kauf und je Verkauf.

| Märkte, in Euro | davon im Plus | Punkte je Tag: Weihnachten | andere Monatswechsel | übrige Tage | Alpha (t) | Hälften | dieselben Jahre in Dollar (t) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Europa | 20 | 12,8 | 6,4 | 1,9 | +0,9 % (1,94) | +1,1 % und +0,7 % | +1,1 % (2,46) |
| Japan | 22 | 17,1 | 6,7 | 2,0 | +1,2 % (2,88) | +1,2 % und +1,1 % | +1,4 % (3,49) |
| Asien-Pazifik ohne Japan | 24 | 21,7 | 7,4 | 2,4 | +1,5 % (2,97) | +1,6 % und +1,5 % | +1,8 % (3,72) |
| **alle drei, entscheidet** | 25 | 17,2 | 6,8 | 2,1 | **+1,2 % (3,02)** | +1,3 % und +1,1 % | +1,4 % (3,82) |
| US-Aktien, zur Ansicht | 16 | 5,4 | 7,3 | 3,5 | +0,1 % (0,10) | -0,0 % und +0,2 % | +0,4 % (0,82) |

- **Der Dollar erklärt nur einen kleinen Teil.** Er fiel an diesen Tagen im Mittel um 0,04 % je Tag gegen den Euro.
- **US-Aktien:** Seit 1999 ist nichts mehr zu erkennen. Der „Kandidat“ aus Abschnitt 9 lebt von den Jahren davor.
- **Europa allein ist wackelig:** Ohne die drei besten Jahre bleibt mit einem Wert je Jahreswechsel t = 1,03.
- **Noch nicht handelbar geprüft:** Gerechnet ist mit US-Handelstagen. In Japan und Teilen Asiens sind die Börsen um Neujahr zu, und passende Fonds kosten mehr als 0,05 % je Order. Es geht um rund 1 % einmal im Jahr.

## 12. Drei bekannte Daytrading-Strategien nach dem Ende ihrer Studien (Nachträge 1, 4 und 10 des Prüfplans)

Bis 29.12.2026, Stand `6cbdd28`, ein Lauf, Selbsttests 9 von 9 bestanden. Ein Trade beginnt und endet am selben Tag, ohne Kredit. Alpha gegen das Halten desselben Fonds.

| Strategie | ab | Tage | 0,02 % je Order (entscheidet): pro Jahr | Alpha (t) | Hälften | fast ohne Kosten: pro Jahr | Alpha (t) | Urteil |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| „Beat the Market“ auf SPY (Zarattini, Aziz, Barbon) | 06/2024 | 646 | -7,0 % | -6,5 % (-1,75) | -3,7 % und -9,5 % | +1,3 % | +2,1 % (0,57) | **hält nicht** |
| Ausbruch der ersten fünf Minuten auf QQQ (Zarattini, Aziz) | 03/2023 | 962 | -5,1 % | -4,8 % (-1,11) | -1,6 % und -7,1 % | +4,9 % | +5,2 % (1,19) | **hält nicht** |
| Durchschnittskurs (VWAP) auf QQQ (Zarattini, Aziz) | 10/2023 | 814 | -77,1 % | -144,7 % (-14,74) | -148,5 % und -141,3 % | +9,1 % | +10,4 % (1,39) | **hält nicht** |

„Fast ohne Kosten“ heißt 0,001 % je Order wie in der Studie bei „Beat the Market“ und null bei den beiden anderen.

- **Der Nachbau stimmt.** Von Juli 2020 bis Mai 2024, also vor dem Erscheinen, bringt „Beat the Market“ auf SPY +9,5 % pro Jahr bei einer Sharpe von 1,42. Die Studie nennt +9,7 % und 1,24 seit 2007.
- **Danach blieb wenig übrig.** Selbst fast ohne Kosten sind es seit Juni 2024 nur +1,3 % pro Jahr. Mit 1,8 Orders am Tag kosten 0,02 % rund 9 % im Jahr.
- **Der Durchschnittskurs dreht rund 15-mal am Tag.** Das sind 31 Orders. Schon bei 0,001 % je Order bleibt nichts übrig. Der Ausbruch verträgt 0,010 % je Order.
- **Nur Käufe,** wie sie der Bot darf, ändern nichts: SPY -6,1 % Alpha (t = -3,33), Ausbruch -5,3 % (t = -2,21), Durchschnittskurs -77,0 %.
- **QQQ fällt bei „Beat the Market“ auf, zählt aber nicht:** +4,0 % Alpha (t = 0,79) bei 0,02 %, +11,9 % (t = 2,40) fast ohne Kosten. Vorher war SPY als entscheidend festgelegt. IWM (-11,3 %) und DIA (-6,7 %)
  verlieren wie SPY, und nur mit Käufen bleibt auch bei QQQ nichts (-1,4 %).
- **Nachgerechnet:** Ein zweites, unabhängiges Programm trifft den Durchschnittskurs genau und den Ausbruch auf jeden Tag genau, wenn beide die zwei gestutzten Fehlkurse gleich behandeln (ohne Stutzen -5,9 % statt
  -5,1 %). Bei „Beat the Market“ kommt es auf -6,2 % statt -6,5 % Alpha, weil es nach halben Handelstagen anders zählt. Mit den Rohdaten ohne jede Bereinigung bleiben alle Urteile gleich.

## 13. Neun bekannte Marktsignale, jedes erst ab seinem Erscheinen (Nachtrag 12 des Prüfplans)

Bis 30.10.2026, Stand `88f5e8f`, ein Lauf, Selbsttests 20 von 20 bestanden. Ganzer US-Aktienmarkt, draußen Geldzins, 0,05 % je Kauf und je Verkauf.

| Signal | ab | im Markt | Wechsel | pro Jahr | Markt | größter Rückgang | Markt | Alpha (t) | Hälften | Urteil |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Coppock-Kurve, 1962 | 11/1962 | 88 % | 25 | +11,9 % | +11,1 % | -45,1 % | -54,6 % | +2,2 % (1,99) | +1,7 % und +2,7 % | nein |
| 4-%-Regel, Martin Zweig, 1986 | 01/1987 | 76 % | 212 | +7,2 % | +11,3 % | -39,6 % | -54,6 % | +0,0 % (0,02) | +0,8 % und -0,7 % | nein |
| Bestätigungstag, William O'Neil, 1988 | 01/1989 | 36 % | 217 | +6,0 % | +11,4 % | -33,1 % | -54,6 % | +0,5 % (0,35) | -0,7 % und +1,6 % | nein |
| Drei Erhöhungen und ein Stolpern, Edson Gould | 02/1994 | 70 % | 10 | +7,7 % | +10,8 % | -54,6 % | -54,6 % | -1,4 % (-1,16) | -1,5 % und -1,1 % | nein |
| Umgekehrte Zinskurve, Estrella und Mishkin, 1996 | 01/1997 | 89 % | 4 | +9,6 % | +10,2 % | -51,2 % | -54,6 % | +0,1 % (0,09) | +1,0 % und -0,3 % | nein |
| Nicht gegen die Notenbank, Prather und Bertin, 1997 | 01/1998 | 59 % | 10 | +6,9 % | +9,6 % | -54,6 % | -54,6 % | -0,5 % (-0,35) | -0,6 % und +0,4 % | nein |
| Shiller-KGV, 1998 | 07/1998 | 2 % | 2 | +2,5 % | +9,2 % | -26,9 % | -54,6 % | 0,0 % (-0,02) | +0,6 % und 0,0 % | nein |
| Weniger bei Unruhe, Moreira und Muir, 2017 | 09/2017 | 64 % | 27 | +8,5 % | +14,7 % | -13,8 % | -34,2 % | +0,5 % (0,33) | -0,5 % und +1,6 % | nein |
| Sahm-Regel, 2019 | 06/2019 | 83 % | 4 | +8,4 % | +16,2 % | -34,2 % | -34,2 % | -5,4 % (-2,46) | -9,5 % und -2,0 % | nein |
| **alle zusammen** | 01/1989 | 65 % | 81 | +8,2 % | +11,4 % | -37,5 % | -54,6 % | -0,1 % (-0,16) | -0,1 % und -0,1 % | nein |

Bei der Zinskurve und bei „Weniger bei Unruhe“ sind Teilschritte zu ganzen Wechseln zusammengezählt.

- **Die Coppock-Kurve verfehlt die Vorstufe knapp** (t = 1,994, nötig 2,0), dabei bleibt es. Ihr Vorsprung stammt vor allem aus den 1970ern (+5,4 % pro Jahr, t = 2,16). Seit 2010 sind es -0,4 % (t = -0,94). Bei neun Signalen landet
  auch durch Zufall leicht eines nahe 2.
- **Wer auf die Warnungen hörte, war oft zur falschen Zeit draußen.** Die Sahm-Regel verkaufte im Mai 2020 nach dem Einbruch und verpasste die Erholung. Das sind aber nur zwei Ausstiege. Das Shiller-KGV hielt Anleger seit 1998 bis
  auf sieben Monate vom Markt fern, das kostete 6,7 Punkte pro Jahr.
- **Zinsschritte schützten nicht.** Beide Regeln stiegen bei der ersten Senkung wieder ein und nahmen den Einbruch von 2008 voll mit.
- **Weniger Rückgang gab es nur gegen weniger Rendite.** O'Neils Signal fiel höchstens um 33 statt 55 %, brachte aber 6,0 statt 11,4 % pro Jahr. Dasselbe erreicht man etwa auch, wenn man dauerhaft weniger investiert.
- **Nachgerechnet:** Ein zweites Programm, fertig vor dem ersten Ergebnis, trifft jede Zahl der Tabelle. Sein Autor kannte den Code vom Laden der Daten, ganz unabhängig ist es also nicht. „Weniger bei Unruhe“ wich beim Anteil um höchstens
  0,0007 ab, weil es Monatsrenditen anders verzinst.

## 14. Fondsmanager des Jahres und 53 weitere Fonds (Nachtrag 11 des Prüfplans)

Bis 30.11.2026, Stand `1a23d65`, Selbsttests 7 von 7 bestanden, je ein Lauf.

**A. Den Fonds nach dem Preis kaufen und 36 Monate halten**

| Preise für | Zeitraum | Jahrgänge | pro Jahr | Indexfonds | Alpha (t) | Hälften | drei Jahre davor | drei Jahre danach | danach vorn | Urteil |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| US-Aktien, gegen Vanguard 500 | 02/1988 bis 01/2021 | 26 | +10,6 % | +10,7 % | +0,1 % (0,11) | -1,2 % und +1,4 % | +7,2 % | -0,7 % | 13 von 26 | nein |
| Aktien im Ausland, gegen Vanguard Total International | 02/1997 bis 01/2021 | 21 | +6,8 % | +5,4 % | +1,5 % (1,11) | +2,9 % und -0,7 % | +6,4 % | +0,3 % | 14 von 21 | nein |

„Davor“ und „danach“ ist der Vorsprung pro Jahr vor dem Indexfonds. Auch mit 12 oder 60 Monaten ist nichts belegt (USA t = 0,32 und -0,02, Ausland 0,80 und 1,91).

- **Der Preis belohnt, was schon war.** In den USA lag danach genau die Hälfte vorn, wie beim Münzwurf. Wie gut ein Fonds vorher war, sagte nichts über nachher (Rangkorrelation +0,01).
- **Die bekanntesten Fälle gehen in beide Richtungen:** Peter Lynch lag danach 4,1 Punkte pro Jahr vorn, Bill Miller 5,1. Bruce Berkowitz lag 8,8 zurück, Jim Callinan 18,0.
- **Sieben Jahrgänge fehlen,** weil Yahoo ihre Fonds nicht führt (USA 1989, 1990, 1994, 2010, 2011, Ausland 1995, 2002). In welche Richtung das wirkt, ist offen.

**B. 53 weitere Fonds gegen den S&P 500, vom ersten Tag an**

| Gruppe, gleich gewichtet, ab 2005 | Fonds | vor dem S&P 500 | pro Jahr | S&P 500 | Alpha (t) | Hälften | Urteil |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Geringe Schwankung | 5 | 0 | +10,5 % | +13,5 % | 0,0 % (-0,02) | +4,2 % und -4,0 % | nein |
| Optionsprämien und Angst verkaufen | 10 | 0 | +9,3 % | +10,6 % | +1,0 % (0,55) | +3,8 % und -2,1 % | nein |
| Übernahmen | 5 | 0 | +3,6 % | +10,6 % | +0,3 % (0,58) | +0,7 % und +0,1 % | nein |
| Abspaltungen, Börsengänge, Aktivisten | 4 | 1 | +10,4 % | +11,0 % | -1,0 % (-0,46) | +1,7 % und -4,1 % | nein |
| Dividenden | 8 | 0 | +9,6 % | +10,6 % | 0,0 % (0,01) | +0,2 % und 0,0 % | nein |
| Gute und billige Firmen | 8 | 1 | +10,1 % | +10,7 % | -0,8 % (-0,55) | -0,4 % und -0,8 % | nein |
| KI und Stimmung wählen aus | 2 | 0 | +8,9 % | +14,0 % | -5,4 % (-1,41) | -6,6 % und -4,5 % | nein |
| Mit Leerverkäufen | 9 | 1 | +3,8 % | +10,6 % | +0,7 % (0,40) | +0,7 % und +1,8 % | nein |
| Absicherung gegen Einbrüche | 2 | 0 | -1,6 % | +14,3 % | -2,4 % (-0,97) | +1,4 % und -5,9 % | nein |

- **Zwei Fonds erreichen die Vorstufe „Kandidat“, keiner ist belegt:** The Merger Fund (Übernahmen, Alpha +1,7 %, t = 2,70) und Boston Partners Long/Short (+5,6 %, t = 2,23). Bei beiden ist seit 2016 wenig übrig (+0,3 %, t = 0,38
  und +2,1 %, t = 0,65). Gabelli ABC hat t = 2,54, aber eine negative zweite Hälfte.
- **So viele entstehen auch durch Zufall:** Drei von 53 Fonds liegen über t 2, zu erwarten wären ein bis zwei. Über 3 liegt keiner.
- **Beide Kandidaten passen nicht zum Bot.** Er verkauft nichts leer. Und wer auf angekündigte Übernahmen setzt, gewinnt meist wenig und verliert selten viel, das Gegenteil der Grundregel 2:1. Ein zweiter Test entfällt deshalb.
- **KI als Aktienwähler** (AIEQ, seit 2017) brachte +8,7 % pro Jahr, der S&P 500 +14,0 %. Die Aktien, die im Netz am besten ankommen (BUZZ), brachten +4,5 % gegen +13,8 %.
- **Das Bild ist eher zu gut:** Geschlossene Fonds fehlen, bei den KI-Fonds war das über die Hälfte.
- **Bereinigt und nachgerechnet:** 27 Tage mit falsch verrechneten Ausschüttungen sind ersetzt, mit den rohen Kursen bleiben alle Urteile gleich. Ein zweites Programm trifft 694 von 706 Zahlen genau. Der Rest kam von einem Fehler
  im ersten: Tage ohne laufenden Jahrgang zählten für den Indexfonds mit. Das ist behoben und neu gerechnet, seither stimmen 704 von 706. Es betraf fast nur die 12 Monate.

## 15. Geldregeln berühmter Trader auf Käufen ohne Meinung (Nachtrag 13 des Prüfplans)

04.01.2005 bis 29.12.2023, jede Woche jede Aktie des S&P 500 mit Kursen, 349.162 Käufe, 0,17 % je Kauf und je Verkauf. Alle Regeln bekommen dieselben Käufe, sie unterscheiden sich nur im Umgang danach.

| Regel | gegen | Unterschied pro Jahr | t | Hälften | ohne Kosten (t) | Urteil |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Stop 3 ATR nachziehen (Basso, Tharp) | Halten | -4,18 % | -6,01 | -5,19 % und -3,12 % | -0,82 % (-1,17) | **schadet** |
| 8 % Verlust oder 20 % Gewinn (O'Neil) | Halten | +0,42 % | 0,51 | -0,37 % und +1,04 % | +1,58 % (1,97) | kein Unterschied belegt |
| Gewinne bei 10 % mitnehmen, kein Stop | Halten | +0,33 % | 0,51 | +0,82 % und -0,31 % | +0,94 % (1,43) | kein Unterschied belegt |
| Verlierer verbilligen | Halten | -0,48 % | -1,04 | +0,03 % und -0,99 % | -0,40 % (-0,86) | kein Unterschied belegt |
| Gewinner aufstocken | Halten | -0,42 % | -1,30 | -0,59 % und -0,17 % | -0,31 % (-0,97) | kein Unterschied belegt |
| Turtles mit Zukäufen | Turtles ohne | +0,19 % | 0,25 | +0,24 % und +0,18 % | +0,65 % (0,82) | kein Unterschied belegt |
| zur Ansicht: Turtles ohne Zukäufe | Halten | -5,25 % | -4,36 | -7,67 % und -2,72 % | -1,53 % (-1,30) | schadet |
| zur Ansicht: Stop 8 %, Ziel 16 % | Halten | +0,38 % | 0,46 | -0,29 % und +0,89 % | +1,87 % (2,29) | kein Unterschied belegt |

„Halten“ verkauft nach 252 Handelstagen. Der Unterschied ist um das Marktrisiko bereinigt und gilt je eingesetztem Dollar.

| Regel | Rendite pro Jahr auf das eingesetzte Geld | Gewinner | netto je Kauf | über 20 % Verlust | über 50 % Verlust | Tage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Halten | +10,6 % | 67 % | +12,2 % | 12,3 % | 2,0 % | 243 |
| Stop nachziehen | +5,7 % | 40 % | +0,7 % | 0,4 % | 0,0 % | 23 |
| O'Neil | +9,0 % | 42 % | +2,8 % | 0,1 % | 0,0 % | 72 |
| Gewinne mitnehmen | +10,6 % | 83 % | +4,5 % | 7,0 % | 1,1 % | 100 |
| Verlierer verbilligen | +10,6 % | 77 % | +18,6 % | 5,8 % | 1,1 % | 243 |
| Gewinner aufstocken | +10,3 % | 58 % | +3,1 % | 14,4 % | 2,3 % | 243 |
| Turtles mit Zukäufen | +4,4 % | 20 % | -0,9 % | 0,2 % | 0,0 % | 19 |
| Stop 8 %, Ziel 16 % | +9,0 % | 46 % | +2,3 % | 0,1 % | 0,0 % | 59 |

- **Bassos Münzwurf trägt bei Aktien nicht.** Der nachgezogene Stop verkauft im Schnitt nach 23 Tagen. Vier Fünftel seines Rückstands sind Gebühren, und auch ohne Gebühren bringt er nichts.
- **83 % Gewinner und trotzdem kein Vorteil:** Wer jeden Gewinn bei 10 % mitnimmt, hat fast immer recht und verdient genauso viel wie jemand, der liegen lässt.
- **Verbilligen sieht je Kauf am besten aus und ist es nicht.** Die Zukäufe fallen oft mitten in Einbrüche, nach denen sich der ganze Markt erholte. Gegen andere Aktien an denselben Tagen war nichts gewonnen. Von Firmen, die pleitegingen,
  fehlen die Kurse, der echte Wert liegt also eher tiefer.

**Schützen Stops das Depot?** Ausgestopptes Geld bleibt liegen, bis wieder gekauft wird. Nach dem Plan nein: Die Rückgänge sind klein, die Rendite aber auch.

| Regel | im Schnitt investiert | Rendite pro Jahr | größter Rückgang | Halten mit demselben festen Anteil | Halten mit gleich großem Rückgang | Alpha (t) | Hälften |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| O'Neil | 31 % | +3,7 % | -6,5 % | +4,7 %, Rückgang -19,9 % | +2,5 % | +0,7 % (1,27) | +1,4 % und 0,0 % |
| Stop 8 %, Ziel 16 % | 26 % | +3,3 % | -5,3 % | +4,1 %, Rückgang -16,5 % | +2,4 % | +0,6 % (1,26) | +1,2 % und +0,1 % |
| Stop nachziehen | 11 % | +1,8 % | -4,5 % | +2,5 %, Rückgang -6,5 % | +2,2 % | -0,4 % (-1,56) | -0,6 % und -0,2 % |
| Turtles ohne Zukäufe | 10 % | +1,7 % | -3,3 % | +2,5 %, Rückgang -6,2 % | +2,0 % | -0,4 % (-1,60) | -0,5 % und -0,3 % |

Bei gleich großem Rückgang brachten feste Stops mit Ziel rund einen Punkt pro Jahr mehr als Halten. Das ist nicht belegt, stammt ganz aus der Hälfte mit der Finanzkrise und war erst nach dem Ergebnis dazugekommen. Deshalb gibt es keinen zweiten Test.

**Geprüft:** Ein zweites, nur nach dem Plan geschriebenes Programm kommt auf dieselben Urteile und trifft nach zwei geklärten Kleinigkeiten jede Zelle. Es fand dabei zwei Fehler. Zukäufe am selben Tag zählten in einer Anzeigespalte als einer. Und bei
vier Kürzeln (WM, MNST, TT, T) gehörten die Kurse in frühen Jahren zu einer anderen Firma, zusammen 472 Käufe. Die Tabellen zeigen den berichtigten zweiten Lauf, im ersten (`8f4fdbb`) waren alle Urteile gleich und jede Zahl der ersten Tabelle höchstens 0,12 Punkte anders.
Von den Mitgliedern des Index haben 2005 nur 48 % brauchbare Kurse, 2023 93 %. Es fehlen vor allem Firmen, die es nicht mehr gibt.

**Für den Bot:** Sein Ausstieg mit 2:1 ist nicht schlechter als Halten, solange er nicht zu oft handelt. Den Stop enger nachzuziehen wäre ein Fehler. Der Nachkauf bei Panik ab Risikostufe 6 ist weder als schädlich noch als nützlich belegt.

## 16. Sell in May und Monatswechsel außerhalb der USA (Nachtrag 14 des Prüfplans)

Bis 30.10.2026, Stand `a157636`, ein Lauf, nach 0,05 % je Kauf und je Verkauf.

| Regel | geprüft ab | Alpha in Dollar (t) | Hälften | Alpha in Euro (t) | Hälften | Urteil |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| **Sell in May, alle drei Regionen** | 2003 | +2,6 % (1,41) | +3,0 % und +2,2 % | +1,4 % (0,88) | +1,3 % und +1,5 % | **offen** |
| Europa | | +3,3 % (1,63) | +3,5 % und +3,2 % | +2,3 % (1,28) | +2,1 % und +2,4 % | |
| Japan | | +1,4 % (0,83) | +2,4 % und +0,3 % | +0,4 % (0,22) | +1,0 % und -0,4 % | |
| Asien-Pazifik ohne Japan | | +2,8 % (1,33) | +2,7 % und +3,4 % | +1,7 % (0,87) | +0,9 % und +2,6 % | |
| **Monatswechsel, alle drei Regionen** | 04/2008 | -1,3 % (-0,84) | -0,6 % und -2,0 % | -0,7 % (-0,45) | +0,7 % und -2,0 % | **nicht bestätigt** |
| Europa | | -0,4 % (-0,24) | +0,3 % und -1,1 % | +0,2 % (0,14) | +1,5 % und -1,1 % | |
| Japan | | -4,0 % (-2,12) | -3,1 % und -5,1 % | -3,4 % (-1,76) | -1,7 % und -5,1 % | |
| Asien-Pazifik ohne Japan | | +0,5 % (0,29) | +0,8 % und +0,1 % | +1,1 % (0,72) | +2,1 % und +0,2 % | |

- **Sell in May zeigt überall in die richtige Richtung, ist aber nicht belegt.** Wer von Mai bis Oktober draußen war, bekam in Euro 6,7 statt 8,8 % pro Jahr, bei 30,9 statt 49,9 % größtem Rückgang. Mehr Rendite bringt die Regel also nicht.
- **Der Monatswechsel ist verschwunden.** In Japan waren diese Tage seit 2008 sogar schlechter als andere, vor Kosten bleibt auch im Mittel aller Regionen nichts.
- **Die Weihnachtsrallye bleibt damit die einzige bekannte Kalenderregel, die nach ihrem Erscheinen hielt.**

**Geprüft:** Ein zweites, nur nach dem Plan geschriebenes Programm kommt auf dieselben Urteile. Beim Monatswechsel lässt das erste den 30.10.2026 weg, weil der November noch fehlt. Das verschiebt das Alpha um höchstens 0,07 Punkte. Es sind 24 Winter,
nicht 23, weil der angefangene Winter 2003 mitläuft.

## Was das heißt

1. **Die Regel allein war nicht das Geheimnis.** Was von diesen Methoden im Kurs steht und sich programmieren lässt, bringt bei großen US-Aktien keinen belegbaren Vorteil.
   Was bleibt, ist Ermessen, Firmenwahl, Hebel oder Glück. Welches davon, zeigt der Test nicht.
2. **Lange laufen lassen ist weniger schlecht als schnell handeln.** Die fünf Regeln mit einem Alpha über null halten Wochen bis Monate. Jede Regel, die nur wenige Tage
   hält, verliert auf Aktien nachweislich.
3. **Der Vorsprung ist verschwunden, falls es ihn gab.** Alle fünf lagen bis Mitte 2014 vorn und danach nicht mehr.
4. **Viele Gewinner heißt nicht Gewinn.** Connors' Regeln gewinnen bis zu 71 % der Trades, verlieren aber beim Verlust mehr als sie sonst gewinnen.
5. **Für das Nachmachen, was Berühmte kaufen, ist kein Vorsprung vor dem Markt belegt,** weder bei den Fonds, die es mit echtem Geld tun, noch in der Nachrechnung mit den Meldungen. Auch dem zuletzt Besten zu folgen, belegte keinen.
6. **Rückrechnungen im Internet zählen erst ab dem Tag, an dem sie erschienen.** Von 13 bekannten Fondsdepots brachte danach eines mehr als der S&P 500, mit größerem Rückgang. Das einzige auffällige hielt auf anderen Jahren nicht.
7. **Eine Regel hat gehalten, aber nicht dort, wo der Bot handelt.** Die Weihnachtsrallye besteht in Japan und Asien-Pazifik, bei US-Aktien seit 1999 nicht. Sell in May, Monatswechsel, Feiertage und Montag brachten nach
   ihrem Erscheinen und nach Kosten nichts Belegbares. Das gilt für Sell in May und Monatswechsel auch
   außerhalb der USA.
8. **Daytrading scheitert an den Kosten.** Vor Kosten bewegen sich alle drei Strategien leicht im Plus, keine davon belegbar. Wer mehrmals am Tag handelt, zahlt mehr, als dort zu holen ist.
9. **Kein berühmtes Warnsignal ersetzt das Aushalten.** Neun Signale zusammen brachten seit 1989 gegenüber einem gleich stark investierten Depot nichts. Wer ruhiger schlafen will, investiert besser dauerhaft einen kleineren Teil.
10. **Auszeichnungen und gute Geschichten sind kein Vorsprung.** Von 97 Fonds mit bekannter Strategie schlugen 9 den S&P 500, bei keinem ist Können belegt. Das gilt für ausgezeichnete Manager, KI-Fonds, Dividendenaristokraten und
    Optionsprämien gleichermaßen.
11. **Der Umgang mit der Position macht aus einem beliebigen Kauf keinen guten.** Stops, Ziele, Verbilligen und Aufstocken verschieben nur, wie oft und wie hoch man gewinnt. Unterm Strich zählt, wie viel man handelt: Wer alle paar Wochen
    ausgestoppt wird, zahlt das mit rund vier Punkten pro Jahr.

## Schluss

In den untersuchten US-Tests hat keine der Regeln einen belastbaren Vorteil für den Bot gezeigt. Einzelne Regeln, Fonds und Depots lagen in ihrem Zeitraum vor dem S&P 500,
ohne dass daraus Können belegt wäre. Die Weihnachtsrallye ist außerhalb der USA belegt. Ein Grund, eine der vier vom Bot abgelehnten Regeln zu aktivieren, ergibt sich nicht.

## Was es nicht beweist

- **Nicht stichtagsgetreu nachgerechnet.** Mit dem korrigierten Programm können die Zahlen anders ausfallen. Ein Vergleich mit Kaufen und Halten über dieselben Tage, mit
  gleichem Startkapital und gleicher Währung und mit Handelskosten und Steuern getrennt ist offen, weil dafür keine Kurse vorliegen, die zulässig genutzt werden können.
  Alle Ergebnisse sind vor Steuern.
- **Nicht mit den Zahlen des Bots vergleichen.** Hier steigt jede Regel so aus, wie es der Trader beschreibt. Im Paper-Trading und in der Gegenprobe des Bots gelten immer Stop und Ziel
  im Verhältnis 2:1, der Ausstieg der Regel kommt nur dazu. Trendfolge, die Gewinne lange laufen lässt, ist dort eine andere Strategie.
- Bei kleineren, wilderen Firmen kann es anders sein. Minervini und Kullamägi handeln dort. Der Maßstab dafür fehlt: Pleitegegangene kleine Firmen haben wir nicht.
- Ganz tot sind die Daytrading-Strategien damit nicht. In zwei bis vier Jahren lässt sich vor Kosten weder belegen, dass der Vorteil weg ist, noch, dass es ihn noch gibt. Wer viel größere Orders fast ohne
  Gebühr ausführt, rechnet anders. Beim Ausbruch nutzten die Autoren außerdem bis zu vierfachen Kredit.
- Die Turtles handelten Rohstoffe, Zinsen und Währungen in beide Richtungen. Auf Aktien zahlen ihre vielen kleinen Käufe vor allem Gebühren.
- O'Neil und Minervini verlangen dazu wachsende Gewinne. Das fehlt im Nachbau, nicht aber bei FFTY.
- Drei der sechs Fonds ohne Kurse enden bei Yahoo 2021, 2024 und Anfang 2026 und sind vermutlich geschlossen. Das Bild der Fonds ist damit eher zu gut.
- Yahoo rechnet nach Abspaltungen manchmal alte Kurse herunter, die Dividenden davor aber nicht. Dann entstehen erfundene Gewinne. Bei den Aktien aus Abschnitt 1 fand die Suche zwei Fälle, Danaher
  (05.07.2016) und Xerox (03.01.2017). Solche Fehler schönen Regeln, die starke Aktien kaufen, am „nein“ ändern sie also nichts.
- GMOM beginnt bei Yahoo erst Ende 2018. GLRE springt am 30.09.2008 um 28 % und am nächsten Tag zurück, auf den ganzen Zeitraum hebt sich das auf.
- „Netto je Kauf“ der Turtles in der Ausgabe des Programms wiegt Käufe, die gleich ausgestoppt wurden, zu stark. Entscheidend ist das Alpha.
