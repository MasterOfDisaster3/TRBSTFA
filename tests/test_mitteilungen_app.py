"""Mitteilungen zum Nachlesen in der App: mit Depotwert, auch wenn keiner dabeisteht."""

import json

from trbstfa.mitteilungen import overview


def write(folder, **runner):
    (folder / "runner.json").write_text(json.dumps(runner))
    return overview(folder)


def test_newest_first_with_value(tmp_path):
    out = write(tmp_path, start_capital=10000, notifications=[
        {"time": "2026-12-27T10:00:00+00:00", "title": "Interactive Brokers nicht erreichbar", "body": "Grund", "channels": ["Mac"], "art": "broker"},
        {"time": "2026-12-28T10:00:00+00:00", "title": "Depot 3 % im Minus", "body": "Text", "channels": ["Mac", "ntfy"], "art": "verlust",
         "wert": 9690.0, "rendite_pct": -3.1}],
        equity_curve=[{"time": "2026-12-27T09:55:00+00:00", "equity": 10510}, {"time": "2026-12-27T10:05:00+00:00", "equity": 9000}])
    new, old = out["liste"]
    assert (new["titel"], new["art"], new["wert"], new["rendite_pct"], new["wohin"]) == ("Depot 3 % im Minus", "verlust", 9690.0, -3.1, "am Mac und aufs Handy")
    assert (old["t"], old["wert"], old["rendite_pct"]) == (1798365600, 10510, 5.1)


def test_unknown_value_stays_empty(tmp_path):
    row = write(tmp_path, notifications=[{"time": "2026-12-27T10:00:00+00:00", "title": "Broker", "body": "Text", "channels": ["Mac"]}])["liste"][0]
    assert row["wert"] is None and row["rendite_pct"] is None


def test_without_a_run(tmp_path):
    out = overview(tmp_path)
    assert out["liste"] == [] and "+5, +10, +15 %" in out["regel"] and "−3, −5, −10 %" in out["regel"]
