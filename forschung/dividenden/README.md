# Kaufen, bevor die Dividende kommt

Firmen zahlen ihre Dividende fast immer um dieselbe Zeit im Jahr. Wer sie haben will, kauft vorher. In den Wochen davor liefen Aktien deshalb besser als
sonst, danach etwas schlechter. Der Bot könnte einen Monat vorher kaufen und am Tag vor dem Dividendenabschlag verkaufen, ohne die Dividende selbst zu
brauchen.

**Was bekannt ist**
- In [44 Märkten von 1993 bis 2018](https://fba.um.edu.mo/wp-content/uploads/RePEc/doc/202405.pdf) lagen Aktien im Monat der Dividende 0,5 % über ihren
  übrigen Monaten, in entwickelten Märkten 0,8 %, danach gaben sie 0,3 bis 0,4 % ab.
- Bei [großen deutschen Aktien von 2003 bis 2017](https://link.springer.com/article/10.1057/s41260-021-00215-3) waren es in den 45 Handelstagen davor 1,8 %.
  Der Vorteil verschwand erst bei Kosten von 0,3 bis 0,8 % je Order.
- Beide Auswertungen enden spätestens 2018. **Was seither geschah, ist die eigentliche Probe.**

Geprüft werden große und mittlere Aktien. Bei kleinen fräßen die Kosten den Vorteil sicher auf.

## Prüfplan (festgelegt am 29.12.2026, bevor eine Rendite rund um Dividenden gerechnet war)

**Kauf und Verkauf**
- Erwarteter Termin: Tag des letztjährigen Dividendenabschlags plus 364 Tage. Der Abschlag wird aus den Kursen erkannt (bereinigter gegen echten Kurs), es
  zählen Ausschüttungen von 0,2 bis 8 % des Kurses.
- Kauf zum Schlusskurs 21 Handelstage vor dem erwarteten Termin. Keiner, wenn die Aktie in den 30 Handelstagen davor schon einen Abschlag hatte.
- Verkauf zum letzten Schlusskurs vor dem wirklichen Abschlag, spätestens 10 Handelstage nach dem erwarteten Termin. Der wirkliche Termin wird Wochen vorher
  bekannt gegeben, am Vortag kennt ihn jeder.

**Vier Aussagen**

| Aktien | Kosten je Order |
| --- | --- |
| Europa, große (über 10 Mio. Euro Umsatz am Tag, 15 Länder, Kurse wie in `../nebenwerte`) | 0,2 %, beim Kauf in Großbritannien 0,5 % Steuer dazu |
| Europa, mittlere (1 bis 10 Mio. Euro) | 0,4 %, ebenso |
| USA, S&P 500 (Mitglieder am jeweiligen Tag, Kurse wie in `../rangliste`) | 0,17 % |
| USA, andere Firmen (Auswahl aus `../firmendaten`, Teil 5, über 10 Mio. Dollar Umsatz am Tag) | 0,17 % |

**Vergleich:** alle Aktien derselben Gruppe, die in den letzten 370 Tagen ebenfalls eine Dividende zahlten, über genau dieselben Tage und ohne Kosten, in
Europa in Euro gerechnet. Auch solche, die selbst gerade kurz vor dem Abschlag stehen. Das macht den Abstand etwas kleiner, misst aber ehrlich, ob der Aufwand
gegenüber einfachem Halten lohnt. Je Woche zählt der Durchschnitt aller laufenden Käufe gegen den Durchschnitt ihrer Vergleiche, ab zehn laufenden Käufen,
daraus das Alpha pro Jahr (Newey-West, 8 Wochen).

| Urteil | nach Kosten |
| --- | --- |
| belegt | t ≥ 3,5, bis 2018 und ab 2019 über null, ab 2019 für sich t ≥ 1,65 |
| reif für einen Versuch | t ≥ 2,0, bis 2018 und ab 2019 über null |
| nein | sonst |

**Nur gezeigt, ohne Urteil**
- Verlauf vor Kosten in Abschnitten von 21 Handelstagen rund um den erwarteten Termin, von drei Monaten davor bis zwei Monate danach
- Kauf 10 oder 42 Handelstage vorher
- einen Tag länger halten, also mit Dividende (vor Steuern)
- Vergleich nur innerhalb der eigenen Ländergruppe, denn in Deutschland oder Skandinavien zahlen fast alle im Frühjahr
- Dividenden über und unter dem Median der letztjährigen Höhe

Gerechnet wird einmal. Danach rechnet ein zweites, unabhängig geschriebenes Programm nach. Jede spätere Variante zählt als weiterer Versuch.

```bash
python dividenden.py ORDNER abdeckung      # zählt nur, zeigt keine Rendite
python dividenden.py ORDNER                # ORDNER/dividenden.md
```
