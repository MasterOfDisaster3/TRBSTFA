import gzip
import json
import urllib.error

import pandas as pd

import kurse_europa as ke

COLUMNS = ["symbol", "name", "country", "industry", "industry_group", "isin", "lei", "delisted"]


def pick(*rows):
    info, notes = ke.choose(pd.DataFrame([dict(zip(COLUMNS, (*r, *[None] * (7 - len(r)), "False"))) for r in rows]))
    return info, notes


def test_auswahl_nur_heimatboerse_ohne_fonds_und_vorzuege():
    info, notes = pick(("AAA.DE", "Alpha AG", "Germany"), ("BBB.DE", "Beta Inc.", "United States"), ("CCC.L", "Gamma Investment Trust plc", "United Kingdom"),
                       ("HICL.L", "HICL Infrastructure", "Guernsey", "Capital Markets"), ("INV.ST", "Investor AB", "Sweden", "Capital Markets"),
                       ("DMGT.L", "Daily Mail and General Trust plc", "United Kingdom", "Media"), ("SBB-D.ST", "Samhalls D", "Sweden"),
                       ("BE0941244536.BR", "Auktion", "Belgium"), ("0ABC.L", "Zweitnotiz", "United Kingdom"), ("EEE", "Epsilon", "United States"),
                       ("ACQ.MI", "Acinque", None, None, None, "IT0001382024"), ("US.MI", "Fremd", None, None, None, "US0000000001"), ("FFF.L", None, "Jersey"),
                       ("DGN.L", "Asia Dragon Trust plc", "United Kingdom"), ("LLO.DE", "Lloyd Trust AG", "Germany"), ("AROS-PREF-B.ST", "Aros", "Sweden"))
    assert sorted(info) == ["AAA.DE", "ACQ.MI", "DMGT.L", "FFF.L", "INV.ST", "LLO.DE"]
    assert notes[0].startswith("3 Fonds und 4 andere") and info["FFF.L"]["land"] == "GB"


def test_gleiche_firma_ueber_name_isin_und_lei():
    info, _ = pick(("DDD-A.ST", "Delta AB (publ) ser. A", "Sweden"), ("DDD-B.ST", "Delta AB (publ) ser. B", "Sweden"), ("DRI.DE", "Drillisch", "Germany", None, None, "DE1", "L1"),
                   ("1U1.DE", "1&1", "Germany", None, None, "DE2", "L1"), ("ALT.DE", "Uralt", "Germany", None, None, "DE1"), ("X.DE", "Delta", "Germany"))
    firm = {s: v["firma"] for s, v in info.items()}
    assert firm["DDD-A.ST"] == firm["DDD-B.ST"] != firm["X.DE"] and firm["DRI.DE"] == firm["1U1.DE"] == firm["ALT.DE"]


def test_laden_hoert_bei_ablehnung_auf_setzt_fort_und_versucht_stoerungen_erneut(tmp_path, monkeypatch):
    names = ["A.ST", "B.ST", "X.ST", "Y.ST"]
    (tmp_path / "aktien.json").write_text(json.dumps({s: {"land": "SE", "firma": 1 if s in names[:2] else s, "weg": s == "X.ST"} for s in names}))
    monkeypatch.setattr(ke, "PAUSE", 0)
    days, asked = [d.date().isoformat() for d in pd.bdate_range("2020-01-01", periods=40)], []

    def answer(s):
        asked.append(s)
        if s == "X.ST" and len(asked) < 4:
            raise ke.Refused("Quelle lehnt ab (429)")
        if s == "Y.ST" and asked.count(s) == 1:
            raise TimeoutError("zu langsam")
        if s == "X.ST":
            raise urllib.error.HTTPError("", 404, "Not Found", None, None)
        return [[d, 1.0, 1.0, 1.0, 1.0, 100 if s == "A.ST" else 500] for d in days], "SEK"

    monkeypatch.setattr(ke, "fetch", answer)
    ke.load_all(tmp_path, names)
    assert asked == names[:3] and set(json.loads((tmp_path / "stand.json").read_text())) == {"A.ST", "B.ST"}
    ke.load_all(tmp_path, names)
    assert asked[3:] == ["X.ST", "Y.ST", "Y.ST"] and gzip.open(tmp_path / "kurse" / "A.ST.csv.gz", "rt").readline().startswith("date,high")
    assert ke.finish(tmp_path) == ["SE: 3 Firmen auf der Liste, 2 mit Kursen", "verschwundene Aktien: 1 auf der Liste, 0 mit Kursen"]
    assert json.loads((tmp_path / "aktien-mit-kursen.json").read_text()) == {"B.ST": {"land": "SE", "waehrung": "SEK"}, "Y.ST": {"land": "SE", "waehrung": "SEK"}}
