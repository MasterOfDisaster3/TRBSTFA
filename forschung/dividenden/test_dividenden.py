import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import dividenden as d  # noqa: E402

DAYS = pd.bdate_range("2004-01-01", "2026-11-30")


def stocks(n=80, seed=1, lift=0.0, every=1, rise=1.0):
    """Je Aktie eine Dividende von 3 % im Jahr, verteilt auf every Termine. lift: zusätzliche Rendite in den 20 Tagen vor dem Abschlag."""
    rng = np.random.default_rng(seed)
    market, out = rng.normal(0.0003, 0.01, len(DAYS)), {}
    for k in range(n):
        r = market + rng.normal(0, 0.015, len(DAYS))
        paid = np.zeros(len(DAYS))
        first = rng.integers(40, 250 // every)
        for y in range(23 * every):
            e = first + int(y * 260.7 / every) + rng.integers(-3, 4)
            if e < len(DAYS):
                paid[e] = 0.03 / every
                r[max(0, e - 20):e] += lift / 20
        close = 50 * np.exp(np.cumsum(r)) * np.cumprod(1 - paid)
        adj = close * (np.cumprod(1 - paid)[-1] / np.cumprod(1 - paid))
        out[f"A{k}"] = pd.DataFrame({"high": close * 1.001, "low": close * 0.999, "close": close, "adj": adj, "volume": 2e7 / close * rise}, DAYS)
    return out


def area(**more):
    parts = {s: d.column(x)[0] for s, x in stocks(**more).items()}
    return d.assemble(parts, np.full(3, 0.002), {s: "GB" if s == "A0" else "SE" if int(s[1:]) % 2 else "DE" for s in parts})


def test_payout_is_read_from_the_two_price_series():
    x = stocks(1)["A0"]
    paid = d.payouts(x["close"].to_numpy(), x["adj"].to_numpy())
    assert 20 <= (paid > 0).sum() <= 23 and paid.max() == pytest.approx(0.03) and paid[paid > 0].min() == pytest.approx(0.03)


def test_buys_a_month_before_last_years_date_and_sells_the_day_before():
    a = area(n=20)
    b = d.windows(a)
    x = b[b["aktie"] == 3].iloc[5]
    ex = np.flatnonzero(a.paid[:, 3])
    last_year, now = ex[ex < x["von"]][-1], ex[ex > x["von"]][0]
    assert x["termin"] == DAYS.searchsorted(DAYS[last_year] + pd.Timedelta(days=364)) and x["von"] == x["termin"] - 21 and x["bis"] == now - 1
    assert d.windows(a, collect=True)["bis"].iloc[0] == b["bis"].iloc[0] + 1
    assert b["von"].is_monotonic_increasing


def test_sells_at_the_latest_ten_days_after_the_expected_date():
    a = area(n=20)
    a.paid = a.paid.copy()
    a.paid[2600:, 3] = 0
    b = d.windows(a)
    x = b[b["aktie"] == 3].iloc[-1]
    assert x["bis"] == x["termin"] + 10


def test_no_buy_right_after_a_payout():
    a = area(n=20)
    b = d.windows(a)
    x = b[b["aktie"] == 3].iloc[5]
    a.paid = a.paid.copy()
    a.paid[int(x["von"]) - 5, 3] = 0.01
    assert x["von"] not in d.windows(a).query("aktie == 3")["von"].to_numpy()


def test_decisions_use_only_the_past():
    x, cut = stocks(12), 3000
    whole, short = (d.assemble({s: d.column(v.iloc[:n])[0] for s, v in x.items()}, np.full(3, 0.002)) for n in (len(DAYS), cut))
    a, b = d.windows(whole), d.windows(short)
    done = lambda w: w[(w["bis"] < cut - 30)][["aktie", "von", "bis", "klasse"]].reset_index(drop=True)
    assert len(done(b)) > 50 and done(a).equals(done(b))


def test_payer_means_a_payout_within_a_year():
    a = area(n=20)
    ex = np.flatnonzero(a.paid[:, 3])[0]
    assert not a.payer[ex - 1, 3] and a.payer[ex, 3] and a.payer[ex + 255, 3]


def test_without_an_advantage_only_the_fees_remain():
    a = area(n=150)
    v = d.measure(a, d.windows(a))
    assert abs(v["t_vor"]) < 2.5 and v["laufend"] > 9
    assert v["alpha"] - v["vor_kosten"] == pytest.approx(-12 * 0.004, abs=0.012)  # rund zwölf Runden im Jahr
    assert d.verdict(v) == "nein"


def test_finds_a_planted_advantage_and_shows_where_it_sits():
    a = area(n=150, lift=0.015)
    b = d.windows(a)
    v = d.measure(a, b)
    assert v["je_trade"] == pytest.approx(0.015 - 0.004 - 0.001, abs=0.003) and d.verdict(v) == "belegt"
    way = d.course(a, b)
    assert max(way, key=way.get) == "-21 bis +0" and way["-21 bis +0"] > 0.009 and abs(way["-63 bis -42"]) < 0.005


def test_stamp_tax_counts_on_the_buy_only():
    a = area(n=20)
    b = d.windows(a)
    buy, sell = d.fees(a, b)
    assert set(buy[b["aktie"] == 0].round(6)) == {0.007} and set(sell) == {0.002} and set(buy[b["aktie"] > 0]) == {0.002}


def test_french_tax_starts_later_and_spares_middle_sized_firms():
    days = pd.DatetimeIndex(["2012-07-31", "2012-08-01", "2018-01-02", "2025-04-01"])
    size = np.array([[d.LARGE, d.MIDDLE, d.MIDDLE]] * 4)
    got = d.stamps(days, size, ["FR", "FR", "IE"]).round(6)
    assert got[:, 0].tolist() == pytest.approx([0, 0.002, 0.003, 0.004]) and not got[:, 1].any() and got[:, 2] == pytest.approx(0.01)


def test_tiny_payout_ends_a_trade_but_does_not_start_one():
    a = area(n=20)
    x = d.windows(a).query("aktie == 3").iloc[5]
    a.paid = a.paid.copy()
    a.paid[int(x["von"]) + 8, 3] = 0.001
    b = d.windows(a).query("aktie == 3")
    assert b[b["von"] == x["von"]]["bis"].iloc[0] == x["von"] + 7
    year_later = d.expected(a.m, int(x["von"]) + 8)
    assert year_later not in b["termin"].to_numpy()


def test_new_years_must_hold_on_their_own():
    v = {"alpha": 0.05, "t": 4.0, "haelften": [0.06, 0.04], "t_haelften": [3.5, 1.7]}
    assert d.verdict(v) == "belegt"
    assert d.verdict(v | {"t_haelften": [3.5, 1.2]}) == "reif für einen Versuch"
    assert d.verdict(v | {"haelften": [0.06, -0.01]}) == "nein" and d.verdict(v | {"t": 1.9}) == "nein" and d.verdict(None) == "nein"


def test_all_four_areas_from_files(tmp_path, capsys):
    def write(folder, name, x):
        folder.mkdir(parents=True, exist_ok=True)
        x = x.assign(date=x.index.strftime("%Y-%m-%d"), open=x["close"])[["date", "open", "high", "low", "close", "adj", "volume"]]
        with gzip.open(folder / f"{name}.csv.gz", "wt") as fh:
            x.to_csv(fh, index=False)
    flat = pd.DataFrame({k: 1.0 for k in ("high", "low", "close", "adj", "volume")}, DAYS)
    big, middle = stocks(45, 3), stocks(45, 4, rise=0.15)
    for s, x in big.items():
        paid = d.payouts(x["close"].to_numpy(), x["adj"].to_numpy()) / 100  # so liefert es Yahoo für London
        pence = x.assign(**{k: x[k] * 100 for k in ("high", "low", "close")})
        write(tmp_path / "europa" / "kurse", f"{s}.L", pence.assign(adj=pence["close"] * np.append(np.cumprod((1 - paid[1:])[::-1])[::-1], 1.0)))
        write(tmp_path / "kurse", s, x)
        write(tmp_path / "kurse-neu", s, x)
    for s, x in middle.items():
        write(tmp_path / "europa" / "kurse", f"{s}.DE", x)
    write(tmp_path / "europa" / "kurse", "EURGBP=X", flat)
    write(tmp_path / "kurse", "SPY", flat)
    info = {f"{s}.L": {"land": "GB", "waehrung": "GBp"} for s in big} | {f"{s}.DE": {"land": "DE", "waehrung": "EUR"} for s in middle}
    (tmp_path / "europa" / "aktien-mit-kursen.json").write_text(json.dumps(info))
    (tmp_path / "mitglieder.json").write_text(json.dumps([["2003-01-01", list(big)[:40]]]))
    found, _ = d.areas(tmp_path)
    buys = {k: d.windows(a) for k, a in found.items()}
    assert (buys["Europa, große"]["klasse"] == 2).all() and (buys["Europa, mittlere"]["klasse"] == 1).all()
    assert buys["USA, S&P 500"]["aktie"].nunique() == 40 and buys["USA, andere Firmen"]["aktie"].nunique() == 45
    d.main(tmp_path, "abdeckung")
    assert "Alpha" not in capsys.readouterr().out
    for where, name, other in (("usa", "USA, S&P 500", "Europa"), ("europa", "Europa, große", "USA")):
        d.main(tmp_path, where)
        text = (tmp_path / f"dividenden-{where}.md").read_text()
        assert text.count(f"| {name}") == (8 if where == "europa" else 7) and other not in text
        assert json.loads((tmp_path / f"dividenden-{where}.json").read_text())
