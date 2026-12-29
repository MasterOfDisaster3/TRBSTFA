import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import insider as i  # noqa: E402

DAYS = pd.bdate_range("2016-01-01", "2026-06-30")


def market(n=120, seed=1, euro=4e5, drift=None):
    """Aktien mit gemeinsamem Markt und eigenem Rauschen. drift: Tage mal Aktien, zusätzliche Rendite."""
    rng = np.random.default_rng(seed)
    r = rng.normal(0.0003, 0.01, (len(DAYS), 1)) + rng.normal(0, 0.03, (len(DAYS), n))
    if drift is not None:
        r = r + drift
    names = [f"A{k}.ST" for k in range(n)]
    price = pd.DataFrame(100 * np.exp(np.cumsum(r, axis=0)), DAYS, names)
    return i.build(price, price * 0 + euro * 10, price * 0 + 1.0, pd.Series(10.0, DAYS))


def cases(rows):
    d = pd.DataFrame(rows, columns=["firma", "kuerzel", "tag"])
    return d.assign(tag=pd.to_datetime(d["tag"]), markt="haupt")


def many(n=120, per=12, seed=2):
    rng = np.random.default_rng(seed)
    return cases([(k, f"A{k}.ST", t) for k in range(n) for t in rng.choice(DAYS[200:-10], per, replace=False)])


def test_buys_on_the_first_trading_day_after_publication():
    m = market(20)
    friday = cases([(1, "A1.ST", "2020-03-06")])
    monday, _ = i.entries(m, friday)
    assert m.days[monday["von"][0]] == pd.Timestamp("2020-03-09") and monday["bis"][0] - monday["von"][0] == i.HOLD
    assert m.days[i.entries(m, friday, later=5)[0]["von"][0]] == pd.Timestamp("2020-03-16")


def test_one_position_per_firm_and_missing_firms_count_once():
    m = market(20)
    buys, lost = i.entries(m, cases([(1, "A1.ST", "2020-03-06"), (1, "A2.ST", "2020-04-06"), (1, "A1.ST", "2020-11-02"),
                                     (2, np.nan, "2020-03-06"), (2, np.nan, "2020-05-06"), (2, np.nan, "2021-03-06"), (3, "A3.ST", "2016-02-01")]))
    assert len(buys) == 2 and lost == {"ohne Kurse": 2, "nicht handelbar": 1}
    assert i.lacking(m, cases([(2, np.nan, "2020-03-06"), (1, "A1.ST", "2020-03-06")])) == 0.5


def test_at_most_twenty_at_once():
    m = market(60)
    buys, _ = i.entries(m, cases([(k, f"A{k}.ST", "2020-03-06") for k in range(60)]), most=20)
    assert len(buys) == 20


def test_size_class_knows_only_the_past():
    m = market(20)
    assert (m.size[:100] == -1).all() and (m.size[130:] == 0).all()
    rich = pd.DataFrame(100.0, DAYS, ["A", "B"])
    turnover = rich * 0 + 4e6
    turnover.iloc[1000:, 0] = 1e9
    late = i.build(rich, turnover, rich * 0 + 1, pd.Series(10.0, DAYS)).size[:, 0]
    assert late[1000] == 0 and late[1100] == 2


def test_weeks_cover_the_holding_period_without_gaps():
    m = market(20)
    parts = i.segments(m, 500, 626)
    assert parts[0][1] == 500 and parts[-1][2] == 626
    assert all(a[2] == b[1] and b[0] == a[0] + 1 for a, b in zip(parts, parts[1:]))


def test_vanished_stock_is_sold_at_its_last_price():
    m = market(20)
    price = m.price.copy()
    price[1100:, 1] = np.nan
    m = replace(m, price=price)
    buys, _ = i.entries(m, cases([(1, "A1.ST", str(DAYS[1050].date()))]))
    assert buys["bis"][0] == 1099
    assert np.isnan(m.returns(1099, 1105)[1]) and m.returns(1090, 1105)[1] == pytest.approx(m.price[1099, 1] / m.price[1090, 1] - 1)


def test_nothing_there_costs_the_fees():
    m = market()
    buys, _ = i.entries(m, many())
    v = i.judge(m, buys, i.follow(m, buys))
    assert abs(v["t_vor"]) < 2.5
    assert v["alpha"] - v["vor_kosten"] == pytest.approx(-0.04, abs=0.01)  # zwei Orders zu 1 % je halbem Jahr
    assert i.verdict(v, 0.1) == "nein"


def test_finds_a_planted_advantage():
    plain = market()
    buys, _ = i.entries(plain, many())
    drift = np.zeros(plain.price.shape)
    for x in buys.itertuples():
        drift[x.von + 1:x.bis + 1, x.aktie] = 0.30 / 252
    m = market(drift=drift)
    again, _ = i.entries(m, many())
    v = i.judge(m, again, i.follow(m, again))
    assert v["vor_kosten"] == pytest.approx(0.30, abs=0.08) and i.verdict(v, 0.1) == "belegt"
    assert i.path(m, again)["6 Monate"] == pytest.approx(0.15, abs=0.05)


def test_comparison_leaves_out_running_cases_and_can_match_the_past():
    m = market(40)
    c = cases([(k, f"A{k}.ST", "2020-03-06") for k in range(30)])
    buys, _ = i.entries(m, c)
    held = i.follow(m, buys)
    a = int(buys["von"][0])
    first = held[(held["kauf"] == 0) & held["erste"]].iloc[0]
    end = i.segments(m, a, a + 126)[0][2]
    assert first["vergleich"] == pytest.approx(m.returns(a, end)[30:].mean())
    assert i.follow(m, buys, alike=True).empty  # nur zehn übrig, je Drittel weniger als zehn


def test_buffer_and_verdict():
    v = {"alpha": 0.06, "t": 2.5, "haelften": [0.05, 0.07]}
    assert i.buffer(v, 0.1) == pytest.approx(0.27)
    assert i.verdict(v, 0.1) == "reif für einen Versuch" and i.verdict(v, 0.3) == "nein"
    assert i.verdict(v | {"t": 4.0}, 0.1) == "reif für einen Versuch"
    assert i.verdict(v | {"haelften": [np.nan, 0.07]}, 0.1) == "nein" and i.verdict(v | {"haelften": [-0.01, 0.2]}, 0.1) == "nein"


def test_report_runs_through(tmp_path):
    m = market(80)
    c = many(80, 14)
    text, raw = i.report(m, {"drei": c, "gross": c.iloc[::2]}, ["x"])
    assert "drei kaufen, kleine Firmen" in text and raw["großer Kauf, alle Größen"]["urteil"] == "nein"
    assert any("handelbar am" in l for l in i.coverage(m, {"drei": c, "gross": c}))


def test_load_reads_prices_and_cases(tmp_path):
    import gzip
    import json
    folder = tmp_path / "europa" / "kurse"
    folder.mkdir(parents=True)
    m = market(3)
    for k, s in enumerate([*m.symbols, "EURSEK=X"]):
        p = m.price[:, k] if k < 3 else np.full(len(DAYS), 10.0)
        d = pd.DataFrame({"date": DAYS.strftime("%Y-%m-%d"), "open": p, "high": p, "low": p, "close": p, "adj": p, "volume": 1e5})
        with gzip.open(folder / f"{s}.csv.gz", "wt") as fh:
            d.to_csv(fh, index=False)
    (tmp_path / "europa" / "aktien-mit-kursen.json").write_text(json.dumps({s: {"land": "SE", "waehrung": "SEK"} for s in m.symbols}))
    (tmp_path / "insider-se").mkdir()
    (tmp_path / "insider-se" / "faelle.csv").write_text("firma,kuerzel,art,tag,markt,gleichpreis,vorzug,verkauf\n1,A1.ST,drei,2020-03-06,haupt,0,0,0\n2,,gross,2020-03-06,wachstum,1,0,0\n")
    got, notes = i.load(tmp_path)
    c, more = i.cases_of(tmp_path)
    assert got.symbols == m.symbols and got.size[500, 0] == 0 and len(c["drei"]) == 1 and c["gross"].empty
    assert len(i.entries(got, c["drei"])[0]) == 1


def test_small_firms_use_the_share_missing_on_growth_markets():
    m = market(80)
    c = many(80, 14)
    lost = cases([(200 + k, np.nan, f"20{18 + k % 8}-03-05") for k in range(200)]).assign(markt="wachstum")
    c = pd.concat([c.assign(markt=np.where(c["firma"] % 4 == 0, "wachstum", "haupt")), lost], ignore_index=True)
    _, raw = i.report(m, {"drei": c, "gross": c}, [])
    whole, small = raw["drei kaufen, alle Größen"], raw["drei kaufen, kleine Firmen"]
    assert small["fehlend"] > whole["fehlend"] > 0.1
