"""Wie schnell liefern kostenlose Nachrichtenquellen ohne Schlüssel?

PYTHONPATH=../../src python quellen.py [MINUTEN]    # Standard 40, fragt jede Quelle einmal je Minute

Gezählt werden nur Meldungen, die während der Messung neu erscheinen: Zeit vom angegebenen Veröffentlichungszeitpunkt bis zum ersten
Auftauchen im Abruf. So misst sich die Verspätung der Quelle selbst. Quellen, die zweimal nacheinander ablehnen, werden nicht weiter
gefragt. Ausgegeben werden nur Zahlen, keine Schlagzeilen.
"""

import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from statistics import median

from trbstfa.world import delay, parse

FEEDS = {
    "CNBC Top": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "CNBC Welt": "https://www.cnbc.com/id/100727362/device/rss/rss.html",
    "CNBC Wirtschaft": "https://www.cnbc.com/id/20910258/device/rss/rss.html",
    "Bloomberg Märkte": "https://feeds.bloomberg.com/markets/news.rss",
    "MarketWatch": "https://feeds.content.dowjones.io/public/rss/mw_topstories",
    "Guardian Wirtschaft": "https://www.theguardian.com/business/rss",
    "NYT Wirtschaft": "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml",
    "Investing.com": "https://www.investing.com/rss/news.rss",
    "OilPrice": "https://oilprice.com/rss/main",
    "SCMP": "https://www.scmp.com/rss/91/feed",
    "US-Notenbank": "https://www.federalreserve.gov/feeds/press_all.xml",
    "EZB": "https://www.ecb.europa.eu/rss/press.html",
    "Business Wire": "https://feed.businesswire.com/rss/home/?rss=G1QFDERJXkJeGVtQXw==",
    "Google Welt": "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-US&gl=US&ceid=US:en",
}


def main(minutes: float = 40) -> None:
    seen = {n: None for n in FEEDS}
    lag, errors, refused = {n: [] for n in FEEDS}, {n: "" for n in FEEDS}, dict.fromkeys(FEEDS, 0)
    end = time.time() + minutes * 60
    while time.time() < end:
        started = time.time()
        for name, url in FEEDS.items():
            if refused[name] >= 2:
                continue
            try:
                req = urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0 (trbstfa paper-trading bot)"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    rows = parse(resp.read())
                refused[name] = 0
            except Exception as exc:  # jede Quelle für sich, die anderen laufen weiter
                errors[name], refused[name] = f"{type(exc).__name__} {getattr(exc, 'code', '')}".strip(), refused[name] + 1
                continue
            now, ids = datetime.now(timezone.utc), {r["id"] for r in rows}
            if seen[name] is None:
                seen[name] = ids
                continue
            lag[name] += [delay(r["time"], now) for r in rows if r["id"] not in seen[name]]
            seen[name] |= ids
        time.sleep(max(1, 60 - (time.time() - started)))
    for name in FEEDS:
        v = sorted(lag[name])
        print(json.dumps({"quelle": name, "meldungen_im_abruf": len(seen[name] or ()), "neu": len(v),
                          "median_min": round(median(v) / 60, 1) if v else None,
                          "bis_2_min": sum(x <= 120 for x in v), "bis_5_min": sum(x <= 300 for x in v), "fehler": errors[name]}, ensure_ascii=False))


if __name__ == "__main__":
    main(*map(float, sys.argv[1:2]))
