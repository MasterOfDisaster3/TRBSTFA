"""Anbindungen, die Zusatzpakete brauchen: ChatGPT-Anmeldung, Claude API, MCP-Server. Alles gegen nachgebaute Server."""

import asyncio
import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from importlib.util import find_spec
from pathlib import Path
from unittest import mock

from test_assistant import FakeServer, fake_bars, home_in

from trbstfa import settings
from trbstfa.assistant import chatgpt_login, providers
from trbstfa.assistant.session import ProviderError, Session, Text, ToolFinished
from trbstfa.assistant.tools import Toolbox, load_pending


def body(**values):
    return 200, "application/json", json.dumps(values).encode()


@unittest.skipUnless(find_spec("jwt") and find_spec("cryptography"), "braucht pyjwt[crypto]")
class ChatGPTLoginTest(unittest.TestCase):
    def setUp(self):
        from cryptography.hazmat.primitives.asymmetric import rsa
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "c" / "chatgpt.json"
        self.login = chatgpt_login.Login(self.path)
        self.key = rsa.generate_private_key(65537, 2048)

    def id_token(self, nonce, aud="oaiapp_1", **more):
        import jwt
        now = int(time.time())
        return jwt.encode({"iss": chatgpt_login.ISSUER, "aud": aud, "sub": "u", "iat": now, "exp": now + 600, "nonce": nonce,
                           "email": "a@b.c", **more}, self.key, algorithm="RS256")

    def sign_in(self, server, tamper=None, nonce=None):
        """Spielt den Browser: liest die Anmeldeadresse und ruft die Rückmeldung auf."""
        seen = {}

        def browser(url):
            q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).items()}
            seen.update(q)
            token = self.id_token(nonce or q["nonce"])
            server.answers.append(body(access_token="at1", refresh_token="rt1", id_token=token, expires_in=3600))
            answer = {"code": "abc", "state": q["state"], "client_id": "oaiapp_1", **(tamper or {})}

            def call():
                for query in ({"code": "böse", "state": "falsch"}, answer):  # die fremde Rückmeldung darf nichts auslösen
                    try:
                        urllib.request.urlopen(f"{q['redirect_uri']}?{urllib.parse.urlencode(query)}", timeout=5).read()
                    except urllib.error.HTTPError as exc:
                        self.assertEqual(exc.code, 404)
            threading.Thread(target=call, daemon=True).start()
        with mock.patch.object(chatgpt_login, "TOKEN", f"{server.url}/token"), \
                mock.patch.object(chatgpt_login, "_signing_key", lambda _: self.key.public_key()):
            account = self.login.sign_in(show=lambda _: None, open_browser=browser, timeout=10)
        return account, seen

    def test_sign_in_stores_privately_and_reuses_the_issued_client(self):
        with FakeServer() as server:
            account, first = self.sign_in(server)
            self.assertEqual(account, "a@b.c")
            self.assertEqual(self.login.token(), "at1")
            _, second = self.sign_in(server)
        self.assertEqual((first["client_id"], first["agent_name_hint"]), ("dynamic_agent_client", "TRB-STFA"))
        self.assertEqual(second["client_id"], "oaiapp_1")
        self.assertNotIn("agent_name_hint", second)
        self.assertEqual(first["ext_agent_host_id"], second["ext_agent_host_id"])
        self.assertTrue(first["redirect_uri"].startswith("http://127.0.0.1:"))
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        sent = {k: v[0] for k, v in urllib.parse.parse_qs(server.requests[0]["body"].decode()).items()}
        self.assertEqual((sent["grant_type"], sent["client_id"], sent["code"]), ("authorization_code", "oaiapp_1", "abc"))

    def test_foreign_or_denied_answers_are_refused(self):
        with FakeServer() as server:
            with self.assertRaisesRegex(ProviderError, "gehört nicht"):
                self.sign_in(server, nonce="andere")
            self.assertFalse(self.login.signed_in)
            with self.assertRaisesRegex(ProviderError, "unerwartete Kennung"):
                self.sign_in(server, tamper={"client_id": "oaiapp_fremd"})

    def test_refresh_rotates_and_expired_login_keeps_only_the_client(self):
        self.login._write({"client_id": "oaiapp_1", "host_id": "h", "refresh_token": "rt1", "access_token": "alt", "expires_at": time.time() + 100})
        gone = (400, "application/json", b'{"error": "invalid_grant"}')
        with FakeServer(body(access_token="at2", refresh_token="rt2", expires_in=3600), gone) as server, \
                mock.patch.object(chatgpt_login, "TOKEN", f"{server.url}/token"):
            self.assertEqual(self.login.token(), "at2")
            saved = json.loads(self.path.read_text())
            self.assertEqual(saved["refresh_token"], "rt2")
            self.login._write({**saved, "expires_at": 0})
            with self.assertRaisesRegex(ProviderError, "abgelaufen"):
                self.login.token()
        self.assertEqual(set(json.loads(self.path.read_text())), {"client_id", "host_id"})
        self.assertFalse(self.login.signed_in)

    def test_sign_out_deletes_even_offline(self):
        self.login._write({"client_id": "c", "refresh_token": "r"})
        with mock.patch.object(chatgpt_login, "DISCOVERY", "http://127.0.0.1:9/x"):
            self.login.sign_out()
        self.assertFalse(self.path.exists())


def claude_stream(*blocks, stop="end_turn"):
    events = [{"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "content": [],
                                                    "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}}]
    for i, (start, delta) in enumerate(blocks):
        events += [{"type": "content_block_start", "index": i, "content_block": start}, {"type": "content_block_delta", "index": i, "delta": delta},
                   {"type": "content_block_stop", "index": i}]
    events += [{"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 5}}, {"type": "message_stop"}]
    return 200, "text/event-stream", "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()


@unittest.skipUnless(find_spec("anthropic"), "braucht anthropic")
class ClaudeProviderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        home = home_in(folder.name)
        self.box = Toolbox(home, fake_bars(home))

    def session(self, server):
        import anthropic
        client = anthropic.Anthropic(api_key="test", base_url=server.url, max_retries=0)
        return Session(providers.ClaudeProvider(client=client), self.box)

    def test_tool_round_trip_keeps_blocks_unchanged(self):
        with FakeServer(claude_stream(({"type": "thinking", "thinking": "", "signature": ""}, {"type": "signature_delta", "signature": "sig"}),
                                      ({"type": "tool_use", "id": "t1", "name": "depot", "input": {}}, {"type": "input_json_delta", "partial_json": "{}"}),
                                      stop="tool_use"),
                        claude_stream(({"type": "text", "text": ""}, {"type": "text_delta", "text": "Noch leer."}))) as server:
            events = list(self.session(server).send("Stand?"))
        self.assertIn(Text("Noch leer."), events)
        self.assertTrue(next(e for e in events if isinstance(e, ToolFinished)).ok)
        first, second = (json.loads(r["body"]) for r in server.requests)
        self.assertEqual((first["model"], first["output_config"], first["fallbacks"]), ("claude-opus-5-6", {"effort": "medium"}, "default"))
        self.assertNotIn("temperature", first)
        self.assertEqual(second["messages"][0], first["messages"][0])  # nur angehängt
        assistant, result = second["messages"][1], second["messages"][2]
        self.assertEqual(assistant["content"][0]["signature"], "sig")
        self.assertEqual((result["content"][0]["type"], result["content"][0]["tool_use_id"]), ("tool_result", "t1"))

    def test_refusal_and_rejected_key(self):
        denied = (401, "application/json", b'{"type": "error", "error": {"type": "authentication_error", "message": "x"}}')
        with FakeServer(claude_stream(stop="refusal"), denied) as server:
            session = self.session(server)
            self.assertIn("abgelehnt", list(session.send("x"))[-1].message)
            self.assertIn("ant auth login", list(session.send("x"))[-1].hint)
        self.assertEqual(session.provider.history, [])


@unittest.skipUnless(find_spec("mcp"), "braucht mcp")
class McpServerTest(unittest.TestCase):
    def test_tools_over_mcp_and_settings_wait_for_the_human(self):
        from mcp import Client
        from trbstfa.assistant.mcp_server import build

        async def main(home):
            async with Client(build(home, Toolbox(home, fake_bars(home)))) as client:
                tools = {t.name: t for t in (await client.list_tools()).tools}
                good = await client.call_tool("einstellungen_vorschlagen", {"risikostufe": 9, "begruendung": "Wunsch"})
                bad = await client.call_tool("kurse", {})
                return tools, good, bad
        with tempfile.TemporaryDirectory() as folder:
            home = home_in(folder)
            tools, good, bad = asyncio.run(main(home))
            self.assertEqual(settings.read(home.config).risk_level, 5)
            self.assertEqual(load_pending(home).new.risk_level, 9)
        self.assertEqual(set(tools), set(Toolbox(home).tools))
        self.assertTrue(tools["depot"].annotations.read_only_hint)
        self.assertFalse(tools["stellschraube_setzen"].annotations.read_only_hint)
        self.assertIn("trbstfa confirm", good.content[0].text)
        self.assertTrue(bad.is_error)


if __name__ == "__main__":
    unittest.main()
