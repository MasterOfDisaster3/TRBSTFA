"""Lädt Kurse von Alpaca (Gratistarif): 30-Minuten-Kerzen aller Aktien, 5-Minuten-Kerzen der umsatzstärksten. Alles bleibt lokal.

Aufruf: python kurse_laden.py ORDNER TAGESORDNER
TAGESORDNER enthält mitglieder.json von forschung/rangliste/laden.py. Schlüssel und Geheimnis kommen über vault.py (APCA_API_KEY_ID, APCA_API_SECRET_KEY).
Unterbrochene Läufe setzen fort: Vorhandene Dateien werden nicht noch einmal geladen.
"""

from __future__ import annotations

import bisect
import json
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from trbstfa import net, vault  # noqa: E402

URL = "https://data.alpaca.markets/v2/stocks/bars"
START = "2016-01-04"  # Aktienliste und Namen von diesem Tag, damit spätere Gewinner nicht bevorzugt sind
LIQUID = 100  # so viele Aktien bekommen 5-Minuten-Kerzen
LIQUID_UNTIL = "2016-04-01"  # ausgewählt nach dem Umsatz vor diesem Tag, gehandelt wird erst danach
PER_MINUTE = 180  # erlaubt sind 200
NEW_YORK = ZoneInfo("America/New_York")


class Client:
    def __init__(self, key: str, secret: str):
        self.headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret, "User-Agent": net.API}
        self.lock, self.next, self.calls = threading.Lock(), 0.0, 0

    def get(self, params: dict) -> dict:
        for attempt in range(6):
            with self.lock:
                wait = max(self.next - time.monotonic(), 0)
                self.next = max(self.next, time.monotonic()) + 60 / PER_MINUTE
                self.calls += 1
            time.sleep(wait)
            try:
                with urllib.request.urlopen(urllib.request.Request(f"{URL}?{urllib.parse.urlencode(params)}", headers=self.headers), timeout=60) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as exc:
                if exc.code != 429 and exc.code < 500:
                    raise RuntimeError(f"HTTP {exc.code}: {exc.read()[:200].decode(errors='replace')}") from None
                time.sleep(10 * (attempt + 1))
            except OSError:
                time.sleep(5 * (attempt + 1))
        raise RuntimeError("Alpaca antwortet nicht")


def fetch(client: Client, symbol: str, frame: str, feed: str, start: str = START, end: str | None = None) -> dict:
    """Alle Kerzen einer Aktie, bereinigt um Splits und Dividenden."""
    end = end or (datetime.now(timezone.utc) - timedelta(days=1)).date().isoformat()
    params = {"symbols": symbol, "timeframe": frame, "start": start, "end": end, "limit": 10000, "adjustment": "all", "feed": feed, "asof": START}
    rows = []
    while True:
        page = client.get(params)
        for bars in (page.get("bars") or {}).values():
            rows += [(int(datetime.fromisoformat(b["t"].replace("Z", "+00:00")).timestamp()), b["o"], b["h"], b["l"], b["c"], b["v"]) for b in bars]
        if not page.get("next_page_token"):
            break
        params["page_token"] = page["next_page_token"]
    a = np.array(sorted(rows), float).reshape(-1, 6)
    return dict(zip(("ts", "o", "h", "l", "c", "v"), a.T))


def market_hours(ts: np.ndarray) -> np.ndarray:
    """Nur 9:30 bis 16:00 Uhr in New York."""
    days, idx = np.unique(ts // 86400, return_inverse=True)
    offset = np.array([datetime.fromtimestamp(d * 86400 + 54000, NEW_YORK).utcoffset().total_seconds() for d in days.tolist()])
    minute = (ts + offset[idx]) % 86400 / 60
    return (minute >= 570) & (minute < 960)


def save(path: Path, bars: dict) -> int:
    keep = market_hours(bars["ts"]) & (bars["l"] > 0)
    if keep.sum() < 1000:
        return 0
    bars = {k: x[keep] for k, x in bars.items()}
    part = path.with_name(path.name + ".part")
    with part.open("wb") as fh:
        np.savez_compressed(fh, ts=bars["ts"].astype(np.int64), **{k: bars[k].astype(np.float64 if k == "v" else np.float32) for k in ("o", "h", "l", "c", "v")})
    part.replace(path)
    return int(keep.sum())


def members(folder: Path) -> list[str]:
    """Mitglieder des S&P 500 am ersten Tag."""
    history = json.loads((folder / "mitglieder.json").read_text())
    return history[bisect.bisect_right([m[0] for m in history], START) - 1][1]


def most_traded(folder: Path) -> list[str]:
    until = datetime.fromisoformat(LIQUID_UNTIL).replace(tzinfo=timezone.utc).timestamp()
    volume = {}
    for p in (folder / "stunde").glob("*.npz"):
        z = np.load(p)
        early = z["ts"] < until
        volume[p.stem] = float((z["c"][early] * z["v"][early]).sum())
    return sorted(volume, key=volume.get, reverse=True)[:LIQUID]


def load_all(client: Client, folder: Path, symbols: list[str], frame: str, feed: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    missing_file = folder / "fehlend.json"
    missing = json.loads(missing_file.read_text()) if missing_file.exists() else {}
    todo = [s for s in symbols if not (folder / f"{s}.npz").exists() and s not in missing]
    lock, done = threading.Lock(), [0]

    def one(s: str) -> None:
        try:
            count = save(folder / f"{s}.npz", fetch(client, s.replace("-", "."), frame, feed))
            why = "" if count else "zu wenig Kurse"
        except RuntimeError as exc:
            if "HTTP 4" not in str(exc) or "HTTP 401" in str(exc) or "HTTP 403" in str(exc):
                raise
            why = str(exc)
        with lock:
            done[0] += 1
            if why:
                missing[s] = why
                missing_file.write_text(json.dumps(missing, indent=0))
            if done[0] % 25 == 0 or done[0] == len(todo):
                print(f"{frame}: {done[0]}/{len(todo)}, ohne Kurse {len(missing)}, Abrufe {client.calls}", flush=True)

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(one, todo))


def main() -> None:
    folder, daily = (Path(a).expanduser() for a in sys.argv[1:3])
    key, secret = vault.lookup("APCA_API_KEY_ID"), vault.lookup("APCA_API_SECRET_KEY")
    if not (key and secret):
        raise SystemExit("Zugang zu Alpaca fehlt: APCA_API_KEY_ID und APCA_API_SECRET_KEY")
    client = Client(key, secret)
    feed = "sip"
    try:  # reine Übungskonten bekommen womöglich nur die Kurse der Börse IEX
        first = fetch(client, "AAPL", "30Min", feed, "2016-01-04", "2016-02-01")
    except RuntimeError as exc:
        print("Alle Börsen nicht erlaubt:", exc)
        raise SystemExit("Abbruch. Nur mit Kursen einer Börse gilt der Prüfplan nicht, erst neu planen.") from None
    print(f"AAPL Januar 2016: {len(first['ts'])} Kerzen, Quelle {feed}", flush=True)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "quelle.txt").write_text("alpaca")
    load_all(client, folder / "stunde", members(daily), "30Min", feed)
    chosen = most_traded(folder)
    (folder / "liquide.json").write_text(json.dumps(chosen))
    load_all(client, folder / "minute", chosen, "5Min", feed)


if __name__ == "__main__":
    main()
