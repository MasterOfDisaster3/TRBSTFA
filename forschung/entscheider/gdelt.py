"""Wie vollständig und wie schnell ist die offene Artikelliste von GDELT? Gibt nur Zahlen aus, keine Schlagzeilen.

PYTHONPATH=../../src python gdelt.py [MINUTEN]

Verspätung: Guardian nennt in seinem RSS den Veröffentlichungszeitpunkt. Gemessen wird, wie lange es dauert, bis dieselbe Adresse in der
Liste von GDELT steht. Lücke: Artikel, die GDELT bis zum Ende der Messung nicht hat.
"""

import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from statistics import median
from urllib.parse import urlsplit

from trbstfa import net

GDELT = "https://data.gdeltproject.org/gdeltv3/gal/feed.rss"
GUARDIAN = ("https://www.theguardian.com/world/rss", "https://www.theguardian.com/business/rss")


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": net.BOT}), timeout=30) as resp:
        return resp.read()


def key(url: str) -> str:
    p = urlsplit(url or "")
    return p.netloc.removeprefix("www.") + p.path.rstrip("/")


def main(minutes: float = 40) -> None:
    begin, end = datetime.now(timezone.utc), time.time() + minutes * 60
    first, published, hosts, sizes, errors, shown = {}, {}, Counter(), [], Counter(), False
    while time.time() < end:
        started = time.time()
        try:
            raw = get(GDELT)
            items = list(ET.fromstring(raw).iter("item"))
            if not shown and items:
                shown = True
                print(json.dumps({"felder": [c.tag for c in items[0]], "attribute": [c.attrib for c in items[0]],
                                  "datum": [items[i].findtext("pubDate") for i in (0, -1)], "bytes": len(raw), "artikel": len(items),
                                  "titel_lateinisch": sum(bool(re.fullmatch(r"[\x00-\x7f‘’“”–—]+", i.findtext("title") or "")) for i in items)}))
            sizes.append(len(items))
            for i in items:
                k = key(i.findtext("link"))
                if k not in first:
                    first[k] = datetime.now(timezone.utc)
                    hosts[k.split("/")[0]] += 1
        except Exception as exc:
            errors[f"gdelt {type(exc).__name__} {getattr(exc, 'code', '')}"] += 1
        for url in GUARDIAN:
            try:
                for i in ET.fromstring(get(url)).iter("item"):
                    when = parsedate_to_datetime(i.findtext("pubDate"))
                    if when >= begin:
                        published.setdefault(key(i.findtext("link")), when)
            except Exception as exc:
                errors[f"guardian {type(exc).__name__} {getattr(exc, 'code', '')}"] += 1
        time.sleep(max(1, 60 - (time.time() - started)))
    lag = [(first[k] - t).total_seconds() / 60 for k, t in published.items() if k in first]
    names = ("reuters.com", "apnews.com", "cnbc.com", "bloomberg.com", "marketwatch.com", "wsj.com", "ft.com", "theguardian.com", "bbc.com", "bbc.co.uk",
             "nytimes.com", "scmp.com", "aljazeera.com", "businesswire.com", "prnewswire.com", "globenewswire.com", "finance.yahoo.com", "oilprice.com")
    print(json.dumps({"artikel_je_abruf": median(sizes) if sizes else 0, "verschieden": len(first), "quellen": len(hosts),
                      "auswahl": {n: hosts[n] for n in names}, "guardian_neu": len(published), "davon_in_gdelt": len(lag),
                      "median_min": round(median(lag), 1) if lag else None, "max_min": round(max(lag), 1) if lag else None, "fehler": errors}))


if __name__ == "__main__":
    main(*map(float, sys.argv[1:2]))
