"""Kein Test darf ein echtes Claude Code oder Codex auf diesem Rechner starten oder dessen Anmeldung benutzen. Und keiner darf dem Anwender
etwas melden: Die Tests rechnen mit erfundenen Depots."""

import pytest

from trbstfa import macapp, notify
from trbstfa.assistant import anbieter, chatgpt_login, programs

FIND, INSTALLIERT, MAC = programs.find, macapp.installiert, notify._mac


@pytest.fixture(autouse=True)
def no_real_programs(monkeypatch, tmp_path_factory):
    monkeypatch.setenv("HOME", str(tmp_path_factory.mktemp("home")))  # was hier installiert ist, darf kein Ergebnis ändern
    monkeypatch.setattr(programs, "find", lambda program: None)
    monkeypatch.setattr(macapp, "installiert", lambda: None)
    monkeypatch.setattr(notify, "_mac", lambda *_: False)
    monkeypatch.setattr(chatgpt_login.webbrowser, "open", lambda *_: pytest.fail("Ein Test wollte den Browser öffnen"))
    for memory in (programs._known, programs._jobs, programs._failed, programs._asking, anbieter._unreachable, anbieter._sign_in):
        memory.clear()
