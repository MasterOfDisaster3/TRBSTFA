"""KI-Anbieter: verwalten, automatisch wechseln, Claude Code und Codex als Programme. Die Programme sind hier Attrappen."""

import json
import os
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from importlib.util import find_spec
from pathlib import Path
from unittest import mock

import conftest
from test_assistant import Script, fake_bars, home_in

from trbstfa import tuning
from trbstfa.assistant import anbieter, launch, present, programs, thinker
from trbstfa.assistant.anbieter import Anbieter
from trbstfa.assistant.program_provider import ProgramProvider, reset_time
from trbstfa.assistant.session import Done, Failure, ProposalReady, ProviderError, Session, Text, ToolCall, ToolFinished, ToolStarted
from trbstfa.assistant.tools import Toolbox
from trbstfa.assistant.web import Chat

# Spielt ein Drehbuch ab: Zeilen aus antwort.jsonl, und merkt sich Aufruf und Eingabe. Python startet über sh, weil eine #!-Zeile
# keine Leerzeichen im Pfad verträgt („Application Support“). Für Python sind die ersten Zeilen nur ein Text.
FAKE = f"""#!/bin/sh
'''exec' "{sys.executable}" "$0" "$@"
' '''
import json, os, pathlib, sys, time
here = pathlib.Path(__file__).parent
name, args = pathlib.Path(__file__).name, sys.argv[1:]
def out(text, code=0):
    print(text, flush=True); sys.exit(code)
with open(here / "aufrufe.jsonl", "a") as log:
    log.write(json.dumps({{"name": name, "args": args, "key": os.environ.get("ANTHROPIC_API_KEY"), "app": os.environ.get("CLAUDECODE")}}) + "\\n")
if args == ["--version"]:
    out("2.1.357 (Claude Code)" if name == "claude" else "codex-cli 0.180.0")
signed_in = (here / f"{{name}}.angemeldet").exists()
if args[:2] in (["auth", "status"], ["login", "status"]):
    if name == "claude":
        out(json.dumps({{"loggedIn": signed_in, "authMethod": "claude.ai" if signed_in else "none"}}), 0 if signed_in else 1)
    out("Logged in using ChatGPT" if signed_in else "Not logged in", 0 if signed_in else 1)
if args in (["auth", "login"], ["login"]):
    if (here / "warten").exists():
        time.sleep(60)
    (here / f"{{name}}.angemeldet").touch(); out("ok")
if args == ["update"]:
    out("aktuell", 1 if (here / "kaputt").exists() else 0)
if name == "codex" and "fork" in args and "--no-read-memories" in args:
    print("Error: --read-memories and --no-read-memories require a fresh local prompt or review.", file=sys.stderr); sys.exit(1)
if name == "codex" and (here / "andere_fassung").exists() and any("code_mode" in a for a in args):
    print("Error: unknown configuration field `features.code_mode.direct_only_tool_namespaces` for -c/--config.", file=sys.stderr); sys.exit(1)
(here / "eingabe.txt").write_text(sys.stdin.read())
script = here / f"{{name}}.jsonl"
for line in script.read_text().splitlines():
    if line == "warten":
        time.sleep(60)
    print(line, flush=True)
"""


def claude_says(*rows, text="Alles gut.", session="s1", **result):
    return [{"type": "system", "subtype": "init", "session_id": session, "mcp_servers": [{"name": "trbstfa", "status": "connected"}]}, *rows,
            {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": text}}},
            {"type": "result", "subtype": "success", "is_error": False, "result": text, "session_id": session, **result}]


LIMIT = [{"type": "rate_limit_event", "rate_limit_info": {"status": "rejected", "resetsAt": int(time.time()) + 7200}},
         {"type": "assistant", "error": "rate_limit", "message": {"content": [{"type": "text", "text": "You've hit your session limit"}]}},
         {"type": "result", "subtype": "success", "is_error": True, "result": "You've hit your session limit · resets 3pm"}]


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home, self.bin = home_in(folder.name), Path(folder.name) / "bin"
        self.bin.mkdir()
        self.all = Anbieter(self.home)
        for patch in (mock.patch.object(present, "local_models", lambda: ["qwen", "pplx-decider-flash"]),
                      mock.patch.object(programs, "find", lambda p: (self.bin / p) if (self.bin / p).exists() else None),
                      mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(self.bin), "TRBSTFA_KEYSTORE": str(self.bin / "schluessel.json")})):
            patch.start()
            self.addCleanup(patch.stop)

    def program(self, name, rows=(), signed_in=True):
        path = self.bin / name
        path.write_text(FAKE)
        path.chmod(0o755)
        (self.bin / f"{name}.jsonl").write_text("\n".join(r if isinstance(r, str) else json.dumps(r) for r in rows))
        if signed_in:
            (self.bin / f"{name}.angemeldet").touch()
        programs._known.clear()

    def calls(self, name):
        rows = [json.loads(line) for line in (self.bin / "aufrufe.jsonl").read_text().splitlines()]
        return [r for r in rows if r["name"] == name]

    def row(self, id):
        return next(r for r in self.all.lesen()["anbieter"] if r["id"] == id)

    def until(self, check):
        for _ in range(300):
            if check():
                return
            time.sleep(0.02)
        self.fail("dauert zu lange")


class ManageTest(Base):
    def test_overview_has_the_agreed_shape(self):
        found = self.all.lesen()
        json.dumps(found)
        self.assertEqual([r["id"] for r in found["rollen"]], ["gespraech", "entscheider"])
        self.assertEqual(found["rollen"][0]["reihenfolge"], ["claude", "codex", "chatgpt", "lokal", "anthropic", "openai"])
        for row in found["anbieter"]:
            self.assertEqual(set(row), {"id", "name", "rollen", "an", "zustand", "text", "abrechnung", "version", "aktuell", "aktion", "modelle", "modell",
                                        "wieder_ab", "zugang"})
        states = {r["id"]: (r["an"], r["zustand"], r["aktion"]) for r in found["anbieter"]}
        self.assertEqual(states["claude"], (True, "fehlt", "installieren"))
        self.assertEqual(states["lokal"], (True, "bereit", None))
        self.assertEqual(states["openai"], (False, "anmelden", None))  # kostet Geld, deshalb aus
        self.assertEqual((self.row("lokal")["modelle"], self.row("entscheider-lokal")["modelle"]), ([["qwen", "qwen"]], [["pplx-decider-flash"] * 2]))
        self.assertFalse((self.home.data / "ki.json").exists())  # Ansehen ändert nichts

    def test_switches_order_and_models_stay_saved(self):
        self.assertTrue(self.all.schalten("lokal", False)["ok"])
        self.assertTrue(self.all.reihenfolge("gespraech", ["codex", "claude"])["ok"])
        self.assertTrue(self.all.modell("claude", "opus")["ok"])
        again = Anbieter(self.home).lesen()
        self.assertEqual(again["rollen"][0]["reihenfolge"][:3], ["codex", "claude", "chatgpt"])
        rows = {r["id"]: r for r in again["anbieter"]}
        self.assertEqual((rows["lokal"]["an"], rows["claude"]["modell"], rows["claude"]["an"]), (False, "opus", True))
        self.assertIn('[brain]\nprovider = "rule_based"', self.home.config.read_text())
        for bad in (self.all.schalten("fremd", True), self.all.modell("claude", "fremd"), self.all.reihenfolge("gespraech", ["openrouter"]),
                    self.all.reihenfolge("fremd", ["claude"]), self.all.aktion("lokal", "installieren"), self.all.aktion("claude", "anmelden")):
            self.assertFalse(bad["ok"], bad)

    def test_decision_models_share_the_knob_with_the_bot(self):
        value = lambda: tuning.value_of(tuning.default_path(self.home.state), "entscheider.modell")
        self.all.schalten("entscheider-lokal", True)
        self.assertEqual(value(), "pplx-decider-flash")
        self.all.schalten("openrouter", True)
        self.all.reihenfolge("entscheider", ["openrouter", "entscheider-lokal"])
        self.assertEqual(value(), "openrouter:google/gemini-decision-2, pplx-decider-flash")
        self.all.modell("openrouter", "liquid/d1.3-ultra")
        self.assertEqual((value(), self.row("openrouter")["modell"]), ("openrouter:liquid/d1.3-ultra, pplx-decider-flash", "liquid/d1.3-ultra"))
        self.all.schalten("openrouter", False)
        self.assertEqual((value(), tuning.history(tuning.default_path(self.home.state))[-1]["by"]), ("pplx-decider-flash", "Anwender"))

    def test_earlier_choice_still_counts(self):
        self.home.config.write_text('[chat]\nprovider = "openai_compatible"\nmodel = "eigenes"\nbase_url = "http://127.0.0.1:1234/v1"\n')
        self.program("claude")
        self.assertEqual(self.all.lesen()["rollen"][0]["reihenfolge"][0], "lokal")
        cfg = self.all.config("lokal")
        self.assertEqual((cfg.model, cfg.base_url), ("eigenes", "http://127.0.0.1:1234/v1"))


class ProgramTest(Base):
    def test_programs_are_found_outside_the_path(self):
        self.program("codex")
        with mock.patch.object(programs.shutil, "which", lambda name: None), mock.patch.object(programs, "FOLDERS", (str(self.bin),)):
            self.assertEqual((conftest.FIND("codex"), conftest.FIND("claude")), (self.bin / "codex", None))

    def test_install_then_sign_in_with_one_click(self):
        curl = self.bin / "curl"
        curl.write_text("#!/bin/sh\nwhile [ $# -gt 1 ]; do [ \"$1\" = -o ] && out=$2; shift; done\n"
                        f"echo '#!/bin/bash' > \"$out\"; echo 'cp {self.bin}/vorlage {self.bin}/claude' >> \"$out\"\n")
        curl.chmod(0o755)
        self.program("vorlage")
        with mock.patch.dict(os.environ, {"PATH": f"{self.bin}:{os.environ['PATH']}"}):
            self.assertTrue(self.all.aktion("claude", "installieren")["ok"])
            self.assertEqual((self.row("claude")["zustand"], self.all.aktion("claude", "installieren")["ok"]), ("arbeitet", False))
            self.until(lambda: not programs.job("claude"))
        row = self.row("claude")
        self.assertEqual((row["zustand"], row["version"], row["abrechnung"]), ("bereit", "2.1.357", "Zählt auf dein Claude-Abo"))
        self.assertIn(["auth", "login"], [c["args"] for c in self.calls("claude")])

    def test_failed_download_and_cancelled_sign_in(self):
        with mock.patch.object(programs, "_work", lambda *a: (22, "")):
            self.all.aktion("codex", "installieren")
            self.until(lambda: not programs.job("codex"))
        self.assertEqual((self.row("codex")["zustand"], self.row("codex")["aktion"]), ("fehler", "installieren"))
        self.program("codex", signed_in=False)
        programs._failed.clear()
        (self.bin / "warten").touch()
        self.assertEqual(self.row("codex")["zustand"], "anmelden")
        self.all.aktion("codex", "anmelden")
        self.assertEqual(self.row("codex")["aktion"], "abbrechen")
        self.until(lambda: programs._jobs["codex"].process)
        self.all.aktion("codex", "abbrechen")
        self.until(lambda: not programs.job("codex"))
        self.assertEqual(self.row("codex")["zustand"], "anmelden")

    def test_upkeep_once_a_day_and_only_when_switched_on(self):
        self.program("claude")
        self.program("codex")
        self.all.schalten("codex", False)
        (self.bin / "kaputt").touch()
        for _ in range(2):
            self.all.pflegen()
            self.until(lambda: not programs.job("claude"))
        updates = [c["name"] for n in ("claude", "codex") for c in self.calls(n) if c["args"] == ["update"]]
        self.assertEqual(updates, ["claude"])
        row = self.row("claude")
        self.assertEqual((row["zustand"], row["aktuell"], row["aktion"]), ("bereit", False, "aktualisieren"))


@unittest.skipUnless(find_spec("mcp"), "braucht mcp")
class ConversationTest(Base):
    def setUp(self):
        super().setUp()
        self.box = Toolbox(self.home, fake_bars(self.home))

    def session(self, program="claude"):
        return Session(ProgramProvider(program, self.home), self.box)

    def test_claude_code_answers_with_our_tools_and_remembers(self):
        depot = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "mcp__trbstfa__depot", "input": {}}]}},
                 {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": [{"type": "text", "text": "10.026"}]}]}}]
        self.program("claude", claude_says(*depot))
        session = self.session()
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "geheim", "CLAUDECODE": "1"}):
            events = [e for e in session.send("Wie steht es?") if e != Text("")]
        self.assertEqual([type(e) for e in events], [ToolStarted, ToolFinished, Text, Done])
        self.assertEqual((events[0].label, events[1].result, events[1].ok), (self.box.tools["depot"].label, "10.026", True))
        first = self.calls("claude")[-1]
        self.assertEqual((first["key"], first["app"]), (None, None))  # sonst rechnet es über die API ab
        self.assertNotIn("--resume", first["args"])
        self.assertEqual(first["args"][first["args"].index("--tools") + 1], "")
        self.assertIn("Wie steht es?", (self.bin / "eingabe.txt").read_text())
        self.program("claude", claude_says(session="s2"))
        list(session.send("Und jetzt?"))
        args = self.calls("claude")[-1]["args"]
        self.assertEqual((args[args.index("--resume") + 1], "--fork-session" in args), ("s1", True))
        self.assertEqual([k for k, _ in session.provider.history], ["frage", "gespräch"] * 2)

    def test_codex_answers_and_forks_the_last_state(self):
        call = {"id": "i1", "type": "mcp_tool_call", "server": "trbstfa", "tool": "depot", "arguments": {}}
        self.program("codex", [{"type": "thread.started", "thread_id": "th1"}, {"type": "error", "message": "Reconnecting... 1/5"},
                               {"type": "item.started", "item": {**call, "status": "in_progress"}},
                               {"type": "item.completed", "item": {**call, "status": "failed", "error": {"message": "kaputt"}}},
                               {"type": "item.completed", "item": {"id": "i2", "type": "agent_message", "text": "Alles gut."}}, {"type": "turn.completed"}])
        session = self.session("codex")
        events = [e for e in session.send("Stand?") if e != Text("")]
        self.assertEqual([type(e) for e in events], [ToolStarted, ToolFinished, Text, Done])
        self.assertEqual((events[1].result, events[1].ok), ("kaputt", False))
        self.assertEqual(self.calls("codex")[-1]["args"][-2:], ["--no-read-memories", "-"])
        self.assertIsInstance(list(session.send("Und jetzt?"))[-1], Done)
        self.assertEqual(self.calls("codex")[-1]["args"][-3:], ["fork", "th1", "-"])
        self.assertIn('features.code_mode.direct_only_tool_namespaces=["mcp__trbstfa"]', self.calls("codex")[-1]["args"])

    def test_codex_without_direct_tools_still_answers(self):
        self.program("codex", [{"type": "thread.started", "thread_id": "th1"},
                               {"type": "item.completed", "item": {"id": "i2", "type": "agent_message", "text": "Alles gut."}}, {"type": "turn.completed"}])
        (self.bin / "andere_fassung").touch()
        session = self.session("codex")
        for starts in (2, 3):  # bei der zweiten Frage weiß die App es schon
            self.assertEqual([type(e) for e in session.send("Stand?") if e != Text("")], [Text, Done])
            self.assertEqual(sum(c["args"][:1] == ["exec"] for c in self.calls("codex")), starts)

    def test_problems_are_told_apart(self):
        busy = "Server is temporarily limiting requests (not your usage limit) · Rate limited"
        for rows, kind in ((LIMIT, "aufgebraucht"), ([{"type": "result", "is_error": True, "result": "Not logged in · Please run /login"}], "anmelden"),
                           ([{"type": "result", "is_error": True, "result": busy}], "weg"), ([{"type": "result", "is_error": True, "result": "Unsinn"}], ""),
                           ([{"type": "system", "subtype": "init", "mcp_servers": [{"name": "trbstfa", "status": "failed"}]}], "weg"), ([], "")):
            self.program("claude", rows)
            provider = ProgramProvider("claude", self.home)
            provider.add_user("x")
            with self.assertRaises(ProviderError) as caught:
                list(provider.stream())
            self.assertEqual(caught.exception.kind, kind, rows)
        self.program("codex", [{"type": "turn.failed", "error": {"message": "You've hit your usage limit. Try again at 5:17 PM."}}])
        provider = ProgramProvider("codex", self.home)
        provider.add_user("x")
        with self.assertRaises(ProviderError) as caught:
            list(provider.stream())
        self.assertEqual((caught.exception.kind, caught.exception.until.astimezone().hour), ("aufgebraucht", 17))

    def test_reset_time_is_always_ahead(self):
        now = datetime(2026, 12, 23, 14, 0, tzinfo=timezone.utc)
        self.assertEqual(reset_time("resets 3pm (Europe/Vienna)", now).hour, 15)
        self.assertEqual(reset_time("try again at 12:05 AM", now), datetime(2026, 12, 24, 0, 5, tzinfo=timezone.utc))
        self.assertIsNone(reset_time("später", now))

    def test_silent_program_can_be_cancelled_and_is_stopped(self):
        self.program("claude", ["warten"])
        chat = Chat(self.home, fake_bars(self.home))
        self.addCleanup(chat.stop_all)
        started = time.monotonic()
        with mock.patch.object(chat.anbieter, "melden"):
            run = chat.send("Hallo")
            import threading
            threading.Timer(0.5, chat.stop).start()
            rows = list(run)
        self.assertEqual(([r["art"] for r in rows], time.monotonic() - started < 10), (["fertig"], True))

    def test_proposal_from_the_program_reaches_the_app(self):
        from trbstfa.assistant.mcp_server import IN_APP, call
        with mock.patch.dict(os.environ, {IN_APP: "1"}):
            text, ok = call(self.box, "einstellungen_vorschlagen", {"risikostufe": 3, "begruendung": "Wunsch"})
        self.assertNotIn("trbstfa confirm", text)
        use = {"type": "tool_use", "id": "t", "name": "mcp__trbstfa__einstellungen_vorschlagen", "input": {"risikostufe": 3}}
        self.program("claude", claude_says({"type": "assistant", "message": {"content": [use]}},
                                           {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t", "content": text}]}}))
        ready = [e for e in self.session().send("Weniger Risiko") if isinstance(e, ProposalReady)]
        self.assertEqual([p.proposal.new.risk_level for p in ready], [3])


class SwitchTest(Base):
    def answers(self, *turns):
        """Ersetzt die Anbieter durch Drehbücher: {Anbieter: Drehbuch}"""
        self.scripts = dict(turns)
        patch = mock.patch.object(anbieter, "create", lambda cfg, home: self.scripts[cfg.provider])
        patch.start()
        self.addCleanup(patch.stop)

    def session(self, **kw):
        return Session(self.all.verbinden(**kw), Toolbox(self.home, fake_bars(self.home)))

    def test_next_one_takes_over_when_a_subscription_is_used_up(self):
        self.program("claude")
        self.program("codex")
        until = datetime.now(timezone.utc) + timedelta(hours=2)
        self.answers(("claude", Script([Text("Erste Antwort.")], [ToolCall("1", "depot", {})], [ProviderError("Claude ist aufgebraucht", "", "aufgebraucht", until)])),
                     ("codex", Script([Text("Zweite Antwort.")], [Text("Dritte.")])))
        self.scripts["claude"].label, self.scripts["codex"].label = "Claude Code", "Codex"
        session = self.session()
        list(session.send("Erste Frage"))
        events = list(session.send("Zweite Frage"))
        self.assertEqual(events[-2:], [Text("Zweite Antwort."), Done("Claude ist aufgebraucht. Statt Claude Code antwortet jetzt Codex.")])
        given = self.scripts["codex"].history[0][1]
        for part in ("Erste Frage", "Erste Antwort.", "Zweite Frage", "depot {}", "schon geschehen", "Stufe 5"):
            self.assertIn(part, given)
        self.assertEqual((self.row("claude")["zustand"], self.row("claude")["wieder_ab"][:16]), ("aufgebraucht", until.isoformat()[:16]))
        self.assertEqual(self.all.aktuell()[0], "Codex")
        self.assertEqual(list(session.send("Dritte Frage"))[-1], Done(""))
        self.assertNotIn("uebergabe", self.scripts["codex"].history[-2][1])

    def test_user_switches_in_the_middle_and_the_talk_goes_on(self):
        self.program("claude")
        self.answers(("claude", Script([Text("Hier Claude.")])), ("openai_compatible", Script([Text("Hier lokal.")])))
        session = self.session()
        list(session.send("Erste Frage"))
        self.assertTrue(self.all.waehlen("lokal:qwen")["ok"])
        self.assertIn(Text("Hier lokal."), list(session.send("Zweite Frage")))
        self.assertIn("Hier Claude.", self.scripts["openai_compatible"].history[0][1])

    def test_nobody_left_and_other_errors_do_not_switch(self):
        self.program("claude")
        self.answers(("claude", Script([ProviderError("Abgelehnt")], [ProviderError("Leer", "", "aufgebraucht")])), ("openai_compatible", Script([Text("x")])))
        session = self.session()
        self.assertEqual(list(session.send("a")), [Failure("Abgelehnt")])
        self.all.schalten("lokal", False)
        self.assertEqual(list(session.send("b")), [Failure("Leer")])
        self.assertEqual(session.provider.history, [])
        with self.assertRaises(ProviderError):
            self.all.verbinden()

    def test_automatic_rounds_never_use_the_claude_plan(self):
        self.program("claude")
        self.assertEqual((self.all.aktuell()[0], thinker.who(self.home)[0]), ("Claude Code", "qwen"))

    @unittest.skipUnless(find_spec("mcp"), "braucht mcp")
    def test_terminal_programs_keep_the_users_plan(self):
        self.program("claude")
        with mock.patch.object(launch.os, "execvp") as start, mock.patch.object(launch.os, "chdir"), \
                mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "geheim"}):
            launch.launch("claude", self.home, [])
            self.assertNotIn("ANTHROPIC_API_KEY", os.environ)
        self.assertEqual(start.call_args[0][0], str(self.bin / "claude"))


if __name__ == "__main__":
    unittest.main()
