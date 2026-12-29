"""Interactive Brokers über IB Gateway (TWS API mit ib_async). Nur Papierkonto.

Stop und Ziel liegen als stehende Orders bei IBKR und wirken auch, wenn der Bot nicht läuft. Gebucht wird ausschließlich, was IBKR als
Ausführung meldet. Verwaltet wird nur, was im eigenen Buch steht.
"""

from __future__ import annotations

import logging
import math
import re
import time
import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

from ..fees import FeeModel
from ..models import Fill, Order, Side
from ..risk import RiskConfig
from .base import Broker, BrokerError, BrokerOffline, PackageMissing, Position

HOST = "127.0.0.1"  # fest: IB Gateway läuft auf demselben Rechner
LIVE_PORTS = frozenset({4001, 7496})
PAPER_ACCOUNT = re.compile(r"DU\d+")
ACCOUNT_NUMBER = re.compile(r"\b(?:DU|DF|U|F)\d{4,}\b")
BUFFER = 1.003  # Spielraum über dem Kurs beim Kauf
# Geplant ist jeder Kauf mit 2:1 (levels.py). Bis er ausgeführt ist, darf der Kurs etwas steigen, aber nie unter diese Grenze.
FLOOR_RATIO = RiskConfig().min_reward_to_risk_net
FUNDS = frozenset({"ETF", "ETN", "ETP", "ETC"})
ACCEPTED = frozenset({"PreSubmitted", "Submitted", "Filled"})
NETWORK = (ConnectionError, OSError, TimeoutError)

OFFLINE = ("Keine Verbindung zu IB Gateway. Bitte IB Gateway starten und im Papierkonto anmelden, unter Configure, Settings, API die "
           "Schnittstelle einschalten und dort den Port prüfen (Papierkonto: 4002). Stop und Ziel liegen weiter bei IBKR.")
READ_ONLY = ("IB Gateway läuft im Nur-Lese-Modus. Bitte unter Configure, Settings, API, Settings das Häkchen bei „Read-Only API“ "
             "entfernen.")
REQUIREMENT = "ib_async>=3.1,<4"  # wie im Extra ibkr in pyproject.toml
MISSING = 'Für Interactive Brokers fehlt ein Zusatzpaket. Installieren im Ordner des Bots mit: pip install -e ".[ibkr]"'
NOT_PAPER = "Abgebrochen: Der Bot handelt nur in einem IBKR-Papierkonto mit genau einem Konto. Bitte in IB Gateway „Paper Trading“ wählen."


def _lib():
    try:
        import ib_async
    except ImportError:
        raise PackageMissing(MISSING) from None
    return ib_async


def _parts(ref: str) -> tuple[str, str, str] | None:
    """orderRef „trbstfa:<Kürzel>:<art>:<id>“ → (Kürzel, art, id)."""
    parts = (ref or "").split(":")
    return tuple(parts[1:]) if len(parts) == 4 and parts[0] == "trbstfa" else None


def _ref(symbol: str, kind: str, ident: str) -> str:
    return f"trbstfa:{symbol}:{kind}:{ident}"


def _base_id(exec_id: str) -> str:
    return exec_id.rsplit(".", 1)[0]  # Korrekturen von IBKR ändern nur den letzten Punktteil


def _tick(price: float, tick: Decimal, rounding: str) -> float:
    return float((Decimal(str(round(price, 6))) / tick).to_integral_value(rounding) * tick)


class IBKRBroker(Broker):
    id = "ibkr"
    spielgeld = True  # verbindet sich nur mit einem Papierkonto

    def __init__(self, data: dict, fees: FeeModel, budget: float, *, port: int = 4002, client_id: int = 17,
                 refuse: Callable[[str], str | None] = lambda symbol: None, save: Callable[[dict], None] = lambda data: None,
                 make_ib: Callable[[], object] | None = None, wait: float = 30.0):
        if int(port) in LIVE_PORTS:
            raise BrokerError(f"Port {int(port)} gehört zum Echtgeldhandel. Der Bot verbindet sich nur mit dem Papierkonto (Port 4002).")
        self.fees, self.currency, self.fx_rate_to_eur, self.cash = fees, "USD", 1.0, budget
        self.clock: datetime | None = None
        self.trail_pct: float | None = None
        self.allow_short = False
        self.wait, self.client_id, self._refuse, self.save = wait, client_id, refuse, save
        self._contracts: dict[str, tuple] = {}
        self._funds: set[str] = set()
        self._later: dict[str, list[Fill]] = {}  # gebucht, aber noch nicht gemeldet
        self._errors: list[str] = []
        self.load_state(data)
        self.ib = make_ib() if make_ib else _lib().IB()
        self._connect(int(port))
        self._reconcile()

    def __repr__(self) -> str:
        return f"IBKRBroker(Papierkonto, {len(self.positions)} Positionen)"

    def load_state(self, data: dict) -> None:
        super().load_state(data)
        self.pending: list[dict] = [dict(i) for i in data.get("auftraege", [])]
        self.reported: list[str] = list(data.get("gemeldet", []))
        self.paused: dict[str, str] = dict(data.get("pausiert", {}))

    def to_state(self) -> dict:
        return {**super().to_state(), "auftraege": [dict(i) for i in self.pending], "gemeldet": self.reported[-500:],
                "pausiert": dict(self.paused)}

    def close(self) -> None:
        self.ib.disconnect()

    def refusal(self, symbol: str) -> str | None:
        return self._refuse(symbol) or self.paused.get(symbol)

    # Verbindung

    def _connect(self, port: int) -> None:
        log = logging.getLogger("ib_async")  # schreibt sonst Kontonummern auf stderr
        log.setLevel(logging.CRITICAL + 1)
        log.propagate = False
        log.addHandler(logging.NullHandler())
        lib = _lib()
        fetch = (lib.StartupFetch.POSITIONS | lib.StartupFetch.ORDERS_OPEN | lib.StartupFetch.ACCOUNT_UPDATES
                 | lib.StartupFetch.EXECUTIONS)
        self.ib.RequestTimeout = self.wait
        self.ib.errorEvent += self._on_error
        try:
            self.ib.connect(HOST, port, clientId=self.client_id, timeout=min(self.wait, 10), readonly=False,
                            raiseSyncErrors=True, fetchFields=fetch)
        except NETWORK:
            raise (BrokerError(READ_ONLY) if READ_ONLY in self._errors else BrokerOffline(OFFLINE)) from None
        self._account = ""
        self._check_account()
        if READ_ONLY in self._errors:
            self.ib.disconnect()
            raise BrokerError(READ_ONLY)

    def _on_error(self, req_id, code, message, *_) -> None:
        if re.search(r"read[- ]?only", str(message), re.IGNORECASE):
            self._errors.append(READ_ONLY)

    def _check_account(self) -> str:
        accounts = list(self.ib.managedAccounts())
        if len(accounts) != 1 or not PAPER_ACCOUNT.fullmatch(accounts[0]) or self._account not in ("", accounts[0]):
            self.ib.disconnect()
            raise BrokerError(NOT_PAPER)
        self._account = accounts[0]
        return accounts[0]

    def _scrub(self, text: str) -> str:
        return ACCOUNT_NUMBER.sub("[Konto]", text.replace(self._account or "\0", "[Konto]"))

    def _ask(self, call: Callable, *args):
        if not self.ib.isConnected():
            raise BrokerOffline(OFFLINE)
        try:
            return call(*args)
        except NETWORK:
            raise BrokerOffline(OFFLINE) from None

    def _refresh(self) -> None:
        # Bestand zuerst: Was danach noch ausgeführt wird, steht in den Ausführungen und fehlt so nie unerklärt.
        self._ask(self.ib.reqPositions)
        self._ask(self.ib.reqExecutions)

    def _wait(self, done: Callable[[], bool], trades: list | None = None, limit: float | None = None) -> bool:
        end = time.monotonic() + (self.wait if limit is None else limit)
        while True:
            if any(t.orderStatus.status == "Disconnected" for t in trades or []):
                raise BrokerOffline(OFFLINE)
            if done():
                return True
            left = end - time.monotonic()
            if left <= 0:
                return False
            self._ask(self.ib.waitOnUpdate, min(left, 0.5))

    # Orders

    def _send(self, contract, order):
        """Der einzige Weg, eine Order an IBKR zu schicken."""
        order.account = self._check_account()
        if not self.ib.isConnected():
            raise BrokerOffline(OFFLINE)
        try:
            return self.ib.placeOrder(contract, order)
        except NETWORK:
            raise BrokerOffline(OFFLINE) from None

    def _own(self, symbol: str, *kinds: str) -> list:
        """Lebende eigene Orders dieser Aktie."""
        found = ((t, _parts(t.order.orderRef)) for t in self._ask(self.ib.openTrades))
        return [t for t, p in found if p and p[0] == symbol and p[1] in kinds]

    def _cancel(self, trades: list) -> bool:
        """Storniert und wartet auf die Bestätigung."""
        if any(t.order.clientId != self.client_id for t in trades):
            return False  # fremde clientId: Die Ordernummer könnte bei uns eine andere Order treffen
        for trade in trades:
            if not trade.isDone():
                self._ask(self.ib.cancelOrder, trade.order)
        return self._wait(lambda: all(t.isDone() for t in trades), trades)

    def _contract(self, symbol: str) -> tuple:
        """(Kontrakt, kleinster Kursschritt, Handelszeiten), je Lauf einmal erfragt."""
        if symbol not in self._contracts:
            wanted = _lib().Stock(symbol.replace("-", " "), "SMART", "USD")
            found = self._ask(self.ib.qualifyContracts, wanted)
            details = self._ask(self.ib.reqContractDetails, found[0]) if found and found[0] else []
            if not details:
                raise BrokerError(f"{symbol} ist bei Interactive Brokers unbekannt oder nicht eindeutig.")
            tick = details[0].minTick or Decimal("0.01")
            if details[0].stockType in FUNDS:
                self._funds.add(symbol)
            self._contracts[symbol] = (found[0], tick, details[0].liquidSessions())
        return self._contracts[symbol]

    def _require_open(self, symbol: str) -> tuple:
        contract, tick, sessions = self._contract(symbol)
        now = datetime.now(timezone.utc)
        if not any(s.start <= now <= s.end for s in sessions):
            raise BrokerError("Die Börse ist geschlossen")
        return contract, tick

    def _held(self, symbol: str) -> int:
        name = symbol.replace("-", " ")
        positions = self.ib.positions(self._account)
        held = sum(p.position or 0 for p in positions if p.contract.symbol == name and p.contract.secType == "STK")
        return max(0, math.floor(held))

    # Ausführungen buchen

    def _intent(self, ref: str) -> dict | None:
        return next((i for i in self.pending if i["ref"] == ref), None)

    def _new(self, symbol: str) -> list[list]:
        """Noch nicht gebuchte eigene Ausführungen, je Order gebündelt, in zeitlicher Folge."""
        seen, found = set(self.reported), {}
        for fill in self.ib.fills():
            e = fill.execution
            p = _parts(e.orderRef)
            if not p or p[0] != symbol or e.acctNumber != self._account or _base_id(e.execId) in seen:
                continue
            if p[1] != "kauf" or self._intent(e.orderRef):  # ohne gemerkte Absicht kein Kauf: Stop und Ziel wären unbekannt
                found[_base_id(e.execId)] = fill
        groups: dict[str, list] = {}
        for fill in sorted(found.values(), key=lambda f: (f.execution.time, _parts(f.execution.orderRef)[1] != "kauf")):
            groups.setdefault(fill.execution.orderRef, []).append(fill)
        return list(groups.values())

    def _collect(self, symbol: str, ref: str | None = None) -> list[Fill]:
        groups = [g for g in self._new(symbol) if ref in (None, g[0].execution.orderRef)]
        # erst alle Gebühren abwarten: Bricht dabei die Verbindung ab, ist noch nichts gebucht
        self._wait(lambda: all(f.commissionReport.commissionAndFees is not None for g in groups for f in g), limit=min(self.wait, 5))
        booked = [self._book_executions(g) for g in groups]
        return [fill for fill in booked if fill]

    def _book_executions(self, group: list) -> Fill | None:
        ref = group[0].execution.orderRef
        symbol, kind, _ = _parts(ref)
        intent, pos = self._intent(ref) or {}, self.positions.get(symbol)
        shares = [float(f.execution.shares) for f in group]
        quantity = sum(shares)
        price = sum(n * float(f.execution.price) for n, f in zip(shares, group)) / quantity
        fees = [f.commissionReport.commissionAndFees for f in group]
        commission = float(sum(fees)) if None not in fees else self.fees.commission(quantity, price)
        when = max(f.execution.time for f in group).astimezone(timezone.utc)
        self.reported += [_base_id(f.execution.execId) for f in group]
        side = Side.BUY if kind == "kauf" else Side.SELL
        if side is Side.SELL:
            quantity = min(quantity, pos.quantity if pos else 0)
        fill = None
        if quantity > 0:
            stop_reason = "Trailing-Stop" if pos and pos.trail_pct else "Stop-Loss"
            reason = {"stop": stop_reason, "ziel": "Take-Profit"}.get(kind, intent.get("grund", ""))
            order = Order(symbol, side, quantity, None, intent.get("stop"), intent.get("ziel"), reason)
            saved, self.trail_pct = self.trail_pct, intent.get("trail")
            try:
                fill = self._book(order, quantity, price, commission, when)
            finally:
                self.trail_pct = saved
        if intent and not any(t.order.orderRef == ref for t in self._own(symbol, kind)):
            self._forget(ref)
        return fill

    def _remember(self, order: Order, kind: str, ident: str) -> str:
        """Absicht sichern, bevor etwas gesendet wird: Bricht die Verbindung ab, bucht der nächste Lauf nach."""
        ref = _ref(order.symbol, kind, ident)
        self.pending.append({"symbol": order.symbol, "seite": order.side.value, "stueck": order.quantity, "stop": order.stop_loss,
                             "ziel": order.take_profit, "trail": self.trail_pct, "grund": order.reason, "ref": ref})
        self.save(self.to_state())
        return ref

    def _forget(self, ref: str) -> None:
        if self._intent(ref):
            self.pending = [i for i in self.pending if i["ref"] != ref]
            self.save(self.to_state())

    def _drop_dead(self) -> None:
        """Absichten ohne Ausführung und ohne lebende Order verwerfen."""
        for intent in list(self.pending):
            symbol, _, ident = _parts(intent["ref"])
            unbooked = any(g[0].execution.orderRef == intent["ref"] for g in self._new(symbol))
            # Lebt noch Stop oder Ziel dazu, wurde wohl gekauft, auch wenn IBKR die Ausführung nicht mehr meldet.
            alive = any(_parts(t.order.orderRef)[2] == ident for t in self._own(symbol, "kauf", "verkauf", "stop", "ziel"))
            if not unbooked and not alive:
                self._forget(intent["ref"])

    def _reconcile(self) -> None:
        self._ask(self.ib.reqAllOpenOrders)
        self._refresh()
        symbols = {i["symbol"] for i in self.pending}
        stale = [t for s in symbols for t in self._own(s, "kauf")]  # auf einen alten Kauf wartet niemand mehr
        if stale:
            self._cancel(stale)
            self._refresh()
        self._drop_dead()
        for symbol in list(self.positions):
            if not self._new(symbol):  # sonst erst buchen, das geschieht in update_price
                self._protect(symbol)

    # Schutz

    def _protect(self, symbol: str) -> None:
        """Genau ein Paar aus Stop und Ziel über die Stückzahl im Buch, nie über mehr als im Konto liegt."""
        pos, legs = self.positions.get(symbol), self._own(symbol, "stop", "ziel")
        if self._own(symbol, "kauf", "verkauf") or any(t.orderStatus.filled for t in legs):
            return  # gerade in Ausführung
        if not pos:
            unclear = {_parts(i["ref"])[2] for i in self.pending if i["symbol"] == symbol}
            if any(_parts(t.order.orderRef)[2] in unclear for t in legs):
                self.paused[symbol] = f"Ein Kauf von {symbol} wurde wohl ausgeführt, IBKR meldet ihn nicht mehr. Bitte im Konto prüfen."
            else:
                self._cancel(legs)
                self.paused.pop(symbol, None)
            return
        if self._held(symbol) < pos.quantity:  # IBKR meldet den Bestand manchmal erst kurz nach der Ausführung
            self._wait(lambda: self._held(symbol) >= pos.quantity, limit=min(self.wait, 3))
        quantity = min(int(pos.quantity), self._held(symbol))
        missing = quantity < pos.quantity
        if missing:
            self.paused[symbol] = (f"Im Konto liegen weniger {symbol} als im Buch des Bots, ohne passende Ausführung. "
                                   "Bitte im Konto prüfen, bis dahin keine Order für diese Aktie.")
        if quantity and self._fits(symbol, legs, pos, quantity):
            if not missing:
                self.paused.pop(symbol, None)
            return
        reason = self._replace_protection(symbol, legs, pos, quantity)
        if not missing:
            if reason:
                self.paused[symbol] = f"Für {symbol} liegt kein Stop und Ziel bei IBKR: {reason}"
            else:
                self.paused.pop(symbol, None)

    def _protect_booked(self, symbol: str) -> None:
        """Nach dem Buchen: Ein Abbruch darf die Ausführung nicht verschlucken, sie muss noch ins Journal."""
        try:
            self._protect(symbol)
        except BrokerOffline:
            self.paused[symbol] = "Die Verbindung brach ab, bevor Stop und Ziel geprüft waren."

    def _fits(self, symbol: str, legs: list, pos: Position, quantity: int) -> bool:
        by_kind = {_parts(t.order.orderRef)[1]: t for t in legs}
        if len(legs) != 2 or set(by_kind) != {"stop", "ziel"} or any(t.orderStatus.status == "PendingCancel" for t in legs):
            return False
        stop, target = by_kind["stop"].order, by_kind["ziel"].order
        tick = self._contract(symbol)[1]
        paired = stop.ocaGroup and stop.ocaGroup == target.ocaGroup and stop.ocaType == target.ocaType == 1
        if not paired or not stop.totalQuantity == target.totalQuantity == quantity:
            return False
        if float(target.lmtPrice) != _tick(pos.take_profit, tick, ROUND_CEILING):
            return False
        if pos.trail_pct:  # der Stopkurs wandert bei IBKR selbst, nur der Abstand zählt
            return stop.orderType == "TRAIL" and float(stop.trailingPercent) == round(pos.trail_pct * 100, 4)
        return stop.orderType == "STP" and float(stop.auxPrice) == _tick(pos.stop_loss, tick, ROUND_CEILING)

    def _replace_protection(self, symbol: str, legs: list, pos: Position, quantity: int) -> str | None:
        """Gibt den Grund zurück, wenn kein Schutz gelegt werden konnte."""
        if not self._cancel(legs):
            return "Der alte Schutz ließ sich nicht stornieren."
        if not quantity:
            return None
        self._refresh()
        if self._new(symbol):
            return None  # beim Stornieren wurde noch ausgeführt, erst buchen
        if pos.stop_loss is None or pos.take_profit is None:
            return "Im Buch fehlen Stop oder Ziel."
        try:
            contract, tick, _ = self._contract(symbol)
            ident = uuid.uuid4().hex[:10]
            trades = [self._send(contract, o) for o in self._pair(symbol, ident, quantity, pos.stop_loss, pos.take_profit,
                                                                 pos.trail_pct, tick)]
            self._wait(lambda: all(t.orderStatus.status in ACCEPTED for t in trades) or any(t.isDone() for t in trades), trades)
            if all(t.orderStatus.status in ACCEPTED for t in trades):
                return None
            self._cancel(trades)
            return self._why(trades)
        except BrokerOffline:
            raise
        except BrokerError as exc:
            return str(exc)

    def _pair(self, symbol: str, ident: str, quantity: int, stop: float, target: float, trail: float | None, tick: Decimal) -> list:
        lib = _lib()
        common = {"tif": "GTC", "outsideRth": False, "ocaGroup": f"trbstfa:{symbol}:{ident}", "ocaType": 1}
        profit = lib.LimitOrder("SELL", quantity, _tick(target, tick, ROUND_CEILING), orderRef=_ref(symbol, "ziel", ident),
                                transmit=True, **common)
        level, ref = _tick(stop, tick, ROUND_CEILING), _ref(symbol, "stop", ident)
        if trail:
            loss = lib.Order(action="SELL", totalQuantity=quantity, orderType="TRAIL", trailingPercent=round(trail * 100, 4),
                             trailStopPrice=level, orderRef=ref, **common)
        else:
            loss = lib.StopOrder("SELL", quantity, level, orderRef=ref, **common)
        return [profit, loss]

    def _why(self, trades: list) -> str:
        if READ_ONLY in self._errors or any("read-only" in e.message.lower() for t in trades for e in t.log):
            return READ_ONLY
        messages = [e.message for t in trades for e in t.log if e.errorCode]
        return self._scrub(f"IBKR meldet: {messages[0]}") if messages else "IBKR hat die Order nicht angenommen."

    # Schnittstelle

    def update_price(self, symbol: str, price: float, time: datetime | None = None, high: float | None = None,
                     low: float | None = None, open_: float | None = None) -> list[Fill]:
        self.last_prices[symbol] = price
        if time is not None:
            self.clock = time
        self._refresh()
        fills = self._later.pop(symbol, []) + self._collect(symbol)
        if fills:
            self._protect_booked(symbol)
        else:
            self._protect(symbol)
        pos = self.positions.get(symbol)
        if pos and pos.trail_pct:
            pos.high_water = max(pos.high_water or pos.avg_price, price, high or price)
            pos.stop_loss = max(pos.stop_loss or 0.0, pos.high_water * (1 - pos.trail_pct))
        return fills

    def place_order(self, order: Order) -> Fill:
        if order.quantity <= 0 or order.quantity != int(order.quantity):
            raise BrokerError("Nur ganze Stückzahlen über null.")
        return self._buy(order) if order.side is Side.BUY else self._sell(order)

    def _limit(self, order: Order, tick: Decimal) -> float:
        last = self.last_prices.get(order.symbol, order.limit_price)
        if last is None:
            raise BrokerError(f"Kein Kurs für {order.symbol}")
        caps = [last * BUFFER]
        if order.limit_price is not None:
            caps.append(order.limit_price * BUFFER)
        if order.symbol not in self.positions:
            caps.append((order.take_profit + FLOOR_RATIO * order.stop_loss) / (1 + FLOOR_RATIO))
        limit = _tick(min(caps), tick, ROUND_FLOOR)
        if limit < _tick(last, tick, ROUND_FLOOR):
            raise BrokerError(f"{order.symbol}: Der Kurs ist schon zu hoch, das Ziel lohnt den möglichen Verlust nicht mehr.")
        return limit

    def dollars(self) -> float:
        """Echtes Dollarguthaben im Konto, ohne Kredit und ohne andere Währungen."""
        return sum(float(v.value) for v in self.ib.accountValues(self._account) if v.tag == "CashBalance" and v.currency == "USD")

    def _check_money(self, quantity: int, limit: float) -> None:
        cost, dollars = quantity * limit + self.fees.commission(quantity, limit), self.dollars()
        if cost > dollars:
            raise BrokerError(f"Nicht genug Dollar im Konto: nötig sind {cost:,.2f} USD, vorhanden {dollars:,.2f} USD. "
                              "Euro werden nicht automatisch getauscht.")
        if cost > self.cash:
            raise BrokerError(f"Nicht genug Budget des Bots: nötig sind {cost:,.2f} USD, frei {self.cash:,.2f} USD.")

    def _buy(self, order: Order) -> Fill:
        symbol, quantity = order.symbol, int(order.quantity)
        if order.stop_loss is None or order.take_profit is None:
            raise BrokerError("Kein Kauf ohne Stop und Ziel.")
        self._refresh()
        if reason := self.refusal(symbol):
            raise BrokerError(reason)
        if self._new(symbol) or self._own(symbol, "kauf", "verkauf"):
            raise BrokerError(f"Für {symbol} steht noch eine Ausführung aus. Erst beim nächsten Lauf wieder kaufen.")
        contract, tick = self._require_open(symbol)
        if symbol in self._funds:  # alle Kontrakte hier sind US-Papiere in Dollar
            raise BrokerError(f"{symbol} ist ein US-Fonds. Kleinanleger in der EU dürfen ihn nicht kaufen, das Informationsblatt fehlt.")
        limit = self._limit(order, tick)
        self._check_money(quantity, limit)
        ident = uuid.uuid4().hex[:10]
        ref = self._remember(order, "kauf", ident)
        trades = self._send_bracket(contract, order, ident, limit, tick)
        parent = trades[0]
        if not self._wait(lambda: parent.isDone() or READ_ONLY in self._errors, trades) or not parent.isDone():
            if not self._cancel([parent]):
                raise BrokerError(f"IBKR bestätigt die Stornierung für {symbol} nicht. Bitte im Konto prüfen.")
        self._refresh()
        fills = self._collect(symbol, ref)
        if not fills:
            self._cancel(trades)
            self._drop_dead()
            why = self._why(trades) if any(e.errorCode for t in trades for e in t.log) else "Zum Limit war nichts zu bekommen."
            raise BrokerError(f"{symbol} nicht gekauft. {why}")
        self._protect_booked(symbol)
        return fills[0]

    def _send_bracket(self, contract, order: Order, ident: str, limit: float, tick: Decimal) -> list:
        lib, quantity = _lib(), int(order.quantity)
        parent = lib.LimitOrder("BUY", quantity, limit, tif="DAY", outsideRth=False, transmit=False,
                                orderRef=_ref(order.symbol, "kauf", ident))
        trades = [self._send(contract, parent)]
        children = self._pair(order.symbol, ident, quantity, order.stop_loss, order.take_profit, self.trail_pct, tick)
        for child, transmit in zip(children, (False, True)):
            child.parentId, child.transmit = parent.orderId, transmit
            trades.append(self._send(contract, child))
        return trades

    def _sell(self, order: Order) -> Fill:
        symbol, pos = order.symbol, self.positions.get(order.symbol)
        if not pos or order.quantity > pos.quantity:
            raise BrokerError(f"Verkauf abgelehnt: Der Bot hält nicht so viele {symbol}. Leerverkäufe gibt es nicht.")
        self._refresh()
        if done := self._collect(symbol):  # Stop oder Ziel waren schneller
            return self._finish_sale(symbol, done)
        contract, _ = self._require_open(symbol)
        if self._own(symbol, "verkauf"):
            raise BrokerError(f"Für {symbol} läuft schon ein Verkauf.")
        if self._held(symbol) < pos.quantity:
            self._protect(symbol)
            raise BrokerError(self.paused.get(symbol, f"Im Konto liegen zu wenige {symbol}."))
        if not self._cancel(self._own(symbol, "stop", "ziel")):
            self._protect(symbol)
            raise BrokerError(f"{symbol} nicht verkauft: IBKR bestätigt die Stornierung von Stop und Ziel nicht.")
        self._refresh()
        if done := self._collect(symbol):  # während des Stornierens ausgeführt
            return self._finish_sale(symbol, done)
        return self._sell_at_market(contract, order)

    def _sell_at_market(self, contract, order: Order) -> Fill:
        symbol = order.symbol
        ref = self._remember(order, "verkauf", uuid.uuid4().hex[:10])
        trade = self._send(contract, _lib().MarketOrder("SELL", int(order.quantity), tif="DAY", outsideRth=False, orderRef=ref))
        if not self._wait(lambda: trade.isDone() or READ_ONLY in self._errors, [trade]) or not trade.isDone():
            self._cancel([trade])
        self._refresh()
        fills = self._collect(symbol, ref)
        if not fills:
            self._drop_dead()
            self._protect(symbol)
            raise BrokerError(f"{symbol} nicht verkauft. {self._why([trade])}")
        return self._finish_sale(symbol, fills)

    def _finish_sale(self, symbol: str, fills: list[Fill]) -> Fill:
        self._later.setdefault(symbol, []).extend(fills[1:])
        self._protect_booked(symbol)  # ein Rest braucht wieder Schutz
        return fills[0]
