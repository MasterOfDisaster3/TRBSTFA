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

## Abweichungen von den Vorlagen

- **Kein Kredit, keine fallenden Kurse.** Die Turtles handelten Terminkontrakte in beide Richtungen und mit Hebel, hier zählt nur die Kaufseite mit Aktien.
- **Keine Firmenzahlen.** O'Neil und Minervini verlangen wachsende Gewinne. Geprüft ist nur der Teil, der im Kurs steht. Die ganze Methode sieht man bei den Fonds.
- **Große Aktien.** Kullamägi und Minervini handeln meist kleinere, wildere Firmen. „Stärkste 5 %“ statt 1 bis 2 %, weil im Index sonst zu wenige bleiben.
- **Einstieg mit Tageskerzen.** Kullamägi kauft in den ersten Minuten und setzt den Stop ans Tagestief, hier liegt er eine übliche Tagesspanne unter dem Kauf.
- **Der Markt** gilt bei O'Neil als gut, wenn der S&P 500 über seinem 200-Tage-Schnitt liegt.
- **Allzeithoch** heißt bei `wilcox`: höchster Schluss seit Beginn der Kurse 2003.
- **Ermessen fällt weg.** Alle nennen ihr eigenes Urteil als Teil der Methode. Das kann ein Test nicht prüfen, ein Bot aber auch nicht nachmachen.

## Grenzen

Rund ein Drittel der früheren Indexaktien fehlt, vor allem Pleiten und Übernahmen. Deshalb der Vergleich mit denselben Aktien. Käufe nach Kursverlusten sehen
trotzdem etwas zu gut aus.

## Laufen lassen

```bash
python -m pytest forschung/trader                   # Selbsttests mit künstlichen Kursen
python forschung/trader/trader.py aktien ORDNER     # ebenso: indexfonds, fonds, neu
```

Die Selbsttests prüfen auch, dass aus reinem Zufall kein Gewinn wird. Beim Bauen fiel damit ein Fehler auf: Waren die künstlichen Tageshochs zu klein, fehlten
die Fehlausbrüche, und die Turtles sahen gut aus.
