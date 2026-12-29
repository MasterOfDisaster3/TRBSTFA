"""Simulator von IB Gateway, nur für Tests: spricht auf 127.0.0.1 das echte Protokoll, damit eine unveränderte `ib_async.IB()` verbindet.

Handelsregeln sind so weit nachgestellt, wie unser Code sie braucht. Alles andere landet in `unknown`, damit Tests zeigen, was fehlt.
Zustand (Geld, Bestand, Orders, Ausführungen) lebt im Objekt und übersteht Verbindungsabbrüche.
"""

from __future__ import annotations

import asyncio
import importlib
import itertools
import struct
import threading
import time
import zlib
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ib_async import _pb_msgids as ids

ZONE = "US/Eastern"
MIN_TICK = 0.01


class _Messages:
    """`pb.Position` ist die generierte Klasse aus ib_async._pb.Position_pb2."""

    def __getattr__(self, name):
        return getattr(importlib.import_module(f"ib_async._pb.{name}_pb2"), name)


pb = _Messages()

# Nummern der Antworten, wie sie decoder.py erwartet
OUT = {"OrderStatus": 3, "ErrorMessage": 4, "OpenOrder": 5, "AccountValue": 6, "PortfolioValue": 7, "NextValidId": 9, "ContractData": 10,
       "ExecutionDetails": 11, "ManagedAccounts": 15, "CurrentTime": 49, "ContractDataEnd": 52, "OpenOrdersEnd": 53, "AccountDataEnd": 54,
       "ExecutionDetailsEnd": 55, "CommissionAndFeesReport": 59, "Position": 61, "PositionEnd": 62, "AccountUpdateMulti": 73,
       "AccountUpdateMultiEnd": 74, "CompletedOrdersEnd": 102, "CurrentTimeInMillis": 109, "ConfigResponse": 110}
# Abbestellungen und Einstellungen ohne Antwort
SILENT = {ids.CANCEL_POSITIONS, ids.CANCEL_ACCOUNT_UPDATES_MULTI, ids.REQ_AUTO_OPEN_ORDERS, ids.CANCEL_CONTRACT_DATA}


class _Order:
    def __init__(self, client: int, request, perm: int):
        self.client, self.id, self.perm = client, request.orderId, perm
        self.contract, self.order = request.contract, request.order
        self.status = ""  # leer = noch nicht übermittelt (transmit=False)
        self.fill_price = 0.0
        self.stop = 0.0  # nachgezogener Stop einer TRAIL-Order

    @property
    def qty(self) -> float:
        return float(self.order.totalQuantity)

    @property
    def done(self) -> bool:
        return self.status in ("Filled", "Cancelled")


class _Link:
    def __init__(self, writer):
        self.writer = writer
        self.client: int | None = None
        self.positions = self.account = False  # abonniert?
        self.multi: set[int] = set()

    def send(self, name: str, **fields) -> None:
        body = struct.pack(">I", OUT[name] + ids.PROTOBUF_MSG_ID) + getattr(pb, name)(**fields).SerializeToString()
        self.writer.write(struct.pack(">I", len(body)) + body)

    def error(self, req_id: int, code: int, text: str) -> None:
        self.send("ErrorMessage", id=req_id, errorTime=int(time.time() * 1000), errorCode=code, errorMsg=text)


class GatewaySim:
    def __init__(self, account: str = "DU1234567", usd: float = 100_000.0, port: int = 0, server_version: int = 228):
        self.account, self.cash, self.port, self.server_version = account, usd, port, server_version
        self.read_only = self.closed = False
        self.stock_type = "COMMON"
        self.prices: dict[str, float] = {}
        self.positions: dict[str, tuple[float, float]] = {}  # Symbol -> (Stück, Einstand je Aktie)
        self.orders: list[_Order] = []
        self.executions: list[tuple[int, object, dict, dict]] = []  # clientId, Contract, Execution, Gebührenmeldung
        self.unknown: list[int | str] = []
        self.links: list[_Link] = []
        self._perm = itertools.count(1000)
        self._loop: asyncio.AbstractEventLoop | None = None

    # --- Betrieb ---

    def start(self) -> int:
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._thread.start()
        self._server = self._call(asyncio.start_server(self._serve, "127.0.0.1", self.port))
        self.port = self._server.sockets[0].getsockname()[1]
        return self.port

    def stop(self) -> None:
        if not self._loop:
            return
        self._call(self._shutdown())
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(5)
        self._loop.close()
        self._loop = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *exc):
        self.stop()

    def drop(self) -> None:
        """Alle Verbindungen kappen, wie beim nächtlichen Neustart des Gateways."""
        self._call(self._close_links())

    def set_price(self, symbol: str, price: float) -> None:
        """Neuer Kurs. Passende Limits und Stops werden sofort ausgeführt."""
        async def apply():
            self.prices[symbol] = price
            self._match()
            self._publish(symbol)

        if self._loop:
            self._call(apply())
        else:
            self.prices[symbol] = price

    def _call(self, coroutine):
        # Der Zustand gehört dem Thread des Simulators
        return asyncio.run_coroutine_threadsafe(coroutine, self._loop).result(5)

    async def _close_links(self) -> None:
        for link in self.links:
            link.writer.close()
        self.links.clear()

    async def _shutdown(self) -> None:
        self._server.close()
        await self._close_links()
        tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
        if tasks:
            await asyncio.wait(tasks, timeout=2)

    async def _serve(self, reader, writer) -> None:
        link = _Link(writer)
        self.links.append(link)

        async def frame() -> bytes:
            return await reader.readexactly(struct.unpack(">I", await reader.readexactly(4))[0])

        try:
            await reader.readexactly(4)  # "API\0"
            low, high = (await frame()).decode().split()[0].lstrip("v").split("..")
            answer = f"{max(int(low), min(int(high), self.server_version))}\0{self._now()}\0".encode()
            writer.write(struct.pack(">I", len(answer)) + answer)
            while True:
                body = await frame()
                self._handle(link, struct.unpack(">I", body[:4])[0] - ids.PROTOBUF_MSG_ID, body[4:])
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            writer.close()
            if link in self.links:
                self.links.remove(link)

    # --- Anfragen ---

    def _handle(self, link: _Link, msg: int, data: bytes) -> None:
        def read(name):
            return getattr(pb, name).FromString(data)

        if msg == ids.START_API:
            self._start_api(link, read("StartApiRequest").clientId)
        elif msg == ids.REQ_IDS:
            link.send("NextValidId", orderId=self._next_id(link.client))
        elif msg == ids.REQ_MANAGED_ACCTS:
            link.send("ManagedAccounts", accountsList=self.account)
        elif msg == ids.REQ_CURRENT_TIME:
            link.send("CurrentTime", currentTime=int(time.time()))
        elif msg == ids.REQ_CURRENT_TIME_IN_MILLIS:
            link.send("CurrentTimeInMillis", currentTimeInMillis=int(time.time() * 1000))
        elif msg == ids.REQ_CONFIG:
            link.send("ConfigResponse", reqId=read("ConfigRequest").reqId)
        elif msg == ids.REQ_POSITIONS:
            link.positions = True
            for symbol in self.positions:
                self._send_position(link, symbol)
            link.send("PositionEnd")
        elif msg == ids.REQ_ACCT_DATA:
            link.account = read("AccountDataRequest").subscribe
            if link.account:
                self._send_account(link)
                for symbol in self.positions:
                    self._send_portfolio(link, symbol)
                link.send("AccountDataEnd", accountName=self.account)
        elif msg == ids.REQ_ACCOUNT_UPDATES_MULTI:
            req = read("AccountUpdatesMultiRequest").reqId
            link.multi.add(req)
            self._send_multi(link, req)
            link.send("AccountUpdateMultiEnd", reqId=req)
        elif msg in (ids.REQ_OPEN_ORDERS, ids.REQ_ALL_OPEN_ORDERS):
            for order in self.orders:
                if order.status and not order.done and (msg == ids.REQ_ALL_OPEN_ORDERS or order.client == link.client):
                    self._report(order, link)
            link.send("OpenOrdersEnd")
        elif msg == ids.REQ_COMPLETED_ORDERS:
            link.send("CompletedOrdersEnd")
        elif msg == ids.REQ_EXECUTIONS:
            req = read("ExecutionRequest").reqId
            for _, contract, execution, fee in self.executions:
                link.send("ExecutionDetails", reqId=req, contract=contract, execution=execution)
                link.send("CommissionAndFeesReport", **fee)
            link.send("ExecutionDetailsEnd", reqId=req)
        elif msg == ids.REQ_CONTRACT_DATA:
            self._contract_details(link, read("ContractDataRequest"))
        elif msg == ids.PLACE_ORDER:
            self._place(link, read("PlaceOrderRequest"))
        elif msg == ids.CANCEL_ORDER:
            self._cancel_request(link, read("CancelOrderRequest").orderId)
        elif msg == ids.REQ_GLOBAL_CANCEL and not self.read_only:
            for order in self.orders:
                self._cancel(order)
        elif msg not in SILENT:
            self.unknown.append(msg)

    def _start_api(self, link: _Link, client: int) -> None:
        if any(other.client == client for other in self.links):
            link.error(-1, 326, "Unable to connect as the client id is already in use.")
            link.writer.close()
            return
        link.client = client
        link.send("ManagedAccounts", accountsList=self.account)
        link.send("NextValidId", orderId=self._next_id(client))
        link.error(-1, 2104, "Market data farm connection is OK:usfarm")

    def _next_id(self, client: int) -> int:
        return max((o.id for o in self.orders if o.client == client), default=0) + 1

    def _contract(self, symbol: str, exchange: str = "SMART"):
        return pb.Contract(conId=zlib.crc32(symbol.encode()) >> 1, symbol=symbol, secType="STK", exchange=exchange, primaryExch="NASDAQ",
                           currency="USD", localSymbol=symbol, tradingClass="NMS")

    def _contract_details(self, link: _Link, request) -> None:
        wanted = request.contract
        known = set(self.prices) | set(self.positions) | {o.contract.symbol for o in self.orders}
        symbol = wanted.symbol or next((s for s in known if self._contract(s).conId == wanted.conId), "")
        if not symbol or wanted.secType not in ("", "STK") or wanted.currency not in ("", "USD"):
            link.error(request.reqId, 200, "No security definition has been found for the request")
            return
        today = datetime.now(ZoneInfo(ZONE))
        day, after = f"{today:%Y%m%d}", f"{today + timedelta(days=1):%Y%m%d}"
        # Offen heißt den ganzen Tag, damit Tests nicht von der Uhrzeit abhängen
        hours = f"{day}:CLOSED" if self.closed else f"{day}:0000-{after}:0000"
        details = pb.ContractDetails(marketName="NMS", minTick=str(MIN_TICK), timeZoneId=ZONE, liquidHours=hours, tradingHours=hours,
                                     orderTypes="LMT,MKT,STP,TRAIL", validExchanges="SMART", longName=symbol, stockType=self.stock_type)
        link.send("ContractData", reqId=request.reqId, contract=self._contract(symbol), contractDetails=details)
        link.send("ContractDataEnd", reqId=request.reqId)

    # --- Orders ---

    def _find(self, client: int, order_id: int) -> _Order | None:
        return next((o for o in self.orders if o.client == client and o.id == order_id), None)

    def _refusal(self, client: int, request) -> tuple[int, str] | None:
        order, contract = request.order, request.contract
        if self.read_only:
            return 321, "Error validating request.-'bW' : cause - The API interface is currently in Read-Only mode."
        if order.orderType not in ("LMT", "MKT", "STP", "TRAIL") or contract.secType != "STK" or contract.currency != "USD":
            self.unknown.append(f"Order {order.orderType} {contract.secType} {contract.currency}")
            return 201, "Order rejected - reason: not supported by the simulator"
        prices = [order.lmtPrice] if order.orderType == "LMT" else [order.auxPrice] if order.orderType == "STP" else []
        if any(abs(p / MIN_TICK - round(p / MIN_TICK)) > 1e-6 for p in prices):
            return 110, "The price does not conform to the minimum price variation for this contract."
        if order.parentId:
            parent = self._find(client, order.parentId)
            if not parent or parent.status == "Cancelled":
                return 135, f"Can't find order with id = {order.parentId}"
        return None

    def _place(self, link: _Link, request) -> None:
        old = self._find(link.client, request.orderId)
        refusal = (104, "Cannot modify a filled order.") if old and old.done else self._refusal(link.client, request)
        if refusal:
            link.error(request.orderId, *refusal)
            return
        if old:
            old.order, old.stop, new = request.order, 0.0, old
        else:
            new = _Order(link.client, request, next(self._perm))
            self.orders.append(new)
        if new.order.transmit:
            self._transmit(new)
        self._match()

    def _transmit(self, order: _Order) -> None:
        # transmit=True am letzten Kind schickt die ganze Klammer ab
        root = order.order.parentId or order.id
        family = [o for o in self.orders if o.client == order.client and root in (o.id, o.order.parentId)]
        for member in sorted(family, key=lambda o: bool(o.order.parentId)):
            if not member.done and (not member.status or member is order):
                member.status = "PreSubmitted"
                self._activate(member)
                self._report(member)

    def _waiting(self, order: _Order) -> bool:
        parent = order.order.parentId and self._find(order.client, order.order.parentId)
        return bool(parent) and parent.status != "Filled"

    def _activate(self, order: _Order) -> None:
        # Stops liegen bei IBKR simuliert und bleiben bis zur Auslösung "PreSubmitted"
        if not self._waiting(order) and order.order.orderType in ("LMT", "MKT") and not self.closed:
            order.status = "Submitted"

    def _triggered(self, order: _Order, price: float) -> bool:
        kind, buy, spec = order.order.orderType, order.order.action == "BUY", order.order
        sign = 1 if buy else -1
        if kind == "MKT":
            return True
        if kind == "LMT":
            return (price - spec.lmtPrice) * sign <= 0
        if kind == "TRAIL":
            gap = price * spec.trailingPercent / 100 if spec.HasField("trailingPercent") else spec.auxPrice
            follow = round(price + sign * gap, 2)
            start = order.stop or (spec.trailStopPrice if spec.HasField("trailStopPrice") else follow)
            order.stop = min(start, follow) if buy else max(start, follow)
        return (price - (order.stop or spec.auxPrice)) * sign >= 0

    def _match(self) -> None:
        for order in list(self.orders):
            price = self.prices.get(order.contract.symbol)
            if price is None or not order.status or order.done or self._waiting(order) or (self.closed and not order.order.outsideRth):
                continue
            if self._triggered(order, price):
                self._fill(order, price)

    def _fill(self, order: _Order, price: float) -> None:
        symbol, qty, buy = order.contract.symbol, order.qty, order.order.action == "BUY"
        fee = round(max(1.0, 0.005 * qty), 2)
        held, cost = self.positions.get(symbol, (0.0, 0.0))
        signed = qty if buy else -qty
        total = held + signed
        closing = min(qty, abs(held)) if held * signed < 0 else 0.0
        # IBKR rechnet die Kaufgebühr in den Einstand ein
        unit = price + fee / signed
        realized = (unit - cost) * closing * (1 if held > 0 else -1) if closing else None
        if not total:
            self.positions.pop(symbol, None)
        else:
            if not closing:
                cost = (cost * held + unit * signed) / total
            elif total * held < 0:
                cost = unit
            self.positions[symbol] = (total, cost)
        self.cash -= signed * price + fee
        order.status, order.fill_price = "Filled", price

        exec_id = f"0000e0d5.{len(self.executions) + 1:08x}.01.01"
        execution = dict(orderId=order.id, clientId=order.client, permId=order.perm, execId=exec_id, time=self._now(),
                         acctNumber=self.account, exchange="SMART", side="BOT" if buy else "SLD", shares=f"{qty:g}", price=price,
                         cumQty=f"{qty:g}", avgPrice=price, orderRef=order.order.orderRef)
        report = dict(execId=exec_id, commissionAndFees=fee, currency="USD")
        if realized is not None:
            report["realizedPNL"] = round(realized, 2)
        contract = self._contract(symbol)
        self.executions.append((order.client, contract, execution, report))
        owners = [link for link in self.links if link.client == order.client]
        for link in owners:
            link.send("ExecutionDetails", reqId=-1, contract=contract, execution=execution)
        self._report(order)
        # Wie beim echten Gateway kommt die Gebühr erst nach dem Status "Filled"
        for link in owners:
            link.send("CommissionAndFeesReport", **report)
        self._publish(symbol)
        self._after_fill(order)

    def _after_fill(self, filled: _Order) -> None:
        group, parent = filled.order.ocaGroup, filled.order.parentId
        for other in self.orders:
            if other is filled or other.done:
                continue
            same_client = other.client == filled.client
            if (group and other.order.ocaGroup == group) or (same_client and parent and other.order.parentId == parent):
                self._cancel(other)
            elif same_client and other.status and other.order.parentId == filled.id:
                self._activate(other)
                self._report(other)

    def _cancel(self, order: _Order) -> None:
        if order.done:
            return
        order.status = "Cancelled"
        self._report(order)
        for link in self.links:
            if link.client == order.client:
                link.error(order.id, 202, "Order Canceled - reason:")
        for child in self.orders:
            if child.client == order.client and child.order.parentId == order.id:
                self._cancel(child)

    def _cancel_request(self, link: _Link, order_id: int) -> None:
        order = self._find(link.client, order_id)
        if self.read_only:
            link.error(order_id, 321, "Error validating request.-'bW' : cause - The API interface is currently in Read-Only mode.")
        elif not order:
            link.error(order_id, 10147, f"OrderId {order_id} that needs to be cancelled is not found.")
        elif order.done:
            link.error(order_id, 10148, f"OrderId {order_id} that needs to be cancelled cannot be cancelled, state: {order.status}.")
        else:
            self._cancel(order)

    # --- Meldungen ---

    def _report(self, order: _Order, only: _Link | None = None) -> None:
        spec = pb.Order()
        spec.CopyFrom(order.order)
        spec.orderId, spec.clientId, spec.permId, spec.account = order.id, order.client, order.perm, self.account
        if order.stop:
            spec.trailStopPrice = order.stop
        filled = order.qty if order.status == "Filled" else 0.0
        for link in [only] if only else [x for x in self.links if x.client == order.client]:
            link.send("OpenOrder", orderId=order.id, contract=order.contract, order=spec, orderState=pb.OrderState(status=order.status))
            link.send("OrderStatus", orderId=order.id, status=order.status, filled=f"{filled:g}", remaining=f"{order.qty - filled:g}",
                      avgFillPrice=order.fill_price, permId=order.perm, parentId=spec.parentId, lastFillPrice=order.fill_price,
                      clientId=order.client, whyHeld="", mktCapPrice=0)

    def _values(self) -> list[tuple[str, str]]:
        worth = self.cash + sum(q * self.prices.get(s, c) for s, (q, c) in self.positions.items())
        rows = [("CashBalance", self.cash), ("TotalCashValue", self.cash), ("AvailableFunds", self.cash), ("NetLiquidation", worth)]
        return [(key, f"{value:.2f}") for key, value in rows]

    def _send_account(self, link: _Link) -> None:
        for key, value in self._values():
            link.send("AccountValue", key=key, value=value, currency="USD", accountName=self.account)

    def _send_multi(self, link: _Link, req: int) -> None:
        for key, value in self._values():
            link.send("AccountUpdateMulti", reqId=req, account=self.account, key=key, value=value, currency="USD")

    def _send_position(self, link: _Link, symbol: str) -> None:
        qty, cost = self.positions.get(symbol, (0.0, 0.0))
        link.send("Position", account=self.account, contract=self._contract(symbol), position=f"{qty:g}", avgCost=cost)

    def _send_portfolio(self, link: _Link, symbol: str) -> None:
        qty, cost = self.positions.get(symbol, (0.0, 0.0))
        price = self.prices.get(symbol, cost)
        link.send("PortfolioValue", contract=self._contract(symbol, "NASDAQ"), position=f"{qty:g}", marketPrice=price,
                  marketValue=qty * price, averageCost=cost, unrealizedPNL=(price - cost) * qty, realizedPNL=0, accountName=self.account)

    def _publish(self, symbol: str) -> None:
        for link in self.links:
            if link.positions:
                self._send_position(link, symbol)
            if link.account:
                self._send_account(link)
                self._send_portfolio(link, symbol)
            for req in link.multi:
                self._send_multi(link, req)

    @staticmethod
    def _now() -> str:
        return f"{datetime.now(ZoneInfo(ZONE)):%Y%m%d %H:%M:%S} {ZONE}"
