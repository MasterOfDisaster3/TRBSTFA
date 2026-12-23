"""Nach außen nennt keine Anfrage den Projektnamen."""

import ast
import re
import unittest
from pathlib import Path

from trbstfa import net

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r"trb.?stfa", re.I)
ALLOWED = {"BOT", "API"}


def _is_agent(node) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, str) and re.fullmatch(r"user[-_]agent", node.value, re.I) is not None


def agent_values(tree):
    """Alle Werte, die im Quelltext als User-Agent gesetzt werden."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            yield from (v for k, v in zip(node.keys, node.values) if k is not None and _is_agent(k))
        elif isinstance(node, ast.Call):
            yield from (k.value for k in node.keywords if k.arg and k.arg.lower() == "user_agent")
            if len(node.args) == 2 and _is_agent(node.args[0]):  # add_header("user-agent", …)
                yield node.args[1]
        elif isinstance(node, ast.Assign):
            yield from (node.value for t in node.targets if isinstance(t, ast.Subscript) and _is_agent(t.slice))


def foreign(source: str) -> list[int]:
    """Zeilen, deren User-Agent nicht aus net.py kommt."""
    return [v.lineno for v in agent_values(ast.parse(source))
            if not (isinstance(v, ast.Attribute) and isinstance(v.value, ast.Name) and v.value.id == "net" and v.attr in ALLOWED)]


class AgentTest(unittest.TestCase):
    def test_constants_are_neutral(self):
        self.assertEqual(net.API, "python")
        self.assertIn("bot", net.BOT, "gibt sich nicht als Browser aus")
        self.assertIsNone(NAME.search(net.BOT))

    def test_every_user_agent_comes_from_net(self):
        files = [p for folder in ("src", "forschung", "scripts") for p in (ROOT / folder).rglob("*.py")]
        self.assertGreater(len(files), 30)
        found = {str(p.relative_to(ROOT)): lines for p in files if (lines := foreign(p.read_text(encoding="utf-8")))}
        self.assertEqual(found, {}, "User-Agent bitte aus trbstfa/net.py nehmen")

    def test_no_line_names_the_project_next_to_a_user_agent(self):
        # Fängt auch, was der Baum oben nicht sieht, etwa Befehle für curl in Skripten.
        hits = [f"{p.relative_to(ROOT)}:{n}" for folder in ("src", "forschung", "scripts", ".github")
                for p in (ROOT / folder).rglob("*") if p.suffix in (".py", ".sh", ".yml", ".ps1", ".command")
                for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1)
                if re.search(r"user.?agent", line, re.I) and NAME.search(line)]
        self.assertEqual(hits, [])

    def test_the_check_notices_a_named_agent(self):
        for bad in ('h = {"User-Agent": "trbstfa"}', 'f(user_agent="x")', 'r.add_header("User-agent", "bot")', 'h["user-agent"] = UA'):
            self.assertEqual(foreign(bad), [1], bad)
        self.assertEqual(foreign('h = {"user-agent": net.API}'), [])


if __name__ == "__main__":
    unittest.main()
