# Strategien erfolgreicher Trader: bestehende Regeln suchen und prüfen

Auftrag vom 29.12.2026: nicht alles neu erfinden, sondern im Internet nach Strategien suchen, die es schon gibt, zum Beispiel von erfolgreichen Tradern, und
sie überprüfen.

Warum das nötig ist: Bekannt werden nur die Gewinner. In der US Investing Championship meldeten 2022 nach zehn Monaten 26 von 316 Teilnehmern einen Gewinn,
2026 nach neun Monaten 85 von 712 ([Auswertung](https://completetradersedge.com/us-investing-championship/)). Ob eine Regel den Erfolg gemacht hat oder das Glück
des einen unter Hunderten, sieht man dem Sieger nicht an. Man kann aber nachrechnen, was die Regel ohne ihn bringt.

## Prüfplan, festgelegt am 29.12.2026, bevor eine Zahl aus echten Kursen angesehen war

### 1. Regeln auf Aktien (entscheidet)

Aktien des S&P 500, jede nur solange sie im Index war, 2005 bis 2023. Kosten 0,17 % je Kauf und je Verkauf. Jede Regel gibt es genau einmal, ohne Einstellungen
zum Drehen. Der Ausstieg ist der des Traders, nicht der des Bots.

| Regel | Von wem | Kurz |
| --- | --- | --- |
| `turtle_kurz`, `turtle_lang` | Richard Dennis, William Eckhardt | Ausbruch über das 20- oder 55-Tage-Hoch, Nachkauf in vier Teilen, Stop zwei Spannen, raus am 10- oder 20-Tage-Tief ([Regeln](https://ryanoconnellfinance.com/turtle-trading-rules-and-backtests/)) |
| `darvas` | Nicolas Darvas | Box am Jahreshoch, Kauf über dem Deckel, Stop unter dem Boden, jede neue Box zieht ihn nach ([Regeln](https://www.tradingsim.com/day-trading/darvas-box)) |
| `oneil` | William O'Neil | Ausbruch aus einer Basis von sieben Wochen mit viel Umsatz und relativer Stärke ab 80, Stop 8 %, Ziel 20 %, Läufer acht Wochen halten |
| `weinstein` | Stan Weinstein | Wochenkerzen: aus der Seitwärtsphase nach oben, 30-Wochen-Schnitt, doppelter Umsatz ([Test von Bulkowski](https://www.thepatternsite.com/Stages.html)) |
| `minervini_vorlage` | Mark Minervini | alles halten, was seine acht Bedingungen erfüllt, bis unter den 200-Tage-Schnitt ([Test](https://www.marketinout.com/blog/minervini-trend-template-backtest-markets)) |
| `minervini_vcp` | Mark Minervini | dieselbe Vorlage, dann enge Pause und Ausbruch mit Umsatz, Stop höchstens 8 %, Hälfte bei +20 % |
| `clenow` | Andreas Clenow | Rangliste nach Steigung mal Bestimmtheitsmaß über 90 Tage, wöchentlich, Größe nach Schwankung ([Regeln](https://www.quantconnect.com/forum/discussion/10493/andreas-clenow-momentum-strategy-using-framework-from-stocks-on-the-move-book/p1)) |
| `kullamaegi` | Kristjan Kullamägi | stärkste 5 % der letzten 1, 3 oder 6 Monate, Pause, Ausbruch, Hälfte nach vier Tagen, Rest am 20-Tage-Schnitt ([Regeln](https://completetradersedge.com/?p=233509)) |
| `raschke_gral`, `raschke_suppe` | Linda Raschke, Larry Connors | Rücksetzer an den 20-Tage-Schnitt bei ADX über 30 ([Regeln](https://tradingsetupsreview.com/the-holy-grail-trading-setup)), misslungener Ausbruch unter das 20-Tage-Tief |
| `connors_rsi2` | Larry Connors | RSI(2) unter 5 über dem 200-Tage-Schnitt, raus über dem 5-Tage-Schnitt |
| `wilcox` | Cole Wilcox, Eric Crittenden | Kauf am Allzeithoch, nachgezogener Stop zehn Tagesspannen ([Studie](https://www.cis.upenn.edu/~mkearns/finread/trend.pdf), [Neuauflage 2025](https://concretumgroup.com/does-trend-following-still-work-on-stocks/)) |
| `hoch52` | Thomas George, Chuan-Yang Hwang | jeden Monat das Zehntel, das seinem Jahreshoch am nächsten ist. Kein Trader, aber der auffälligste reine Kurswert in `../landkarte` |

**Rechnung:** Alle Trades einer Regel zusammen bilden ein Depot, jeder zählt gleich viel. Bei weniger als 20 gleichzeitigen Trades liegt der Rest als Geld zum
Zins dreimonatiger US-Staatspapiere. Entschieden wird mit dem Schluss von Tag t, gekauft zur nächsten Eröffnung oder über eine Order, die schon im Markt lag. Ob
das Tagestief vor oder nach einem solchen Kauf lag, weiß die Tageskerze nicht. Dann zählt der Stop am Kauftag nur, wenn der Schluss darunter liegt oder zur
Eröffnung gekauft wurde.

**Maßstab:** alle Indexaktien mit Kursen, gleich gewichtet. Gemessen wird das Alpha über dem Geldzins, damit weder viel noch wenig Marktrisiko als Können zählt.

- **Belegt:** Alpha nach Kosten mit t ab 3,0 und in beiden Hälften (bis und ab Mitte 2014) über null. Bei 22 Regeln wäre t = 2 oft nur Zufall.
- **Kandidat:** t ab 2,0 und beide Hälften über null. Der wird einmal auf 946 kleineren Firmen wiederholt, an denen diese Regeln noch nie gerechnet wurden (`neu`). Hält er
  dort mit t ab 2,0, kommt die Schlussprüfung ab 2024, die bis dahin zu bleibt.
- **Nur zur Ansicht:** Ergebnis je Kauf gegen den Markt in denselben Tagen, Alpha nach dem Jahr der Veröffentlichung, Verhältnis von Gewinn zu Verlust und ein Depot
  mit höchstens 20 Aktien zu je 5 %.

### 2. Kurzfristige Regeln auf Indexfonds

Von Larry Connors (`connors_rsi2`, `cum_rsi`, `doppel_sieben`, `mehrere_tage_runter`, `r3`, `drei_tiefere`) und Larry Williams (`williams_ausbruch`,
`williams_oops`). Sie stammen aus Büchern bis 2009 und sind für Indizes gedacht. Entscheidend sind deshalb SPY, QQQ, IWM, DIA und MDY von 2010 bis 2023, also nur
Jahre nach dem Erscheinen. Kosten 0,05 % je Kauf und je Verkauf, weil diese Fonds fast ohne Spanne gehandelt werden, daneben zur Ansicht 0,17 %. Dieselben Stufen
wie oben, Hälften bis und ab 2017. Wiederholung auf neun Branchen und 22 Ländern und Regionen.

### 3. Fonds, die solche Strategien mit echtem Geld umsetzen

Kein Nachrechnen, sondern was Anleger bekommen haben: 50 Fonds und Beteiligungen aus `fonds.json`, ausgewählt vor dem Laden der Kurse, von ihrem ersten Tag bis
heute, mit Ausschüttungen und nach allen Gebühren, gegen den SPY im selben Zeitraum. Alpha aus Wochenrenditen. Es geht um das Gesamtbild je Gruppe. Dass bei 50
Fonds einzelne vorn liegen, ist zu erwarten und kein Beleg. Geschlossene Fonds fehlen meist, das Bild ist also eher zu gut. Für CANGX, EQCHX, WAVIX, SEQUX, GFGF
und TPOU.L liefert Yahoo keine Kurse. Statt PSH.AS steht PSHZF in der Liste.

## Nachtrag 1: Intraday-Strategie von 2024, festgelegt am 29.12.2026, bevor Kurse geladen waren

Carlo Zarattini, Andrew Aziz und Andrea Barbon veröffentlichten im Mai 2024 „Beat the Market“ ([Studie](https://www.sfi.ch/de/publications/n-24-97-beat-the-market-an-effective-intraday-momentum-strategy-for-s-p500-etf-spy)):
im S&P-500-Fonds SPY von 2007 bis Anfang 2024 ohne Kredit +9,7 % pro Jahr nach Kosten, Sharpe 1,24. Zarattini handelt selbst, Aziz führt eine bekannte Handelsschule.

**Regel** (`intraday.py`): Aus den letzten 14 Tagen ergibt sich, wie weit sich der Kurs bis zu jeder Uhrzeit üblicherweise von der Eröffnung entfernt. Geprüft wird zu
jeder vollen und halben Stunde von 10:00 bis 15:30. Liegt der Kurs über diesem Bereich und über dem volumengewichteten Durchschnittskurs des Tages, wird gekauft,
darunter auf fallende Kurse gesetzt, dazwischen nichts gehalten. Kurslücken zum Vortag verschieben den Bereich. Zum Börsenschluss ist alles verkauft. Ohne Kredit.

- **Zeitraum:** nur ab 01.06.2024, also nach dem Erscheinen. Die Jahre davor dienen allein als Kontrolle, ob der Nachbau stimmt: Dort muss er im Plus liegen.
- **Entscheidend:** SPY mit 0,02 % je Kauf und je Verkauf, das ist bei einer Order von 10.000 $ rund das Doppelte von Mindestgebühr und Spanne. Daneben die Kosten der Studie
  (0,001 %) und die der anderen Indexfonds (0,05 %). QQQ, IWM und DIA nur zur Ansicht, ebenso die Fassung ohne fallende Kurse, denn der Bot darf nur kaufen.
- **Urteil:** Alpha gegen SPY null oder darunter: „hält nicht“. t ab 2,0 und beide Hälften über null: „Kandidat“ für das Paper-Trading. Sonst „offen“. Belegen lässt sich
  in zweieinhalb Jahren nichts: Selbst wenn die Strategie so gut bleibt wie in der Studie, liegt t im Mittel nur bei 2,0.
- **Abweichungen:** 30-Minuten-Kerzen statt Minuten, auch für den Durchschnittskurs. Gehandelt wird zur Eröffnung der nächsten Kerze. Dividenden verschieben die Kurslücke
  viermal im Jahr geringfügig.

## Nachtrag 2: Nachkaufen, was bekannte Investoren melden, festgelegt am 29.12.2026, bevor eine Rendite gerechnet war

Große US-Verwalter melden ihre Aktien 45 Tage nach jedem Quartal (Formular 13F). Wer Berkshires Käufe bis 2006 nach der Meldung nachkaufte, lag laut einer
[Studie](https://www.gurufocus.com/news/17637/imitation-is-the-sincerest-form-of-flattery-warren-buffett-and-berkshire-hathaway) deutlich vor dem Markt. Gilt das noch?

**Daten:** Meldungen von neun Verwaltern seit Mitte 2013 ([Hugging Face](https://huggingface.co/datasets/eagle0504/sec-13f-holdings), CC0). Bekannt waren vor der Festlegung nur
Zeilenzahlen, Meldetage und für wie viele Positionen es Kurse gibt.

**Entscheidend** sind die sechs, die einzelne Aktien auswählen und 2013 schon berühmt waren: Berkshire Hathaway (Buffett), Greenlight (Einhorn), Lone Pine (Mandel), Paulson, Pershing Square
(Ackman) und Third Point (Loeb). ARK wurde erst 2020 berühmt, AQR und Bridgewater streuen über Hunderte Aktien. Diese drei stehen nur zur Ansicht da.

**Regeln** (`nachkaufen.py`), jede genau einmal, 2013 bis 2023, Kosten 0,17 % je Kauf und je Verkauf, gekauft zum Schluss des Handelstags nach der Meldung:

1. die zehn größten Positionen je Verwalter, gleich gewichtet, bis zur nächsten Meldung
2. nur die größte Position je Verwalter
3. jede neue Position ab 2 % des Depots, ein Jahr gehalten, bei weniger als 20 der Rest als Geld

Optionen zählen nicht. Bei Nachmeldungen gilt der spätere Tag, damit nichts zu früh bekannt ist. Kommt sie erst nach dem nächsten Quartalsbericht, entfällt sie.

**Maßstab:** Alpha gegen den SPY mit Ausschüttungen, über dem Geldzins. Dieselben Stufen wie oben, Hälften bis und ab 2019. Ein Kandidat wird an zehn anderen Verwaltern
wiederholt, die 2013 ebenfalls bekannt waren (Duquesne, Soros, Icahn, Tiger Global, Baupost, Viking, Coatue, ValueAct, Trian, Appaloosa), danach folgen die Jahre ab 2024.

**Grenze:** Für etwa jede zehnte große Position fehlen Kurse, vor allem nach Übernahmen und Pleiten, bei Paulson für jede dritte. Ihr Anteil geht auf die übrigen Aktien des
Verwalters über. Zur Ansicht läuft dieselbe Rechnung mit SPY an ihrer Stelle.

## Nachtrag 3: den zuletzt besten Verwaltern folgen, festgelegt am 29.12.2026, bevor eine Rendite gerechnet war

Berühmten Investoren nachzukaufen brachte nichts. Berühmt wird man aber erst nach dem Erfolg. Die neue Vermutung: Wer in den letzten zwei Jahren mit dem, was er meldet, vorn lag, wählt auch
weiter besser aus. Für Hedgefonds stimmte das früher deutlich, seit 2003 nicht einmal mehr halb so stark ([Bollen, Joenväärä und Kauppila 2024](https://cfr.ivo-welch.org/forthcoming/papers/bollen2024decreasing.pdf)).
Zwei weitere Vermutungen nutzen dieselben Daten: Die Aktien, von denen ihre Halter am meisten überzeugt sind, laufen besser ([Cohen, Polk und Silli](https://personal.lse.ac.uk/polk/research/BestIdeas.pdf)),
und ebenso die, die immer mehr Verwalter halten ([Chen, Hong und Stein](https://www.nber.org/papers/w8151)). Die Studie zur Überzeugung rechnet ab dem Quartalsende, als die Meldung noch niemand kannte. Hier zählt nur,
was ein Anleger wissen konnte.

**Daten:** alle 13F-Meldungen seit Mitte 2013 ([Hugging Face](https://huggingface.co/datasets/austin-starks/sec-ownership-disclosures), Aufbereitung MIT). Auch die Kurse kommen daraus: Wert geteilt durch Stückzahl, im Median
über mindestens fünf Verwalter. So fehlen auch Firmen nicht, die übernommen wurden oder pleitegingen. Splits erkennt man daran, dass sich die Stückzahl bei allen Haltern zugleich ändert
(`meldungen_bauen.py`). Dividenden fehlen, auch beim Vergleich. Verschwindet eine Aktie, zählt sie in ihrem letzten Quartal wie der S&P 500.

**Wer zählt als Auswähler:** 10 bis 100 einzelne Aktien, mindestens 100 Millionen Dollar, höchstens 10 % in Fonds. Optionen zählen nicht.

**Zeitablauf:** Stand am Ende von Quartal q, gemeldet im Lauf von q+1, gekauft am Ende von q+1, gehalten bis zum Ende von q+2. Kosten 0,17 % je Kauf und je Verkauf.

**Regeln** (`folgen.py`), jede genau einmal, bis Ende 2023:

1. **den Besten folgen:** Jedes Quartal die 20 Verwalter mit dem höchsten t-Wert des Vorsprungs vor dem S&P 500 in den letzten acht Quartalen, gemessen an ihren nachgekauften zehn größten Positionen. Von
   jedem diese zehn, gleich gewichtet.
2. **Überzeugung:** die 50 Aktien, die beim größten Anteil ihrer Halter unter den ersten fünf Positionen stehen.
3. **Breite:** die 50 Aktien, bei denen die Zahl der Halter am stärksten zugenommen hat, unter den Verwaltern, die in beiden Quartalen gemeldet haben.

Bei 2 und 3 zählen Aktien mit mindestens zehn Haltern unter den Auswählern und einem Kurs ab 5 Dollar, wie er damals war.

**Urteil:** Alpha je Quartal nach Kosten gegen den S&P 500 und gegen den Durchschnitt ohne Auswahl (alle bewerteten Verwalter, bei 2 und 3 alle zulässigen Aktien, ohne Kosten). Es zählt der kleinere
der beiden t-Werte: ab 3,0 belegt, ab 2,0 Kandidat, jeweils nur mit beiden Hälften über null. Ein Kandidat wird auf den Quartalen ab 2024 einmal wiederholt.
Zur Ansicht: der Vorsprung im nächsten Quartal für alle fünf Fünftel der Verwalter, vom zuletzt besten bis zum schlechtesten.

**Grenze:** Die Regel handelt nur viermal im Jahr und sechs Wochen später, als es ginge, weil es aus den Meldungen nur Quartalskurse gibt. Bei rund 33 Quartalen lässt sich nur ein Vorsprung von mehreren
Prozentpunkten pro Jahr belegen. Abspaltungen sehen wie Verluste aus, weil die neue Aktie unter einer eigenen Nummer steht. Ändert eine Firma ihre Nummer, zählt sie ein Quartal lang wie der S&P 500.

**Vor dem Lauf an den Daten geprüft, ohne Renditen:** Die Kurse aus den Meldungen treffen den Tagesschluss am Quartalsende bei bekannten Split-Tagen in 99,7 % der Fälle auf 1 % genau. Als Split gilt nur ein runder
Faktor, den fast alle Halter zugleich zeigen. Sonst haben sie bloß dazugekauft.

**Nach einer weiteren Datenprüfung geändert, vor dem ersten Ergebnis:** (1) Einige Verwalter melden ab Ende 2022 tausendfach zu hohe Werte. Deshalb gilt der Median aller Meldungen als Anker, und nur Meldungen in
seiner Nähe bestimmen den Kurs. (2) Quartalsrenditen über +200 % oder unter -60 % zählen nur bei mindestens 20 gemeinsamen Haltern, sonst wie der S&P 500. Meist steckt eine Zusammenlegung mit neuer Nummer
dahinter. (3) Bei „Breite“ muss es die Aktie schon im Quartal davor gegeben haben. Ein Börsengang ist kein Meinungswechsel. (4) Gezählt wird ab dem 30.06.2013, davor meldeten nur einzelne.

## Nachtrag 4: zwei Daytrading-Strategien, festgelegt am 29.12.2026, bevor Kurse geladen waren

Carlo Zarattini und Andrew Aziz haben zwei Regeln veröffentlicht, die im Internet oft als Beweis dienen, dass sich Daytrading lohnt. Geprüft wird nur mit Kursen, die ihre Studien noch nicht kannten
(`tagehandel.py`).

| Regel | Studie | geprüft ab |
| --- | --- | --- |
| **Ausbruch der ersten fünf Minuten:** Steigt QQQ in der ersten Kerze, zur Eröffnung der zweiten kaufen, sonst auf fallende Kurse setzen. Stop am anderen Ende der ersten Kerze, Ziel beim Zehnfachen des Risikos, sonst Verkauf zum Börsenschluss. Höchstens 1 % des Depots am Stop | [Can Day Trading Really Be Profitable?](https://papers.ssrn.com/abstract=4416622), Kurse bis 17.02.2023 | 01.03.2023 |
| **Durchschnittskurs:** QQQ halten, solange der Kurs über dem volumengewichteten Durchschnitt des Tages (VWAP) liegt, darunter auf fallende Kurse setzen. Minutenkerzen, zum Börsenschluss alles verkauft | [VWAP, The Holy Grail](https://concretumgroup.com/volume-weighted-average-price-vwap-the-holy-grail-for-day-trading-systems/): +671 % von 2018 bis 28.09.2023 | 01.10.2023 |

- **Schon bekannt:** Ein [Nachbau](https://www.mql5.com/en/blogs/post/776235) des Ausbruchs auf fünf Indizes fand den Vorteil vor Kosten wieder, nach Kosten blieb nichts. Beim Durchschnittskurs berichten
  [andere](https://www.quantconnect.com/forum/discussion/16706/bear-bull-traders-039-paper-on-quot-the-holy-grail-quot-not-so-fast/) von viel schlechteren Ergebnissen als in der Studie.
- **Entscheidend:** QQQ mit 0,02 % je Order, ohne Kredit. Beide Studien rechnen fast ohne Kosten, die erste dazu mit bis zu vierfachem Kredit. Zur Ansicht ohne Kosten und mit 0,05 %, der Ausbruch auf
  SPY, beides nur mit Käufen und die Kosten je Order, ab denen nichts übrig bleibt.
- **Urteil** wie in Nachtrag 1: „hält nicht“, „offen“ oder „Kandidat“ (t ab 2,0, beide Hälften über null).
- Treffen Stop und Ziel in dieselbe Kerze, zählt der Stop.

## Nachtrag 5: bekannte Fondsdepots, festgelegt am 29.12.2026, bevor eine Rendite gerechnet war

Im Internet kursieren feste Regeln, nach denen man einmal im Monat zwischen Indexfonds wechselt. Ihre Rückrechnungen sehen fast immer glänzend aus. Das beweist wenig, weil die Regel an denselben Jahren
gebaut wurde. `fondsdepots.py` rechnet deshalb jede Regel **erst ab dem Monat nach ihrem Erscheinen**, bis heute.

| Regel | Quelle | geprüft ab |
| --- | --- | --- |
| **Permanent Portfolio:** je 25 % Aktien, lange Staatsanleihen, kurze Staatsanleihen, Gold, einmal im Jahr angeglichen | [Harry Browne](https://en.wikipedia.org/wiki/Fail-Safe_Investing), 1999 | 01/2005, erst seit Ende 2004 gibt es den Goldfonds |
| **GTAA 5:** je 20 % US-Aktien, Aktien Ausland, Anleihen, Immobilien, Rohstoffe, aber nur über dem Schnitt der letzten zehn Monate | [Meb Faber](https://edgetools.pages.dev/portfolio-models/gtaa5-live), Frühjahr 2007 | 07/2007 |
| **Drei stärkste Branchen**, nur wenn der S&P 500 über seinem Zehnmonatsschnitt liegt | [Meb Faber](https://the7circles.uk/?p=35490), 2010 | 01/2011 |
| **Global Equities Momentum:** S&P 500 oder Aktien Ausland, was in zwölf Monaten besser lief. Lag der S&P 500 hinter dem Geldzins, Anleihen | [Gary Antonacci](https://indexswingtrader.blogspot.com/2016/10/prospecting-dual-momentum-with-gem.html), Buch 2014 | 01/2015 |
| **All Weather:** 30 % Aktien, 40 % lange, 15 % mittlere Staatsanleihen, je 7,5 % Gold und Rohstoffe | [Ray Dalio bei Tony Robbins](https://awealthofcommonsense.com/2014/11/back-testing-tony-robbins-weather-portfolio/), 11/2014 | 01/2015 |
| **Doppelter S&P 500** über dem 200-Tage-Schnitt, sonst Geld | [Gayed und Bilello](https://the7circles.uk/?p=36245), „Leverage for the Long Run“, 03/2016 | 04/2016 |
| **VAA-G4:** stärkster von vier Fonds, sobald einer davon fällt, die stärkste Anleihe | [Keller und Keuning](https://de.tradingview.com/script/AGViqeuJ-Vigilant-Asset-Allocation-VAA/), 07/2017 | 08/2017 |
| **Accelerating Dual Momentum:** S&P 500 oder kleine Firmen im Ausland, fallen beide, lange Staatsanleihen | [Engineered Portfolio](https://turingtrader-com.web.app/portfolios/ep-accelerating-dual-momentum), 05/2018 | 06/2018 |
| **DAA-G12:** sechs stärkste von zwölf Fonds. Schwellenländer und Anleihen warnen: Fällt eines, die Hälfte in Sicherheit, fallen beide, alles | [Keller und Keuning](https://indexswingtrader.blogspot.com/2018/07/announcing-defensive-asset-allocation.html), 07/2018 | 08/2018 |
| **55 % dreifacher S&P 500, 45 % dreifache lange Staatsanleihen**, vierteljährlich angeglichen | [„Hedgefundie“ im Bogleheads-Forum](https://www.optimizedportfolio.com/hedgefundie-adventure/), 08/2019 | 09/2019 |
| **BAA-G12 und BAA-G4:** wie DAA, aber vier Warnfonds, und schon einer reicht für den Rückzug | [Wouter Keller](https://thechartist.com.au/wp-content/uploads/2024/12/5369/SSRN-id4166845.pdf), 07/2022 | 08/2022 |
| **HAA:** vier stärkste von acht Fonds, inflationsgeschützte Anleihen warnen | [Keller und Keuning](https://indexswingtrader.blogspot.com/2023/02/introducing-hybrid-asset-allocation-haa.html), 02/2023 | 03/2023 |

- **Rechnung:** entschieden zum Monatsende, gehandelt zum Schluss des nächsten Tages. 0,05 % je Kauf und je Verkauf entscheiden, 0,17 % zur Ansicht. Kurse mit Ausschüttungen, freies Geld bringt den Geldzins.
- **Maßstab:** der S&P 500 und eine schlichte Mischung aus 60 % S&P 500 und 40 % mittleren Staatsanleihen. Die Mischung ist wichtig, weil fast alle Regeln weniger schwanken als der S&P 500.
- **Urteil:** Alpha gegen beide Maßstäbe über null, dazu gegen den S&P 500 in beiden Hälften. „Kandidat“ ab t 2,0, „belegt“ ab t 3,0, es zählt der kleinere t-Wert.
- **Alle zusammen:** Aus einer Regel über wenige Jahre lässt sich kaum etwas schließen. Deshalb zusätzlich das gleich gewichtete Mittel aller Regeln, die es zum jeweiligen Zeitpunkt schon gab, ab 2015.
- **Schon bekannt:** 2022 fielen Aktien und Anleihen zugleich. Das traf alle Regeln mit festen Anleihen, das weiß ich vor der Rechnung. Eine eigene Trendregel für Fonds bestand schon nicht (`../fondstrend`).
- **Festgelegt, wo die Quelle offen ist:** Faber nennt mehrere Zeiträume und Zahlen von Branchen, hier zählen drei Branchen und die Summe aus 1, 3, 6, 9 und 12 Monaten.

**Nach einer Datenprüfung geändert, vor dem ersten Ergebnis:** Gerechnet wird bis 30.11.2026 statt bis heute. Bei mindestens fünf Fonds (VEA, VEU, VGK, VWO, DBC) hatte Yahoo am 29.12.2026 die Ausschüttungen vom
Dezember noch nicht eingetragen. Sie sähen wie ein Verlust von 1 bis 3 % aus. Der Vergleich der Fonds mit echtem Geld (ERGEBNIS.md, Abschnitt 3) lief bis 28.12.2026 und wird deshalb mit demselben Enddatum
noch einmal gerechnet.

## Nachtrag 6: Permanent Portfolio auf älteren Jahren, festgelegt am 29.12.2026 nach Nachtrag 5

Von 13 Fondsdepots kam nur eines auf „Kandidat“ (t = 2,11). Bei so vielen Versuchen ist das wenig. Harry Browne beschrieb die Aufteilung schon in seinem
[Buch vom November 1987](https://www.kirkusreviews.com/book-reviews/harry-browne-4/why-the-best-laid-investment-plans-usually-go-w/print/), Aktien, Anleihen, Gold und Geld „etwa gleich viel“. Die Jahre **1988 bis 2004**
liegen also nach dem Erscheinen und vor dem Test mit Indexfonds. Sie entscheiden (`dauerdepot.py`).

- **Bausteine:** US-Aktienmarkt und Geldzins von Kenneth French, eine 30-jährige und für 60/40 eine 10-jährige US-Staatsanleihe, monatlich aus den Marktrenditen nachgerechnet (Yahoo, `^TYX` und `^TNX`), Gold aus
  der Preisliste der Weltbank (CC BY 4.0, Zusammenstellung von [datahub](https://datahub.io/core/gold-prices)). Browne nahm Geld statt kurzer Anleihen.
- **Eichung zuerst:** Für 02/2005 bis 2026 muss der Nachbau die +7,0 % pro Jahr der Indexfonds auf 0,5 Punkte treffen, dazu Alpha gegen Aktien über null. Sonst wird nicht weiter gerechnet.
- **Urteil:** „bestätigt“, wenn das Alpha gegen Aktien und gegen 60/40 je t ab 2,0 hat und gegen Aktien in beiden Hälften über null liegt. „Offen“, wenn nur die Vorzeichen stimmen, sonst „nicht bestätigt“.
- **Zur Ansicht:** 1978 bis 1987, die Jahre vor dem Buch mit der großen Goldblase, und was jeder Baustein je Zeitraum über dem Geldzins brachte.
- **Schon bekannt:** Gold trat von 1988 bis 2004 auf der Stelle, Aktien und Anleihen liefen gut. William Bernstein kam für [1964 bis 2009](https://www.efficientfrontier.com/ef/0adhoc/harry.htm) auf 8,5 % pro Jahr bei
  7,7 % Schwankung, fast so viel wie eine 60/20/20-Mischung mit 11,3 %.
- **Grenze:** Der Goldpreis ist ein Monatsmittel, kein Schlusskurs. Das glättet ihn deutlich: seit 2005 schwankt er mit 13,6 % statt 17,4 % pro Jahr, Rückgang und Sharpe-Zahl des Nachbaus sehen dadurch zu gut aus.

## Nachtrag 7: bekannte Kalenderregeln, festgelegt am 29.12.2026, bevor eine Rendite gerechnet war

„Sell in May“, Weihnachtsrallye, Januar-Barometer: Kaum etwas wird im Internet öfter empfohlen. Viele dieser Regeln stammen aus dem Stock Trader's Almanac von Yale Hirsch, andere aus der Forschung. Geprüft wird
jede **erst nach ihrem Erscheinen** auf dem ganzen US-Aktienmarkt (Tagesdaten von Kenneth French, `kalender.py usa`).

| Regel: Geld nur an diesen Tagen im Markt, sonst Geldzins | Quelle | geprüft ab |
| --- | --- | --- |
| **Weihnachtsrallye:** letzte fünf Handelstage des Jahres und erste zwei des neuen | [Hirsch 1972](https://en.wikipedia.org/wiki/Santa_Claus_rally) | 1973 |
| **Januar-Barometer:** Februar bis Dezember nur nach einem Januar im Plus | [Hirsch 1972](https://en.wikipedia.org/wiki/January_barometer) | 1973 |
| **Wahlzyklus:** nur im Jahr vor der US-Präsidentenwahl | Hirsch, um 1970 | 1973 |
| **Ohne Montag** | Kenneth French, „Stock returns and the weekend effect“, 1980 | 1981 |
| **Monatswechsel:** letzter Handelstag und die ersten drei | [Lakonishok und Smidt 1988](https://doi.org/10.1093/rfs/1.4.403) | 1989 |
| **Vor Feiertagen:** nur am letzten Handelstag davor | [Ariel 1990](https://ideas.repec.org/a/bla/jfinan/v45y1990i5p1611-26.html) | 1991 |
| **Sell in May:** nur November bis April | [Bouman und Jacobsen 2002](https://ideas.repec.org/a/aea/aecrev/v92y2002i5p1618-1635.html) | 2003 |

- **Entscheidend:** Alpha gegen den Markt nach 0,05 % je Kauf und je Verkauf, bis zum Ende der Daten im Oktober 2026. „Kandidat“ ab t 2,0, „belegt“ ab t 3,0, jeweils mit beiden Hälften über null. Zur Ansicht ohne Kosten
  und die Jahre vor dem Erscheinen.
- **Schon bekannt:** `../marktanteil` hielt Monatswechsel und Feiertage nach Lage der Literatur für verschwunden oder zu klein für die Kosten, gerechnet hatte es niemand. Der Anstieg vor Zinsentscheiden der US-Notenbank fehlt
  hier, weil [die Forschung](https://papers.ssrn.com/author=3571041) sein Ende schon beschreibt.
- **Grenze:** Der Wahlzyklus hat seit 1973 nur 13 Fälle, die Weihnachtsrallye 53. Solche Regeln trafen immer alle Aktien zugleich, zusätzliche Aktien machen den Beweis nicht stärker.
- **Nutzen für den Bot:** Er könnte Käufe auf gute Tage legen, die Aktienauswahl ersetzt das nicht.

**Nach einer Prüfung der Tage geändert, vor dem ersten Ergebnis:** Tage vor Schließungen, die kein Feiertag waren, zählen nicht (Staatstrauer 1973, 1994, 2004, 2018 und 2025, Stromausfall, Stürme, Anschläge, die freien
Mittwoche von 1968). Ab 1991 sind das vier von 318 Tagen. Alle 30 Feiertage der Jahre 2023 bis 2025 trifft die Regel richtig.

## Nachtrag 8: Weihnachtsrallye außerhalb der USA, festgelegt am 29.12.2026 nach Nachtrag 7

Von sieben Kalenderregeln kam nur die Weihnachtsrallye auf „Kandidat“ (t = 2,60). Yale Hirsch hat sie auf US-Kursen gefunden. **Europa, Japan und Asien-Pazifik** seit Juli 1990 sind andere Märkte und liegen nach dem
Erscheinen (Tagesdaten von Kenneth French, in Dollar, `kalender.py regionen`).

- **Tage:** dieselben Kalendertage wie in den USA, vom fünftletzten US-Handelstag des Jahres bis zum zweiten des neuen. So entscheidet kein fremder Feiertagskalender.
- **Entscheidend:** das gleich gewichtete Mittel der drei Regionen, Alpha nach 0,05 % je Kauf und je Verkauf. „Bestätigt“ ab t 2,0 mit beiden Hälften über null und mindestens zwei Regionen über null. „Offen“, wenn nur die
  Vorzeichen stimmen, sonst „nicht bestätigt“.
- **Zur Ansicht:** Ist Weihnachten besser als die elf anderen Monatswechsel, oder ist es nur einer davon?
- **Grenze:** Börsen steigen und fallen weltweit gemeinsam. Ein Bestehen wäre deshalb kein unabhängiger zweiter Beweis, ein Scheitern spräche aber klar gegen die Regel. Es sind nur 36 Jahreswechsel.

## Nachtrag 9: Weihnachtsrallye in Euro, festgelegt am 29.12.2026 nach Nachtrag 8

Außerhalb der USA bestand die Weihnachtsrallye mit t = 4,04, aber in Dollar gerechnet. Wer in Euro rechnet, hat nichts davon, wenn in diesen Tagen nur der Dollar fällt (`kalender.py euro`).

- **Rechnung:** dieselben drei Regionen und Tage, umgerechnet mit den [Referenzkursen der EZB](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) ab Januar 1999. Das
  sind noch 27 volle Jahreswechsel, gezählt ab 06.01.1999. An Tagen ohne neuen Kurs gilt der letzte.
- **Urteil** wie in Nachtrag 8: „bestätigt“ ab t 2,0 im Mittel der drei Regionen mit beiden Hälften über null und mindestens zwei Regionen über null.
- **Zur Ansicht:** dieselben Jahre in Dollar, US-Aktien in Euro und in Dollar, und was der Dollar selbst in diesen Tagen tat.
- **Grenze:** Die EZB legt ihre Kurse am Nachmittag fest, die Börsen schließen zu anderen Zeiten. Das macht einzelne Tage ungenau, über das ganze Fenster hebt es sich weitgehend auf.

**Erste echte Vorhersage:** Das laufende Fenster vom 24.12.2026 bis 05.01.2027 liegt außerhalb aller Daten. Danach wird verglichen, was der S&P 500 vom Schluss am 23.12. bis zum Schluss am 05.01. brachte. Ein einzelnes
Jahr beweist nichts, in den Regionen ging es in 6 von 36 Fällen schief.

## Abweichungen von den Vorlagen

- **Kein Kredit, keine fallenden Kurse.** Die Turtles handelten Terminkontrakte in beide Richtungen und mit Hebel, hier zählt nur die Kaufseite mit Aktien.
- **Keine Firmenzahlen.** O'Neil und Minervini verlangen wachsende Gewinne. Geprüft ist nur der Teil, der im Kurs steht. Die ganze Methode sieht man bei den Fonds.
- **Große Aktien.** Kullamägi und Minervini handeln meist kleinere, wildere Firmen. „Stärkste 5 %“ statt 1 bis 2 %, weil im Index sonst zu wenige bleiben.
- **Einstieg mit Tageskerzen.** Kullamägi kauft in den ersten Minuten und setzt den Stop ans Tagestief, hier liegt er eine übliche Tagesspanne unter dem Kauf.
- **Der Markt** gilt bei O'Neil als gut, wenn der S&P 500 über seinem 200-Tage-Schnitt liegt.
- **Allzeithoch** heißt bei `wilcox`: höchster Schluss seit Beginn der Kurse 2003.
- **Ermessen fällt weg.** Alle nennen ihr eigenes Urteil als Teil der Methode. Das kann ein Test nicht prüfen, ein Bot aber auch nicht nachmachen.

## Versuche fürs Paper-Trading

`bot_regeln.json` enthält die vier nicht widerlegten Regeln, die sich in der Regelsprache des Bots ausdrücken lassen (Wilcox, Minervini, Weinstein, O'Neil). Sie sind nicht belegt. Am 29.12.2026
lehnte die Gegenprobe des Bots alle vier als Versuch ab (ERGEBNIS.md, Abschnitt 6). Er steigt mit Stop und Ziel nach der Grundregel 2:1
aus, nicht wie der Trader. Clenows Rangliste vergleicht alle Aktien miteinander, das kann die Regelsprache nicht.

## Grenzen

Rund ein Drittel der früheren Indexaktien fehlt, vor allem Pleiten und Übernahmen. Deshalb der Vergleich mit denselben Aktien. Käufe nach Kursverlusten sehen
trotzdem etwas zu gut aus.

## Nachtrag 10: Kurse für die Daytrading-Strategien bereinigt, festgelegt am 29.12.2026, bevor eine Rendite gerechnet war

Die Kerzen kommen von Twelve Data: 30 Minuten für SPY, QQQ, IWM und DIA ab Juli 2020, 5 Minuten für QQQ und SPY ab März 2023, 1 Minute für QQQ ab Oktober 2023, alle bis 29.12.2026.
Minuten, 5 und 30 Minuten passen zueinander. Eine Prüfung ohne Renditen fand drei Fehler, die `intraday.py` jetzt beim Einlesen behebt:

- **Halbe Handelstage:** An fünf von vierzehn Tagen, an denen die Börse um 13 Uhr schloss, reichten die Kerzen bis in den Nachhandel. Nach 13 Uhr zählt dort nichts mehr.
- **Falsches Volumen:** Seit Ende 2025 stehen bei QQQ an vielen Tagen Millionen Anteile in einzelnen Minuten, im letzten Quartal 2026 neun Zehntel des Tagesvolumens. Das verschiebt den Durchschnittskurs.
  Gezählt wird höchstens das Fünffache dessen, was in den 14 Tagen davor zu dieser Uhrzeit üblich war. In den sauberen Quartalen ändert das bei 0,3 bis 1,0 % der Minuten, ob der Kurs darüber oder
  darunter liegt, in den fehlerhaften bei 4 bis 8 %.
- **Falsche Hochs und Tiefs:** Einzelne Kerzen zeigen einen Ausschlag von 1 bis 15 %, während die anderen Fonds stillhielten. Ragt ein Hoch oder Tief mehr als 0,7 % über die Kurse der Kerze und ihrer Nachbarn
  hinaus und mehr als das Dreifache (plus 0,3 Prozentpunkte) des größten Ausschlags der anderen, wird es gestutzt. Das trifft bei QQQ 7 von 74.659 Kerzen mit 5 Minuten. In den Minutenkerzen bleiben sie stehen, dort verschieben sie
  den Durchschnittskurs kaum.

## Nachtrag 11: Fondsmanager des Jahres und 55 weitere Fonds, festgelegt am 30.12.2026, bevor Kurse geladen waren

Zwei Fragen zu bekannten Strategien, die selten handeln. Beide rechnet `fondsmanager.py`.

**A. Lohnt es sich, den Fonds eines ausgezeichneten Managers zu kaufen?** Morningstar ernennt seit 1987 den „Fund Manager of the Year“, darunter Peter Lynch, Bill Miller, Bruce Berkowitz und Will Danoff
([Liste](https://newsroom.morningstar.com/news/news-details/2025/Morningstar-Hall-of-Fame-Fund-Manager-of-the-Year-Winners/default.aspx)). Eine
[Studie](https://www.advisorperspectives.com/articles/2017/10/16/should-you-invest-with-the-fund-manager-of-the-year) fand für 1995 bis 2012 nach sechs Monaten keinen Vorsprung vor den anderen Kandidaten mehr.
- **Regel:** Der Preis wird im Lauf des Januars bekannt gegeben. Gekauft wird zum Schluss des letzten Handelstags im Januar, alle ausgezeichneten Fonds zu gleichen Teilen, gehalten 36 Monate. Laufen mehrere
  Jahrgänge, bekommt jeder den gleichen Anteil. 12 und 60 Monate nur zur Ansicht.
- **Wer zählt:** alle Preise der Jahre 1987 bis 2017 für US-Aktien (`fondsmanager.json`). Danach änderte Morningstar den Preis. Wiederholung: die Preise für Aktien außerhalb der USA, 1995 bis 2017.
- **Maßstab:** der Indexfonds, den man stattdessen hätte kaufen können: Vanguard 500 (VFINX), im Ausland Vanguard Total International (VGTSX).
- **Urteil:** „belegt“ ab t 3,0, „Kandidat“ ab t 2,0, beide Hälften über null. „Bestätigt“ nur, wenn die Wiederholung im Ausland ebenfalls über null liegt.
- **Bekannte Schwäche:** Verschwundene Fonds fehlen bei Yahoo. Welche Jahrgänge ausfallen, steht im Ergebnis. Ausgabeaufschläge und Steuern zählen nicht, das macht die Regel eher zu gut.

**B. Was brachten weitere bekannte Strategien mit echtem Geld?** Wie Abschnitt 3 des Ergebnisses, mit 55 anderen Fonds in neun Gruppen (`fonds2.json`): geringe Schwankung, Optionsprämien, Übernahmen,
Abspaltungen und Aktivisten, Dividenden, gute und billige Firmen, KI wählt aus, Käufe mit Leerverkäufen, Absicherung gegen Einbrüche.
- **Rechnung:** vom ersten Tag bis 30.11.2026, nach allen Gebühren, mit Ausschüttungen, gegen den SPY. Alpha aus Wochenrenditen über dem Geldzins. Viele dieser Fonds schwanken weniger als der S&P 500, deshalb
  entscheidet das Alpha und nicht die bloße Rendite.
- **Urteil:** je Gruppe (alle Fonds gleich gewichtet, seit 2005) und je Fonds mit denselben Schwellen. Bei 55 Fonds und neun Gruppen ist ein t über 2 durch Zufall zu erwarten. Ein einzelner Fonds ist deshalb
  höchstens ein Hinweis, auch über t 3.
- **Folge:** Wer besteht, bekommt vor jedem Gebrauch einen zweiten, vorher festgelegten Test mit anderen Kursen. Der Bot kauft nur Aktien und Fonds, er verkauft nichts leer und handelt keine Optionen. Gruppen, die das
  brauchen, sagen also nur, ob es die Quelle gibt.
- **Schon bekannt, bevor gerechnet wurde:** Fonds mit verkauften Calls lagen von 2013 bis 2023 bei der Rendite [weit zurück](https://alphaarchitect.com/covered-calls/). Übernahmefonds brachten von 2009 bis 2023
  [2 bis 4 % pro Jahr](https://alphaarchitect.com/merger-spread/). Von zwölf KI-Fonds, die Morningstar verfolgte, sind [sieben geschlossen](https://finance.yahoo.com/news/ai-powered-etfs-aren-t-100000600.html),
  übrig sind eher die besseren. Long-Short-Fonds von AQR liefen seit 2021 sehr gut. SVXY halbierte im Februar 2018 nach einem Verlust von rund 90 % seinen Hebel.

**Daten:** Yahoo, langsam geladen nach 22:45 Uhr auf dem eigenen Rechner. Vor der ersten Rendite wurden Namen, Beginn, Lücken, Sprünge und Ausschüttungen geprüft.

**Nach dieser Datenprüfung geändert, vor der ersten Rendite:**
- **Falsch verrechnete Ausschüttungen:** An 27 Tagen bei zehn Fonds (`kursfehler.json`) passt die Tagesrendite nicht zum Markt, weil eine Ausschüttung fehlt, nur teilweise oder doppelt zählt. Das trifft vor allem den
  Skyline-Fonds (SKSEX) und den Clipper Fund (CFIMX), meist Ende Dezember. An diesen Tagen bekommt der Fonds die Rendite seines Vergleichsfonds. Das hebt manche Fonds und senkt andere. **Die bereinigten Kurse entscheiden,**
  die unbereinigten stehen zur Ansicht daneben (`preise-roh`, `fonds-roh`). Fehler unter etwa 2 % findet die Prüfung nicht.
- **BTAL:** Der Kurs vom 29.04.2015 (12,96 zwischen zweimal 19,29) wird gestrichen. **ARBFX** zählt erst ab 2004, davor springt er bis zu 20 % am Tag.
- **CNTAX** gehört heute einem anderen Fonds und fliegt aus der Liste. QRFT und AMOM führt Yahoo nur noch mit einer Kurszeile, die Gruppe „KI und Stimmung“ besteht deshalb nur aus zwei Fonds.
- **Jahrgänge ohne Kurse:** USA 1989, 1990, 1994, 2010 und 2011, Ausland 1995 und 2002. Sie werden nicht ersetzt. Es bleiben 26 und 21. Für USA 2013 und Ausland 2012 fehlt je einer der ausgezeichneten Fonds.

**Nach der Rechnung berichtigt:** Tage, an denen kein Jahrgang läuft, zählten für den Indexfonds mit und für das Depot nicht. Das ist behoben (`c654e82`) und noch einmal gerechnet. Es betraf fast nur die 12 Monate zur Ansicht,
beim Urteil über 36 Monate änderte sich das Alpha in den USA von +0,2 auf +0,1 %.

**Nicht gerechnet, weil die Daten es nicht hergeben:**
- **Aktien kaufen, die aus dem S&P 500 fliegen** ([Research Affiliates 2024](https://www.advisorperspectives.com/commentaries/2024/08/13/nixed-upside-getting-dumped)): Von 580 Abgängen seit 2005 gibt es nur für 111 brauchbare Kurse danach, fast nur von
  Firmen, die überlebt haben. Der Test sähe zu gut aus. Auch nach der Studie selbst lagen die Abgänge bis 2023 hinter dem S&P 500.
- **Aktien nach einem Split kaufen** ([Ikenberry 1996](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/what-do-stock-splits-really-signal/46D1B882F218BBED33C37FA9C4ED1709)): Die Tage der Splits fehlen in unseren Kursen. Der
  bekannteste [Börsenbrief](https://cabotwealth.com/premium/2-for-1-stock-split-newsletter) dazu nennt selbst nur rund 11 % pro Jahr seit 1996.

## Nachtrag 12: neun bekannte Marktsignale, festgelegt am 30.12.2026, bevor eine Rendite gerechnet war

Wann soll man den ganzen Markt verlassen? Dafür gibt es berühmte Warnsignale, die nur alle paar Monate oder Jahre umschlagen. `marktsignale.py` rechnet jedes **erst ab seinem Erscheinen** auf dem ganzen
US-Aktienmarkt (Tagesdaten von Kenneth French). Draußen liegt das Geld zum Geldzins.

| Signal | Regel | Quelle | geprüft ab |
| --- | --- | --- | --- |
| **Coppock-Kurve** | gewichteter Zehnmonatsschnitt aus der Veränderung über 14 und 11 Monate. Rein, wenn sie unter null nach oben dreht, raus, wenn sie unter null fällt | [Edwin Coppock](https://en.wikipedia.org/wiki/Coppock_curve), Barron's, 10/1962. Er nannte nur Käufe, der [Ausstieg](https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/coppock-curve) kam später dazu | 11/1962 |
| **4-%-Regel** | rein, wenn der Wochenschluss 4 % über dem tiefsten seit dem Ausstieg liegt, raus 4 % unter dem höchsten seit dem Einstieg | [Martin Zweig](https://www.cxoadvisory.com/technical-trading/martin-zweigs-four-percent-model-indicator/), „Winning on Wall Street“, 1986 | 01/1987 |
| **Bestätigungstag** | raus nach fünf Verteilungstagen (mindestens 0,2 % Verlust mit mehr Volumen als am Vortag) in 25 Tagen. Rein ab dem vierten Tag eines Anlaufs bei 1 % Gewinn mit mehr Volumen, seit der Auflage von 2002 bei 1,7 % | William O'Neil, 1988, [Bestätigung](https://www.luxalgo.com/library/concept/follow-through-day.md) und [Verteilung](https://www.luxalgo.com/library/concept/distribution-days.md) | 01/1989 |
| **Drei Erhöhungen und ein Stolpern** | raus nach der dritten Zinserhöhung ohne Senkung dazwischen, rein bei der ersten Senkung | [Edson Gould](https://sentimentrader.com/blog/the-third-federal-reserve-target-rate-increase), spätestens 1970er | 02/1994, seither nennt die Notenbank ihr Ziel am selben Tag |
| **Umgekehrte Zinskurve** | für jeden der letzten zwölf Monate, in dem zehnjährige Zinsen mindestens das dritte Mal in Folge unter dreimonatigen lagen, ein Zwölftel weniger Aktien | [Estrella und Mishkin](https://www.newyorkfed.org/research/current_issues/ci2-7.html), 06/1996, Umsetzung nach [Fama und French](https://www.pwlcapital.com/wp-content/uploads/2023/11/inverted-yield-curves-and-expected-stock-returns-july-28-2019.pdf) | 01/1997 |
| **Nicht gegen die Notenbank** | raus bei der ersten Zinserhöhung, rein bei der ersten Senkung | [Prather und Bertin](https://openjournals.libs.uga.edu/fsr/article/download/3837/3284/10861), 1997 | 01/1998 |
| **Shiller-KGV** | nur drin, wenn es nicht über seinem Durchschnitt seit 1881 liegt | [Campbell und Shiller](https://www.nber.org/papers/w8221), 1998 | 07/1998 |
| **Weniger bei Unruhe** | Anteil im Verhältnis zum Kehrwert der Varianz des letzten Monats, höchstens ganz investiert | [Moreira und Muir](https://amoreira2.github.io/alan-moreira.github.io/VolPortfolios_published.pdf), 08/2017 | 09/2017 |
| **Sahm-Regel** | raus, solange die Arbeitslosigkeit im Dreimonatsschnitt mindestens 0,5 Punkte über ihrem Tief der letzten zwölf Monate liegt | [Claudia Sahm](https://www.hamiltonproject.org/papers/direct_stimulus_payments_to_individuals), 05/2019 | 06/2019 |

- **Rechnung:** entschieden zum Schluss, gehandelt zum Schluss des nächsten Tages. 0,05 % je Kauf und je Verkauf. Die Kurssignale rechnen mit dem S&P 500, auch das von Zweig, der einen anderen Index nahm. Beim Leitzins zählt
  das Ziel der Notenbank statt des Diskontsatzes. Das Shiller-KGV gilt mit einem Monat Verspätung, der Wert der Sahm-Regel ab dem 10. des Folgemonats, in der damals veröffentlichten Fassung.
- **Entscheidend:** Alpha gegen den Markt. Wer nur seltener investiert ist, bekommt dafür nichts gutgeschrieben. t-Wert nach Newey-West über 63 Handelstage. „Kandidat“ ab t 2,0, „belegt“ ab t 3,0, jeweils mit beiden Hälften über null.
- **Alle zusammen:** gleich gewichtetes Mittel aller Signale, die es am jeweiligen Tag schon gab, ab 1989.
- **Wiederholung:** Wer besteht, wird mit denselben US-Signalen auf Aktien in Europa, Japan und Asien-Pazifik gerechnet (`regionen`, ab 1990) und gilt nur als bestätigt, wenn das Alpha in mindestens zwei der drei Regionen über null liegt.
- **Schon bekannt:** Die Einbrüche 2000 bis 2002 und 2008 kenne ich. Signale, die damals draußen waren, sehen deshalb über den ganzen Zeitraum gut aus, darum zählen beide Hälften. Zinskurven brachten
  [bei Fama und French bis 2018](https://www.pwlcapital.com/wp-content/uploads/2023/11/inverted-yield-curves-and-expected-stock-returns-july-28-2019.pdf) nichts, die 4-%-Regel lag auf vier Indexfonds bis 2014 zurück. Das
  Shiller-KGV liegt seit Anfang der 1990er fast ständig über seinem Durchschnitt.
- **Nicht dabei:** Der 200-Tage-Schnitt und das „Goldene Kreuz“ sind schon in `../marktanteil` geprüft. Yardenis „Fed-Modell“ braucht erwartete Gewinne, die es nicht frei gibt. Zweigs Schubsignal der Marktbreite und das
  „Hindenburg-Omen“ brauchen die Zahl steigender Aktien und neuer Hochs an der New Yorker Börse.
- **Nutzen für den Bot:** Ein bestätigtes Signal könnte steuern, wie viel Geld überhaupt investiert ist. Die Aktienauswahl ersetzt es nicht.

**Nach einer Datenprüfung ergänzt, vor der ersten Rendite:**
- **Zinskurve:** Die Reihe für dreimonatige Zinsen ist ein Diskontsatz und liegt rechnerisch etwas unter der Rendite einer Anleihe. Sie wird deshalb umgerechnet (365·d / (360 − 91·d)). Seit 1996 sind damit 49 statt 43
  Monate umgekehrt.
- **Leitzins:** Seit 2017 steht das neue Ziel in der Reihe erst am Tag nach der Bekanntgabe. Das bleibt so, die Regel handelt dadurch höchstens einen Tag später.
- **Shiller-KGV:** Seit 1998 war das Signal nur von Ende Dezember 2008 bis Ende Juli 2009 im Markt. Das ist ein einziger Fall, ein t-Wert beweist hier nichts, egal wie er ausfällt. Die Tabelle ist außerdem der heutige Stand.
- **Volumen des S&P 500:** Ein Tag ohne Volumen (24.05.2023) und einer mit auffällig wenig (29.11.1996) ändern kein Signal. An elf Tagen zwischen 2004 und 2018 gleicht es dem Vortag, das könnte höchstens 41 Tage verschieben.
- **Samstage** von 1950 bis 1952 fehlen dem Index, sie gehen nur in den Vorlauf der Coppock-Kurve ein.

**Nach der Rechnung genauer beschrieben, am Code nichts geändert:** Bei der Zinskurve zählt das Monatsmittel der täglichen Differenz. Verteilungstage zählen erst seit dem letzten Einstieg. Am Tag des Ausstiegs beginnt noch
kein neuer Anlauf, ein neues Tief und Tag 1 dürfen auf denselben Tag fallen. Die 1,7 % gelten ab 01.01.2003. „Dreht nach oben“ heißt bei der Coppock-Kurve höher als im Vormonat, der unter null lag.

## Nachtrag 13: Geldregeln berühmter Trader, festgelegt am 30.12.2026, bevor eine Rendite gerechnet war

Fast jeder berühmte Trader sagt, der Einstieg sei weniger wichtig als der Umgang mit der Position danach. Tom Basso kaufte und verkaufte nach Münzwurf, sicherte nur mit einem nachgezogenen Stop, und Van Tharp berichtet, das habe
in seiner Wiederholung [immer Geld verdient](https://the7circles.uk/?p=32719). Stimmt das für Aktien? Gerechnet mit `geldregeln.py`.

**Käufe ohne jede Meinung:** Zum Schluss des ersten Handelstags jeder Woche wird jede Aktie gekauft, die am Vortag im S&P 500 war, jedes Mal für den gleichen Betrag, von 2005 bis 2023. Alle Regeln bekommen dieselben Käufe.
Was sie unterscheidet, ist nur der Umgang danach. Jede Position endet spätestens nach 252 Handelstagen zum Schluss, sonst am letzten Tag mit Kurs.

| Regel | was geschieht | Quelle | verglichen mit |
| --- | --- | --- | --- |
| `halten` | nichts, Verkauf nach 252 Handelstagen | Kontrolle | |
| `nachziehen` | Stop 3-mal ATR unter dem höchsten Schluss, nur nach oben (ATR: gleitender Schnitt über 10 Tage) | [Basso und Tharp](https://the7circles.uk/?p=32719), 1998 | `halten` |
| `oneil` | Verkauf bei 8 % Verlust oder 20 % Gewinn | [O'Neil](https://www.moneycrashers.com/can-slim-sell-rule/), 1988 ([Gewinnziel](https://www.moomoo.com/au/learn/when-to-sell-stock-the-20-25-profit-taking-rule)) | `halten` |
| `mitnehmen` | Verkauf bei 10 % Gewinn, kein Stop | Baruch: „[I got rich by selling too soon](https://www.irishtimes.com/business/personal-finance/trading-truisms-and-time-tested-investment-adages-1.3039098)“ | `halten` |
| `verbilligen` | bei -10, -20 und -30 % je noch einmal den gleichen Betrag dazukaufen | verboten bei [Livermore 1940, O'Neil](https://www.oreilly.com/library/view/trade-like-an/9780470616536/9780470616536_averaging_down.html) und [Paul Tudor Jones](https://www.turtletrader.com/losers-average-losers/) | `halten` |
| `aufstocken` | bei +10, +20 und +30 % je noch einmal den gleichen Betrag dazukaufen | Gegenstück, Grundgedanke der Trendfolger | `halten` |
| `turtle_voll` | bei jedem halben N über dem Kauf eine Einheit mit gleich vielen Aktien dazu, höchstens vier, Stop für alle 2 N unter dem letzten Zukauf | [Turtles](https://ryanoconnellfinance.com/turtle-trading-rules-and-backtests/), 1983, veröffentlicht 2003 | `turtle` |
| `turtle` | Stop 2 N unter dem Kauf oder Bruch des Tiefs der letzten 20 Tage | ebenda | zur Ansicht mit `halten` |
| `zwei_zu_eins` | Stop 8 %, Ziel 16 % | die Grundregel des Bots ohne ihre Auswahl | zur Ansicht mit `halten` |

- **Ausführung:** Regeln gelten ab dem Tag nach dem Kauf, mit Marken aus Kursen bis zum Vortag. Liegt das Tagestief am oder unter dem Stop, wird zum Stop verkauft, bei tieferer Eröffnung zur Eröffnung. Erst danach zählt das Ziel (Tageshoch am
  oder über dem Ziel, bei höherer Eröffnung zur Eröffnung). Zukäufe genauso zur Marke oder zur schlechteren beziehungsweise besseren Eröffnung, jede Stufe einmal, mehrere am selben Tag sind möglich. Am Tag eines Verkaufs wird nichts
  dazugekauft, am letzten Tag auch nicht. Bei den Turtles gehen die Stufen vom ersten Kaufkurs aus (halbes, ganzes, anderthalbes N), der Stop liegt 2 N unter der höchsten erreichten Stufe, Stand Vortag, und N bleibt das vom Kauftag (Wilder, 20 Tage).
- **Messung:** Rendite je Tag auf das eingesetzte Geld: Gewinn aller Positionen des Tages durch ihren Wert am Vortag. Zukäufe zählen ab dem nächsten Tag zum Einsatz. 0,17 % je Kauf und je Verkauf auf den gehandelten Betrag, die Kosten des ersten Kaufs fallen auf den
  Tag danach. So zählt nicht, wie oft jemand investiert ist, sondern was jeder eingesetzte Dollar bringt.
- **Entscheidend:** der Unterschied zur Vergleichsregel, bereinigt um das Marktrisiko (Alpha gegen alle Indexaktien gleich gewichtet, über dem Geldzins, Newey-West über 20 Tage). „Hilft“ ab t 2,0, „belegt“ ab t 3,0, jeweils mit beiden Hälften über null
  (bis und ab Mitte 2014). „Schadet“ ab t -2,0 mit beiden Hälften unter null. Sonst „kein Unterschied belegt“. Sechs Vergleiche entscheiden. Daneben steht jeder Unterschied ohne Kosten.
- **Schützen Stops das Depot?** Das ist die eigentliche Behauptung. Wird eine Position ausgestoppt, bleibt ihr Geld bis zum nächsten Kauf liegen. Investierter Anteil je Tag: laufende Positionen geteilt durch die von `halten`, der Rest bekommt den
  Geldzins. Verglichen wird mit `halten` und einem festen Anteil in derselben durchschnittlichen Höhe. „Schützt“ heißt: größter Rückgang in beiden Hälften um mindestens ein Zehntel kleiner und Rendite pro Jahr nicht schlechter. Das gilt für
  `nachziehen`, `oneil` und `turtle`, `zwei_zu_eins` zur Ansicht.
- **Zur Ansicht je Kauf:** Anteil der Gewinner, mittleres Ergebnis nach Kosten, Anteil der Käufe mit mehr als 20 und mehr als 50 % Verlust, Haltedauer.
- **Schon bekannt:** `../rangliste` fand, dass ein nachgezogener Stop von 8 % bei 60 Tagen Haltedauer große Verluste begrenzt und viel Ertrag kostet (+0,74 statt +2,81 % je Kauf), und dass kleinere Beträge für unruhige Aktien nichts bringen (t 0,55). Die
  verbreitete Regel „nur 1 % Risiko je Trade“ wird deshalb nicht noch einmal gerechnet. [Kaminski und Lo](https://dspace.mit.edu/handle/1721.1/114876) zeigen, dass Stops bei zufälligen Kursen immer Rendite kosten und nur helfen, wenn Kurse
  Trends haben.
- **Grenze:** Von verschwundenen Firmen fehlen viele Kurse, gerade von Pleiten. Das schönt vor allem `verbilligen` und `mitnehmen`, die Verlierer behalten oder dazukaufen. Bestehen sie, heißt das nur „offen“. Fallen sie durch, zählt das.
- **Abweichung:** O'Neil hält Aktien, die in drei Wochen 20 % steigen, mindestens acht Wochen. Das fehlt hier. Basso handelte in beide Richtungen und auf Terminmärkten, hier zählt nur die Kaufseite mit Aktien.
- **Geändert vor der ersten Rendite:** Zuerst zählten Zukäufe schon am selben Tag zum Einsatz. Auf 48 künstlichen Zufallsmärkten verlor `turtle_voll` damit 3,1 % pro Jahr, obwohl dort nichts zu verlieren ist: Zugekauft wird an Tagen mit großer
  Bewegung, und das neue Geld verdünnte nur deren Rendite. Mit dem Wert vom Vortag liegen alle acht Vergleiche dort zwischen -0,2 und +0,2 %.
- **Nach dem ersten Lauf geändert:** vier falsche Firmen gestrichen (`FALSE_FIRMS`), Zukäufe am selben Tag einzeln gezählt, dazu zur Ansicht das Alpha des Depots und das Halten mit gleich großem Rückgang. Kein Urteil änderte sich.
- **Nutzen für den Bot:** Er kauft ab Risikostufe 6 bei Panik einmal nach (`paper_runner.py`, `_dip_buy`). Schadet `verbilligen`, gehört das auf den Prüfstand. Hilft eine Regel, bekommt sie vor jedem Einbau einen zweiten Test auf anderen Aktien.

## Nachtrag 14: Sell in May und Monatswechsel außerhalb der USA, festgelegt am 30.12.2026, bevor eine Rendite dieser Regeln gerechnet war

Bei US-Aktien hielten beide Regeln nach ihrem Erscheinen nicht (Nachtrag 7). Beide Studien fanden sie aber in vielen Ländern, und die Weihnachtsrallye hielt ebenfalls nur außerhalb der USA. Gerechnet mit `kalender.py halbjahr`.

- **Sell in May:** nur November bis April im Markt, sonst Geldzins. Geprüft ab 2003, nach [Bouman und Jacobsen 2002](https://ideas.repec.org/a/aea/aecrev/v92y2002i5p1618-1635.html) (37 Länder).
- **Monatswechsel:** letzter Handelstag und die ersten drei des neuen Monats, nach dem US-Kalender. Geprüft ab April 2008, nach [McConnell und Xu 2008](https://ideas.repec.org/a/taf/ufajxx/v64y2008i2p49-64.html) (in 31 von 35 Ländern gefunden).
- **Märkte:** Europa, Japan und Asien-Pazifik ohne Japan wie in Nachtrag 8, jeweils gegen den eigenen Markt, nach 0,05 % je Kauf und je Verkauf.
- **Urteil** wie in Nachtrag 8 für das gleich gewichtete Mittel, aber in Dollar **und** in Euro, das schwächere zählt: „bestätigt“ ab t 2,0 mit beiden Hälften über null und mindestens zwei Regionen über null. „Belegt“ erst ab t 3,0.
- **Schon bekannt:** Eine [Wiederholung von 2013](https://rpc.cfainstitute.org/research/financial-analysts-journal/2013/sell-in-may-and-go-away-just-wont-go-away) fand den Unterschied zwischen den Halbjahren weiter bei rund zehn Punkten. Aus Abschnitt 10
  des Ergebnisses kenne ich die mittleren Tage um den Monatswechsel (7,0 gegen 1,5 Punkte je Tag, 1990 bis 2026, sieben statt vier Tage). Der Monatswechsel ist deshalb kein ganz unvoreingenommener Test.
- **Grenze:** 23 Halbjahre sind wenig. Erst ein Vorteil von rund vier Punkten pro Jahr wäre deutlich zu erkennen.

## Nicht selbst gerechnet, weil andere es schon geprüft haben (30.12.2026)

| Idee | was die Prüfung ergab |
| --- | --- |
| Privaten Tradern auf Plattformen wie wikifolio folgen | Wer den Tradern mit der höchsten Rendite folgt, verliert viel. Nach Kosten schlägt [keine untersuchte Art zu folgen](https://ideas.repec.org/a/eee/quaeco/v70y2018icp160-171.html) den Markt (Dorfleitner und andere, 2018). |
| Käufe von US-Abgeordneten nachmachen | Ihre Depots lagen von 2012 bis 2023 [höchstens gleichauf mit dem Markt](https://www.nber.org/papers/w35041) (NBER 2026). Wer 2016 bis 2026 nach der Meldung nachkaufte, lag nach zwölf Monaten im Schnitt [0,8 Punkte zurück](https://ieee-dataport.org/documents/does-congress-beat-market-returns-after-46000-congressional-stock-trades-2016-2026), vor Kosten. |
| Nur über Nacht halten | Fast der ganze Anstieg des S&P 500 fiel in 30 Jahren in die Nacht. Kosten [fressen das auf](https://elmwealth.com/night-shift/), zwei Fonds dafür schlossen nach rund einem Jahr. |
| Vor Sitzungen der US-Notenbank kaufen | Seit der Veröffentlichung 2011 nur noch [an Tagen mit Pressekonferenz](https://libertystreeteconomics.newyorkfed.org/2018/11/the-pre-fomc-announcement-drift-more-recent-evidence.html), rund 0,4 % je Sitzung bis Mitte 2018. Mit unseren Kosten von 0,34 % bleibt nichts. |

## Laufen lassen

```bash
python -m pytest forschung/trader                   # Selbsttests mit künstlichen Kursen
python forschung/trader/trader.py aktien ORDNER     # ebenso: indexfonds, fonds, neu
python forschung/trader/intraday.py KERZENORDNER     # ebenso: tagehandel.py
python forschung/trader/nachkaufen.py ORDNER
python forschung/trader/fondsdepots.py laden ORDNER  # dann pruefen, dann rechnen
python forschung/trader/dauerdepot.py eichen ORDNER   # dann rechnen
python forschung/trader/marktsignale.py laden ORDNER   # dann pruefen, dann rechnen, für Kandidaten regionen
python forschung/trader/fondsmanager.py laden ORDNER   # dann pruefen, dann preise und fonds
python forschung/trader/kalender.py usa ORDNER       # ebenso: regionen, euro, halbjahr
python forschung/trader/geldregeln.py ORDNER
python forschung/trader/meldungen_bauen.py QUELLE ORDNER/trader/13f-alle && python forschung/trader/folgen.py ORDNER
```

Die Selbsttests prüfen auch, dass aus reinem Zufall kein Gewinn wird und dass später angehängte Zeilen weder Auswahl noch Signale davor ändern (`test_stichtag.py`). Beim Bauen fiel damit ein Fehler auf: Waren die künstlichen Tageshochs zu klein, fehlten
die Fehlausbrüche, und die Turtles sahen gut aus.

## Nachtrag 15: Auswahl und Signale nur mit dem Wissen des Tages

Nach allen Rechnungen geändert, deshalb gelten die Zahlen in [ERGEBNIS.md](ERGEBNIS.md) für den früheren Stand. Nichts davon ist neu gerechnet. Die früheren
Nachträge bleiben, wie sie festgelegt waren, wo sie sich widersprechen, gilt ab jetzt dieser.

- Die 95 % Kursabdeckung einer Indexzeit zählt nur bis zum jeweiligen Tag, nicht über die ganze Zeit im Index.
- Kurssprünge um mehr als das Dreifache werden am Tag selbst zurückgehalten, ohne auf den nächsten Tag zu schauen. Echte Sprünge zählen dadurch einen Tag später.
- Fehlende Tage werden höchstens drei Tage lang aufgefüllt, auch wenn die Aktie dort endet. Mindestlängen zählen nur bis zum jeweiligen Tag, gekauft wird ab dem 300. Kurstag.
- Die Ranglisten sind vom Anfang her gezählt, neue Tage verschieben keine alte.
- Meldungen: Es gilt die erste Einreichung eines Quartals, spätere Berichtigungen nicht. Verglichen wird mit dem jüngsten früheren Quartal, das am Meldetag vorlag.
- Ob ein Hoch oder Tief einer Tageshandels-Kerze falsch gemeldet ist, entscheidet sich ohne die Eröffnung der nächsten Kerze.
- Ein nachgekaufter Wert ohne Kurs wird sofort zum letzten bekannten verkauft, auch wenn er später wieder Kurse hat.

Weiterhin mit Wissen von später, offen: die von Hand gepflegte Liste falscher Kürzel (`FALSE_FIRMS`, `kursfehler.json`), die Zuordnung von CUSIP zu Kürzel, die
rückwirkende Bereinigung der Kurse um Splits und Dividenden durch die Quelle und die fehlenden verschwundenen Firmen.
