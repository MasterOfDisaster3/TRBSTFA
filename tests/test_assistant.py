"""Gespräch, Werkzeuge, Denker und MCP-Server mit nachgebauten Sprachmodellen."""

import json
import os
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from trbstfa import notes, settings, tuning, view
from trbstfa.assistant import launch, memory, present, providers, thinker, tools
from trbstfa.assistant.home import Home
from trbstfa.assistant.prompt import situation
from trbstfa.assistant.session import Done, Failure, ProposalReady, Provider, ProviderError, Session, Text, ToolCall, ToolFinished
from trbstfa.assistant.tools import Toolbox, confirm, load_pending
from trbstfa.models import Bar


def home_in(folder) -> Home:
    root = Path(folder)
    (root / "state").mkdir()
    (root / "config.toml").write_text('risk_level = 5\nhorizon_days = 0\n[brain]\nprovider = "rule_based"\nmodel = ""\n')
    return Home(root / "config.toml", root / "state")


def fake_bars(home):
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    rows = [Bar(start + timedelta(days=i), 100, 102, 98, 100 + i % 7, 1000) for i in range(300)]
    return view.Bars(home.state, fetch=lambda symbol: rows)


class Script(Provider):
    """Sprachmodell nach Drehbuch: eine Liste von Antworten, jede eine Liste von Ereignissen."""
    label, billing = "Drehbuch", "nichts"

    def __init__(self, *turns):
        super().__init__()
        self.turns = list(turns)

    def add_user(self, text):
        self.history.append(("user", text))

    def add_results(self, results):
        self.history.append(("results", results))

    def stream(self):
        turn = self.turns.pop(0)
        for event in turn:
            if isinstance(event, Exception):
                raise event
            yield event
        self.history.append(("assistant", turn))
        yield Done()


class FakeServer:
    """Kleiner HTTP-Server, der vorbereitete Antworten ausliefert und die Anfragen festhält."""

    def __init__(self, *answers):
        self.answers, self.requests = list(answers), []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def _serve(self):
                body = self.rfile.read(int(self.headers.get("content-length") or 0))
                outer.requests.append({"path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}, "body": body})
                status, kind, data = outer.answers.pop(0)
                self.send_response(status)
                self.send_header("content-type", kind)
                self.end_headers()
                self.wfile.write(data)
            do_GET = do_POST = _serve

            def log_message(self, *_):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()
        return self

    def __exit__(self, *_):
        self.server.shutdown()
        self.server.server_close()


def sse(*events, done=True):
    text = "".join(f"data: {json.dumps(e)}\n\n" for e in events) + ("data: [DONE]\n\n" if done else "")
    return 200, "text/event-stream", text.encode()


class SessionTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = home_in(folder.name)
        self.box = Toolbox(self.home, fake_bars(self.home))

    def test_tool_result_goes_back_and_proposal_changes_nothing_before_confirmation(self):
        call = ToolCall("1", "einstellungen_vorschlagen", {"risikostufe": 8, "begruendung": "mehr Risiko gewünscht"})
        provider = Script([Text("Moment."), call], [Text("Liegt vor dir.")])
        events = list(Session(provider, self.box).send("Mach es riskanter"))
        proposal = next(e.proposal for e in events if isinstance(e, ProposalReady))
        self.assertIsInstance(events[-1], Done)
        self.assertTrue(next(e for e in events if isinstance(e, ToolFinished)).ok)
        self.assertEqual(settings.read(self.home.config).risk_level, 5)
        with self.assertRaises(ValueError):
            confirm(self.home, proposal, risk_ack=False)  # ab Stufe 7 nur mit ausdrücklicher zweiter Bestätigung
        self.assertEqual(confirm(self.home, proposal, risk_ack=True).risk_level, 8)

    def test_situation_only_in_first_message_and_notes_in_the_next(self):
        provider = Script([Text("Hallo")], [Text("Gut")])
        session = Session(provider, self.box)
        list(session.send("Hi"))
        session.note("Der Anwender hat den Vorschlag bestätigt.")
        list(session.send("Und jetzt?"))
        first, second = [text for kind, text in provider.history if kind == "user"]
        self.assertIn("Einstellungen: Stufe 5", first)
        self.assertNotIn("Einstellungen: Stufe", second)
        self.assertIn("bestätigt", second)

    def test_changes_during_the_talk_reach_the_model_once(self):
        provider = Script(*[[Text("ok")]] * 4)
        session = Session(provider, self.box)
        list(session.send("a"))
        note = memory.remember(self.home.memory, "keine Waffenaktien")  # etwa durch einen Rundgang nebenher
        list(session.send("b"))
        list(session.send("c"))
        memory.forget(self.home.memory, note["id"])
        list(session.send("d"))
        _, second, third, fourth = [text for kind, text in provider.history if kind == "user"]
        self.assertIn("keine Waffenaktien", second)
        self.assertNotIn("keine Waffenaktien", third)
        self.assertIn("gelten nicht mehr", fourth)

    def test_a_wish_is_kept_in_the_users_words_and_replaces_the_old_one(self):
        old = memory.remember(self.home.memory, "keine Waffenaktien")
        text, ok = self.box.call("merken", {"text": "Rüstung ist jetzt erlaubt", "wortlaut": "Rüstung darfst du\n ruhig kaufen", "ersetzt": old["id"]})
        self.assertTrue(ok and "anweisung.entscheider" in text, text)
        self.assertIn("Rüstung ist jetzt erlaubt (seine Worte: „Rüstung darfst du ruhig kaufen“)", situation(self.home))
        self.assertNotIn("keine Waffenaktien", situation(self.home))
        self.assertFalse(self.box.call("merken", {"text": "x", "ersetzt": "gibtsnicht"})[1])
        self.assertEqual(len(memory.entries(self.home.memory)), 1)

    def test_a_trade_during_the_talk_is_reported_with_the_next_message(self):
        now = datetime.now(timezone.utc)
        provider, session = Script(*[[Text("ok")]] * 3), None
        session = Session(provider, self.box)
        shown = view.Snapshot(True, updated=now)
        with mock.patch.object(view, "snapshot", lambda state: shown):
            list(session.send("a"))
            shown.trades = [view.Trade(now, "KO", "Verkauf", 3, 93.28, 1.0, "Stop-Loss erreicht"),
                            view.Trade(now - timedelta(days=3), "JPM", "Kauf", 1, 300, 1.0, "alt")]
            list(session.send("b"))
            list(session.send("c"))
        first, second, third = [text for kind, text in provider.history if kind == "user"]
        self.assertIn("Verkauf KO zu 93,28 $ (Stop-Loss erreicht).", second)
        self.assertNotIn("JPM", second)
        self.assertNotIn("Verkauf KO", first + third)

    def test_tool_errors_tell_the_model_what_is_allowed(self):
        text, ok = self.box.call("kurse", {"symbol": "AAPL", "tag": 3})
        self.assertFalse(ok)
        self.assertIn("Erlaubt: symbol", text)
        schema = self.box.tools["strategie_testen"].parameters
        self.assertEqual(tools.check(schema, {"baustein": "Trend_RSI", "parameter": [2, 10, 70, 200], "vermutung": "Rücksetzer"})["baustein"], "trend_rsi")
        long = tools._shorten("A" * 9000 + "ENDE")
        self.assertTrue(long.endswith("ENDE") and "hier fehlen 4 von 9004" in long)

    def test_failure_rolls_history_back(self):
        provider = Script([Text("ok")], [ToolCall("1", "depot", {})], [ProviderError("kaputt", "neu versuchen")], [Text("wieder da")])
        session = Session(provider, self.box)
        list(session.send("a"))
        before = list(provider.history)
        self.assertEqual(list(session.send("b"))[-1], Failure("kaputt", "neu versuchen"))
        self.assertEqual(provider.history, before)
        self.assertIsInstance(list(session.send("b"))[-1], Done)

    def test_closing_early_rolls_history_back(self):
        provider = Script([Text("eins"), Text("zwei")])
        run = Session(provider, self.box).send("a")
        next(run)
        run.close()
        self.assertEqual(provider.history, [])

    def test_unknown_tool_and_bad_arguments_reach_the_model_as_text(self):
        provider = Script([ToolCall("1", "order_aufgeben", {}), ToolCall("2", "kurse", "kein json")], [Text("ok")])
        found = [e for e in Session(provider, self.box).send("x") if isinstance(e, ToolFinished)]
        self.assertEqual([e.ok for e in found], [False, False])
        self.assertIn("gibt es nicht", found[0].result)

    def test_every_tool_schema_is_strict_and_free_of_account_access(self):
        for tool in self.box.tools.values():
            self.assertFalse(tool.parameters["additionalProperties"])
            self.assertTrue(set(tool.parameters["required"]) <= set(tool.parameters["properties"]))
        self.assertFalse([n for n in self.box.tools if any(w in n for w in ("order", "konto", "live", "schluessel"))])


class MemoryTest(unittest.TestCase):
    def test_remember_forget_and_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "g.jsonl"
            first = memory.remember(path, "mag  keine\nRüstungsaktien")
            self.assertEqual(memory.entries(path)[0]["text"], "mag keine Rüstungsaktien")
            memory.forget(path, first["id"])
            self.assertEqual(memory.entries(path), [])
            with self.assertRaises(ValueError):
                memory.forget(path, first["id"])
            with self.assertRaises(ValueError):
                memory.remember(path, "x" * 500)
            for i in range(memory.MAX_ENTRIES):
                memory.remember(path, f"Nr. {i}")
            with self.assertRaises(ValueError):
                memory.remember(path, "einer zu viel")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)


class ThinkerTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = home_in(folder.name)

    def test_round_acts_logs_and_only_proposes_settings(self):
        note = notes.add(self.home.notes, "AAPL", "Warum hier kein Kauf?")
        provider = Script(
            [Text("Ich sehe nach."), ToolCall("1", "depot", {}), ToolCall("2", "notiz_beantworten", {"id": note["id"], "antwort": "Trend fehlte."})],
            [ToolCall("3", "stellschraube_setzen", {"name": "mathe.gewicht", "wert": "0.5", "symbol": "TSLA", "grund": "schwankt stark"}),
             ToolCall("4", "einstellungen_vorschlagen", {"verlustgrenze_pct": 20, "begruendung": "bisher keine Bremse"})],
            [Text("TSLA halbiert, "), Text("Rest gelassen.")])
        report = thinker.run(self.home, provider, fake_bars(self.home))
        self.assertEqual(report["bericht"], "TSLA halbiert, Rest gelassen.")
        self.assertEqual([d["werkzeug"] for d in report["getan"]],
                         ["notiz_beantworten", "stellschraube_setzen", "einstellungen_vorschlagen"])
        self.assertEqual(settings.read(self.home.config).max_loss_pct, 0)
        self.assertEqual(load_pending(self.home).new.max_loss_pct, 20)
        self.assertEqual(tuning.value_of(tuning.default_path(self.home.state), "mathe.gewicht", "TSLA"), 0.5)
        again = Script([Text("Nichts zu tun.")])
        thinker.run(self.home, again)
        self.assertIn("TSLA halbiert", again.history[0][1])  # kennt seinen letzten Bericht

    def test_daily_round_is_off_by_default_and_never_raises(self):
        with mock.patch.object(thinker, "run") as run:
            thinker.daily(self.home.config, self.home.state)
            run.assert_not_called()
            self.home.config.write_text('[thinker]\nenabled = true\nprovider = "anthropic"\n')
            run.side_effect = RuntimeError("kaputt")
            thinker.daily(self.home.config, self.home.state)
            run.assert_called_once()

    def test_paid_brain_is_not_used_without_being_asked(self):
        self.home.config.write_text('[brain]\nprovider = "anthropic"\nmodel = "x"\n[thinker]\nenabled = true\n')
        with mock.patch.object(present, "local_models", lambda: []), mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-api-0000"}):
            self.assertEqual(thinker.who(self.home), ("", ""))
            self.assertIn("keine KI bereit", thinker.run(self.home)["fehler"])


class TunedProfileTest(unittest.TestCase):
    def test_knobs_only_make_position_and_stop_smaller(self):
        from trbstfa.risk_profile import profile
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "s.jsonl"
            base = profile(5)
            self.assertEqual(tuning.tuned_profile(base, path, "AAPL"), base)
            for key, value in (("mathe.gewicht", 1.5), ("mathe.stop_faktor", 1.2)):
                with self.assertRaises(ValueError):
                    tuning.set_value(path, key, value, "zu viel")
            tuning.set_value(path, "mathe.gewicht", 0.5, "x", symbol="AAPL")
            tuning.set_value(path, "mathe.stop_faktor", 0.5, "x")
            own, other = (tuning.tuned_profile(base, path, s) for s in ("AAPL", "KO"))
            self.assertEqual((own.max_position_pct, other.max_position_pct), (base.max_position_pct / 2, base.max_position_pct))
            self.assertEqual(other.stop_pct, base.stop_pct / 2)


class LocalProviderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = home_in(folder.name)
        self.box = Toolbox(self.home, fake_bars(self.home))

    def test_streams_text_and_split_tool_call(self):
        first = sse({"choices": [{"delta": {"content": "Ich "}}]}, {"choices": [{"delta": {"content": "schaue."}}]},
                    {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "c1", "function": {"name": "kurse", "arguments": '{"sym'}}]}}]},
                    {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": 'bol": "AAPL"}'}}]}, "finish_reason": "tool_calls"}]})
        with FakeServer(first, sse({"choices": [{"delta": {"content": "Fertig"}, "finish_reason": "stop"}]})) as server:
            session = Session(providers.LocalProvider("qwen", f"{server.url}/v1"), self.box)
            events = list(session.send("Apple?"))
        self.assertEqual("".join(e.text for e in events if isinstance(e, Text)), "Ich schaue.Fertig")
        self.assertTrue(next(e for e in events if isinstance(e, ToolFinished)).ok)
        sent = json.loads(server.requests[1]["body"])
        self.assertEqual([m["role"] for m in sent["messages"]], ["system", "user", "assistant", "tool"])
        self.assertEqual(sent["messages"][3]["tool_call_id"], "c1")

    def test_errors_are_explained(self):
        with FakeServer((404, "application/json", b'{"error": {"message": "model not found"}}')) as server:
            failure = list(Session(providers.LocalProvider("qwen", f"{server.url}/v1"), self.box).send("x"))[-1]
        self.assertIn("ollama pull qwen", failure.hint)
        failure = list(Session(providers.LocalProvider("qwen", "http://127.0.0.1:9/v1"), self.box).send("x"))[-1]
        self.assertIn("nicht erreichbar", failure.message)

    def test_long_history_is_cut_at_a_user_message(self):
        p = providers.LocalProvider("m", "http://127.0.0.1:1")
        for i in range(5):
            p.history += [{"role": "user", "content": f"{i}" * 20_000}, {"role": "assistant", "content": "ok"}]
        window = p._window()
        self.assertEqual(window[0]["role"], "user")
        self.assertLess(len(json.dumps(window)), providers.KEEP_CHARS)
        self.assertEqual(window[-2:], p.history[-2:])


    def test_memory_survives_a_long_talk(self):
        memory.remember(self.home.memory, "keine Waffenaktien")
        provider = providers.LocalProvider("m", "http://127.0.0.1:1")
        session = Session(provider, self.box)
        with mock.patch.object(providers, "sse", side_effect=lambda *a: iter([{"choices": [{"delta": {"content": "x" * 9000}, "finish_reason": "stop"}]}])) as call:
            for i in range(20):
                self.assertIsInstance(list(session.send(f"Frage {i}"))[-1], Done)
                sent = json.dumps(call.call_args.args[2]["messages"][1:], ensure_ascii=False)
                self.assertEqual(sent.count("keine Waffenaktien"), 1)
        self.assertNotIn("Frage 3", sent)  # der Anfang ist wirklich weg


class FakeLogin:
    signed_in = True

    def token(self):
        return "tok"


class ChatGPTProviderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = home_in(folder.name)
        self.box = Toolbox(self.home, fake_bars(self.home))

    def provider(self, server, model="gpt-x"):
        p = providers.ChatGPTProvider(model, login=FakeLogin())
        p.API = f"{server.url}/v1"
        return p

    def test_round_trip_without_storage(self):
        think = {"type": "reasoning", "id": "r1", "summary": [], "encrypted_content": "geheim"}
        bare = {"type": "reasoning", "id": "r2", "summary": []}
        call = {"type": "function_call", "call_id": "c1", "name": "depot", "namespace": "trbstfa", "arguments": "{}"}
        text = {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "Leer."}]}
        with FakeServer((200, "application/json", b'{"models": [{"slug": "a", "visibility": "hide"}, {"slug": "gpt-x", "visibility": "list"}]}'),
                        sse({"type": "response.completed", "response": {"output": [think, bare, call]}}, done=False),
                        sse({"type": "response.output_text.delta", "delta": "Leer."},
                            {"type": "response.completed", "response": {"output": [text]}}, done=False)) as server:
            provider = self.provider(server, "")
            events = list(Session(provider, self.box).send("Stand?"))
        self.assertEqual(provider.label, "gpt-x")
        self.assertIn(Text("Leer."), events)
        first, second = (json.loads(r["body"]) for r in server.requests[1:])
        self.assertEqual((first["store"], first["stream"], first["tools"][0]["type"]), (False, True, "namespace"))
        self.assertEqual(server.requests[1]["headers"]["authorization"], "Bearer tok")
        for forbidden in ("temperature", "previous_response_id", "max_output_tokens", "metadata", "user"):
            self.assertNotIn(forbidden, first)
        self.assertEqual([i["type"] for i in second["input"]], ["message", "reasoning", "function_call", "function_call_output"])

    def test_limit_and_broken_stream(self):
        limit = json.dumps({"error": {"code": "subscription_sharing_usage_limit_exceeded", "message": "x"}}).encode()
        with FakeServer((429, "application/json", limit), sse({"type": "response.output_text.delta", "delta": "Hal"}, done=False)) as server:
            session = Session(self.provider(server), self.box)
            self.assertIn("Kontingent", list(session.send("x"))[-1].message)
            self.assertIn("unvollständig", list(session.send("x"))[-1].message)
        self.assertEqual(session.provider.history, [])


class LaunchTest(unittest.TestCase):
    def test_claude_and_codex_get_only_our_tools(self):
        home = Home(Path("/x/config.toml"), Path("/x/state"))
        claude = launch.command("claude", home, "/x/system.md", ["Hallo"])
        self.assertEqual(claude[claude.index("--tools") + 1], "")
        self.assertIn("--strict-mcp-config", claude)
        server = json.loads(claude[claude.index("--mcp-config") + 1])["mcpServers"]["trbstfa"]
        self.assertEqual(server["args"][-4:], ["--config", "/x/config.toml", "--state", "/x/state"])
        self.assertNotIn("--dangerously-skip-permissions", claude)
        self.assertTrue(json.loads(claude[claude.index("--settings") + 1])["disableAllHooks"])
        codex = launch.command("codex", home, "/x/system.md", [])
        self.assertIn("features.shell_tool=false", codex)
        self.assertEqual(codex[codex.index("--sandbox") + 1], "read-only")


if __name__ == "__main__":
    unittest.main()
