# Landkarte: Wo gibt es überhaupt noch einen Vorteil?

Festgelegt am 29.12.2026, bevor eine Rendite aus diesen Daten angesehen oder berechnet war. Getrennt vom Bot.

Alle eigenen Tests bisher liefen auf Kursen von Yahoo, fast nur mit großen US-Aktien, und dort fehlen verschwundene Firmen. Diese Frage geht den umgekehrten
Weg: Sie nimmt fertige Renditen aus der Forschung, in denen auch pleitegegangene und übernommene Firmen stecken, und sucht darin nach Gegenden, in denen sich
eine eigene Strategie lohnen könnte. Für große US-Aktien ist die Antwort schon bekannt: Seit 2006 schlägt die Kaufseite der rund 200 veröffentlichten Signale
den Markt nicht ([What Useful Alphas?](https://arxiv.org/abs/2607.06502)). Offen sind andere Länder und kleinere Firmen.

## Daten

- **Global Factor Data** ([Jensen, Kelly, Pedersen 2023](https://jkpfactors.com), CC BY-NC 4.0): 153 Signale, je Land in drei gleich große Gruppen sortiert,
  Monatsrenditen in US-Dollar über dem Geldmarktzins, nach Börsenwert gewichtet mit Obergrenze für Riesen (`vw_cap`).
- **Kenneth French Data Library:** 25 Gruppen nach Größe und einem zweiten Merkmal, USA und Europa.

Beides bleibt auf dem Rechner, hierher kommen nur Auswertungen.

## Regeln

- **Nur kaufen.** Je Signal zählt die Gruppe, die laut Forschung besser laufen soll. Leerverkauf gibt es nicht.
- **Regionen:** USA. Europa (Großbritannien, Frankreich, Deutschland, Schweiz, Schweden, Italien, Spanien, Niederlande, je gleich gewichtet). Japan. Übrige
  (Kanada, Australien, Hongkong, Singapur, je gleich gewichtet).
- **Erst nach der Veröffentlichung:** Ein Signal zählt ab dem Jahr nach dem Erscheinen der Studie, die es bekannt gemacht hat. Fehlt das Jahr (11 Signale),
  gilt das Ende ihrer Daten plus fünf Jahre. Gruppen mit weniger als 10 Aktien fallen aus.
- **Zeitraum:** 2006 bis zum Ende der Daten, Hälften bis 2015 und ab 2016. Ältere Jahre dienen nur der Auswahl in Frage 2.
- **Maßstab:** der Markt derselben Länder mit derselben Gewichtung. Gemessen wird das Alpha pro Jahr, also ohne den Teil, der nur aus mehr Marktrisiko stammt
  (Regression, Fehler nach Newey-West mit 12 Monaten).
- **Kosten je Order:** USA 0,17 %, Japan 0,20 %, Europa und Übrige 0,30 % (darin Steuern auf Käufe wie die 0,5 % in Großbritannien und 0,4 % in Frankreich).
  Bei kleinen Firmen doppelt.
- **Umschlag:** In den Daten steht er nicht. Angenommen wird, wie viel des Depots im Jahr ausgetauscht wird, nach [Novy-Marx und Velikov
  2016](https://doi.org/10.1093/rfs/hhv063) für drei statt zehn Gruppen: langsame Signale aus Jahresberichten 50 %, mittlere wie Kursanstieg über Monate oder
  Quartalszahlen 200 %, schnelle aus dem letzten Monat 700 %. Ausgetauscht heißt verkauft und gekauft, also zwei Orders.

## Fragen

1. **Alle Signale zusammen** (4 Aussagen, je Region eine): Schlägt das Mittel aller schon veröffentlichten Kaufseiten den Markt?
2. **Hilft Auswählen?** (4 Aussagen) Jedes Jahr die zehn Signale mit dem höchsten t-Wert des Alphas nach Kosten aus den zehn Jahren davor, gehalten im
   nächsten Jahr.
3. **Welche Themen?** (13 Themen in 4 Regionen, 52 Aussagen) Mittel der Signale je Thema, etwa Kursanstieg, Ertragskraft, Bewertung, geringes Risiko.
4. **Kleinere Firmen** (16 Aussagen): Bewertung, Ertragskraft, Investitionen und Kursanstieg, jeweils das beste Fünftel, in den USA und Europa, bei großen
   Firmen (größtes Fünftel) und kleinen (zweitkleinstes Fünftel). Maßstab ist der Durchschnitt aller fünf Gruppen derselben Größe. Das kleinste Fünftel wird
   nur gezeigt, weil sich diese Aktien kaum handeln lassen.

## Urteil

- **Belegt:** Alpha nach Kosten über null mit t ab 3,3 (rund 105 Aussagen samt den bisherigen), beide Hälften über null.
- **Spur:** t ab 2,0, beide Hälften über null und in mindestens drei der vier Regionen dasselbe Vorzeichen (Frage 4: in beiden Regionen).
- Eine Spur ist noch keine Strategie. Sie bekommt einen eigenen Prüfplan und einen Test mit einzelnen Aktien, erst danach darf der Bot sie im Paper-Trading
  versuchen.

## Was der Test nicht kann

- Die 153 Signale sind bekannt, weil sie in der Vergangenheit funktionierten. Deshalb zählen sie erst nach der Veröffentlichung.
- In den US-Daten vom 04.08.2026 sind Verluste bei Börsenabgängen vermutlich doppelt gezählt, die Autoren haben das am 02.09.2026 behoben. Signale, die
  schwache Firmen meiden, sehen in den USA dadurch etwas zu gut aus. Frage 4 rechnet mit anderen Daten und ist davon nicht betroffen.
- Kosten und Umschlag sind Annahmen. Der Bericht zeigt auch, was vor Kosten übrig wäre.
- Die Gruppen enthalten Hunderte Aktien. Ein Depot mit 20 oder 50 davon schwankt stärker um dasselbe Ergebnis.
- Gerechnet wird in US-Dollar. Für das Alpha gegen den Markt derselben Länder spielt die Währung kaum eine Rolle.

Der erste Plan (Commit e8a8ae8) ließ alle Signale ab 2006 zählen. Mit den Daten kam eine Liste der Erscheinungsjahre, damit geht es strenger. Geändert, bevor
eine Rendite angesehen oder berechnet war.
