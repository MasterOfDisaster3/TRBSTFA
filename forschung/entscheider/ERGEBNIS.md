# Ergebnis: Modelle für den Entscheider

Gemessen am 23.12.2026 auf einem Mac mit 48 GB, Ollama 0.40.25, 190 Schlagzeilen. 62 davon melden ein Ereignis bei der Firma selbst.
Die Lösungen hat Claude vorab festgelegt, ein Mensch hat sie nicht geprüft. Schwelle 0,5.

| Modell | erkannt (von 62) | Fehlalarme (von 128) | Sekunden je Fall | Speicher |
| --- | --- | --- | --- | --- |
| pplx-decider-flash | 61 | 11 | 0,19 | 5,6 GB |
| d3:4b | 62 | 18 | 0,35 | 6,1 GB |
| d3:9b | 62 | 19 | 0,58 | 10 GB |
| nimble-v3 (nur nicht kommerziell) | 55 | 9 | 0,52 | 9,6 GB |
| tev1:4b | 61 | 35 | 0,27 | 4,6 GB |
| qwen2.5:7b, dieselben Fragen | 31 | 6 | 0,72 | 6,6 GB |
| qwen3.5:9b, dieselben Fragen | 30 | 5 | 0,57 | 7,7 GB |
| Nachrichtenprüfung bisher (qwen2.5:7b) | 16 | 9 | 0,96 | 6,6 GB |
| Stichwortregel | 3 | 7 | 0 | – |

autotrust-jev:9b war nicht vergleichbar, es verlangt sechs Stufen bei Bewertungsfragen.

Gewählt: **pplx-decider-flash**. Der Abstand zu d3:4b ist klein. Mit der auf der einen Hälfte gewählten Schwelle 0,85 lag d3:4b auf der
anderen Hälfte knapp vorn (27 von 28 erkannt, 2 Fehlalarme gegen 26 und 3).

Gemessen ist das Einordnen von Nachrichten, nicht ob sich ein Trade danach lohnt. Das zeigt erst der Schattenbetrieb.

# Ergebnis: Wie schnell sind freie Nachrichtenquellen?

Gemessen am 23.12.2026 auf einem GitHub-Rechner, 17:31 bis 19:00 Wien, jede Quelle einmal je Minute (`quellen.py`). Verspätung heißt: Zeit
vom angegebenen Veröffentlichungszeitpunkt bis zum ersten Auftauchen im Abruf. Ein einzelner Abend mit wenigen Meldungen, also nur ein Anhalt.

| Quelle | neue Meldungen | Verspätung im Median (Minuten) | innerhalb von 5 Minuten |
| --- | --- | --- | --- |
| SCMP | 2 | 0,7 | 2 |
| MarketWatch | 8 | 3,0 | 8 |
| CNBC Top | 6 | 5,3 | 3 |
| CNBC Welt | 2 | 6,3 | 1 |
| Bloomberg Märkte | 8 | 12,1 | 1 |
| OilPrice | 2 | 19,5 | 1 |
| Guardian Wirtschaft | 3 | 150,7 | 0 |
| Google News Welt | 19 | 1310,2 | 0 |

Keine neue Meldung in dieser Zeit: CNBC Wirtschaft, NYT Wirtschaft, EZB, US-Notenbank, Business Wire. Investing.com lieferte nichts, Google
lehnte auf GitHub zeitweise ab (429).

**Schnell reicht nicht, der Abruf muss erlaubt sein.** SCMP verbietet automatischen Abruf und die Verarbeitung durch KI ausdrücklich. Für CNBC,
MarketWatch und Bloomberg ließ sich keine Erlaubnis finden. Angebunden ist keine davon.

**GDELT** erlaubt jede Nutzung mit Quellenangabe. Eine Stunde Messung: 24.513 Artikel aus 3.331 Häusern, aber keine von Reuters, AP, Bloomberg,
WSJ oder FT. Zwei neue Artikel des Guardian standen nach 8 bis 14 Minuten in der Liste. Zwei Fälle belegen kein Tempo, nur die Größenordnung.

Die Liste erneuert sich etwa alle 15 Minuten und ist 1,4 MB groß, das Zusammenfassen dauert 0,2 Sekunden. Von rund 1.600 englischen
Schlagzeilen melden mindestens 3 Häuser dasselbe: 55 Meldungen beim ersten Abruf, danach 15 bis 18 neue je Erneuerung. Ab 5 Häusern sind es 26
und danach 3 bis 4. Gewählt sind 3 Häuser, das schafft der Entscheider in seinen 30 Sekunden. Ob darunter die wichtigen Meldungen sind, zeigt
erst der Schattenbetrieb.
