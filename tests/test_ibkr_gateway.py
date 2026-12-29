"""Die IBKR-Anbindung mit der echten Bibliothek ib_async gegen einen Simulator, der das Protokoll von IB Gateway spricht."""

import importlib.util
import sys
import unittest
from pathlib import Path

from trbstfa.broker import BrokerError, BrokerOffline
from trbstfa.fees import FeeModel
from trbstfa.models import Order, Side

HAS_LIB = importlib.util.find_spec("ib_async") is not None
if HAS_LIB:
    sys.path.insert(0, str(Path(__file__).parent))
    from gateway_sim import GatewaySim


def buy(symbol="AAPL", quantity=10, stop=95.0, target=112.0):
    return Order(symbol, Side.BUY, quantity, 100.0, stop, target, "aufwaerts: Test")


@unittest.skipUnless(HAS_LIB, "ib_async ist nicht installiert")
class GatewayTest(unittest.TestCase):
    def setUp(self):
        self.sim = GatewaySim()
        self.sim.start()
        self.addCleanup(self.sim.stop)
        self.sim.set_price("AAPL", 100.0)
        self.saved = {}

    def connect(self, data=None, **options):
        from trbstfa.broker.ibkr import IBKRBroker
        broker = IBKRBroker(data or {}, FeeModel(), 10_000.0, port=self.sim.port, wait=3.0, save=self.saved.update, **options)
        self.addCleanup(broker.close)
        return broker

    def bought(self):
        broker = self.connect()
        self.assertEqual(broker.update_price("AAPL", 100.0), [])
        fill = broker.place_order(buy())
        self.assertEqual((fill.quantity, fill.price, fill.fees), (10, 100.0, 1.0))
        return broker

    def test_kauf_legt_stop_und_ziel_beim_broker(self):
        broker = self.bought()
        live = {(o.order.orderType, o.order.action) for o in self.sim.orders if o.status in ("Submitted", "PreSubmitted")}
        self.assertEqual(live, {("STP", "SELL"), ("LMT", "SELL")})
        self.assertAlmostEqual(broker.cash, 10_000 - 1000 - 1)
        self.assertEqual(self.sim.unknown, [])

    def test_stop_loest_aus_waehrend_der_bot_aus_ist(self):
        self.bought().close()
        self.sim.set_price("AAPL", 94.0)
        again = self.connect(dict(self.saved))
        fills = again.update_price("AAPL", 94.0)
        self.assertEqual([(f.side, f.quantity, f.order_reason) for f in fills], [(Side.SELL, 10, "Stop-Loss")])
        self.assertEqual(again.positions, {})
        again.close()
        self.assertEqual(self.connect(again.to_state()).update_price("AAPL", 94.0), [])  # nicht doppelt gebucht

    def test_verkauf_raeumt_stop_und_ziel_weg(self):
        broker = self.bought()
        self.sim.set_price("AAPL", 104.0)
        fill = broker.place_order(Order("AAPL", Side.SELL, 10, None, None, None, "Verkauf"))
        self.assertEqual((fill.side, fill.price), (Side.SELL, 104.0))
        self.assertEqual([o for o in self.sim.orders if not o.done], [])

    def test_schutz_bleibt_bei_neuer_verbindung_unveraendert(self):
        self.bought().close()
        count = len(self.sim.orders)
        self.connect(dict(self.saved)).update_price("AAPL", 101.0)
        self.assertEqual(len(self.sim.orders), count)

    def test_nur_lesen_wird_erklaert(self):
        self.sim.read_only = True
        with self.assertRaisesRegex(BrokerError, "Read-Only API"):
            broker = self.connect()
            broker.update_price("AAPL", 100.0)
            broker.place_order(buy())

    def test_boerse_geschlossen(self):
        self.sim.closed = True
        broker = self.connect()
        broker.update_price("AAPL", 100.0)
        with self.assertRaisesRegex(BrokerError, "geschlossen"):
            broker.place_order(buy())
        self.assertEqual(len(self.sim.orders), 0)

    def test_us_fonds_ohne_informationsblatt(self):
        self.sim.stock_type = "ETF"
        broker = self.connect()
        broker.update_price("AAPL", 100.0)
        with self.assertRaisesRegex(BrokerError, "US-Fonds"):
            broker.place_order(buy())

    def test_abbruch_der_verbindung(self):
        broker = self.bought()
        self.sim.drop()
        with self.assertRaises(BrokerOffline):
            broker.update_price("AAPL", 100.0)


@unittest.skipUnless(HAS_LIB, "ib_async ist nicht installiert")
class EchtgeldKontoTest(unittest.TestCase):
    def test_echtes_konto_wird_abgewiesen(self):
        from trbstfa.broker.ibkr import IBKRBroker
        with GatewaySim(account="U1234567") as sim:
            with self.assertRaisesRegex(BrokerError, "Papierkonto") as caught:
                IBKRBroker({}, FeeModel(), 10_000.0, port=sim.port, wait=3.0)
            self.assertNotIn("U1234567", str(caught.exception))
            self.assertEqual(len(sim.orders), 0)
