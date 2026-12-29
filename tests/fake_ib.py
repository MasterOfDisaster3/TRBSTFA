"""Attrappe für ib_async.IB. FakeGateway ist der Server (überlebt Verbindungen), FakeIB eine Verbindung dorthin."""

import dataclasses
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from eventkit import Event
from ib_async import (AccountValue, CommissionReport, Contract, ContractDetails, Execution, Fill, Order, OrderStatus, Position, Trade,
                      TradeLogEntry)

ACCOUNT = "DU1234567"


class Record:
    """Eine Order, wie der Server sie kennt."""

    def __init__(self, contract, order):
        self.contract, self.order = contract, order
        self.status, self.filled, self.transmitted, self.log = "PendingSubmit", 0, False, []

    @property
    def done(self):
        return self.status in OrderStatus.DoneStates


class FakeGateway:
    def __init__(self):
        self.accounts = [ACCOUNT]
        self.dollars = 100_000.0
        self.prices: dict[str, float] = {}  # IBKR-Kürzel
        self.stocks: dict[str, int] = {}
        self.orders: dict[int, Record] = {}
        self.executions: list[tuple] = []  # (Contract, Execution, CommissionReport | None)
        self.sent: list = []  # jede Order, die ankam
        self.connects: list[tuple] = []
        self.next_id = 0
        self.open = True
        self.offline = False
        self.readonly = False
        self.entry_fill: int | None = None  # None = ganz, sonst höchstens so viele Stück (0 = nichts)
        self.reject: str | None = None  # Kauf und Marktverkauf ablehnen
        self.reject_protection = False
        self.drop: str | None = None  # Abbruch beim Warten: "vor" oder "nach" der Ausführung
        self.fee_delay: int | None = 0  # Abfragen bis zur Gebührenmeldung, None = nie
        self.fee = 1.0
        self.drop_kind = ""  # erst abbrechen, wenn eine solche Order gesendet ist
        self.stop_on_cancel = False  # der Stop löst aus, während storniert wird
        self.unknown: set[str] = set()

    # Steuerung aus den Tests

    def set_price(self, symbol, price):
        self.prices[symbol] = price
        self.process()

    def live(self, kind=None):
        return [r for r in self.orders.values() if not r.done and (kind is None or f":{kind}:" in r.order.orderRef)]

    def foreign_order(self, symbol, order, client_id=0):
        self.next_id += 1
        order.orderId, order.clientId = self.next_id, client_id
        record = Record(Contract(secType="STK", symbol=symbol, currency="USD"), order)
        record.status, record.transmitted = "Submitted", True
        self.orders[self.next_id] = record
        return record

    def new_day(self):
        self.executions.clear()

    # Server

    def receive(self, contract, order):
        self.sent.append(dataclasses.replace(order))
        record = self.orders[order.orderId] = Record(contract, dataclasses.replace(order))
        self.next_id = max(self.next_id, order.orderId)
        kind = order.orderRef.split(":")[2]
        refused = (kind in ("stop", "ziel") and self.reject_protection) or (kind in ("kauf", "verkauf") and self.reject)
        if refused:
            record.status = "Inactive"
            record.log.append((201, f"Order rejected for account {self.accounts[0]}: {self.reject or 'nicht erlaubt'}"))
        if order.transmit:
            record.transmitted = True
            for other in self.orders.values():
                if order.parentId and order.parentId in (other.order.orderId, other.order.parentId):
                    other.transmitted = True

    def cancel(self, order_id):
        record = self.orders[order_id]
        if self.stop_on_cancel and ":stop:" in record.order.orderRef and not record.done:
            self.stop_on_cancel = False
            self.fill(record, int(record.order.totalQuantity))
            return
        if record.done:
            return
        record.status = "Cancelled"
        if not record.filled:
            for child in self.orders.values():
                if child.order.parentId == order_id and not child.done:
                    child.status = "Cancelled"

    def process(self):
        for record in list(self.orders.values()):
            if record.done or not record.transmitted or record.order.clientId == 0:
                continue
            parent = self.orders.get(record.order.parentId)
            if record.order.parentId and not (parent and parent.done and parent.filled):
                record.status = "PreSubmitted"
                continue
            record.status = "Submitted"
            self._match(record)

    def _match(self, record):
        order, price = record.order, self.prices.get(record.contract.symbol)
        if not self.open or price is None:
            return
        buy = order.action == "BUY"
        entry = order.orderRef.split(":")[2] in ("kauf", "verkauf")
        if order.orderType == "LMT" and (price > order.lmtPrice if buy else price < order.lmtPrice):
            return
        if order.orderType in ("STP", "TRAIL") and price > (order.auxPrice if order.orderType == "STP" else order.trailStopPrice):
            return
        quantity = int(order.totalQuantity) - record.filled
        if entry and self.entry_fill is not None:
            quantity = min(quantity, self.entry_fill - record.filled)
        if quantity > 0:
            self.fill(record, quantity)

    def trigger(self, kind, symbol, price=None):
        """Stop oder Ziel lösen aus."""
        record = next(r for r in self.live(kind) if r.contract.symbol == symbol and r.order.clientId != 0)
        level = {"STP": record.order.auxPrice, "LMT": record.order.lmtPrice, "TRAIL": record.order.trailStopPrice}[record.order.orderType]
        self.fill(record, int(record.order.totalQuantity) - record.filled, price or float(level))

    def fill(self, record, quantity, price=None):
        order, symbol = record.order, record.contract.symbol
        price = price or self.prices[symbol]
        sign = 1 if order.action == "BUY" else -1
        record.filled += quantity
        self.stocks[symbol] = self.stocks.get(symbol, 0) + sign * quantity
        self.dollars -= sign * quantity * price + self.fee
        number = len(self.executions) + 1
        execution = Execution(execId=f"0000e0d5.{number:08x}.01.01", time=datetime.now(timezone.utc), acctNumber=self.accounts[0],
                              shares=Decimal(quantity), price=Decimal(str(price)), orderRef=order.orderRef,
                              orderId=order.orderId, clientId=order.clientId, side="BOT" if sign > 0 else "SLD")
        report = CommissionReport(execId=execution.execId, commissionAndFees=Decimal(str(self.fee)), currency="USD")
        self.executions.append((record.contract, execution, report))
        if record.filled >= order.totalQuantity:
            record.status = "Filled"
            for other in self.orders.values():
                if order.ocaGroup and other is not record and other.order.ocaGroup == order.ocaGroup and not other.done:
                    other.status = "Cancelled"


class FakeClient:
    def __init__(self, ib):
        self.ib = ib

    def getReqId(self):
        self.ib.gateway.next_id += 1
        return self.ib.gateway.next_id


class FakeIB:
    RequestTimeout = 0

    def __init__(self, gateway):
        self.gateway = gateway
        self.errorEvent = Event("errorEvent")
        self.client = FakeClient(self)
        self.connected = False
        self._trades: dict[int, Trade] = {}
        self._fills: dict[str, Fill] = {}
        self._fee_wait: dict[str, int] = {}

    def connect(self, host="127.0.0.1", port=7497, clientId=1, timeout=4, readonly=False, account="", raiseSyncErrors=False,
                fetchFields=None):
        self.gateway.connects.append((host, port, clientId))
        if self.gateway.offline:
            raise ConnectionRefusedError("Connection refused")
        if self.gateway.readonly:
            self.errorEvent.emit(5, 321, "Error validating request: The API interface is currently in Read-Only mode.", None)
            raise ConnectionError(["open orders request timed out"])
        self.connected, self.clientId = True, clientId
        self._sync()
        return self

    def disconnect(self):
        self.connected = False
        for trade in self._trades.values():
            if not trade.isDone():
                trade.orderStatus.status = "Disconnected"

    def isConnected(self):
        return self.connected

    def managedAccounts(self):
        return list(self.gateway.accounts)

    def accountValues(self, account=""):
        return [AccountValue(self.gateway.accounts[0], "CashBalance", str(self.gateway.dollars), "USD", ""),
                AccountValue(self.gateway.accounts[0], "CashBalance", "999999", "EUR", "")]

    def positions(self, account=""):
        return [Position(self.gateway.accounts[0], Contract(secType="STK", symbol=s, currency="USD"), Decimal(n), Decimal(1))
                for s, n in self.gateway.stocks.items() if n]

    def reqPositions(self):
        self._sync()
        return self.positions()

    def reqExecutions(self, execFilter=None):
        self._sync()
        return self.fills()

    def reqAllOpenOrders(self):
        self._sync(all_clients=True)
        return self.openTrades()

    def openTrades(self):
        return [t for t in self._trades.values() if not t.isDone()]

    def fills(self):
        return list(self._fills.values())

    def qualifyContracts(self, *contracts):
        return [None if c.symbol in self.gateway.unknown else c for c in contracts]

    def reqContractDetails(self, contract):
        now = datetime.now(timezone.utc)
        day = f"{now - timedelta(days=1):%Y%m%d:%H%M}-{now + timedelta(days=1):%Y%m%d:%H%M}"
        hours = day if self.gateway.open else f"{now:%Y%m%d}:CLOSED"
        return [ContractDetails(contract=contract, minTick=Decimal("0.01"), liquidHours=hours, timeZoneId="UTC")]

    def placeOrder(self, contract, order):
        order.orderId = order.orderId or self.client.getReqId()
        order.clientId = self.clientId
        trade = self._trades[order.orderId] = Trade(contract, order, OrderStatus(orderId=order.orderId, status="PendingSubmit"), [], [])
        self.gateway.receive(contract, order)
        return trade

    def cancelOrder(self, order, manualCancelOrderTime="", orderCancel=None):
        trade = self._trades[order.orderId]
        trade.orderStatus.status = "PendingCancel"
        self.gateway.cancel(order.orderId)
        return trade

    def waitOnUpdate(self, timeout=0):
        kind = self.gateway.drop_kind
        drop = self.gateway.drop if not kind or any(f":{kind}:" in o.orderRef for o in self.gateway.sent) else None
        if drop:
            self.gateway.drop = None
            if drop == "nach":
                self.gateway.process()
            self.disconnect()
            raise ConnectionError("Socket disconnect")
        time.sleep(min(timeout, 0.005))
        self.gateway.process()
        self._sync()
        return True

    def _sync(self, all_clients=False):
        self.gateway.process()
        for order_id, record in self.gateway.orders.items():
            trade = self._trades.get(order_id)
            if trade is None:
                if record.done or not (all_clients or record.order.clientId == self.clientId):
                    continue
                order = dataclasses.replace(record.order)
                trade = self._trades[order_id] = Trade(record.contract, order, OrderStatus(orderId=order_id), [], [])
            trade.orderStatus.status = record.status
            trade.orderStatus.filled = Decimal(record.filled)
            trade.log = [TradeLogEntry(datetime.now(timezone.utc), record.status, message, code) for code, message in record.log]
        for contract, execution, report in self.gateway.executions:
            self._take(contract, execution, report)

    def _take(self, contract, execution, report):
        key = execution.execId
        if key not in self._fills:
            self._fills[key] = Fill(contract, execution, CommissionReport(), execution.time)
            self._fee_wait[key] = self.gateway.fee_delay
        left = self._fee_wait[key]
        if left is None:
            return
        if left > 0:
            self._fee_wait[key] = left - 1
            return
        for name in ("execId", "commissionAndFees", "currency"):
            setattr(self._fills[key].commissionReport, name, getattr(report, name))


__all__ = ["ACCOUNT", "FakeGateway", "FakeIB", "Order"]
