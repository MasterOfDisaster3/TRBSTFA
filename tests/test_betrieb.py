"""Welcher Bot läuft, und nur einer: Sperre, Fassung, Vertretung, weitere Bots."""

import json
import subprocess
import sys
import textwrap
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import pytest

from trbstfa import betrieb, monitor

NOW = datetime(2026, 12, 29, 15, 0, tzinfo=timezone.utc)
SRC = str(Path(betrieb.__file__).resolve().parents[1])


@pytest.fixture
def home(tmp_path):
    for name in ("state", "data"):
        (tmp_path / name).mkdir()
    return tmp_path


def checked(home, by, minutes):
    (home / "state" / "runner.json").write_text(json.dumps({"checked": {"time": (NOW - timedelta(minutes=minutes)).isoformat(), "by": by}}))


def look(home, **more):
    return betrieb.overview(home / "state", home / "data", NOW, **{"running": [], **more})


@pytest.fixture
def service(home):
    """Ein fremder Prozess, der sich als Dauerbetrieb angemeldet hat."""
    code = textwrap.dedent("""
        import sys, pathlib
        from trbstfa import betrieb
        home = pathlib.Path(sys.argv[1])
        lock = betrieb.begin(home / "data", home / "state")
        print("bereit", flush=True)
        sys.stdin.read()
    """)
    p = subprocess.Popen([sys.executable, "-c", code, str(home)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env={"PYTHONPATH": SRC, "PATH": "/usr/bin:/bin"})
    assert p.stdout.readline().strip() == "bereit"
    yield p
    p.kill()
    p.wait()


def test_running_service_is_shown_until_it_dies(home, service):
    checked(home, "Rechner", 3)
    now = look(home)
    assert now["ort"] in ("Mac", "Rechner") and now["wo"] and now["seit"] and now["bots"] == 0 and now["hinweise"] == []
    service.kill()
    service.wait()
    assert betrieb.service(home / "data") is None


@pytest.mark.parametrize("ohne_kurse, pausen, entscheidet", [
    (2, [30, 30, 300, 300], [True, True, True, False]),        # nach dem Einschalten ist der Bot schneller als das WLAN
    (99, [30] * 4 + [300, 300], [True] * 5 + [False])])        # bleibt es weg, fragt er im üblichen Takt weiter
def test_without_prices_it_tries_again_soon(home, ohne_kurse, pausen, entscheidet):
    slept, decided = [], []

    def cycle(state, symbols, brain, decide, now, *_):
        decided.append(decide)
        if len(decided) > ohne_kurse:
            (home / "state" / "runner.json").write_text(json.dumps({"checked": {"time": now.isoformat(), "by": "Rechner"}}))
        return "handel"

    def sleep(seconds):
        slept.append(round(seconds))
        if len(slept) == len(pausen):
            raise KeyboardInterrupt

    class Noon(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW
    with mock.patch.object(monitor, "cycle", cycle), mock.patch.object(monitor, "datetime", Noon), mock.patch.multiple(monitor, sync_down=mock.DEFAULT, sync_up=mock.DEFAULT), \
            mock.patch.object(monitor, "_wait", sleep), mock.patch.object(monitor, "time", mock.Mock(time=lambda: NOW.timestamp())), pytest.raises(KeyboardInterrupt):
        monitor.watch(home / "state", ["AAPL"], config=None)
    assert slept == pausen and decided == entscheidet


def test_after_sleep_it_does_not_wait_for_the_rest_of_the_pause():
    clock, slept = [0.0], []

    def sleep(seconds):
        slept.append(seconds)
        clock[0] += 1200 if len(slept) == 3 else seconds  # beim dritten Mal ist der Mac zugeklappt
    with mock.patch.object(monitor, "time", mock.Mock(sleep=sleep, time=lambda: clock[0])):
        monitor._wait(300)
        assert slept == [10] * 3
        slept.clear()
        monitor._wait(25)
    assert slept[:2] == [10, 10] and slept[2] == pytest.approx(5)


def test_the_app_says_why_nobody_checked():
    check = {"zuletzt": (NOW - timedelta(minutes=48)).isoformat(), "minuten": 48, "wer": "Rechner", "warnung": True, "text": "alt"}
    before, after, morning = ({"seit": (NOW - timedelta(minutes=m)).isoformat()} for m in (600, 1)), None, NOW.replace(hour=9)
    old, new = before
    text = lambda running, held=("AAPL",), now=NOW, **more: betrieb.explain({**check, **more}, running, list(held), now)["text"]
    assert "holt gleich die Kurse" in text(new) and "Stops und Ziele" in text(new)  # 16 Uhr, die Börse ist offen
    assert "seit 48 Min. keine Kurse" in text(old) and "läuft nicht" in text({})
    early = {"now": morning, "zuletzt": (morning - timedelta(minutes=48)).isoformat()}
    assert text(new, **early).endswith("Verpasst ist nichts, die US-Börse war seitdem geschlossen.")
    assert "Stops und Ziele" in text(new, held=("RHM.DE",), **early)  # Frankfurt ist da schon offen
    assert betrieb.explain(None, {}, [], NOW) is None and betrieb.explain({**check, "warnung": False}, {}, [], NOW)["text"] == "alt"


def test_second_service_does_not_start(home, service, capsys):
    assert betrieb.begin(home / "data", home / "state", wait=0) is None
    with mock.patch.object(betrieb, "HANDOVER", 0), mock.patch.object(monitor.betrieb, "begin", return_value=None), \
            mock.patch.object(monitor, "cycle") as cycle, mock.patch.object(monitor, "sync_down") as sync:
        monitor.watch(home / "state", ["AAPL"], config=None)
    assert not cycle.called and not sync.called and "läuft schon" in capsys.readouterr().out


def test_github_stands_in_and_nobody_runs(home):
    checked(home, "GitHub", 10)
    assert look(home)["ort"] == "GitHub"
    checked(home, "GitHub", 90)
    assert look(home)["ort"] == "" and look(home)["wo"] == ""


def test_older_service_without_lock_counts_as_the_one(home):
    checked(home, "Rechner", 3)
    command = "/opt/Python -m trbstfa watch --state /x/state --interval 300"
    assert look(home, running=[(11, command)])["bots"] == 0
    two = look(home, running=[(11, command), (12, command.replace("/x/", "/Pfad mit Leerzeichen/"))])
    assert two["bots"] == 1 and "/Pfad mit Leerzeichen/state." in two["hinweise"][0]


def test_only_real_bots_are_found(home):
    running = [(1, "/a b/Python -m pytest tests/test_trbstfa.py"), (2, "python -m trbstfa lab --state /x"), (3, "python -m trbstfa app --serve --state /y/state")]
    found = betrieb.others(set(), running)
    assert found == [{"bot": False, "ordner": "/y/state"}]
    assert betrieb.others({3}, running) == []


def test_unknown_processes_are_not_called_none(home):
    with mock.patch.object(betrieb, "processes", return_value=None):
        assert look(home, running=None)["bots"] is None


def test_versions_are_compared(home, service):
    checked(home, "Rechner", 1)
    info = home / "data" / betrieb.INFO
    info.write_text(json.dumps({**json.loads(info.read_text()), "fassung": {"commit": "b", "zeit": "2026-12-29T12:00:00+00:00"}}))
    with mock.patch.object(betrieb, "_contains", side_effect=lambda commit, older: older <= commit):
        assert look(home, newest=lambda _: "b", app={"commit": "b"})["aktuell"] is True
        old = look(home, newest=lambda _: "c", app={"commit": "a"})
        assert old["aktuell"] is False and "App läuft noch in einer älteren" in old["hinweise"][0]
        assert "Bot läuft noch in einer älteren" in look(home, app={"commit": "c"})["hinweise"][0]
    assert look(home)["aktuell"] is None


def test_newest_version_is_asked_rarely(home):
    newest = betrieb.Newest(home / "data")
    with mock.patch.object(betrieb, "_git", return_value="abc\trefs/heads/main") as git:
        newest.ask(NOW)
        assert newest.commit(NOW + timedelta(minutes=5)) == "abc" and git.call_count == 1
    with mock.patch.object(betrieb, "_git", return_value=""):  # ohne Netz bleibt der letzte Stand
        newest.ask(NOW + timedelta(hours=1))
    assert newest.commit(NOW + timedelta(minutes=6)) == "abc"


@pytest.mark.parametrize("zweige, gilt", [("m\trefs/heads/main\nb\trefs/heads/betrieb", "b"), ("m\trefs/heads/main", "m")])
def test_newest_version_is_the_installed_one(home, zweige, gilt):
    """Verglichen wird mit dem Zweig betrieb, den der Einspieldienst setzt, ohne ihn mit main (Auftrag „eine Stelle für Änderungen“)."""
    newest = betrieb.Newest(home / "data")
    with mock.patch.object(betrieb, "_git", return_value=zweige) as git:
        newest.ask(NOW)
    assert git.call_args.args == ("ls-remote", "origin", "refs/heads/betrieb", "refs/heads/main")
    assert newest.commit(NOW) == gilt
