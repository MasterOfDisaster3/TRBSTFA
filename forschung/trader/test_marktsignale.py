"""Selbsttests mit künstlichen Reihen: tun die Signale, was im Prüfplan steht, und wird nichts zu früh gehandelt?"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import marktsignale as ms  # noqa: E402

TAGE = pd.bdate_range("1980-01-01", "2024-12-31")


def index(schluss, tief=None, volumen=None):
    c = pd.Series(np.asarray(schluss, float), TAGE[:len(schluss)])
    return {"index": pd.DataFrame({"close": c, "low": c if tief is None else tief, "volume": 1.0 if volumen is None else volumen})}


def welt(seed=0):
    rng = np.random.default_rng(seed)
    r = pd.Series(rng.normal(0.0003, 0.01, len(TAGE)), TAGE)
    k = 100 * (1 + r).cumprod()
    monate = pd.period_range("1881-01", "2024-12", freq="M")
    zins = lambda s: pd.Series(4 + np.cumsum(rng.normal(0, 0.03, len(TAGE))), TAGE) + s  # noqa: E731
    return {"tage": TAGE, "markt": r, "index": pd.DataFrame({"close": k, "low": k * 0.995, "volume": rng.uniform(1, 2, len(TAGE))}),
            "lang": zins(0.5), "kurz": zins(0), "leitzins": pd.Series(np.cumsum(rng.choice([-0.25, 0, 0.25], len(TAGE[::30]))), TAGE[::30]),
            "sahm": pd.Series(rng.uniform(0, 0.7, 540), pd.date_range("1980-01-01", periods=540, freq="MS")), "kgv": pd.Series(rng.uniform(5, 30, len(monate)), monate)}


def test_gehandelt_wird_erst_am_naechsten_schluss():
    a = pd.Series([1, 1, 0, 0, 0, 1, 1, 1.0], TAGE[:8])
    x, gehalten = ms.ueberrendite(a, pd.Series(0.01, TAGE[:8]), kosten=0.001)
    assert gehalten.iloc[2:].tolist() == [1, 1, 0, 0, 0, 1]      # Entscheidung am dritten Tag, Verkauf am vierten, ab dem fünften draußen
    assert x.iloc[2:].tolist() == pytest.approx([0.01, 0.009, 0, 0, -0.001, 0.01])


def test_zweig_vier_prozent():
    woche = [100, 103, 98.9, 97, 94, 97.7, 97.8, 110, 105.5]     # raus bei 98,9 (vom Hoch 103), rein bei 97,8 (vom Tief 94), raus bei 105,5
    s = ms.zweig(index(np.repeat(woche + [105.5], 5)))
    # die erste Woche beginnt an einem Dienstag, deshalb zählt der letzte Tag jeder Kalenderwoche
    wechsel = s.dropna()[s.dropna().diff() != 0]
    assert wechsel.tolist() == [1, 0, 1, 0]


def test_coppock_faellt_unter_null_und_dreht_dort():
    x = np.concatenate([np.linspace(100, 200, 700), np.linspace(200, 90, 500), np.linspace(90, 220, 900)])
    s = ms.coppock(index(x)).dropna()
    w = s[s.diff().fillna(0) != 0]
    assert w.tolist() == [0, 1]
    assert TAGE[700] < w.index[0] < TAGE[1100] and TAGE[1200] < w.index[1] < TAGE[1500]


def test_oneil_fuenf_verteilungstage_und_bestaetigung():
    r, v = [0.001] * 10, [1.0] * 10
    for _ in range(5):                                             # fünf Tage mit Verlust und mehr Volumen
        r += [-0.003, 0.001]
        v += [2.0, 1.0]
    raus = 10 + 8                                                  # der fünfte Verteilungstag
    r += [-0.02, 0.005, 0.001, 0.001, 0.02, 0.001]                 # neues Tief, Tag 1, 2, 3, am vierten Tag 2 % mit mehr Volumen
    v += [1.0, 1.0, 1.0, 1.0, 3.0, 1.0]
    s = ms.oneil(index(100 * np.cumprod(1 + np.array(r)), volumen=np.array(v)))
    assert s.iloc[raus - 1] == 1 and s.iloc[raus] == 0 and s.iloc[-3] == 0 and s.iloc[-2] == 1
    v[-2] = 0.5                                                    # ohne mehr Volumen keine Bestätigung
    assert ms.oneil(index(100 * np.cumprod(1 + np.array(r)), volumen=np.array(v))).iloc[-1] == 0


def test_notenbank_und_drei_schritte():
    z = pd.Series([5, 5.25, 5.5, 5.75, 5.5, 5.75], TAGE[[0, 100, 200, 300, 400, 500]])
    d = {"tage": TAGE[:600], "leitzins": z}
    drei, erste = ms.drei_schritte(d), ms.notenbank(d)
    assert (drei.iloc[[299, 300, 399, 400, 500]] == [1, 0, 0, 1, 1]).all()
    assert (erste.iloc[[100, 399, 400, 499, 500]] == [0, 0, 1, 1, 0]).all()


def test_zinskurve_zaehlt_ab_dem_dritten_monat():
    lang = pd.Series(5.0, TAGE)
    kurz = lang - 1
    kurz.loc["1990-01":"1990-05"] = 6.0
    s = ms.zinskurve({"lang": lang, "kurz": kurz, "tage": TAGE})
    ende = lambda m: s.loc[m].iloc[-1]  # noqa: E731
    assert ende("1990-02") == 1 and ende("1990-03") == pytest.approx(11 / 12) and ende("1990-05") == pytest.approx(9 / 12)
    assert ende("1991-02") == pytest.approx(9 / 12) and ende("1991-05") == 1


def test_diskontsatz_wird_zur_anleiherendite():
    assert ms.anleiherendite(pd.Series([5.0])).iloc[0] == pytest.approx(5.134, abs=0.001)


def test_shiller_und_sahm_kennen_nur_die_vergangenheit():
    monate = pd.period_range("1881-01", "2024-12", freq="M")
    k = pd.Series(np.where(monate >= pd.Period("2000-03"), 40.0, 15.0), monate)
    s = ms.shiller({"kgv": k, "tage": TAGE})
    assert s.loc["2000-03"].iloc[-1] == 1 and s.loc["2000-04"].iloc[-1] == 0
    a = pd.Series(0.0, pd.date_range("2019-01-01", periods=24, freq="MS"))
    a.loc["2020-04-01"] = 4.0
    s = ms.sahm({"sahm": a, "tage": TAGE})
    assert s.loc["2020-05-08"] == 1 and s.loc["2020-05-11"] == 0 and s.loc["2020-06-10"] == 1


def test_schwankung_senkt_den_anteil_nach_unruhe():
    rng = np.random.default_rng(1)
    r = pd.Series(rng.normal(0.0003, 0.008, len(TAGE)), TAGE)
    r.loc["2010-05"] *= 5
    s = ms.schwankung({"markt": r})
    assert s.loc["2010-06-15"] < 0.2 < 0.4 < s.loc["2010-07-15"] and s.max() <= 1


@pytest.mark.parametrize("name", list(ms.REGELN))
def test_kein_blick_nach_vorn(name):
    """Wer die Zukunft abschneidet, darf die Vergangenheit nicht ändern."""
    d = welt()
    bis = pd.Timestamp("2015-06-17")
    kurz = {k: (v[v <= bis] if k == "tage" else v[v.index <= (pd.Period(bis, "M") if k == "kgv" else bis)]) for k, v in d.items()}
    voll, teil = ms.REGELN[name][0](d).loc[:"2015-05-31"].dropna(), ms.REGELN[name][0](kurz).loc[:"2015-05-31"].dropna()
    pd.testing.assert_series_equal(voll, teil, check_freq=False, check_names=False)


def test_zufall_gewinnt_nicht_und_bericht_laeuft():
    urteile = []
    for seed in range(12):
        d = welt(seed)
        markt = pd.DataFrame({"ueber": d["markt"], "geld": 0.0001})
        e, _ = ms.alle_regeln({n: r[0](d) for n, r in ms.REGELN.items()}, markt)
        urteile += [x["urteil"] for x in e.values()]
    assert urteile.count("belegt") <= 1 and urteile.count("Kandidat") <= 8
    text = ms.bericht(e, "Test")
    assert "alle zusammen" in text and "nan" not in text


def test_vorhersage_wird_erkannt():
    d = welt(3)
    kommt = d["markt"].rolling(20).sum().shift(-21)   # der erste Tag, an dem die Entscheidung wirkt, und die 19 danach
    markt = pd.DataFrame({"ueber": d["markt"], "geld": 0.0})
    e, _ = ms.alle_regeln({"zweig": (kommt > 0).astype(float)}, markt, {"zweig": ms.REGELN["zweig"]})
    assert e["zweig"]["urteil"] == "belegt"
