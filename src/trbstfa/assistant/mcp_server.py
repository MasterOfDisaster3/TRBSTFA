"""Dieselben Werkzeuge für Claude Code, Codex und andere Programme, über das Model Context Protocol (stdio).

Einstellungen kann auch hier niemand am Menschen vorbei ändern: Ein Vorschlag wird nur abgelegt. Wirksam wird er, wenn
der Mensch ihn in der CLI oder mit `trbstfa confirm` bestätigt.
"""

from __future__ import annotations

import asyncio
import os

from .home import Home
from .prompt import situation
from .tools import CHANGING, Toolbox, save_pending

NAME = "trbstfa"
INSTRUCTIONS = ("Werkzeuge des Handelssystems TRB-STFA (Paper-Trading mit Spielgeld). Zuerst depot aufrufen. Vorschläge für Einstellungen "
                "wirken erst, wenn der Mensch sie im Terminal mit `trbstfa confirm` oder in der CLI bestätigt.")


# Startet die App das Programm selbst, sieht der Anwender den Vorschlag dort. Die Lage schickt sie dann mit jeder Nachricht mit.
IN_APP = "TRBSTFA_IN_APP"


def call(box: Toolbox, name: str, args: dict) -> tuple[str, bool]:
    """Werkzeugaufruf ohne Oberfläche: Vorschläge werden zur Bestätigung abgelegt."""
    box.proposal = None
    text, ok = box.call(name, args)
    if box.proposal is not None:
        save_pending(box.home, box.proposal)
        if not os.environ.get(IN_APP):
            text += "\nDer Mensch bestätigt mit: trbstfa confirm"
    return text, ok


def build(home: Home, box: Toolbox | None = None):
    import mcp_types as types
    from mcp.server.lowlevel import Server
    box = box or Toolbox(home)

    async def list_tools(_ctx, _params):
        return types.ListToolsResult(tools=[
            types.Tool(name=t.name, title=t.label, description=t.description, input_schema=t.parameters,
                       annotations=types.ToolAnnotations(read_only_hint=t.name not in CHANGING, destructive_hint=False)) for t in box.tools.values()])

    async def call_tool(_ctx, params):
        text, ok = await asyncio.to_thread(call, box, params.name, params.arguments or {})
        return types.CallToolResult(content=[types.TextContent(type="text", text=text)], is_error=not ok)

    about = "Werkzeuge des Handelssystems TRB-STFA (Paper-Trading mit Spielgeld)." if os.environ.get(IN_APP) else f"{INSTRUCTIONS}\n\n{situation(home)}"
    return Server(NAME, title="TRB-STFA", instructions=about, on_list_tools=list_tools, on_call_tool=call_tool)


def serve(home: Home) -> None:
    from mcp.server.stdio import stdio_server

    async def main() -> None:
        server = build(home)
        async with stdio_server() as (read, write):
            await server.run(read, write, server.create_initialization_options())

    asyncio.run(main())
