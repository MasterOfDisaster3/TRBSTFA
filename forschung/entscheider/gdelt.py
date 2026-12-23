import json, time, urllib.request, gzip
from trbstfa import gdelt, net
known, new = [], []
for n in range(5):
    t = time.time()
    raw = urllib.request.urlopen(urllib.request.Request(gdelt.URL, headers={"user-agent": net.BOT, "accept-encoding": "gzip"}), timeout=30).read()
    size, t1 = len(raw), time.time()
    rows = gdelt.articles(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
    s = gdelt.stories(rows, 2)
    fresh = {}
    for g in s:
        w = gdelt.words(g["title"])
        if g["haeuser"] >= 3 and not any(gdelt.alike(w, k) >= .7 for k in known):
            known.append(w); fresh[g["haeuser"]] = fresh.get(g["haeuser"], 0) + 1
    print(json.dumps({"bytes": size, "laden_s": round(t1 - t, 1), "rechnen_s": round(time.time() - t1, 1), "englisch": len(rows),
      "ab": {k: sum(g["haeuser"] >= k for g in s) for k in (2, 3, 5, 8, 12, 20, 40)}, "neu_ab": {k: sum(v for h, v in fresh.items() if h >= k) for k in (3, 5, 8, 12, 20)}}), flush=True)
    time.sleep(300)
