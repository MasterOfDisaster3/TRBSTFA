import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

import kurse
import uebersee as ue

COLUMNS = ["symbol", "name", "country", "industry", "industry_group", "isin", "lei", "delisted"]


def pick(*rows):
    return kurse.choose(pd.DataFrame([dict(zip(COLUMNS, (*r, *[None] * (7 - len(r)), "False"))) for r in rows]))


def test_auswahl():
    info, notes = pick(
        ("PNR.AX", "Pantoro Limited", "Australia", "Gold", "Basic Materials"), ("MQGPC.AX", "Macquarie", "Australia"), ("LNW.AX", "Light & Wonder", "United States"),
        ("ARG.AX", "Argo Investments Limited", "Australia", "Capital Markets", kurse.FINANCE), ("BWP.AX", "BWP Trust", "Australia", "REITs", "REITs"),
        ("RCT.AX", "Reef Casino Trust", "Australia", "Casinos", "Leisure & Consumer Services"), ("KKC.AX", "KKR Credit Income Fund", "Australia"),
        ("CHE-UN.TO", "Chemtrade Logistics Income Fund", "Canada", "Chemicals", "Basic Materials"), ("AIM-PA.TO", "Aimia Inc.", "Canada"), ("BC-U.TO", "Bespoke", "Canada"),
        ("ACO-X.TO", "ATCO Ltd.", "Canada"), ("AAA-P.V", "First Tidal Acquisition Corp.", "Canada"), ("AAJC.P.V", "Aaj Capital 2 Corp", "Canada"),
        ("A-H.V", "Armor Minerals Inc.", "Canada"), ("DFN.TO", "Dividend 15 Split Corp.", "Canada", "Other", "Other"), ("GFI.CN", "Gravitas", "Canada"),
        ("XYZ.V", "Ohne Land", None), ("LULU.TO", "Lululemon CDR (CAD Hedged)", None), ("US.V", "Fremd", None, None, None, "US0000000001"), ("U-UN.TO", "Sprott Physical Uranium Trust", "Canada", "Uranium", "Energy"),
        ("NEU.AX", "Neu", None, None, None, "AU0000000001"))
    assert sorted(info) == ["A-H.V", "ACO-X.TO", "BWP.AX", "CHE-UN.TO", "NEU.AX", "PNR.AX", "RCT.AX", "XYZ.V"]
    assert notes[0].startswith("5 Fonds") and "5 andere" in notes[0] and info["CHE-UN.TO"]["land"] == "CA"


def test_dieselbe_firma_an_zwei_boersen():
    info, _ = pick(("ABC.V", "Alpha Gold Corp.", "Canada"), ("ABC.TO", "Alpha Gold Corporation", "Canada"), ("TECK-A.TO", "Teck Resources Limited Class A", "Canada"),
                   ("TECK-B.TO", "Teck Resources Limited Class B", "Canada"), ("ABC.AX", "Alpha Gold Ltd", "Australia"), ("CSX.V", "Clean Seed Capital", "Canada"), ("CSX-H.V", "Clean Seed", "Canada"),
                   ("NA.TO", "National Bank of Canada", "Canada"), ("NA.V", "LaSalle Exploration Corp.", "Canada"))
    firm = {s: v["firma"] for s, v in info.items()}
    assert firm["ABC.V"] == firm["ABC.TO"] != firm["ABC.AX"] and firm["TECK-A.TO"] == firm["TECK-B.TO"] and firm["CSX.V"] == firm["CSX-H.V"]
    assert firm["NA.TO"] != firm["NA.V"]


def answer(days, close, splits=()):
    at = [int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()) for d in days]
    return {"meta": {"currency": "AUD", "gmtoffset": 36000}, "timestamp": at, "indicators": {"quote": [{"high": close, "low": close, "close": close, "volume": [100] * len(at)}],
            "adjclose": [{"adjclose": close}]}, "events": {"splits": {str(k): {"date": k, "numerator": n, "denominator": d} for k, n, d in splits}}}


def test_splits_stehen_am_ersten_tag_ab_dem_sie_gelten():
    days = ["2020-01-02", "2020-01-03", "2020-01-07", "2020-01-08"]
    at = int(datetime(2020, 1, 6, tzinfo=timezone.utc).timestamp())  # an dem Tag wurde nicht gehandelt
    rows, currency = kurse.with_splits(answer(days, [1.0, 1.0, 1.1, 1.2], [(at, 1, 10), (at + 86400 * 30, 5, 1)]))
    assert currency == "AUD" and [r[-1] for r in rows] == [1.0, 1.0, 0.1, 1.0]
    d = pd.DataFrame(rows, columns=kurse.HEAD)
    assert ue.stood(d["close"].to_numpy(), d["split"].to_numpy()) == pytest.approx([0.1, 0.1, 1.1, 1.2])


def test_laden_und_einlesen_passen_zusammen(tmp_path, monkeypatch):
    base = tmp_path / "uebersee"
    base.mkdir()
    (base / "aktien.json").write_text(json.dumps({s: {"land": l, "firma": i, "weg": s == "B.TO"} for i, (s, l) in enumerate({"A.AX": "AU", "B.TO": "CA"}.items())}))
    days = [d.date().isoformat() for d in pd.bdate_range("2005-01-03", periods=700)]
    monkeypatch.setattr(kurse.ke, "PAUSE", 0)
    at = int(datetime(2006, 1, 2, tzinfo=timezone.utc).timestamp())
    monkeypatch.setattr(kurse.ke, "ask", lambda s: answer(days, [0.62 if "EUR" in s else 6.0] * 700, [(at, 1, 10)] if s == "A.AX" else ()) | (
        {"meta": {"currency": "CAD"}} if s == "B.TO" else {}))
    full = kurse.ke.ask
    def ask(s):
        res = full(s)
        if s == "B.TO":  # letzter Handel nach 400 Tagen, danach nur noch gleiche Kurse ohne Umsatz
            res["indicators"]["quote"][0]["volume"] = [100] * 400 + [0] * 300
        return res
    monkeypatch.setattr(kurse.ke, "ask", ask)
    kurse.main(tmp_path, "laden")
    x, land, months, over, euro, notes = ue.load(tmp_path)
    i = months.get_loc(pd.Period("2005-10"))
    assert land.tolist() == ["AU", "CA"] and x["price"][i] == pytest.approx([0.6, 6.0]) and euro["AUD"] == pytest.approx(1 / 0.62)
    assert not over[i].any() and over[-1].tolist() == [False, True]
    assert np.isfinite(x["adj"][months.get_loc(pd.Period("2007-06")), 1])
    assert over[:, 1].argmax() == months.get_loc(pd.Period("2006-07"))  # gehandelt bis 14. Juli, danach nicht mehr verkäuflich
    assert "100,0 %" in notes[2]
