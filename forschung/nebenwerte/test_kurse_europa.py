import gzip
import json

import pandas as pd

import kurse_europa as ke


def test_auswahl_nur_heimatboerse_und_keine_fonds():
    rows = [("AAA.DE", "Alpha AG", "Germany", "Machinery"), ("BBB.DE", "Beta Inc.", "United States", "Machinery"), ("CCC.L", "Gamma Investment Trust plc", "United Kingdom", ""),
            ("DDD-A.ST", "Delta AB (publ) ser. A", "Sweden", ""), ("DDD-B.ST", "Delta AB (publ) ser. B", "Sweden", ""), ("EEE", "Epsilon", "United States", ""), ("FFF.L", None, "Jersey", None)]
    info, notes = ke.choose(pd.DataFrame(rows, columns=["symbol", "name", "country", "industry"]))
    assert sorted(info) == ["AAA.DE", "DDD-A.ST", "DDD-B.ST", "FFF.L"] and notes[0].startswith("1 ")
    assert info["DDD-A.ST"]["firma"] == info["DDD-B.ST"]["firma"] == "delta" and info["FFF.L"]["land"] == "GB"


def test_laden_hoert_bei_ablehnung_auf_und_setzt_fort(tmp_path, monkeypatch):
    (tmp_path / "aktien.json").write_text(json.dumps({s: {"land": "SE", "firma": "delta" if s != "X.ST" else "x"} for s in ("A.ST", "B.ST", "X.ST")}))
    monkeypatch.setattr(ke, "PAUSE", 0)
    days, asked = [d.date().isoformat() for d in pd.bdate_range("2020-01-01", periods=40)], []

    def answer(s):
        asked.append(s)
        if s == "X.ST" and len(asked) < 4:
            raise ke.Refused("Quelle lehnt ab (429)")
        return [[d, 1.0, 1.0, 1.0, 1.0, 100 if s == "A.ST" else 500, 1.0] for d in (days if s != "X.ST" else days[:5])], "SEK"

    monkeypatch.setattr(ke, "fetch", answer)
    ke.load_all(tmp_path, ["A.ST", "B.ST", "X.ST"])
    assert asked == ["A.ST", "B.ST", "X.ST"] and set(json.loads((tmp_path / "stand.json").read_text())) == {"A.ST", "B.ST"}
    ke.load_all(tmp_path, ["A.ST", "B.ST", "X.ST"])
    assert asked[3:] == ["X.ST"] and gzip.open(tmp_path / "kurse" / "A.ST.csv.gz", "rt").readline().startswith("date,high")
    assert ke.finish(tmp_path) == ["SE: 2 Firmen auf der Liste, 1 mit Kursen"]
    assert json.loads((tmp_path / "aktien-mit-kursen.json").read_text()) == {"B.ST": {"land": "SE", "waehrung": "SEK"}}


def test_damaliger_kurs_aus_spaeteren_teilungen():
    day = 86400
    splits = {"a": {"date": 10 * day + 100, "numerator": 1, "denominator": 100}, "b": {"date": 20 * day, "numerator": 4, "denominator": 1}}
    assert ke.as_traded([5 * day, 10 * day + 50, 15 * day, 25 * day], splits) == [0.04, 4.0, 4.0, 1.0]
