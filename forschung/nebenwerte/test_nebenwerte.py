import csv
import gzip
import json

import numpy as np
import pandas as pd
import pytest

import nebenwerte as nw

MONTHS = pd.period_range("2004-01", "2026-11", freq="M")


def daily(n=600, seed=0, start="2004-01-01"):
    rng = np.random.default_rng(seed)
    p = 10 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    day = pd.bdate_range(start, periods=n)
    return pd.DataFrame({"high": p * 1.005, "low": p * 0.995, "close": p, "adj": p, "volume": 20000.0}, day)


def test_ausreisser_fallen_weg_und_bleibende_spruenge_werden_ueberbrueckt():
    p = np.full(50, 10.0)
    p[20] = 100.0
    _, ok, n, bridged = nw.clean(p)
    assert n == 1 and not ok[20] and bridged == 0
    q = np.where(np.arange(50) < 30, 10.0, np.where(np.arange(50) < 40, 100.0, 1.0))
    fixed, ok, n, bridged = nw.clean(q)
    assert n == 0 and bridged == 2 and np.allclose(fixed, 1.0) and ok.all()
    half = np.where(np.arange(50) < 30, 10.0, 2.0)  # -80 % an einem Tag kommt vor und bleibt
    assert np.allclose(nw.clean(half)[0], half)


def test_falsch_verrechnete_dividende_zaehlt_nicht_eine_echte_schon():
    close = np.array([100.0, 101, 102, 80, 81, 82])
    adj = close * np.array([0.3, 0.6, 0.6, 0.8, 0.8, 1.0])  # Tag 1: verdoppelt ohne Kursrückgang, Tag 3: echte Sonderdividende, Tag 5: +25 % erfunden
    fixed, wrong = nw.dividends(close, adj)
    r = fixed[1:] / fixed[:-1] - 1
    assert wrong == 2 and r == pytest.approx([0.01, 1 / 101, 80 / 102 * 4 / 3 - 1, 1 / 80, 1 / 81])


def test_zu_frueh_umgerechnete_kapitalerhoehung():
    rng = np.random.default_rng(1)
    real = np.round(np.cumsum(rng.normal(0, 0.4, 60)) + 80, 2)
    day = pd.bdate_range("2025-01-01", periods=60).to_numpy()
    shown = real.copy()
    shown[30:36] *= 0.61803  # ab Tag 30 schon umgerechnet, Stichtag erst Tag 36
    shown[36:] = np.round(real[36:] * 0.61803, 2)
    fixed, n = nw.too_early(day, *[np.float32(shown).astype(float)] * 3, shown)
    r = fixed[1:] / fixed[:-1] - 1
    assert n == 1 and r[29] == 0 and np.abs(r).max() < 0.03 and np.allclose(np.delete(r, 29), np.delete(shown[1:] / shown[:-1] - 1, 29))
    right = np.concatenate((real[:36] * 0.61803, np.round(real[36:] * 0.61803, 2)))  # richtig umgerechnet: alles vor dem Stichtag
    assert nw.too_early(day, *[right] * 4)[1] == 0 and nw.too_early(day, *[real] * 4)[1] == 0
    merged = np.random.default_rng(3).integers(500, 900, (3, 400)) / 1000 * 125  # später zusammengelegt
    assert nw.too_early(np.datetime64("2024-01-01") + np.arange(400), *merged, merged[2])[1] == 0
    assert nw.exact(np.float32([0.1234, 7.045, 45.2, 512.5, 1890.0]).astype(float)).all()


def test_merkmale_kennen_nur_die_vergangenheit():
    d = daily()
    fx = pd.Series(1.0, pd.date_range("2003-01-01", "2026-12-31"))
    a, *_ = nw.features(d, fx, MONTHS)
    changed = d.copy()
    changed.loc["2005-07-01":, ["high", "low", "close", "adj"]] *= 1.3
    b, *_ = nw.features(changed, fx, MONTHS)
    i = MONTHS.get_loc(pd.Period("2005-06"))
    for k in ("adj", "turnover", "share", "spread"):
        assert a[k][i] == b[k][i]
    assert b["exec"][i] == pytest.approx(1.3 * a["exec"][i])
    assert a["exec"][i] == d["adj"]["2005-07-01"] and a["late"][i] == d["adj"]["2005-07-08"]


def test_nicht_gehandelt_heisst_nicht_kaufbar():
    d = daily()
    still = d.loc["2005-06-30", "close"]
    d.loc["2005-07-01":"2005-07-12", ["high", "low", "close", "adj"]] = still
    d.loc["2005-07-01":"2005-07-12", "volume"] = 0
    f, *_ = nw.features(d, pd.Series(1.0, pd.date_range("2003-01-01", "2026-12-31")), MONTHS)
    assert f["alive"][MONTHS.get_loc(pd.Period("2005-06"))] == 0 and f["alive"][MONTHS.get_loc(pd.Period("2005-05"))] == 1


def test_simulation_haelt_ohne_umzuschichten_und_rechnet_kosten():
    r = np.array([[0.1, 0.0], [0.0, 0.2]])
    yes, zero = np.ones((2, 2), bool), np.zeros(2)
    out, traded = nw.simulate(np.ones((2, 2)), yes, yes, yes, r, np.array(0.0), zero)
    assert out[0] == pytest.approx(0.05) and traded == pytest.approx([1.0, 0.0])
    assert (1 + out).prod() == pytest.approx((1.1 + 1.2) / 2)
    cheap, _ = nw.simulate(np.ones((2, 2)), yes, yes, yes, r, np.array(0.01), np.array([0.0, 0.01]))
    assert cheap[0] == pytest.approx((1 - 0.015) * 1.05 - 1)


def test_verkauf_und_grenze_der_anzahl():
    score = np.array([[3.0, 2.0, 1.0], [3.0, 2.0, 1.0]])
    buy, can = np.ones((2, 3), bool), np.ones((2, 3), bool)
    keep = np.array([[True] * 3, [False, True, True]])
    r = np.array([[0.1, 0.1, 0.5], [0.0, 0.0, 0.5]])
    out, traded = nw.simulate(score, buy & (score != 3.0) | np.array([[True] * 3, [False] * 3]) & buy, keep, can, r, np.array(0.0), np.zeros(3), limit=2)
    assert out[0] == pytest.approx(0.1)  # nur die zwei besten
    assert traded[1] == pytest.approx(1.0) and out[1] == pytest.approx(0.25)  # die erste verkauft, die dritte nachgekauft


def world(edge: float, n=240, seed=1):
    """Eine erfundene Welt: Aktien mit Trägheit, wenn edge über null liegt."""
    rng = np.random.default_rng(seed)
    t = len(MONTHS)
    noise = rng.normal(0, 0.09, (t, n)) + rng.normal(0.005, 0.04, (t, 1))
    r = noise.copy()
    for i in range(13, t):
        past = r[i - 12:i - 1].sum(axis=0)
        r[i] += edge * (np.argsort(np.argsort(past)) / n - 0.5)
    p = 10 * np.cumprod(1 + np.clip(r, -0.6, 2), axis=0)
    shifted = np.vstack([p[1:], p[-1:]])  # Ausführung: Kurs am Monatsende plus nichts, hier vereinfacht
    x = {"adj": p, "turnover": np.full_like(p, 3e5), "share": np.ones_like(p), "spread": np.full_like(p, 0.004), "exec": p, "late": shifted,
         "alive": np.ones_like(p)}
    return x, np.array(["DE", "SE", "GB", "FR"] * (n // 4))


FREE = pd.Series(0.001, pd.date_range("2004-01-31", "2026-12-31", freq="ME"))


def test_erfundener_vorsprung_wird_gefunden_und_ohne_ihn_kostet_es_nur():
    x, land = world(0.03)
    p = nw.Panel(x, land, MONTHS)
    v = p.run("klein", FREE)
    assert v["t"] > 4 and v["von"] == "2006-01" and v["bis"] == "2026-11" and 0.5 < v["handel"] < 8
    assert v["grenze"] > 0.01 and p.run("groß", FREE) is None
    cut = p.run("klein", FREE, deduct=0.05)
    assert cut["alpha"] == pytest.approx(v["alpha"] - 0.05, abs=0.002) and p.run("klein", FREE, strict=True)["handel"] > 1.5 * v["handel"]
    x, land = world(0.0)
    w = nw.Panel(x, land, MONTHS).run("klein", FREE)
    assert abs(w["vor_kosten"]) < 0.03 and w["alpha"] < w["vor_kosten"]


def test_urteile():
    good = {"t": 2.5, "haelften": [0.01, 0.02], "alpha": 0.02, "ab_2019": (0.01, 1.0)}
    areas = {k: {"alpha": a} for k, a in zip(nw.GROUPS, (0.1, 0.1, 0.1, -0.1))}
    assert nw.words({"klein": good, "groß": good}, areas, {"alpha": 0.01}) == {"klein": "reif für einen Versuch", "groß": "nein"}
    assert nw.words({"klein": good}, areas, {"alpha": -0.01}) == {"klein": "nein"}
    assert nw.words({"klein": good | {"ab_2019": (-0.01, -1.0)}}, areas, {"alpha": 0.01}) == {"klein": "nein"}
    assert nw.words({"klein": good | {"t": 4}}, areas, {"alpha": 0.01}) == {"klein": "reif für einen Versuch"}


def french_text(value=1.0, first=199011, months=432):
    def block(title, f):
        out = [title, "," + ",".join(["x"] * 25)]
        y, m = divmod(first, 100)
        for i in range(months):
            out.append(f"{y}{m:02d}," + ",".join(f(i, k) for k in range(25)))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        return [*out, ""]
    rng = np.random.default_rng(3)
    noise = rng.normal(0.5, 4, (months, 1)) + rng.normal(0, 1, (months, 25))
    return "\n".join(block("  Average Value Weighted Returns -- Monthly", lambda i, k: f"{noise[i, k] + (value if k % 5 == 4 else 0):.4f}")
                     + block("  Number of Firms in Portfolios", lambda i, k: "100") + block("  Average Market Cap", lambda i, k: str(50 * (k // 5 + 1))))


def test_teil_a_und_teil_b_laufen_durch(tmp_path):
    (tmp_path / "french").mkdir()
    for name in ("Europe_25", "Japan_25", "Asia_Pacific_ex_Japan_25"):
        (tmp_path / "french" / f"{name}_Portfolios_ME_Prior_12_2.csv").write_text(french_text(0.0 if name.startswith("Japan") else 1.0))
    rows = [f"{p.year}{p.month:02d},1,0,0,0.1" for p in pd.period_range("1990-07", "2026-10", freq="M")]
    (tmp_path / "french" / "Europe_3_Factors.csv").write_text("\n".join(["Kopf", ",Mkt-RF,SMB,HML,RF", *rows]))
    text = nw.part_a(tmp_path)
    assert text.count("| belegt |") == 4 and text.count("| nein |") == 2 and "2006 kleinste: 500 Firmen, im Schnitt 50 Mio. Dollar" in text
    (tmp_path / "europa" / "kurse").mkdir(parents=True)
    info = {}
    for i in range(48):
        land, cur = [("DE", "EUR"), ("SE", "SEK"), ("GB", "GBp"), ("FR", "EUR")][i % 4]
        d = daily(5900, seed=i, start="2004-01-02")
        d[["high", "low", "close", "adj"]] *= {"EUR": 1, "SEK": 10, "GBp": 85}[cur]
        info[f"A{i}"] = {"land": land, "waehrung": cur}
        write(tmp_path / "europa" / "kurse" / f"A{i}.csv.gz", d)
    for cur, rate in (("SEK", 10.0), ("GBP", 0.85)):
        d = daily(5900)
        d[["high", "low", "close", "adj"]] = rate
        write(tmp_path / "europa" / "kurse" / f"EUR{cur}=X.csv.gz", d)
    (tmp_path / "europa" / "aktien-mit-kursen.json").write_text(json.dumps(info))
    x, country, months, notes = nw.load(tmp_path)
    assert 1 < np.nanmedian(x["adj"][:, 2]) < 100  # Pence richtig umgerechnet
    assert any("klein: zulässig 2006: 4" in l for l in nw.coverage(nw.Panel(x, country, months)))
    text, raw = nw.part_b(tmp_path)
    assert "zu wenige Aktien" in text and "Eichung" in text and raw["abschlag"] >= 0 and raw["groessen"]["klein"]["aktien"] > 30


def write(path, d):
    with gzip.open(path, "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", *d.columns])
        w.writerows([day.date().isoformat(), *row] for day, row in zip(d.index, d.to_numpy().tolist()))


def test_real_jump_with_heavy_trading_stays():
    price = np.concatenate([np.full(80, 10.0), np.full(80, 50.0)])
    quiet, busy = np.full(160, 1000.0), np.full(160, 1000.0)
    busy[80] = 40000
    assert nw.clean(price, quiet)[3] == 1 and nw.clean(price)[3] == 1
    kept, _, _, bridged = nw.clean(price, busy)
    assert bridged == 0 and kept[80] / kept[79] == 5
    assert nw.clean(price[::-1] / 60, busy)[3] == 0 and nw.clean(np.where(price > 10, 0.2, price), busy)[3] == 1  # nach unten gilt die Ausnahme nicht
    assert nw.clean(price, np.where(np.arange(160) == 80, 500.0, 0.0))[3] == 1  # vorher gar kein Handel


def test_london_dividends_are_a_hundred_times_too_small():
    close = np.full(300, 200.0)
    paid = np.zeros(300)
    paid[[50, 180]] = 0.02
    true = close * np.append(np.cumprod((1 - paid[1:])[::-1])[::-1], 1.0)
    wrong = close * np.append(np.cumprod((1 - paid[1:] / 100)[::-1])[::-1], 1.0)
    assert np.allclose(nw.in_pence(close, wrong), true) and np.allclose(nw.in_pence(close, true), true)
    assert np.allclose(nw.in_pence(close, close), close)


def test_return_after_a_false_fall_is_not_real():
    price = np.concatenate([np.full(80, 10.0), np.full(3, 0.1), np.full(77, 1.5)])
    volume = np.full(160, 1000.0)
    volume[83] = 50000
    fixed, _, _, bridged = nw.clean(price, volume)
    assert bridged == 2 and np.allclose(fixed, fixed[-1])

