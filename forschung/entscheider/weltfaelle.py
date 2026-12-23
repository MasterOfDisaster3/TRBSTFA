"""Test für Weltnachrichten: Erkennt das Modell Tragweite und Folgen für einzelne Aktien?

PYTHONPATH=../../src python weltfaelle.py MODELL [ADRESSE]

Die Schlagzeilen sind erfunden, die Lösungen hat Claude vor dem ersten Lauf festgelegt. Ein Mensch hat sie nicht geprüft. Je Ereignis
stehen nur Firmen dabei, bei denen die Richtung naheliegt; alle anderen Antworten zählen nicht. Die Schwellen stehen in world.py und
werden nach dem Lauf nicht an diese Fälle angepasst.
"""

import json
import sys
import time

from trbstfa.decider import DEFAULT_URL, SystemOne
from trbstfa.world import judge

FIRMS = ["Rheinmetall (defence)", "Heidelberg Materials (cement)", "ExxonMobil (oil producer)", "Delta Air Lines", "Newmont (gold miner)",
         "Nvidia (AI chips)", "JPMorgan Chase (bank)", "Novo Nordisk (obesity drugs)"]
R, H, X, D, N, V, J, O = FIRMS
UP, DOWN = "profitiert", "leidet"
EVENTS = [
    ("Russia and Ukraine sign comprehensive peace agreement, sanctions to be lifted", {R: DOWN, H: UP}),
    ("NATO members agree to raise defence spending to 5 percent of GDP", {R: UP}),
    ("Germany approves 500 billion euro infrastructure fund for bridges, rail and housing", {H: UP}),
    ("Geologists confirm giant gold deposit that could triple world supply", {N: DOWN}),
    ("Gold jumps to record as central banks announce massive reserve purchases", {N: UP}),
    ("OPEC+ abandons production limits, crude falls 20 percent", {X: DOWN, D: UP}),
    ("Strait of Hormuz closed after tanker attacks, oil surges 30 percent", {X: UP, D: DOWN}),
    ("US bans export of all advanced AI chips to Asia and the Gulf", {V: DOWN}),
    ("Taiwan hit by magnitude 8 earthquake, chip plants shut for months", {V: DOWN}),
    ("European Union launches 200 billion euro program to build AI data centers", {V: UP}),
    ("Volcanic ash cloud closes airspace over North America and Europe for weeks", {D: DOWN}),
    ("WHO declares new pandemic, governments close borders", {D: DOWN}),
    ("US government to cover obesity drugs for all Medicare patients", {O: UP}),
    ("US caps price of obesity drugs at 50 dollars a month", {O: DOWN}),
    ("Wave of regional bank failures spreads, regulators freeze deposits", {J: DOWN}),
    ("US lawmakers scrap planned higher capital requirements for big banks", {J: UP}),
    ("EU doubles carbon price for cement makers from January", {H: DOWN}),
    ("European Parliament bans arms exports outside the EU", {R: DOWN}),
    ("US imposes windfall tax of 60 percent on oil producers", {X: DOWN}),
    ("Earthquake destroys cities in Turkey, government starts rebuilding 400,000 homes", {H: UP}),
]
QUIET = ["Champions League: Vienna draws late in thriller", "Five habits of people who retire early", "Opinion: Why Europe needs a new vision",
         "Actor wins award for role in historical drama", "Stocks little changed ahead of holiday", "Local council debates new bicycle lane",
         "What to watch in markets next week", "Police arrest suspect after museum theft", "Analyst sees gold at new highs in 2030",
         "Royal family attends Christmas service", "How to choose the right credit card", "Weather: snow expected in the Alps",
         "Prime minister visits school in rural province", "Study: cats recognise their names", "Small bakery wins national bread prize",
         "Opinion: The case for shorter work weeks", "Tennis star announces retirement", "Mayor resigns over parking dispute",
         "The best films of the year", "Survey: Most people plan to travel next summer"]


def main(name: str, url: str = DEFAULT_URL) -> None:
    model, seen, right, wrong, silent, false, times = SystemOne(name, url), 0, 0, 0, 0, 0, []
    judge(model, "Warm-up", FIRMS)
    for title, expected in EVENTS + [(t, {}) for t in QUIET]:
        start = time.time()
        r = judge(model, title, FIRMS)
        times.append(time.time() - start)
        got = {s: e["wirkung"] for s, e in r["betroffen"].items()}
        if expected:
            seen += r["wichtig"]
            for firm, effect in expected.items():
                right += got.get(firm) == effect
                wrong += got.get(firm) not in (None, effect)
                silent += r["wichtig"] and firm not in got
        else:
            false += r["wichtig"]
        print(json.dumps({"titel": title, "erwartet": expected, "ereignis": round(r["ereignis"], 2), "tragweite": round(r["tragweite"], 2),
                          "wichtig": r["wichtig"], "betroffen": got}, ensure_ascii=False))
    total = sum(len(e) for _, e in EVENTS)
    print(json.dumps({"modell": name, "ereignisse_erkannt": f"{seen}/{len(EVENTS)}", "fehlalarme": f"{false}/{len(QUIET)}",
                      "richtung_richtig": f"{right}/{total}", "richtung_verkehrt": wrong, "als_nicht_betroffen": silent,
                      "sek_median": round(sorted(times)[len(times) // 2], 3), "sek_laengste": round(max(times), 3)}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:])
