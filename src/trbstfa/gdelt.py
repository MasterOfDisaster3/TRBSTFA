"""Offene Artikelliste von GDELT (https://www.gdeltproject.org): was Zeitungen weltweit in der letzten Viertelstunde gebracht haben.

GDELT erlaubt jede Nutzung ohne Gebühr, wenn die Quelle genannt wird. Die Liste ist riesig und ungeordnet, rund 5.000 Artikel je Abruf.
Darum zählt hier, wie viele verschiedene Häuser dasselbe melden: Was niemand sonst bringt, sieht der Entscheider nicht. Das ist eine
Aussage über die Verbreitung, nicht über die Richtigkeit, denn viele Blätter drucken dieselbe Agenturmeldung.
"""

from __future__ import annotations

import gzip
import re
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

from . import net
from .news import visible

URL = "https://data.gdeltproject.org/gdeltv3/gal/feed.rss"
MIN_HOUSES = 3      # ergibt 55 Meldungen beim Start und danach 15 bis 18 je neuer Viertelstunde, gemessen in forschung/entscheider
SAME = 0.5          # Anteil gemeinsamer Wörter, ab dem zwei Schlagzeilen dieselbe Meldung sind
ENGLISH = frozenset("the of to in and for on as after with at from over is are by".split())


def words(title: str) -> frozenset[str]:
    return frozenset(w for w in re.findall(r"[^\W_]+", title.lower()) if len(w) > 2 and w not in ENGLISH)


def alike(a: frozenset, b: frozenset) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def fetch(timeout: float = 15.0) -> list[dict]:
    req = urllib.request.Request(URL, headers={"user-agent": net.BOT, "accept-encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    return stories(articles(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw))


def articles(xml: bytes) -> list[dict]:
    """Nur Schlagzeilen, die erkennbar englisch sind, ohne den angehängten Namen der Zeitung."""
    out = []
    for it in ET.fromstring(xml).iter("item"):
        title = re.sub(r"\s+[|–—-]\s+[^|–—]{2,40}$", "", visible(it.findtext("title")))
        house = (urlsplit(it.findtext("link") or "").hostname or "").removeprefix("www.")
        try:
            when = parsedate_to_datetime(it.findtext("pubDate") or "").astimezone(timezone.utc).isoformat()
        except (TypeError, ValueError):
            continue
        if house and ENGLISH & set(title.lower().split()) and len(words(title)) >= 4:
            out.append({"title": title[:300], "house": house, "time": when})
    return out


def stories(rows: list[dict], least: int = MIN_HOUSES) -> list[dict]:
    """Gleiche Meldungen zusammenfassen. Jede Gruppe trägt die häufigste Schlagzeile und die früheste Zeit."""
    groups, index = [], defaultdict(set)
    for row in sorted(rows, key=lambda r: r["time"]):
        w = words(row["title"])
        shared = Counter(n for word in w for n in index[word])
        best = max(shared, key=lambda n: alike(w, groups[n]["words"]), default=None)
        if best is None or alike(w, groups[best]["words"]) < SAME:
            best = len(groups)
            groups.append({"words": w, "titles": Counter(), "houses": set(), "time": row["time"]})
            for word in w:
                index[word].add(best)
        groups[best]["titles"][row["title"]] += 1
        groups[best]["houses"].add(row["house"])
    big = [g for g in groups if len(g["houses"]) >= least]
    return [{"id": f"gdelt {title}"[:300], "title": title, "source": f"GDELT, {len(g['houses'])} Häuser", "time": g["time"], "haeuser": len(g["houses"])}
            for g in big for title in [g["titles"].most_common(1)[0][0]]]
