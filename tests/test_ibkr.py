import contextlib
import importlib.util
import inspect
import io
import json
import logging
import re
import sys
import unittest
from datetime import timezone
from pathlib import Path
from unittest import mock

from trbstfa.broker.base import BrokerError, BrokerOffline
from trbstfa.broker.ibkr import IBKRBroker
from trbstfa.fees import FeeModel
from trbstfa.models import Order, Side

HAS_IB = importlib.util.find_spec("ib_async") is not None
if HAS_IB:
    sys.path.insert(0, str(Path(__file__).parent))
    from fake_ib import ACCOUNT, FakeGateway, FakeIB
    import ib_async

SOURCE = Path(inspect.getfile(IBKRBroker)).read_text(encoding="utf-8")


def buy(quantity=10, symbol="AAA", stop=90.0, target=130.0, limit=None, reason="Signal"):
    return Order(symbol, Side.BUY, quantity, limit, stop, target, reason)


def sell(quantity=10, symbol="AAA", reason="Verkaufssignal"):
    return Order(symbol, Side.SELL, quantity, None, None, None, reason)


class OhnePaketTest(unittest.TestCase):
    def test_echtgeld_ports_vor_dem_verbinden_abgelehnt(self):
        for port in (4001, 7496, "4001"):
            made = []
            with self.assertRaisesRegex(BrokerError, "Echtgeld"):
                IBKRBroker({}, FeeModel(), 1000, port=port, make_ib=lambda: made.append(1))
            self.assertEqual(made, [])

    def test_fehlendes_paket_nennt_den_befehl(self):
        with mock.patch.dict(sys.modules, {"ib_async": None}):
            with self.assertRaisesRegex(BrokerError, re.escape('pip install "trbstfa[ibkr]"')):
                IBKRBroker({}, FeeModel(), 1000)

    def test_nur_ein_aufruf_von_placeorder_und_kein_host_parameter(self):
        self.assertEqual(SOURCE.count("placeOrder("), 1)
        self.assertNotIn("host", inspect.signature(IBKRBroker).parameters)
        self.assertNotIn("environ", SOURCE)


@unittest.skipUnless(HAS_IB, "ib_async ist nicht installiert (pip install \"trbstfa[ibkr]\")")
class Basis(unittest.TestCase):
    def setUp(self):
        self.gw = FakeGateway()
        self.gw.prices = {"AAA": 100.0, "BBB": 50.0, "BRK B": 100.0}
        self.saved: list[dict] = []

    def broker(self, data=None, budget=10_000, **kwargs):
        kwargs.setdefault("wait", 0.1)
        broker = IBKRBroker(data or {}, FeeModel(), budget, make_ib=lambda: FakeIB(self.gw), save=self.saved.append, **kwargs)
        broker.update_price("AAA", self.gw.prices["AAA"])
        return broker

    def restart(self, broker, data=None):
        broker.close()
        return IBKRBroker(json.loads(json.dumps(data or broker.to_state())), FeeModel(), 10_000, make_ib=lambda: FakeIB(self.gw),
                          save=self.saved.append, wait=0.1)

    def held(self):
        broker = self.broker()
        broker.place_order(buy())
        return broker

    def protection(self):
        return sorted((r.order.orderType, int(r.order.totalQuantity)) for r in self.gw.live() if r.order.action == "SELL"
                      and r.order.clientId and ":verkauf:" not in r.order.orderRef)


class SicherheitTest(Basis):
    def test_nur_genau_ein_papierkonto(self):
        for accounts in (["U1234567"], ["DU1234567", "DU7654321"], [], ["DUX12"], ["DU123\n"]):
            self.gw.accounts = accounts
            ib = FakeIB(self.gw)
            with self.assertRaises(BrokerError) as caught:
                IBKRBroker({}, FeeModel(), 1000, make_ib=lambda: ib)
            self.assertFalse(ib.isConnected())
            self.assertNotRegex(str(caught.exception), r"\d{4}")
        self.assertEqual(self.gw.sent, [])

    def test_host_fest_und_konto_an_jeder_order(self):
        self.held()
        self.assertEqual(self.gw.connects, [("127.0.0.1", 4002, 17)])
        self.assertEqual({o.account for o in self.gw.sent}, {ACCOUNT})

    def test_konto_wird_vor_jeder_order_neu_geprueft(self):
        for accounts in (["U1234567"], ["DU9999999"]):
            self.gw.accounts = [ACCOUNT]
            broker = self.broker()
            self.gw.accounts = accounts
            with self.assertRaises(BrokerError):
                broker.place_order(buy())
            self.assertEqual(self.gw.sent, [])

    def test_kontonummer_nirgends(self):
        self.gw.reject = "Test"
        broker = self.broker()
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(BrokerError) as caught:
            logging.getLogger("ib_async.wrapper").error("Konto %s", ACCOUNT)
            broker.place_order(buy())
        self.assertIn("[Konto]", str(caught.exception))
        for text in (str(caught.exception), stderr.getvalue(), repr(broker), json.dumps(broker.to_state()), json.dumps(self.saved)):
            self.assertNotIn(ACCOUNT, text)
        self.assertFalse(logging.getLogger("ib_async").propagate)

    def test_eigene_order_einer_anderen_verbindung_wird_nicht_angefasst(self):
        broker = self.held()
        for record in self.gw.live():
            record.order.clientId = 99
        again = self.restart(broker)
        again.update_price("AAA", 100.0)
        with self.assertRaises(BrokerError):
            again.place_order(sell())
        self.assertEqual(len(self.gw.sent), 3)

    def test_keine_verbindung(self):
        self.gw.offline = True
        with self.assertRaisesRegex(BrokerOffline, "IB Gateway starten"):
            self.broker()

    def test_nur_lese_modus(self):
        self.gw.readonly = True
        with self.assertRaisesRegex(BrokerError, "Read-Only API"):
            self.broker()

    def test_fremde_aktien_und_orders_bleiben(self):
        self.gw.stocks = {"AAA": 50, "ZZZ": 7}
        foreign = self.gw.foreign_order("AAA", ib_async.StopOrder("SELL", 50, 80))
        broker = self.broker()
        self.assertEqual(broker.positions, {})
        with self.assertRaises(BrokerError):
            broker.place_order(sell())
        broker.place_order(buy())
        broker.place_order(sell())
        self.assertEqual(self.gw.stocks, {"AAA": 50, "ZZZ": 7})
        self.assertFalse(foreign.done)
        self.assertEqual(broker.equity(), broker.cash)

    def test_kein_kredit(self):
        self.gw.dollars = 500
        with self.assertRaisesRegex(BrokerError, "Nicht genug Dollar.*nicht automatisch getauscht"):
            self.broker().place_order(buy())
        self.gw.dollars = 100_000
        with self.assertRaisesRegex(BrokerError, "Budget"):
            self.broker(budget=500).place_order(buy())
        with self.assertRaisesRegex(BrokerError, "Budget"):  # Kurs passt, erst die Gebühr sprengt es
            self.broker(budget=1003).place_order(buy())
        self.assertEqual(self.gw.sent, [])

    def test_nie_mehr_verkaufen_und_kein_leerverkauf(self):
        broker = self.held()
        broker.allow_short = True
        for order in (sell(11), sell(symbol="BBB")):
            with self.assertRaisesRegex(BrokerError, "Leerverk"):
                broker.place_order(order)
        self.assertEqual(self.protection(), [("LMT", 10), ("STP", 10)])

    def test_konto_haelt_weniger_als_das_buch(self):
        broker = self.held()
        self.gw.stocks["AAA"] = 4  # von Hand verkauft
        self.assertEqual(broker.update_price("AAA", 100.0), [])
        self.assertIn("weniger", broker.refusal("AAA"))
        self.assertEqual(broker.positions["AAA"].quantity, 10)
        self.assertEqual(self.protection(), [("LMT", 4), ("STP", 4)])
        for order in (buy(), sell(), sell(4)):
            with self.assertRaises(BrokerError):
                broker.place_order(order)
        self.gw.stocks["AAA"] = 0
        broker.update_price("AAA", 100.0)
        self.assertEqual(self.protection(), [])
        self.gw.stocks["AAA"] = 10
        broker.update_price("AAA", 100.0)
        self.assertIsNone(broker.refusal("AAA"))


class KaufTest(Basis):
    def test_bracket_und_buchung(self):
        broker = self.broker()
        fill = broker.place_order(buy())
        parent, target, stop = self.gw.sent
        self.assertEqual([o.orderType for o in self.gw.sent], ["LMT", "LMT", "STP"])
        self.assertEqual([o.tif for o in self.gw.sent], ["DAY", "GTC", "GTC"])
        self.assertEqual([o.transmit for o in self.gw.sent], [False, False, True])
        self.assertEqual({o.outsideRth for o in self.gw.sent}, {False})
        self.assertEqual({target.parentId, stop.parentId}, {parent.orderId})
        self.assertEqual((target.ocaGroup, target.ocaType), (stop.ocaGroup, 1))
        self.assertEqual(float(parent.lmtPrice), 100.3)
        self.assertRegex(parent.orderRef, r"^trbstfa:AAA:kauf:\w+$")
        self.assertEqual((fill.quantity, fill.price, fill.fees, fill.order_reason), (10, 100.0, 1.0, "Signal"))
        self.assertEqual(fill.time.tzinfo, timezone.utc)
        self.assertEqual(broker.cash, 10_000 - 1001)
        self.assertEqual(broker.positions["AAA"].stop_loss, 90.0)
        self.assertEqual(self.protection(), [("LMT", 10), ("STP", 10)])
        self.assertEqual(len(self.gw.sent), 3)  # der Schutz aus dem Bracket genügt
        self.assertEqual(self.saved[0]["auftraege"][0]["stueck"], 10)
        self.assertEqual(broker.to_state()["auftraege"], [])

    def test_limit_haelt_den_abstand_zum_ziel(self):
        broker = self.broker()
        broker.place_order(buy(stop=90.0, target=115.5))  # (115,5 + 1,5 · 90) / 2,5 = 100,2
        self.assertEqual(float(self.gw.sent[0].lmtPrice), 100.2)
        with self.assertRaisesRegex(BrokerError, "zu hoch"):
            self.broker().place_order(buy(stop=90.0, target=114.0))

    def test_etwas_spielraum_ueber_dem_kurs_und_limit_der_order(self):
        self.broker().place_order(buy(stop=90.0, target=120.0))
        self.assertEqual(float(self.gw.sent[0].lmtPrice), 100.3)
        with self.assertRaisesRegex(BrokerError, "zu hoch"):
            self.broker().place_order(buy(limit=99.0))

    def test_nachkauf_ohne_grundregel_ersetzt_den_schutz(self):
        broker = self.held()
        broker.place_order(buy(5, stop=92.0, target=105.0, reason="Nachkauf"))
        self.assertEqual(broker.positions["AAA"].quantity, 15)
        self.assertEqual(self.protection(), [("LMT", 15), ("STP", 15)])

    def test_ungueltige_orders(self):
        broker = self.broker()
        for order in (buy(0), buy(1.5), buy(stop=None), buy(target=None)):
            with self.assertRaises(BrokerError):
                broker.place_order(order)
        self.gw.unknown = {"BBB"}
        broker.update_price("BBB", 50.0)
        with self.assertRaisesRegex(BrokerError, "unbekannt"):
            broker.place_order(buy(symbol="BBB", stop=45, target=70))
        self.assertEqual(self.gw.sent, [])

    def test_kuerzel_mit_bindestrich(self):
        broker = self.broker()
        broker.update_price("BRK-B", 100.0)
        broker.place_order(buy(symbol="BRK-B"))
        self.assertEqual(self.gw.stocks["BRK B"], 10)
        self.assertEqual(broker.positions["BRK-B"].quantity, 10)

    def test_sperre_des_anwenders(self):
        broker = self.broker(refuse=lambda symbol: "Gibt es hier nicht" if symbol == "AAA" else None)
        with self.assertRaisesRegex(BrokerError, "Gibt es hier nicht"):
            broker.place_order(buy())

    def test_boerse_geschlossen(self):
        self.gw.open = False
        with self.assertRaisesRegex(BrokerError, "Die Börse ist geschlossen"):
            self.broker().place_order(buy())
        self.assertEqual(self.gw.sent, [])

    def test_teilausfuehrung(self):
        self.gw.entry_fill = 4
        broker = self.broker()
        self.assertEqual(broker.place_order(buy()).quantity, 4)
        self.assertEqual(broker.positions["AAA"].quantity, 4)
        self.assertEqual(self.protection(), [("LMT", 4), ("STP", 4)])
        self.assertEqual(self.gw.live("kauf"), [])

    def test_nichts_ausgefuehrt_und_abgelehnt(self):
        for fill, reject, text in ((0, None, "Limit"), (None, "Margin", "IBKR meldet")):
            self.gw.entry_fill, self.gw.reject = fill, reject
            broker = self.broker()
            with self.assertRaisesRegex(BrokerError, text):
                broker.place_order(buy())
            self.assertEqual((broker.positions, broker.cash, broker.pending, self.gw.live()), ({}, 10_000, [], []))

    def test_schutz_abgelehnt_pausiert_und_versucht_erneut(self):
        self.gw.entry_fill, self.gw.reject_protection = 10, True
        broker = self.broker()
        broker.place_order(buy())
        self.assertIn("kein Stop und Ziel", broker.refusal("AAA"))
        self.gw.reject_protection = False
        broker.update_price("AAA", 101.0)
        self.assertIsNone(broker.refusal("AAA"))
        self.assertEqual(self.protection(), [("LMT", 10), ("STP", 10)])

    def test_gebuehr_kommt_spaet_oder_nie(self):
        self.gw.fee_delay, self.gw.fee = 3, 2.5
        self.assertEqual(self.broker().place_order(buy()).fees, 2.5)
        self.gw.fee_delay = None
        self.assertEqual(self.broker().place_order(buy()).fees, FeeModel().commission(10, 100.0))

    def test_trailing_stop(self):
        broker = self.broker()
        broker.trail_pct = 0.1
        broker.place_order(buy(target=150.0))
        stop = self.gw.sent[-1]
        self.assertEqual((stop.orderType, float(stop.trailingPercent), float(stop.trailStopPrice)), ("TRAIL", 10.0, 90.0))
        broker.trail_pct = None
        broker.update_price("AAA", 120.0, high=125.0)
        self.assertEqual((broker.positions["AAA"].high_water, broker.positions["AAA"].stop_loss), (125.0, 112.5))
        self.assertEqual(len(self.gw.sent), 3)
        self.gw.trigger("stop", "AAA")
        self.assertEqual(broker.update_price("AAA", 110.0)[0].order_reason, "Trailing-Stop")


class VerkaufTest(Basis):
    def test_stop_und_ziel_loesen_aus(self):
        for kind, price, reason in (("stop", 90.0, "Stop-Loss"), ("ziel", 130.0, "Take-Profit")):
            self.gw.stocks, self.gw.prices["AAA"] = {}, 100.0
            broker = self.held()
            self.gw.set_price("AAA", price)
            [fill] = broker.update_price("AAA", price)
            self.assertEqual((fill.order_reason, fill.quantity, fill.price, fill.side), (reason, 10, price, Side.SELL), kind)
            self.assertEqual((broker.positions, self.gw.live()), ({}, []))
            self.assertEqual(broker.update_price("AAA", price), [])

    def test_marktverkauf(self):
        broker = self.held()
        fill = broker.place_order(sell())
        self.assertEqual((fill.order_reason, fill.quantity), ("Verkaufssignal", 10))
        self.assertEqual((self.gw.sent[-1].orderType, self.gw.sent[-1].tif), ("MKT", "DAY"))
        self.assertEqual((broker.positions, self.gw.live(), broker.pending), ({}, [], []))

    def test_teilverkauf_behaelt_schutz(self):
        broker = self.held()
        broker.place_order(sell(4))
        self.assertEqual(self.protection(), [("LMT", 6), ("STP", 6)])

    def test_stop_waehrend_des_stornierens(self):
        broker = self.held()
        self.gw.stop_on_cancel = True
        self.assertEqual(broker.place_order(sell()).order_reason, "Stop-Loss")
        self.assertNotIn("MKT", [o.orderType for o in self.gw.sent])
        self.assertEqual(self.gw.stocks["AAA"], 0)

    def test_stop_vor_dem_verkauf(self):
        broker = self.held()
        self.gw.trigger("ziel", "AAA")
        self.assertEqual(broker.place_order(sell()).order_reason, "Take-Profit")
        self.assertEqual(len(self.gw.sent), 3)

    def test_boerse_zu_storniert_nichts(self):
        broker = self.held()
        self.gw.open = False
        broker._contracts.clear()
        with self.assertRaisesRegex(BrokerError, "Die Börse ist geschlossen"):
            broker.place_order(sell())
        self.assertEqual(self.protection(), [("LMT", 10), ("STP", 10)])

    def test_verkauf_scheitert_schutz_wieder_da(self):
        broker = self.held()
        self.gw.reject = "nein"
        with self.assertRaisesRegex(BrokerError, "nicht verkauft"):
            broker.place_order(sell())
        self.assertEqual(self.protection(), [("LMT", 10), ("STP", 10)])
        self.assertEqual((broker.positions["AAA"].quantity, broker.pending), (10, []))


class AbbruchTest(Basis):
    def interrupted(self, moment):
        broker = self.broker()
        self.gw.drop = moment
        with self.assertRaises(BrokerOffline):
            broker.place_order(buy())
        self.assertEqual((broker.positions, broker.cash), ({}, 10_000))
        return broker, self.saved[-1]

    def test_naechster_lauf_bucht_nach(self):
        broker, data = self.interrupted("nach")
        again = self.restart(broker, data)
        [fill] = again.update_price("AAA", 101.0)
        self.assertEqual((fill.side, fill.quantity, fill.order_reason), (Side.BUY, 10, "Signal"))
        self.assertEqual((again.positions["AAA"].stop_loss, again.pending), (90.0, []))
        self.assertEqual(self.protection(), [("LMT", 10), ("STP", 10)])
        self.assertEqual(self.restart(again).update_price("AAA", 101.0), [])

    def test_kauf_und_stop_waehrend_der_pause(self):
        broker, data = self.interrupted("nach")
        self.gw.trigger("stop", "AAA")
        again = self.restart(broker, data)
        fills = again.update_price("AAA", 90.0)
        self.assertEqual([f.order_reason for f in fills], ["Signal", "Stop-Loss"])
        self.assertEqual(again.positions, {})

    def test_wartender_kauf_wird_verworfen(self):
        broker, data = self.interrupted("vor")
        self.gw.open = False  # er wurde nicht mehr ausgeführt
        again = self.restart(broker, data)
        self.assertEqual((again.pending, self.gw.live(), again.update_price("AAA", 100.0)), ([], [], []))

    def test_kauf_ohne_meldung_bleibt_geschuetzt(self):
        broker, data = self.interrupted("nach")
        self.gw.new_day()  # IB Gateway meldet die Ausführung nicht mehr
        again = self.restart(broker, data)
        again.update_price("AAA", 100.0)
        self.assertIn("prüfen", again.refusal("AAA"))
        self.assertEqual((again.positions, self.protection()), ({}, [("LMT", 10), ("STP", 10)]))

    def test_abbruch_beim_verkauf(self):
        for moment in ("nach", "vor"):
            self.gw.stocks = {}
            broker = self.held()
            self.gw.drop, self.gw.drop_kind = moment, "verkauf"
            with self.assertRaises(BrokerOffline):
                broker.place_order(sell())
            again = self.restart(broker, self.saved[-1])
            fills = again.update_price("AAA", 100.0)
            self.assertEqual(([f.order_reason for f in fills], again.positions), (["Verkaufssignal"], {}), moment)
            self.assertEqual((self.gw.live(), self.gw.stocks["AAA"]), ([], 0))
            self.gw.sent.clear()

    def test_abbruch_beim_stornieren_legt_den_schutz_neu(self):
        broker = self.held()
        self.gw.drop = "vor"
        with self.assertRaises(BrokerOffline):
            broker.place_order(sell())
        self.assertEqual(self.protection(), [])
        again = self.restart(broker)
        self.assertEqual((again.update_price("AAA", 100.0), self.protection()), ([], [("LMT", 10), ("STP", 10)]))

    def test_korrektur_wird_nicht_doppelt_gebucht(self):
        broker = self.held()
        contract, execution, report = self.gw.executions[0]
        fixed = ib_async.Execution(**{**vars(execution), "execId": execution.execId[:-2] + "02"})
        self.gw.executions.append((contract, fixed, report))
        again = self.restart(broker)
        self.assertEqual(again.update_price("AAA", 100.0), [])
        self.assertEqual(again.positions["AAA"].quantity, 10)

    def test_altes_buch_ohne_zusatzfelder(self):
        self.gw.stocks = {"AAA": 3}
        old = {"cash": 700.0, "positions": {"AAA": {"quantity": 3, "avg_price": 100, "stop_loss": 90, "take_profit": 130}},
               "last_prices": {"AAA": 100}}
        broker = self.broker(old)
        self.assertEqual((broker.cash, broker.pending, self.protection()), (700.0, [], [("LMT", 3), ("STP", 3)]))
        self.assertEqual(self.restart(broker).to_state()["cash"], 700.0)
        self.assertEqual(len(self.gw.sent), 2)  # stimmt der Schutz, passiert nichts

    def test_schliessen_laesst_orders_stehen(self):
        self.held().close()
        self.assertEqual(self.protection(), [("LMT", 10), ("STP", 10)])


@unittest.skipUnless(HAS_IB, "ib_async ist nicht installiert")
class AttrappeTest(unittest.TestCase):
    def test_benutzte_methoden_gibt_es_wirklich(self):
        used = set(re.findall(r"self\.ib\.(\w+)", SOURCE))
        events = {"errorEvent"}
        real = ib_async.IB()
        for name in used - {"RequestTimeout"} - events:
            self.assertTrue(hasattr(ib_async.IB, name), name)
            self.assertTrue(hasattr(FakeIB, name), name)
            fake = inspect.signature(getattr(FakeIB, name)).parameters
            params = inspect.signature(getattr(ib_async.IB, name)).parameters
            self.assertLessEqual(set(fake), set(params), name)
        for name in events:
            self.assertTrue(hasattr(real, name), name)
        self.assertTrue(hasattr(ib_async.IB, "RequestTimeout"))

    def test_uebergebene_argumente_passen(self):
        inspect.signature(ib_async.IB.connect).bind(None, "127.0.0.1", 4002, clientId=17, timeout=1, readonly=False,
                                                    raiseSyncErrors=True, fetchFields=ib_async.StartupFetch.POSITIONS)
        for name, args in (("placeOrder", 2), ("cancelOrder", 1), ("waitOnUpdate", 1), ("positions", 1), ("accountValues", 1),
                           ("qualifyContracts", 1), ("reqContractDetails", 1)):
            inspect.signature(getattr(ib_async.IB, name)).bind(None, *range(args))


if __name__ == "__main__":
    unittest.main()
