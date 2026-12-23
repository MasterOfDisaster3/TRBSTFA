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
