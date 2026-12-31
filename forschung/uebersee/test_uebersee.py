import json

import numpy as np
import pandas as pd
import pytest

import uebersee as ue

MONTHS = pd.period_range("2004-01", "2026-11", freq="M")
FREE = pd.Series(0.001, pd.date_range("2004-01-31", "2026-12-31", freq="ME"))


def go(r, buy=None, keep=None, can=None, sell=None, cost=0.0, first=None, free=0.0, **more):
    r = np.array(r, float)
    yes = np.ones(r.shape, bool)
    fill = lambda v: yes if v is None else np.array(v, bool)
    return ue.trade(np.zeros(r.shape) if first is None else np.broadcast_to(first, r.shape), fill(buy), fill(keep), fill(can), fill(sell), r, np.full(r.shape, cost),
                    np.zeros(r.shape[1]), np.full(len(r), free), **more)


def test_kursschritt_gebuehr_und_echter_kurs():
    land = np.array(["AU", "AU", "AU", "CA", "CA"])
    price = np.array([0.05, 0.5, 5.0, 0.3, 4.0])
    assert ue.step(price, land) == pytest.approx([0.001, 0.005, 0.01, 0.005, 0.01])
    assert ue.rate(price, land) == pytest.approx([0.0008] * 3 + [0.005, 0.0025])
    # am dritten Tag werden zehn Aktien zu einer: Yahoo zeigt davor das Zehnfache
    assert ue.stood(np.array([1.0, 1.1, 1.2, 1.3]), np.array([1.0, 1.0, 0.1, 1.0])) == pytest.approx([0.1, 0.11, 1.2, 1.3])


def test_zwoelf_monate_ohne_handel_sind_ein_totalverlust_ausser_nach_einer_uebernahme():
    can = np.ones((16, 3), bool)
    can[3:, 0] = can[3:, 1] = False
    can[:5, 2] = False  # noch nicht an der Börse
    over = np.zeros((16, 3), bool)
    over[3:, 1] = True
    r = ue.write_off(np.zeros((15, 3)), can, over)
    assert np.argwhere(r == -1).tolist() == [[14, 0]]


def test_ausgesetzte_aktien_bleiben_liegen():
    r = [[0.0, 0.0], [0.0, 0.0], [-0.8, 0.0]]
    keep = [[1, 1], [0, 1], [0, 1]]
    free = go(r, keep=keep, buy=[[1, 1], [0, 1], [0, 1]])["rendite"]
    stuck = go(r, keep=keep, buy=[[1, 1], [0, 1], [0, 1]], sell=[[1, 1], [0, 1], [0, 1]], can=[[1, 1], [0, 1], [0, 1]])["rendite"]
    assert free[2] == 0 and stuck[2] == pytest.approx(-0.4)


def test_plaetze_reihenfolge_und_geld():
    r = np.zeros((2, 4))
    out = go(r, first=[1.0, 4.0, 3.0, 2.0], slots=2, buy=[[1] * 4, [1] * 4], keep=[[1] * 4, [1, 0, 1, 1]], free=0.01)
    assert out["aktien"].tolist() == [2, 2] and out["geld"][0] == 0 and out["handel"] == pytest.approx([1.0, 1.0])
    # nur eine von zwei Aktien fällt weg und nichts Neues kommt: Das Geld bleibt liegen und bringt Zins
    out = go(r, buy=[[1, 1, 0, 0], [0] * 4], keep=[[1] * 4, [1, 0, 1, 1]], free=0.01)
    assert out["geld"][1] == pytest.approx(0.5) and out["rendite"][1] == pytest.approx(0.005)
    # dürfen die übrigen noch gekauft werden, füllt das Geld die kleinsten auf
    out = go([[0.0, 0.5, 0.0], [0.0] * 3], keep=[[1] * 3, [0, 1, 1]], buy=[[1] * 3, [0, 1, 1]])
    assert out["geld"][1] == pytest.approx(0) and out["handel"][1] == pytest.approx(4 / 7)
    first = go([[0.0, 0.0], [1.0, 0.0]], first=[2.0, 1.0], slots=1)["rendite"]
    assert first.tolist() == [0.0, 1.0]


def test_aufstocken_faengt_bei_der_kleinsten_an():
    extra = ue.top_up(np.array([0.05, 0.2, 0.3, 0.1]), 0.25, 0.25, np.array([True, True, True, False]))
    assert extra == pytest.approx([0.2, 0.05, 0, 0])
    assert ue.top_up(np.array([0.05, 0.2]), 0.1, 0.25, np.ones(2, bool)) == pytest.approx([0.1, 0])


def test_mindestgebuehr_und_zu_grosse_orders():
    r = np.zeros((1, 4))
    rates = np.full(r.shape, 0.001)
    big = go(r, cost=0.01, least=(np.full(4, 5 / 1e6), rates))["rendite"][0]
    small = go(r, cost=0.01, least=(np.full(4, 5 / 1000), rates), turnover=np.full(r.shape, 1e5))
    assert big == pytest.approx(-0.01)  # 250.000 je Order, die Mindestgebühr spielt keine Rolle
    assert small["rendite"][0] == pytest.approx(-0.01 - 4 * (0.005 - 0.00025))  # vier Orders zu 250, je 5 statt 0,25
    assert small["grenze"] == pytest.approx([4e4] * 4)  # ein Viertel davon sind 10 % vom Tagesumsatz


def test_auswahl_nimmt_zufall_wenn_nichts_klar_besser_ist():
    draws = [{"alpha": a / 100} for a in range(100)]
    assert ue.pick(draws, {"staerkste": {"alpha": 0.90}, "umsatz": {"alpha": 0.1}})[0] == "zufall"
    assert ue.pick(draws, {"staerkste": {"alpha": 0.955}, "umsatz": {"alpha": 0.97}}) == ("umsatz", {"staerkste": 96, "umsatz": 97})
    assert ue.middle(draws)["alpha"] == 0.49


def world(edge, n=400, seed=1):
    rng = np.random.default_rng(seed)
    t = len(MONTHS)
    r = rng.normal(0, 0.09, (t, n)) + rng.normal(0.005, 0.04, (t, 1))
    for i in range(13, t):
        r[i] += edge * (np.argsort(np.argsort(r[i - 12:i - 1].sum(axis=0))) / n - 0.5)
    p = np.cumprod(1 + np.clip(r, -0.6, 2), axis=0)
    full = lambda v: np.full_like(p, v)
    x = {"adj": p, "turnover": full(3e5), "share": full(1.0), "spread": full(0.004), "exec": p, "late": np.vstack([p[1:], p[-1:]]), "alive": full(1.0), "alive_late": full(1.0), "price": full(3.0)}
    return x, np.array(["AU", "CA"] * (n // 2)), MONTHS, np.zeros(p.shape, bool), {"AUD": 0.6, "CAD": 0.62}


def test_erfundener_vorsprung_wird_gefunden_ohne_ihn_bleiben_die_kosten():
    good, none = (ue.overseas(*world(e), FREE).run(d) for e in (0.03, 0.0) for d in [ue.orders(400)[0]])
    assert good["alpha"] > 0.03 and good["t"] > 3 and good["aktien"] <= 100 and good["von"] == "2006-01"
    assert none["alpha"] < 0 and abs(none["vor_kosten"]) < 0.04


def test_kleines_depot_leidet_unter_der_mindestgebuehr():
    f = ue.overseas(*world(0.03), FREE)
    a = [f.run("umsatz", depot=d)["alpha"] for d in (5e3, 5e4, 1e6)]
    assert a[0] < a[1] < a[2] and a[2] == pytest.approx(f.run("umsatz")["alpha"], abs=1e-4)


def test_ohne_begrenzung_wie_in_europa():
    """Dieselbe Regel wie im europäischen Programm, bis auf das Geld, das hier Zins bringt."""
    x, land, *_ = world(0.03)
    p = ue.nw.Panel(x, land, MONTHS)
    mine = ue.Field(p, FREE, np.zeros(p.can.shape, bool), np.full(p.can.shape, 0.01)).run(slots=None)
    old = p.run("klein", FREE)
    assert mine["alpha"] == pytest.approx(old["alpha"], abs=0.004) and mine["vergleich"] == pytest.approx(old["vergleich"], abs=0.002)


def test_mindestkurs_faellt_wenn_zu_wenige_uebrig_sind():
    x, land, *_ = world(0.0)
    assert ue.enough(ue.nw.Panel(x, land, MONTHS))[0] == 0.5
    x["price"][:, :200] = 0.3
    assert ue.enough(ue.nw.Panel(x, land, MONTHS)) == (0.2, {0.5: 200.0, 0.2: 400.0})


def test_urteil_und_lohnende_groesse():
    v = lambda alpha=0.03, t=2.5, halves=(0.02, 0.03): {"alpha": alpha, "t": t, "haelften": list(halves), "ab_2019": (0.02, 1.0)}
    lands, draws = {"Australien": v(), "Kanada": v()}, [v()] * 97 + [v(-0.01)] * 3
    assert ue.verdict(v(), lands, v(), draws) == "reif für einen Versuch"
    assert ue.verdict(v(), lands, v(), [v(t=1.9)] * 100) == ue.verdict(v(), lands, v(), draws[50:]) == ue.verdict(v(), lands | {"Kanada": None}, v(), draws) == "nein"
    assert ue.verdict(v(), lands, v(-0.01), [v(t=4.0)] * 100) == "auffällig"
    assert ue.worthwhile({1e4: 0.02, 5e4: 0.005, 1e5: 0.01, 1e6: 0.03}) == 1e5 and ue.worthwhile({1e4: 0.0}) is None
    assert ue.euros(25000.0) == "25.000 Euro"


def test_ergebnis_laesst_sich_schreiben(tmp_path, monkeypatch):
    *data, = world(0.03)
    monkeypatch.setattr(ue, "PICK", "zufall")
    monkeypatch.setattr(ue, "DRAWS", 3)
    monkeypatch.setattr(ue, "load", lambda folder: (*data, ["erfunden"]))
    monkeypatch.setattr(ue.nw, "riskless", lambda folder: FREE)
    monkeypatch.setattr(ue.nw, "french_file", lambda *a: tmp_path)
    monkeypatch.setattr(ue.nw, "text_of", lambda *a: "")
    monkeypatch.setattr(ue.nw, "french_excess", lambda *a: 0.02)
    text, raw = ue.stage_two(tmp_path)
    assert "Urteil: " in text and "Lohnend ab" in text and raw["abschlag"] > 0 and json.dumps(raw)
    monkeypatch.setattr(ue, "europe", lambda folder: (ue.Field(ue.nw.Panel(*data[:3]), FREE, data[3], np.full(data[3].shape, 0.01)), []))
    text, raw = ue.stage_one(tmp_path)
    assert "Auswahl: " in text and json.dumps(raw)
