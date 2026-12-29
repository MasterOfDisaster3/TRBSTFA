"""Dashboard als eine einzige HTML-Datei (ohne Server, auch am Handy lesbar).

Dieselbe Oberfläche wie die App (app.py, assets/app.js), mit Tageskerzen und dem Stand des letzten Laufs. Kerzen von Stunden
und Minuten sowie das Gespräch mit der KI gibt es nur in der App, weil diese Datei ohne Server auskommt.
Sie enthält Kurse und Schlagzeilen Dritter und liegt deshalb in data/, nicht im öffentlichen state-Ordner.
Charts: TradingView Lightweight Charts™ (Apache-2.0, https://www.tradingview.com/lightweight-charts/), eingebettet aus assets/.
"""

from __future__ import annotations

from pathlib import Path

from . import view
from .paths import data_dir
from .strategies import readable


def _rule_text(entry: dict | None) -> str:
    rule = (entry or {}).get("widerlegt_wenn") or {}
    if not rule:
        return "–"
    parts = []
    if rule.get("verluste_in_folge"):
        parts.append(f"{rule['verluste_in_folge']} Verluste in Folge")
    if rule.get("verlust_pct") is not None:
        parts.append(f"Verlust ab {rule['verlust_pct']:.1f} %")
    return " oder ".join(parts) + (f" ({entry.get('quelle')})" if entry.get("quelle") else "")


def _events(runner: dict) -> list[dict]:
    ev = [{"time": n.get("time", ""), "kind": "Meldung", "symbol": "–", "text": f"{n['title']}: {n['body']}"}
          for n in runner.get("notifications", [])]
    ev += [{"time": n.get("time", ""), "kind": "Nachricht, nicht gefragt" if n.get("decision") == "nicht_gefragt"
            else "Nachricht", "symbol": n.get("symbol", ""),
            "text": f"{n.get('decision')} ({n.get('by')}): {n.get('reason')} – "
                    + "; ".join(h['title'] for h in n.get('headlines', [])[:2])} for n in runner.get("news_log", [])]
    ev += [{"time": f.get("time", ""), "kind": "Widerlegung", "symbol": f.get("symbol", ""),
            "text": f"{readable(f.get('strategy'))}: {'widerlegt' if f.get('widerlegt') else 'nicht widerlegt'} – {f.get('reason')}"}
           for f in runner.get("falsify_log", [])]
    return sorted(ev, key=lambda e: e["time"], reverse=True)[:40]


def default_path(state_dir: Path) -> Path:
    return data_dir(state_dir) / "dashboard.html"


def build_dashboard(state_dir: Path, watchlist: list[str], fetch, out: Path | None = None) -> Path:
    """Schreibt die Seite. Aktien ohne Kursdaten fehlen darin, ein Fehler im Chart steht als Text in der Seite."""
    from .app import AppData, export_app
    bars = {}
    for symbol in dict.fromkeys([*watchlist, *view.load(state_dir / "broker.json", {}).get("positions", {}), "SPY"]):
        try:
            bars[symbol] = fetch(symbol)
        except Exception:
            continue
    (state_dir / "dashboard.html").unlink(missing_ok=True)  # frühere Fassungen lagen im öffentlichen Ordner
    out = out or default_path(state_dir)
    out.parent.mkdir(parents=True, exist_ok=True)
    return export_app(AppData(state_dir, watchlist, bars.__getitem__), out)
