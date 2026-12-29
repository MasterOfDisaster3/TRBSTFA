"""Der Gateway-Simulator gegen die echte Bibliothek ib_async."""

import asyncio
import time
import unittest

try:
    from ib_async import IB, LimitOrder, MarketOrder, Order, Stock, StopOrder
except ImportError:  # Extra nicht installiert
    IB = None
else:
    from gateway_sim import GatewaySim


@unittest.skipIf(IB is None, "ib_async ist nicht installiert")
class SimCase(unittest.TestCase):
    def setUp(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.addCleanup(self._close_loop)
        self.sim = GatewaySim()
        self.sim.start()
        self.addCleanup(self.sim.stop)
        self.sim.set_price("AAPL", 100.0)
        self.stock = Stock("AAPL", "SMART", "USD")

    def _close_loop(self):
        self.loop.run_until_complete(asyncio.sleep(0))
        self.loop.close()
        asyncio.set_event_loop(None)

    def connect(self, client_id=7):
        ib = IB()
        ib.connect("127.0.0.1", self.sim.port, clientId=client_id, timeout=3, raiseSyncErrors=True)
        self.addCleanup(ib.disconnect)
        return ib

    def wait(self, ib, done, timeout=3.0):
        end = time.monotonic() + timeout
        while not done():
            self.assertLess(time.monotonic(), end, "Zeitüberschreitung")
            ib.sleep(0.005)

    def bracket(self, ib, entry=101.0, target=110.0, stop=95.0):
        trades = [ib.placeOrder(self.stock, order) for order in ib.bracketOrder("BUY", 10, entry, target, stop)]
        self.wait(ib, lambda: trades[0].orderStatus.status == "Filled" and trades[0].fills and trades[0].fills[0].commissionReport.execId
                  and [t.orderStatus.status for t in trades[1:]] == ["Submitted", "PreSubmitted"])
        return trades


class ConnectTests(SimCase):
    def test_connect_reads_account(self):
        ib = self.connect()
        self.assertEqual(ib.client.serverVersion(), 228)
        self.assertEqual(ib.managedAccounts(), ["DU1234567"])
        values = {(v.tag, v.currency): v.value for v in ib.accountValues("DU1234567")}
        self.assertEqual(values["CashBalance", "USD"], "100000.00")
        self.assertEqual(values["NetLiquidation", "USD"], "100000.00")
        self.assertEqual(ib.positions(), [])
        self.assertLess(abs(ib.reqCurrentTime().timestamp() - time.time()), 5)
        self.assertEqual(self.sim.unknown, [])

    def test_older_server_version(self):
        self.sim.server_version = 226
        self.assertEqual(self.connect().client.serverVersion(), 226)

    def test_contract_details(self):
        ib = self.connect()
        [details] = ib.reqContractDetails(self.stock)
        self.assertEqual(float(details.minTick), 0.01)
        self.assertEqual(details.timeZoneId, "US/Eastern")
        self.assertEqual(len(details.liquidSessions()), 1)
        self.sim.closed = True
        self.assertEqual(ib.reqContractDetails(self.stock)[0].liquidSessions(), [])

    def test_unknown_request_is_collected(self):
        ib = self.connect()
        ib.reqMarketDataType(3)
        self.wait(ib, lambda: self.sim.unknown)
        self.assertEqual(self.sim.unknown, [59])


class OrderTests(SimCase):
    def test_bracket_buy_leaves_stop_and_target(self):
        ib = self.connect()
        parent, target, stop = self.bracket(ib)
        self.assertEqual(parent.orderStatus.avgFillPrice, 100)
        self.assertEqual((target.orderStatus.status, stop.orderStatus.status), ("Submitted", "PreSubmitted"))
        self.assertEqual({t.order.orderId for t in ib.openTrades()}, {target.order.orderId, stop.order.orderId})
        self.wait(ib, lambda: ib.positions())
        [position] = ib.positions()
        self.assertEqual((position.contract.symbol, position.position), ("AAPL", 10))
        self.assertAlmostEqual(float(position.avgCost), 100.1)
        self.assertEqual(self.sim.unknown, [])

    def test_children_wait_for_parent(self):
        ib = self.connect()
        trades = [ib.placeOrder(self.stock, order) for order in ib.bracketOrder("BUY", 10, 99.0, 110.0, 101.0)]
        self.wait(ib, lambda: all(t.orderStatus.permId for t in trades))
        self.assertEqual(self.sim.executions, [])
        self.assertEqual(trades[2].orderStatus.status, "PreSubmitted")

    def test_stop_fills_and_cancels_target(self):
        ib = self.connect()
        _, target, stop = self.bracket(ib)
        self.sim.set_price("AAPL", 94.0)
        self.wait(ib, lambda: stop.orderStatus.status == "Filled" and target.orderStatus.status == "Cancelled" and not ib.positions())
        self.assertEqual(stop.orderStatus.avgFillPrice, 94)
        self.wait(ib, lambda: stop.fills and stop.fills[0].commissionReport.execId)
        self.assertAlmostEqual(float(stop.fills[0].commissionReport.realizedPNL), -62.0)
        self.assertEqual(ib.openTrades(), [])

    def test_oca_and_trailing_stop(self):
        ib = self.connect()
        ib.placeOrder(self.stock, MarketOrder("BUY", 10))
        trail = Order(action="SELL", orderType="TRAIL", totalQuantity=10, trailingPercent=10, ocaGroup="x", ocaType=1)
        orders = [ib.placeOrder(self.stock, trail), ib.placeOrder(self.stock, LimitOrder("SELL", 10, 200.0, ocaGroup="x", ocaType=1))]
        self.wait(ib, lambda: all(t.orderStatus.permId for t in orders))
        self.sim.set_price("AAPL", 120.0)
        self.sim.set_price("AAPL", 109.0)
        self.assertEqual(len(self.sim.executions), 1)  # Stop steht jetzt bei 108
        self.sim.set_price("AAPL", 107.0)
        self.wait(ib, lambda: orders[0].orderStatus.status == "Filled" and orders[1].orderStatus.status == "Cancelled")

    def test_reconnect_delivers_executions_and_orders(self):
        ib = self.connect()
        _, target, stop = self.bracket(ib)
        ib.disconnect()
        again = self.connect()
        self.assertEqual({t.order.orderId for t in again.openTrades()}, {target.order.orderId, stop.order.orderId})
        [fill] = again.fills()
        self.assertEqual((fill.execution.side, fill.execution.price, fill.commissionReport.commissionAndFees), ("BOT", 100, 1))
        self.assertGreater(again.client.getReqId(), stop.order.orderId)

    def test_fill_while_offline_and_dropped_connection(self):
        ib = self.connect()
        self.bracket(ib)
        self.sim.drop()
        # ib_async bricht den laufenden sleep ab, sobald es den Abbruch bemerkt
        with self.assertRaises(ConnectionError):
            ib.sleep(2)
        self.assertFalse(ib.isConnected())
        self.sim.set_price("AAPL", 90.0)
        again = self.connect()
        self.assertEqual([f.execution.side for f in again.fills()], ["BOT", "SLD"])
        self.assertEqual((again.openTrades(), again.positions()), ([], []))

    def test_cancel(self):
        ib = self.connect()
        trade = ib.placeOrder(self.stock, LimitOrder("BUY", 1, 50.0))
        self.wait(ib, lambda: trade.orderStatus.status == "Submitted")
        ib.cancelOrder(trade.order)
        self.wait(ib, lambda: trade.orderStatus.status == "Cancelled")
        self.assertEqual(self.sim.orders[0].status, "Cancelled")

    def test_closed_market_and_tick_size(self):
        self.sim.closed = True
        ib = self.connect()
        waiting = ib.placeOrder(self.stock, MarketOrder("BUY", 1))
        odd = ib.placeOrder(self.stock, StopOrder("SELL", 1, 90.001))
        self.wait(ib, lambda: odd.isDone() and waiting.orderStatus.status == "PreSubmitted")
        self.assertEqual(odd.log[-1].errorCode, 110)
        self.assertEqual(self.sim.executions, [])

    def test_read_only(self):
        self.sim.read_only = True
        ib = self.connect()
        trade = ib.placeOrder(self.stock, MarketOrder("BUY", 1))
        self.wait(ib, trade.isDone)
        self.assertEqual((trade.orderStatus.status, trade.log[-1].errorCode), ("Cancelled", 321))
        self.assertEqual(self.sim.orders, [])


if __name__ == "__main__":
    unittest.main()
