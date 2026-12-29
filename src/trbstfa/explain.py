"""Klartext-Begründungen für Strategien, Marktlagen und Orders (für Berichte und Dashboard)."""

from __future__ import annotations

import re

REGIME_TEXT = {
    "aufwaerts": "Aufwärtstrend (Kurs über dem steigenden 200-Tage-Durchschnitt)",
    "abwaerts": "Abwärtstrend (Kurs unter dem fallenden 200-Tage-Durchschnitt)",
    "seitwaerts": "Seitwärtsphase (kein klarer Trend)",
    "volatil": "Volatile Phase (Schwankung deutlich über dem Jahresmittel)",
}


_END = re.compile(r"[^\s.]{3,}[.!?](?= +[A-ZÄÖÜ„]|$)")  # nicht hinter „z. B.“


def whole(text: str, limit: int = 300) -> str:
    """Kürzt, ohne mitten im Wort aufzuhören: nach dem letzten ganzen Satz, sonst nach dem letzten ganzen Wort. Texte, die früher genau
    an der Grenze abgeschnitten wurden, enden danach ebenso sauber."""
    if len(text) < limit or len(text) == limit and text[-1] in ".!?…":
        return text
    text = text[:limit]
    ends = [m.end() for m in _END.finditer(text)]
    return text[:ends[-1]] if ends and ends[-1] > 80 else text[:limit - 2].rpartition(" ")[0].rstrip(",;:") + " …"


def _tf(tf: str) -> str:
    return {"1d": "Tage", "1h": "Stunden", "60m": "Stunden", "15m": "15-Minuten-Kerzen", "5m": "5-Minuten-Kerzen"}.get(tf, "Kerzen")


def strategy_text(family: str, params, tf: str = "1d") -> tuple[str, str]:
    """(Kaufbedingung, Verkaufsbedingung) in Klartext."""
    p = list(params)
    u = _tf(tf)
    if family == "regel":
        from .rules import conditions, from_compact
        buy, sell = conditions(from_compact(p[0]))
        return f"Eigene Regel: {buy}", sell
    if family == "rsi_reversion":
        n, lo, hi = p
        return (f"Kurzer Rücksetzer: RSI über {n} {u} fällt unter {lo:g} (überverkauft)",
                f"RSI steigt über {hi:g} (Erholung abgeschlossen)")
    if family == "trend_rsi":
        n, lo, hi, trend = p
        return (f"Rücksetzer im Trend: RSI über {n} {u} unter {lo:g} und Kurs über dem Durchschnitt der letzten {trend} {u}",
                f"RSI steigt über {hi:g} oder Kurs fällt unter diesen Durchschnitt")
    if family == "sma_cross":
        f, s = p
        return (f"Trendfolge: {f}er-Durchschnitt liegt über dem {s}er-Durchschnitt",
                f"{f}er-Durchschnitt fällt unter den {s}er-Durchschnitt")
    if family == "breakout":
        e, x = p
        return (f"Ausbruch: Kurs über dem Hoch der letzten {e} {u}", f"Kurs unter dem Tief der letzten {x} {u}")
    return (f"{family}{tuple(p)}", "laut Strategie")


_REASON = re.compile(r"^(?P<regime>\w+): (?P<family>[a-z_]+)\((?P<params>[^)]*)\)(?P<rest>.*)$")


def reason_text(reason: str | None) -> str:
    """Übersetzt ein Order-Kürzel wie 'aufwaerts: rsi_reversion(5, 20, 70)' in einen Satz."""
    if not reason:
        return "–"
    if reason in ("Stop-Loss", "Take-Profit", "Trailing-Stop"):
        return {"Stop-Loss": "Stop-Loss-Order ausgelöst (Verlustbegrenzung)",
                "Trailing-Stop": "Trailing-Stop-Order ausgelöst (Kurs fiel um den festgelegten Abstand unter sein Hoch seit dem Kauf)",
                "Take-Profit": "Take-Profit-Order ausgelöst (Kursziel erreicht, Gewinn gesichert)"}[reason]
    if reason.startswith(("Nachkauf", "Nachricht:", "Anlagehorizont", "Verlustgrenze", "IPO-Regel")):
        return reason
    m = _REASON.match(reason)
    if not m:
        return reason
    from .strategies import StrategySpec
    spec = StrategySpec.parse(f"{m['family']}({m['params']})")
    buy, sell = strategy_text(spec.family, spec.params) if spec else (f"{m['family']}({m['params']})", "laut Strategie")
    regime = REGIME_TEXT.get(m["regime"], m["regime"])
    if "steigt aus" in m["rest"]:
        return f"Marktlage: {regime}. Verkaufssignal: {sell}."
    if m["rest"].strip():
        return f"Marktlage: {regime}. {m['rest'].strip()}"
    return f"Marktlage: {regime}. Kaufsignal: {buy}. Verkaufsbedingung: {sell}."
