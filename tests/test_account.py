"""Einstellungen, Zugänge und Gedächtnis, wie die App sie benutzt."""

import io
import json
import os
import stat
import subprocess
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from trbstfa import data, notify, settings, vault
from trbstfa.account import Account
from trbstfa.assistant import memory, present, thinker
from trbstfa.assistant.home import Home
from trbstfa.assistant.anbieter import Anbieter
from trbstfa.assistant.providers import ChatConfig, OpenAIProvider, create
from trbstfa.assistant.session import Done, Failure, Provider, ProviderError, Session, Text, ToolCall
from trbstfa.assistant.tools import Toolbox

CLAUDE_KEY = "sk-ant-api03-" + "a1B2" * 10
OPENAI_KEY = "sk-proj-" + "Zz9_" * 10


class Reply(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def answer(body, status=200):
    """Ersatz für urlopen. Merkt sich die Anfragen."""
    def urlopen(request, timeout=None):
        urlopen.requests.append(request)
        if status != 200:
            raise urllib.error.HTTPError("https://example.org", status, "nein", {}, io.BytesIO(b"{}"))
        return Reply(json.dumps(body).encode())
    urlopen.requests = []
    return mock.patch("urllib.request.urlopen", urlopen), urlopen


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "state").mkdir()
        self.home = Home(self.root / "config.toml", self.root / "state")
        clean = {k: v for k, v in os.environ.items() if k not in {a.env for a in vault.ACCESS.values()}}
        env = mock.patch.dict(os.environ, clean | {"TRBSTFA_KEYSTORE": str(self.root / "privat" / "schluessel.json")}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        vault._known.clear()
        self.addCleanup(vault._known.clear)
        self.account = Account(self.home)

    def depot(self):
        (self.home.state / "runner.json").write_text(json.dumps({"start_capital": 10_000.0, "start_date": "2026-12-20"}))
        (self.home.state / "broker.json").write_text(json.dumps({"cash": 10_000.0}))


class Trading(Base):
    def test_reading_without_any_file(self):
        d = self.account.lesen()
        self.assertEqual(d["handel"]["risikostufe"], 5)
        self.assertEqual([s["stufe"] for s in d["handel"]["stufen"]], list(range(1, 11)))
        self.assertEqual([p["status"] for p in d["plattformen"]], ["aktiv", "geplant", "geplant"])
        self.assertIsNone(d["denker"]["letzter"])
        json.dumps(d)

    def test_only_named_values_change(self):
        self.assertTrue(self.account.handel_aendern({"verlustgrenze_pct": "12,5"})["ok"])
        self.assertTrue(self.account.handel_aendern({"horizont_tage": 90})["ok"])
        s = settings.read(self.home.config)
        self.assertEqual((s.risk_level, s.horizon_days, s.max_loss_pct), (5, 90, 12.5))
        self.assertTrue(self.account.lesen()["handel"]["horizont_ende"])

    def test_high_risk_needs_a_second_yes(self):
        first = self.account.handel_aendern({"risikostufe": 8})
        self.assertFalse(first["ok"])
        self.assertIn("Totalverlust", first["warnung"])
        self.assertEqual(settings.read(self.home.config).risk_level, 5)
        self.assertTrue(self.account.handel_aendern({"risikostufe": 8}, True)["ok"])
        self.assertTrue(self.account.handel_aendern({"risikostufe": 7})["ok"], "weniger Risiko braucht keine Warnung")
        self.assertTrue(self.account.handel_aendern({"verlustgrenze_pct": 20})["ok"], "andere Werte auch nicht")

    def test_bad_values_change_nothing(self):
        for werte in ({"risikostufe": 11}, {"risikostufe": 5.5}, {"risikostufe": "viel"}, {"verlustgrenze_pct": 200}, {"horizont_tage": -1},
                      {"trading_stage": "live"}, {"risikostufe": "nan"}, {"horizont_tage": "inf"}, {"startkapital": "nan"}):
            self.assertFalse(self.account.handel_aendern(werte)["ok"], werte)
        self.assertFalse(self.home.config.exists())

    def test_start_capital_is_fixed_once_the_depot_exists(self):
        self.assertTrue(self.account.handel_aendern({"startkapital": 5000})["ok"])
        self.depot()
        self.assertFalse(self.account.handel_aendern({"startkapital": 7000})["ok"])
        d = self.account.lesen()
        self.assertEqual((d["handel"]["startkapital"], d["handel"]["startkapital_fest"], d["profil"]["seit"]), (10_000.0, True, "2026-12-20"))

    def test_name_stays_out_of_state_and_away_from_the_model(self):
        self.account.profil_aendern({"name": "  Erika  Muster "})
        self.assertEqual(self.account.lesen()["profil"]["name"], "Erika Muster")
        self.assertEqual(list(self.home.state.iterdir()), [])
        self.assertNotIn("Erika", Toolbox(self.home).call("einstellungen_ansehen", {})[0])


class Thinker(Base):
    def test_daily_round_needs_a_model(self):
        with mock.patch.object(present, "local_models", lambda: []):
            self.assertFalse(self.account.denker_aendern({"taeglich": True})["ok"])
            with answer({})[0]:
                self.account.schluessel_setzen("anthropic", CLAUDE_KEY)
            self.assertFalse(self.account.denker_aendern({"taeglich": True})["ok"])  # ein Schlüssel allein schaltet nichts Bezahltes ein
            Anbieter(self.home).schalten("anthropic", True)
            on = self.account.denker_aendern({"taeglich": True})
            self.assertTrue(on["ok"])
            self.assertIn("Kostet nach Verbrauch", on["hinweis"])
            self.assertTrue(thinker.enabled(self.home))
            self.assertTrue(self.account.denker_aendern({"taeglich": False})["ok"])
            self.assertFalse(thinker.enabled(self.home))

    def test_memory(self):
        self.assertTrue(self.account.merken("Lieber wenige große Positionen.")["ok"])
        self.assertFalse(self.account.merken(f"Schlüssel {CLAUDE_KEY}")["ok"])
        entry, = self.account.lesen()["gedaechtnis"]
        self.assertTrue(self.account.vergessen(entry["id"])["ok"])
        self.assertFalse(self.account.vergessen(entry["id"])["ok"])
        self.assertEqual(memory.entries(self.home.memory), [])


class Keys(Base):
    def access(self, id):
        return next(z for z in self.account.lesen()["zugaenge"] if z["id"] == id)

    def test_store_check_and_delete(self):
        patch, net = answer({"data": []})
        with patch:
            r = self.account.schluessel_setzen("anthropic", f" {CLAUDE_KEY}\n")
        self.assertTrue(r["ok"])
        self.assertIn("funktioniert", r["hinweis"])
        self.assertEqual(net.requests[0].get_header("X-api-key"), CLAUDE_KEY)
        self.assertEqual(vault.lookup("ANTHROPIC_API_KEY"), CLAUDE_KEY)
        path = self.root / "privat" / "schluessel.json"
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        shown = json.dumps([r, self.account.lesen()], ensure_ascii=False)
        self.assertNotIn(CLAUDE_KEY, shown)
        self.assertEqual(self.access("anthropic")["ende"], CLAUDE_KEY[-4:])
        self.assertTrue(self.account.schluessel_loeschen("anthropic")["ok"])
        self.assertFalse(self.access("anthropic")["gesetzt"])
        self.assertEqual(vault.lookup("ANTHROPIC_API_KEY"), "")

    def test_rejected_key_is_not_stored(self):
        with answer({}, 401)[0]:
            r = self.account.schluessel_setzen("openai", OPENAI_KEY)
        self.assertFalse(r["ok"])
        self.assertFalse(self.access("openai")["gesetzt"])
        with answer({"code": 401, "status": "error"})[0]:  # Twelve Data meldet Fehler mit Status 200
            self.assertFalse(self.account.schluessel_setzen("twelvedata", "0123456789abcdef")["ok"])

    def test_unreachable_provider_stores_but_says_so(self):
        with answer({}, 503)[0]:
            r = self.account.schluessel_setzen("openai", OPENAI_KEY)
        self.assertTrue(r["ok"])
        self.assertIn("ungeprüft", r["hinweis"])

    def test_wrong_keys_never_reach_the_network(self):
        patch, net = answer({})
        with patch:
            for id, value in (("anthropic", OPENAI_KEY), ("anthropic", "sk-ant-oat01-" + "x" * 40), ("openai", CLAUDE_KEY), ("openai", "sk-or-v1-" + "a" * 40),
                              ("twelvedata", "ab cd ef gh ij"), ("twelvedata", 'abc"; delete-keychain'), ("ntfy", "kurz"), ("anthropic", ""), ("bank", "x" * 20)):
                r = self.account.schluessel_setzen(id, value)
                self.assertFalse(r["ok"], id)
                if value:
                    self.assertNotIn(value, json.dumps(r))
        self.assertEqual(net.requests, [])

    def test_environment_wins(self):
        with answer({})[0]:
            self.account.schluessel_setzen("twelvedata", "abgelegt0123456789")
        with mock.patch.dict(os.environ, {"TRBSTFA_TWELVEDATA_KEY": "umgebung0123456789"}):
            self.assertEqual(vault.lookup("TRBSTFA_TWELVEDATA_KEY"), "umgebung0123456789")
            self.assertEqual(self.access("twelvedata")["quelle"], "Umgebungsvariable")
            self.assertIn("gilt weiter", self.account.schluessel_loeschen("twelvedata")["hinweis"])
        self.assertFalse(self.access("twelvedata")["gesetzt"])

    def test_bot_uses_stored_keys(self):
        self.account.schluessel_setzen("ntfy", "mein-langes-thema-4711")
        self.assertEqual(self.access("ntfy")["ende"], "", "vom Thema verrät schon das Ende zu viel")
        patch, net = answer({})
        with patch:
            self.assertTrue(notify.push("Titel", "Text"))
            self.assertTrue(self.account.schluessel_pruefen("ntfy")["ok"])
        self.assertEqual(net.requests[0].full_url, "https://ntfy.sh/mein-langes-thema-4711")
        with self.assertRaises(RuntimeError):
            data.fetch_twelvedata("AAPL")


class Keychain(Base):
    """Der Mac-Weg gegen ein nachgestelltes security."""

    def setUp(self):
        super().setUp()
        self.items, self.calls, self.locked = {}, [], False
        for p in (mock.patch.object(vault, "_keychain", lambda: True), mock.patch.object(vault.subprocess, "run", self.security),
                  mock.patch.object(vault, "_blocked", 0.0)):
            p.start()
            self.addCleanup(p.stop)

    def security(self, argv, input=None, **_):
        self.calls.append(argv)
        done = lambda code, out="": subprocess.CompletedProcess(argv, code, out, "")
        if self.locked:
            raise subprocess.TimeoutExpired(argv, 10)
        if argv[1] == "-i":
            w = input.split()
            self.items[w[w.index("-a") + 1]] = w[w.index("-w") + 1]
            return done(0)
        env = argv[argv.index("-a") + 1]
        if env not in self.items:
            return done(44)
        if argv[1] == "delete-generic-password":
            del self.items[env]
            return done(0)
        return done(0, self.items[env] + "\n")

    def test_key_never_appears_in_the_process_list(self):
        access = vault.ACCESS["anthropic"]
        vault.store(access, CLAUDE_KEY)
        self.assertEqual(vault.lookup(access.env), CLAUDE_KEY)
        self.assertFalse(any(CLAUDE_KEY in part for argv in self.calls for part in argv))
        self.assertTrue(vault.remove(access))
        self.assertFalse(vault.remove(access))

    def test_locked_keychain_does_not_hold_up_trading(self):
        self.locked = True
        self.assertEqual([vault.lookup("TRBSTFA_TWELVEDATA_KEY") for _ in range(5)], [""] * 5)
        self.assertEqual(len(self.calls), 1)
        z = next(z for z in self.account.lesen()["zugaenge"] if z["id"] == "openai")
        self.assertIn("antwortet nicht", z["hinweis"])
        self.assertFalse(self.account.schluessel_loeschen("openai")["ok"])


class Fake(Provider):
    label = billing = "Test"

    def __init__(self):
        super().__init__()
        self.seen = []

    def add_user(self, text):
        self.seen.append(text)
        self.history.append(text)

    def add_results(self, results):
        pass

    def stream(self):
        yield Text("ja")
        yield Done()


class Talking(Base):
    def test_keys_never_reach_the_model(self):
        provider = Fake()
        events = list(Session(provider, Toolbox(self.home)).send(f"nimm {CLAUDE_KEY} dafür"))
        self.assertIsInstance(events[0], Failure)
        self.assertEqual((provider.seen, len(events)), ([], 1))
        for harmless in ("Kauf AAPL bei 180, sk-Wert egal", "Was hältst du von ASML.AS?", "trend_rsi(5, 20, 50, 80)"):
            self.assertFalse(vault.contains_secret(harmless))

    def test_model_hears_about_changed_settings(self):
        provider = Fake()
        session = Session(provider, Toolbox(self.home))
        list(session.send("hallo"))
        self.account.handel_aendern({"risikostufe": 3})
        list(session.send("und jetzt?"))
        list(session.send("und jetzt?"))
        self.assertIn("Einstellungen: Stufe 3", provider.seen[1])
        self.assertEqual(provider.seen[2], "und jetzt?")

    def test_model_sees_what_is_set_up_but_no_key(self):
        with answer({})[0]:
            self.account.schluessel_setzen("anthropic", CLAUDE_KEY)
        text, ok = Toolbox(self.home).call("einstellungen_ansehen", {})
        self.assertTrue(ok)
        self.assertEqual(json.loads(text)["zugaenge"]["Claude"], "eingerichtet")
        self.assertNotIn(CLAUDE_KEY[-4:], text)
        self.assertFalse([t for t in Toolbox(self.home).tools if "schluessel" in t or "zugang" in t])

    def test_openai_with_a_key(self):
        with self.assertRaises(ProviderError):
            create(ChatConfig("openai", "gpt-6.2-sol"))
        rows = [{"id": i, "created": n} for n, i in enumerate(("gpt-6-luna", "gpt-6.2-sol", "gpt-6.3-pro", "gpt-6-audio", "whisper-1", "gpt-6.3-astra"))]
        with answer({"data": rows})[0]:
            self.account.schluessel_setzen("openai", OPENAI_KEY)
            self.assertEqual(present.openai_models(), ["gpt-6.3-astra", "gpt-6.2-sol", "gpt-6-luna"])
        provider = create(ChatConfig("openai", "gpt-6.2-sol"))
        self.assertIsInstance(provider, OpenAIProvider)
        provider.tools = list(Toolbox(self.home).tools.values())
        provider.add_user("Stand?")
        sent = {}

        def sse(url, headers, payload, timeout=300.0):
            sent.update(url=url, headers=headers, payload=payload)
            call = {"type": "function_call", "call_id": "c1", "name": "depot", "arguments": "{}"}
            yield {"type": "response.output_item.done", "item": call}
            yield {"type": "response.completed", "response": {"output": [call]}}
        with mock.patch("trbstfa.assistant.providers.sse", sse):
            events = list(provider.stream())
        self.assertEqual(events[0], ToolCall("c1", "depot", {}))
        self.assertEqual(sent["headers"], {"authorization": f"Bearer {OPENAI_KEY}"})
        self.assertEqual({t["type"] for t in sent["payload"]["tools"]}, {"function"})


if __name__ == "__main__":
    unittest.main()
