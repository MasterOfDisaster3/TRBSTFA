"""Startet Claude Code oder Codex als Agenten dieses Systems.

Das Programm selbst bleibt unverändert, auch seine Anmeldung: Wer mit einem Claude- oder ChatGPT-Abo angemeldet ist,
bleibt es. Über offizielle Startoptionen bekommt es unsere Beschreibung statt der eigenen und unsere Werkzeuge statt
Datei- und Shell-Zugriff.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from importlib.util import find_spec

from .home import Home
from .mcp_server import NAME
from .prompt import system_prompt
from .session import ProviderError

PROGRAMS = {"claude": ("Claude Code", "https://code.claude.com/docs/en/setup"), "codex": ("Codex", "https://learn.chatgpt.com/docs/codex")}


# Persönliche Anweisungen und Notizen des Anwenders für andere Projekte gehören nicht in das Gespräch über den Bot.
PRIVATE_OFF = {"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}


def server_command(home: Home) -> list[str]:
    return [sys.executable, "-m", "trbstfa", "mcp", "--config", str(home.config), "--state", str(home.state)]


def command(program: str, home: Home, prompt_file: str, extra: list[str]) -> list[str]:
    run, *args = server_command(home)
    if program == "claude":
        config = {"mcpServers": {NAME: {"type": "stdio", "command": run, "args": args}}}
        return ["claude", "--system-prompt-file", prompt_file, "--tools", "", "--strict-mcp-config", "--mcp-config", json.dumps(config),
                "--settings", json.dumps({"disableAllHooks": True}),
                "--allowedTools", f"mcp__{NAME}", *extra]
    server = f"mcp_servers.{NAME}"
    options = {f"{server}.command": run, f"{server}.args": args, f"{server}.default_tools_approval_mode": "approve",
               "model_instructions_file": prompt_file, "features.shell_tool": False}
    flags = [part for key, value in options.items() for part in ("-c", f"{key}={json.dumps(value)}")]
    return ["codex", *flags, "--sandbox", "read-only", *extra]


def prepare(program: str, home: Home, extra: list[str]) -> tuple[list[str], str]:
    """(Befehl, Arbeitsordner). Schreibt die Beschreibung in eine Datei, die das Programm beim Start liest."""
    name, url = PROGRAMS[program]
    if shutil.which(program) is None:
        raise ProviderError(f"{name} ist nicht installiert", f"Anleitung: {url}")
    if find_spec("mcp") is None:
        raise ProviderError("Für die Werkzeuge fehlt das Paket mcp", 'Installieren: pip install -e ".[cli]"')
    folder = home.data / "agent"  # eigener leerer Ordner, damit keine fremden Projektdateien mitgelesen werden
    folder.mkdir(parents=True, exist_ok=True)
    prompt = folder / "system.md"
    prompt.write_text(system_prompt(), encoding="utf-8")
    return command(program, home, str(prompt), extra), str(folder)


def launch(program: str, home: Home, extra: list[str]) -> None:
    """Ersetzt diesen Prozess durch das gewählte Programm."""
    args, folder = prepare(program, home, extra)
    os.chdir(folder)
    os.environ.update(PRIVATE_OFF)
    sys.stdout.flush()
    os.execvp(args[0], args)
