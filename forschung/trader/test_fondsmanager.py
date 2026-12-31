"""Selbsttests mit künstlichen Kursen: kauft die Rechnung erst nach dem Preis, und findet sie einen eingebauten Vorsprung?"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fondsmanager as fm  # noqa: E402

TAGE = pd.bdate_range("1995-01-02", "2020-11-30")
LISTE = [{"gebiet": "USA", "jahr": j, "manager": str(j), "fonds": [f"F{j}"]} for j in range(1998, 2016)]
ZINS = pd.Series(0.0, TAGE)


def markt(extra=lambda jahr: 0.0, seed=1):
    rng = np.random.default_rng(seed)
    m = rng.normal(0.0004, 0.01, len(TAGE))
    d = {"VFINX": m, "SPY": m}
    for x in LISTE:
        d[x["fonds"][0]] = m + rng.normal(0, 0.003, len(TAGE)) + extra(x["jahr"])
    return pd.DataFrame({k: np.cumprod(1 + v) for k, v in d.items()}, TAGE)


def test_kauf_erst_ende_januar():
    """Ein Vorsprung nur bis zum Preis darf nichts bringen, einer nur danach muss voll zählen."""
    bis = lambda j: np.where(TAGE <= fm.januarende(TAGE, j + 1), 0.001, 0.0)  # noqa: E731
    r, zeilen = fm.folgen(markt(bis), LISTE, "USA", 36)
    e = fm.messen(r, markt()["VFINX"].pct_change(), ZINS)
    assert abs(e["alpha"]) < 0.02 and np.mean([z["vorher"] for z in zeilen]) > 0.15
    assert r.index[0] == TAGE[TAGE > fm.januarende(TAGE, 1999)][0]
    ab = lambda j: np.where(TAGE > fm.januarende(TAGE, j + 1), 0.0002, 0.0)  # noqa: E731
    e = fm.messen(fm.folgen(markt(ab), LISTE, "USA", 36)[0], markt()["VFINX"].pct_change(), ZINS)
    assert e["alpha"] == pytest.approx(0.05, abs=0.015) and e["urteil"] == "belegt"


def test_haltedauer_und_gleiche_teile():
    c = markt()
    r, _ = fm.folgen(c, LISTE[:1], "USA", 12)
    assert r.index[-1] <= fm.januarende(TAGE, 1999) + pd.DateOffset(months=12)
    assert (1 + r).prod() == pytest.approx(c["F1998"][r.index[-1]] / c["F1998"][fm.januarende(TAGE, 1999)])
    zwei = [LISTE[0] | {"fonds": ["F1998", "F1999"]}]
    von, ende = fm.januarende(TAGE, 1999), r.index[-1]
    soll = np.mean([c[f][ende] / c[f][von] for f in ("F1998", "F1999")])
    assert (1 + fm.folgen(c, zwei, "USA", 12)[0]).prod() == pytest.approx(soll)


def test_fonds_endet_oder_fehlt():
    """Ein geschlossener Fonds läuft als Vergleichsfonds weiter, einer ohne Kurse am Kauftag zählt nicht mit."""
    c = markt()
    ende = pd.Timestamp("2000-06-30")
    c.loc[c.index > ende, "F1998"] = np.nan
    r, _ = fm.folgen(c, LISTE[:1], "USA", 36)
    pd.testing.assert_series_equal(r[r.index > ende], c["VFINX"].pct_change()[r.index][r.index > ende], check_names=False)
    c["F1999"] = np.nan
    r, zeilen = fm.folgen(c, LISTE[1:2] + LISTE[2:3], "USA", 12)
    assert "nachher" not in zeilen[0] and r.index[0].year == 2001


def test_zufall_wird_nicht_belegt_und_bericht_laeuft():
    urteile = []
    for s in range(20):
        c = markt(seed=s)
        urteile.append(fm.messen(fm.folgen(c, LISTE, "USA", 36)[0], c["VFINX"].pct_change(), ZINS)["urteil"])
    assert urteile.count("belegt") == 0 and urteile.count("Kandidat") <= 3
    c = markt()
    c["VGTSX"] = c["VFINX"]
    text = fm.bericht_preise(c, ZINS, LISTE + [LISTE[0] | {"gebiet": "Ausland"}])
    assert "zur Ansicht" in text and "nan" not in text
    liste = [{"gruppe": "A", "kuerzel": "F1998", "name": "x", "strategie": "y"}, {"gruppe": "A", "kuerzel": "FEHLT", "name": "x", "strategie": "y"}]
    text = fm.bericht_fonds(c, ZINS, liste)
    assert "Ohne brauchbare Kurse: FEHLT" in text and "von 1 schlugen" in text


def test_luecke_im_fonds():
    """Fehlen dem Fonds zehn Tage, darf der S&P 500 in der Lücke nicht verloren gehen."""
    c = markt()
    r = c["VFINX"].drop(c.index[500:510]).pct_change().iloc[1:]
    e = fm.messen(r, c["VFINX"].pct_change(), ZINS)
    assert abs(e["alpha"]) < 1e-9 and e["rendite"] == pytest.approx(e["markt"])


def test_tage_ohne_jahrgang_zaehlen_nicht():
    """Zwischen zwei Jahrgängen ist das Depot leer. Der Anstieg des Marktes in dieser Zeit darf nicht als verpasst gelten."""
    c = markt()
    c["F1998"] = c["F2003"] = c["VFINX"]
    r, _ = fm.folgen(c, [LISTE[0], LISTE[5]], "USA", 12)
    e = fm.messen(r, c["VFINX"].pct_change(), ZINS, depot=True)
    assert abs(e["alpha"]) < 1e-9 and e["beta"] == pytest.approx(1) and e["rendite"] == pytest.approx(e["markt"])


def test_bereinigen_aendert_nur_den_fehlertag():
    c = markt()
    richtig, tag = c["F1998"].copy(), pd.Timestamp("2001-12-21")
    c.loc[tag:, "F1998"] *= 0.9                                    # eine Ausschüttung von 10 % wurde nicht verrechnet
    r = fm.bereinigt(c, {"USA": {"F1998": ["2001-12-21"]}}).pct_change()
    assert r["F1998"][tag] == pytest.approx(r["VFINX"][tag])
    rest = r.index[1:].difference([tag])
    np.testing.assert_allclose(r["F1998"][rest], richtig.pct_change()[rest], atol=1e-12)
    np.testing.assert_allclose(r["F1999"][rest], c["F1999"].pct_change()[rest], atol=1e-12)


def test_listen():
    for x in fm.lies_liste("fondsmanager.json"):
        assert x["gebiet"] in fm.MARKT and 1987 <= x["jahr"] <= 2017
    k = [f["kuerzel"] for f in fm.lies_liste("fonds2.json")]
    alt = {f["kuerzel"] for f in fm.lies_liste("fonds.json")}
    assert len(set(k)) == len(k) and not alt & set(k)
    fehler = json.loads((fm.HERE / "kursfehler.json").read_text())
    assert set(fehler) == set(fm.MARKT) and {f for x in fehler.values() for f in x} <= set(fm.alle_kuerzel())
