import json, time
from collections import Counter
from pathlib import Path
from trbstfa import paper_runner as pr, testbetrieb as tb
state = Path("probe/state")
print("Start")
for n in (1, 2):
    t = time.time()
    pr.run_lab(state, pr.DEFAULT_WATCHLIST)
    book = json.loads((state / "lernbuch.json").read_text())
    print("Lauf", n, "Sekunden", round(time.time() - t), book.get("entwuerfe"), "vorgemerkt", len(book["vorgemerkt"]))
    print(sorted(Counter((e["marktlage"], e["herkunft"]) for e in book["versuche"].values()).items()), "max p", max(e["zufall_p"] for e in book["versuche"].values()))
    print("verworfen", Counter(e["grund"][:40] for e in book.get("verworfen", [])))
rep = json.loads((state / "repertoire.json").read_text())
print("Repertoire", {s: list(e) for s, e in rep.items() if s != "_history" and e})
print(Counter(h["note"][:70] for h in rep["_history"][-60:] if h["action"] == "verworfen"))
print([l for l in (state / "lab_report.md").read_text().splitlines() if "ausgefallen" in l or "ehlgeschlagen" in l])
