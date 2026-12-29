"""Verkauft der Bot zu früh? Misst Lagen, nach denen Aktien erst spät vorn liegen, auf Aktien, die noch niemand angesehen hat.

    python haltedauer.py QUELLE GEGENPROBE LAGEN.json [ERGEBNIS.json]

Der Prüfplan steht in README.md und gilt vor dem ersten Lauf. Schreibt Ergebnisse, keine Kurse.
"""

from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from math import sqrt
from pathlib import Path
from statistics import fmean
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "forschung" / "gegenprobe")]
from trbstfa import gegenprobe, rules, werkstatt as w  # noqa: E402

MAX_STOP, SEITE, SCHWANKUNG, RUHE = 0.08, 5, 60, 20  # je Seite fünf ähnliche Aktien, ohne Signal in den letzten 20 Tagen
# (Handelstage, Stop in %, Ziel in %), None: Stop und Ziel des Bots
AUSSTIEGE = {"wie der Bot": None, **{f"{n} Tage": (n, None, None) for n in (5, 10, 20, 60)}, **{f"{n} Tage mit Stop": (n, 8, 16) for n in (10, 20, 60)}}
OHNE_STOP, MIT_STOP = ("20 Tage", "60 Tage"), ("20 Tage mit Stop", "60 Tage mit Stop")
KRISEN = {(2008, 1), (2009, 0), (2020, 0)}


def halbjahr(tag) -> tuple[int, int]:
    return tag.year, (tag.month - 1) // 6


def rest(quelle: Path, bekannt: set[str]) -> tuple[dict, dict[str, str]]:
    """Alle brauchbaren Indexaktien außer den bekannten, geschnitten wie in der Gegenprobe."""
    import bauen as b
    zeiten = b.im_index(json.loads((quelle / "mitglieder.json").read_text()))
    bekannt = {*bekannt, *b.DEFAULT_WATCHLIST, *b.STUDY_UNIVERSE, *b.FALSE_FIRMS}
    boersentage, kurse, ab = {x.time for x in b.kerzen(quelle / "kurse" / "SPY.csv.gz")}, {}, {}
    for datei in sorted((quelle / "kurse").glob("*.csv.gz")):
        symbol = unquote(datei.name.removesuffix(".csv.gz"))
        if symbol in bekannt or symbol not in zeiten:
            continue
        von, bis = zeiten[symbol]
        bars = b.kerzen(datei, b.VALID_FROM.get(symbol, ""))
        start = next((i for i, x in enumerate(bars) if x.time.date().isoformat() >= von), len(bars))
        bars = [x for x in bars[max(0, start - b.WARMUP):] if x.time.date().isoformat() < bis]
        if b.brauchbar(bars, boersentage):
            kurse[symbol], ab[symbol] = bars, von
    return kurse, ab


def schwankung(closes: list[float]) -> list[float | None]:
    """Streuung der letzten 60 Tagesrenditen."""
    out, r = [None] * len(closes), [0.0] + [b / a - 1 for a, b in zip(closes, closes[1:])]
    s = q = 0.0
    for t in range(1, len(closes)):
        s, q = s + r[t], q + r[t] ** 2
        if t > SCHWANKUNG:
            s, q = s - r[t - SCHWANKUNG], q - r[t - SCHWANKUNG] ** 2
        if t >= SCHWANKUNG:
            out[t] = sqrt(max(q / SCHWANKUNG - (s / SCHWANKUNG) ** 2, 0.0))
    return out


def kauf(a: w.Abschnitt, t: int, ausstieg) -> tuple[float, int] | None:
    """Signal am Tag t, Kauf zum Schluss des Folgetags: (Ergebnis in % nach Kosten, Verkaufstag). Endet die Reihe vorher, zählt ihr letzter Kurs."""
    if ausstieg is None:
        k = a.kauf(t)
        return k and k[:2]
    tage, stop, ziel = ausstieg
    einstand, ende = a.closes[t + 1], min(t + 1 + tage, len(a.closes) - 1)
    tag, kurs = ende, a.closes[ende]
    if stop:
        unten, oben = einstand * (1 - stop / 100), einstand * (1 + ziel / 100)
        for d in range(t + 2, ende + 1):
            if a.bars[d].low <= unten:
                tag, kurs = d, min(unten, a.bars[d].open)
                break
            if a.bars[d].high >= oben:
                tag, kurs = d, max(oben, a.bars[d].open)
                break
    return (kurs * (1 - a.reibung) / (einstand * (1 + a.reibung)) - 1) * 100, tag


class Feld:
    """Alle Aktien, je Tag nach Schwankung sortiert, damit sich zu jedem Kauf ähnliche Aktien finden."""

    def __init__(self, teile: list[w.Abschnitt]):
        self.teile, self.am_tag = teile, defaultdict(list)
        for nr, a in enumerate(teile):
            for t, x in enumerate(schwankung(a.closes)):
                if x is not None and a.start <= t < len(a.closes) - 1:
                    self.am_tag[a.bars[t].time.date()].append((x, nr, t))
        for zeilen in self.am_tag.values():
            zeilen.sort()
        self.wo = {(nr, t): (tag, i) for tag, zeilen in self.am_tag.items() for i, (_, nr, t) in enumerate(zeilen)}
        self._kauf: dict = {}

    def kauf(self, nr: int, t: int, name: str):
        key = nr, t, name
        if key not in self._kauf:
            self._kauf[key] = kauf(self.teile[nr], t, AUSSTIEGE[name])
        return self._kauf[key]

    def aehnliche(self, nr: int, t: int, belegt: list[list[bool]]) -> list[tuple[int, int]]:
        """Aktien ohne Signal mit ähnlicher Schwankung am selben Tag, gleich viele ruhigere wie wildere. Sonst fehlten der wildesten Aktie die
        wilderen Nachbarn, und ihr größeres Marktrisiko sähe wie ein Vorteil aus. Ganz am Rand gibt es keinen Vergleich."""
        if (nr, t) not in self.wo:
            return []
        tag, i = self.wo[nr, t]
        zeilen = self.am_tag[tag]

        def seite(folge) -> list[tuple[int, int]]:
            out = []
            for j in folge:
                _, n, u = zeilen[j]
                if not belegt[n][u]:
                    out.append((n, u))
                    if len(out) == SEITE:
                        break
            return out
        links, rechts = seite(range(i - 1, -1, -1)), seite(range(i + 1, len(zeilen)))
        k = min(len(links), len(rechts))
        return links[:k] + rechts[:k]


def signale(feld: Feld, node, marktlage: str | None = None) -> tuple[list[list[bool]], list[tuple[int, int]]]:
    """(je Aktie und Tag: hatte sie in letzter Zeit das Signal, alle neuen Signale)"""
    wahr = [[x if marktlage in (None, lage) else False for x, lage in zip(rules.trifft_zu(node, a.reihen), a.lagen)] for a in feld.teile]
    belegt = []
    for reihe in wahr:
        zuletzt, out = -RUHE - 1, []
        for t, x in enumerate(reihe):
            zuletzt = t if x is True else zuletzt
            out.append(t - zuletzt <= RUHE)
        belegt.append(out)
    return belegt, [(nr, t) for nr, a in enumerate(feld.teile) for t in range(max(a.start, 1), len(a.closes) - 1)
                  if wahr[nr][t] is True and wahr[nr][t - 1] is not True]


def kaeufe(feld: Feld, belegt: list[list[bool]], faelle: list[tuple[int, int]], name: str) -> tuple[list[dict], dict]:
    """(Käufe mit einem Ausstieg, je Aktie nie zwei zugleich; Abweichung des Marktvergleichs je Halbjahr).
    aehnlich: gegen ähnliche Aktien am selben Tag. markt: gegen den Markt nach Kosten."""
    frei, zeilen, vergleich = {}, [], defaultdict(float)
    for nr, t in faelle:
        k = feld.kauf(nr, t, name) if t >= frei.get(nr, 0) else None
        if k is None:
            continue
        a, (netto, tag) = feld.teile[nr], k
        frei[nr] = max(tag, t + 1)
        andere = [x[0] for n, u in feld.aehnliche(nr, t, belegt) if (x := feld.kauf(n, u, name))]
        zeilen.append({"nr": nr, "halbjahr": halbjahr(a.bars[t].time), "netto": netto, "tage": tag - t - 1, "markt": a.vorsprung(t, netto, tag),
                       "aehnlich": netto - fmean(andere) if andere else None})
        for (jahr, quartal), x in a.quartale.items():
            vergleich[jahr, quartal // 2] += x * (tag - t - 1)
    return zeilen, vergleich


def messen(feld: Feld, belegt: list[list[bool]], faelle: list[tuple[int, int]], name: str) -> dict:
    zeilen, vergleich = kaeufe(feld, belegt, faelle, name)
    if not zeilen:
        return {"kaeufe": 0}
    ende = max(a.bars[-1].time for a in feld.teile).date().toordinal()
    heute = {nr for nr, a in enumerate(feld.teile) if ende - a.bars[-1].time.date().toordinal() < 30}
    mitte = sorted(z["halbjahr"] for z in zeilen)[len(zeilen) // 2]
    mittel = lambda zz: {"kaeufe": len(zz), "pct": _r(fmean(z["aehnlich"] for z in zz))} if zz else None
    paare = [z for z in zeilen if z["aehnlich"] is not None]
    a_mittel, a_p = w.beleg([(z["halbjahr"], z["aehnlich"]) for z in paare]) if paare else (None, None)
    m_mittel, m_p = w.beleg([(z["halbjahr"], z["markt"]) for z in zeilen], vergleich)
    return {"kaeufe": len(zeilen), "mit_vergleich": len(paare), "haltetage": round(fmean(z["tage"] for z in zeilen), 1), "netto_pct": _r(fmean(z["netto"] for z in zeilen)),
            "aehnlich_pct": _r(a_mittel), "aehnlich_p": a_p and round(a_p, 4), "markt_pct": _r(m_mittel), "markt_p": m_p and round(m_p, 4),
            "erste_haelfte": mittel([z for z in paare if z["halbjahr"] < mitte]), "zweite_haelfte": mittel([z for z in paare if z["halbjahr"] >= mitte]),
            "ohne_krisen": mittel([z for z in paare if z["halbjahr"] not in KRISEN]), "heutige_mitglieder": mittel([z for z in paare if z["nr"] in heute]),
            "ausgeschiedene": mittel([z for z in paare if z["nr"] not in heute])}


def kontrolle(feld: Feld, belegt: list[list[bool]], faelle: list[tuple[int, int]], name: str, zufall: random.Random) -> dict:
    """Dieselben Tage, aber eine ähnliche Aktie ohne Signal."""
    tausch = [zufall.choice(n) for nr, t in faelle if (n := feld.aehnliche(nr, t, belegt))]
    return messen(feld, belegt, sorted(set(tausch)), name)


def _r(x: float | None) -> float | None:
    return None if x is None else round(x, 2)


def rechnen(teile: list[w.Abschnitt], lagen: dict[str, dict], proben: int = 5, marktlage: str | None = None,
            ohne_stop: tuple[str, ...] = OHNE_STOP, mit_stop: tuple[str, ...] = MIT_STOP) -> dict:
    feld, out, zufall = Feld(teile), {}, random.Random(2026)
    for name, lage in lagen.items():
        node = rules.bedingung(lage)
        belegt, faelle = signale(feld, node, marktlage)
        out[name] = {"lage": rules.bedingung_text(node) + (f", nur {marktlage}" if marktlage else ""), "signale": len(faelle),
                     "ausstiege": {s: messen(feld, belegt, faelle, s) for s in dict.fromkeys(("wie der Bot", *ohne_stop, *mit_stop))},
                     "kontrolle": [{s: {k: m.get(k) for k in ("kaeufe", "aehnlich_pct", "aehnlich_p", "markt_pct", "markt_p")}
                                    for s in ohne_stop + mit_stop for m in [kontrolle(feld, belegt, faelle, s, zufall)]} for _ in range(proben)]}
    schwelle = w.SIGNIFIKANT / (len(lagen) * len(ohne_stop))
    ja = lambda m, was: bool(m["kaeufe"] and m[f"{was}_p"] is not None and m[f"{was}_pct"] > 0 and m[f"{was}_p"] <= schwelle)
    for r in out.values():
        r["information_belegt"] = [s for s in ohne_stop if ja(r["ausstiege"][s], "aehnlich")]
        r["handelbar_belegt"] = [s for s in mit_stop if ja(r["ausstiege"][s], "markt")]
    ps = [m["aehnlich_p"] for r in out.values() for probe in r["kontrolle"] for m in probe.values() if m["aehnlich_p"] is not None]
    return {"aktien": len(teile), "zeitraum": w.Werkstatt.zeitraum(teile), "schwelle": schwelle, "lagen": out,
            "kontrolle_unter_5_pct": f"{sum(p <= 0.05 for p in ps)} von {len(ps)}"}


def aktien(quelle: Path, ordner: Path) -> tuple[gegenprobe.Gegenprobe, gegenprobe.Gegenprobe]:
    """(Aktien, die entscheiden, die 200 der Gegenprobe zum Vergleich)"""
    alt = gegenprobe.laden(ordner, [], MAX_STOP)
    neu = gegenprobe.Gegenprobe(*rest(quelle, set(alt.kurse)), MAX_STOP)
    assert not set(neu.kurse) & set(alt.kurse)
    return neu, alt


def main() -> None:
    quelle, ordner, lagen = Path(sys.argv[1]).expanduser(), Path(sys.argv[2]).expanduser(), json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
    neu, alt = aktien(quelle, ordner)
    zeigen({name: rechnen(g.abschnitte(), lagen) for name, g in (("entscheidend", neu), ("zum_vergleich", alt))}, sys.argv[4:])


def zeigen(ergebnis: dict, datei: list[str]) -> None:
    if datei:
        Path(datei[0]).write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    for teil, e in ergebnis.items():
        print(f"\n{teil}: {e['zeitraum']}, belegt ab p {e['schwelle']:.4f}, Kontrolle unter 0,05: {e['kontrolle_unter_5_pct']}")
        for name, r in e["lagen"].items():
            print(f"  {name} ({r['signale']} Signale) Information: {r['information_belegt'] or 'nicht belegt'}, handelbar: {r['handelbar_belegt'] or 'nicht belegt'}")
            for s, m in r["ausstiege"].items():
                print(f"    {s:18} {json.dumps(m, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
