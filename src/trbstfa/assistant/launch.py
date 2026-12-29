"""Startet Claude Code oder Codex als Agenten dieses Systems.

Das Programm selbst bleibt unverändert, auch seine Anmeldung: Wer mit einem Claude- oder ChatGPT-Abo angemeldet ist,
bleibt es. Über offizielle Startoptionen bekommt es unsere Beschreibung statt der eigenen und unsere Werkzeuge statt
Datei- und Shell-Zugriff.
"""

from __future__ import annotations

import json
import os
import sys
from importlib.util import find_spec

from . import programs
from .forschung import KI
from .home import Home
from .mcp_server import IN_APP, NAME
from .prompt import system_prompt
from .session import ProviderError

# Persönliche Anweisungen und Notizen des Anwenders für andere Projekte gehören nicht in das Gespräch über den Bot.
PRIVATE_OFF = {"CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}


def server_command(home: Home) -> list[str]:
    return [sys.executable, "-m", "trbstfa", "mcp", "--config", str(home.config), "--state", str(home.state)]


def command(program: str, home: Home, prompt_file: str, extra: list[str], sub: tuple[str, ...] = (), in_app: bool = False) -> list[str]:
    """`sub` ist ein Unterbefehl wie exec. Mit `in_app` weiß unser Werkzeugserver, dass der Anwender in der App sitzt."""
    run, *args = server_command(home)
    path = str(programs.find(program) or program)
    env = {IN_APP: "1", KI: program} if in_app else {KI: program}
    if program == "claude":
        config = {"mcpServers": {NAME: {"type": "stdio", "command": run, "args": args, "env": env}}}
        return [path, *sub, "--system-prompt-file", prompt_file, "--tools", "", "--strict-mcp-config", "--mcp-config", json.dumps(config),
                "--settings", json.dumps({"disableAllHooks": True}),
                "--allowedTools", f"mcp__{NAME}", *extra]
    server = f"mcp_servers.{NAME}"
    # Ohne die Werkzeuge würde das Modell Zahlen erfinden, deshalb required. Ein Test im Labor dauert länger als die üblichen 60 Sekunden.
    options = {f"{server}.command": run, f"{server}.args": args, f"{server}.default_tools_approval_mode": "approve", f"{server}.required": True,
               f"{server}.tool_timeout_sec": 600, **{f"{server}.env.{k}": v for k, v in env.items()},
               "model_instructions_file": prompt_file, "features.shell_tool": False, "features.memories": False, "project_doc_max_bytes": 0}
    flags = [part for key, value in options.items() for part in ("-c", f"{key}={json.dumps(value)}")]
    return [path, *sub, *flags, "--sandbox", "read-only", *extra]


def prepare(program: str, home: Home, extra: list[str], sub: tuple[str, ...] = (), in_app: bool = False) -> tuple[list[str], str]:
    """(Befehl, Arbeitsordner). Schreibt die Beschreibung in eine Datei, die das Programm beim Start liest."""
    p = programs.PROGRAMS[program]
    if programs.find(program) is None:
        raise ProviderError(f"{p.name} ist hier nicht zu finden", f"In der App unter Einstellungen, KI installieren oder nach Anleitung: {p.page}", "fehlt")
    if find_spec("mcp") is None:
        raise ProviderError("Für die Werkzeuge fehlt das Paket mcp", 'Installieren: pip install -e ".[cli]"', "fehlt")
    folder = home.data / "agent"  # eigener leerer Ordner, damit keine fremden Projektdateien mitgelesen werden
    folder.mkdir(parents=True, exist_ok=True)
    prompt = folder / "system.md"
    if not prompt.exists() or prompt.read_text(encoding="utf-8") != system_prompt():
        prompt.write_text(system_prompt(), encoding="utf-8")
    return command(program, home, str(prompt), extra, sub, in_app), str(folder)


def launch(program: str, home: Home, extra: list[str]) -> None:
    """Ersetzt diesen Prozess durch das gewählte Programm."""
    args, folder = prepare(program, home, extra)
    os.chdir(folder)
    os.environ.update(programs.environment(program) | PRIVATE_OFF)
    for name in programs.NOT_PASSED:
        os.environ.pop(name, None)
    sys.stdout.flush()
    os.execvp(args[0], args)
