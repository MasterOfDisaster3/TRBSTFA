"""Zwei veröffentlichte Daytrading-Strategien auf Kursen nach dem Ende ihrer Studien. Prüfplan: README.md, Nachtrag 4.

    python tagehandel.py ORDNER [ERGEBNIS.md]

ORDNER enthält Kerzen der Börsenzeit (New York) als CSV mit datetime, open, high, low, close, volume:
QQQ_5min*.csv, SPY_5min*.csv und QQQ_1min*.csv. Schreibt Ergebnisse, keine Kurse.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rangliste")]
import intraday as it  # noqa: E402
import modell as md  # noqa: E402

AB_ORB, AB_VWAP = "2023-03-01", "2023-10-01"   # die Kurse der Studien enden am 17.02.2023 und am 28.09.2023
RISIKO, ZIEL = 0.01, 10                        # höchstens 1 % des Depots am Stop, Ziel beim Zehnfachen des Risikos


def tage(d: pd.DataFrame, ab: str | None):
    d = d.loc[ab:] if ab else d
    for tag, x in d.groupby(d.index.normalize()):
        if len(x) >= 10 and x.index[0].strftime("%H:%M") == "09:30":
            yield tag, x["open"].to_numpy(), x["high"].to_numpy(), x["low"].to_numpy(), x["close"].to_numpy(), x["volume"].to_numpy()


def ausbruch(d: pd.DataFrame, ab: str | None, nur_kauf: bool = False) -> pd.DataFrame:
    """Opening Range Breakout: in Richtung der ersten fünf Minuten zur Eröffnung der zweiten Kerze, Stop am anderen Ende der ersten.
    Treffen Stop und Ziel in dieselbe Kerze, zählt der Stop. Je Tag Rendite vor Kosten, gehandelter Anteil und Schluss."""
    zeilen = []
    for tag, o, h, t, c, _ in tage(d, ab):
        seite, brutto, umsatz, r_fach = int(np.sign(c[0] - o[0])), 0.0, 0.0, np.nan
        kauf, stop = o[1], t[0] if seite > 0 else h[0]
        risiko = (kauf - stop) * seite
        if seite and risiko > 0 and not (nur_kauf and seite < 0):
            ziel, ende = kauf + seite * ZIEL * risiko, c[-1]
            for k in range(1, len(c)):
                schlecht, gut = (t[k], h[k]) if seite > 0 else (h[k], t[k])
                if (schlecht - stop) * seite <= 0:
                    ende = stop if k == 1 or (o[k] - stop) * seite > 0 else o[k]
                    break
                if (gut - ziel) * seite >= 0:
                    ende = ziel if (o[k] - ziel) * seite < 0 else o[k]
                    break
            w = min(1.0, RISIKO * kauf / risiko)  # ohne Kredit
            brutto, umsatz, r_fach = w * seite * (ende / kauf - 1), 2 * w, (ende - kauf) * seite / risiko
        zeilen.append((tag, brutto, umsatz, r_fach, c[-1]))
    return pd.DataFrame(zeilen, columns=["tag", "brutto", "umsatz", "r", "schluss"]).set_index("tag")


def durchschnittskurs(d: pd.DataFrame, ab: str | None, nur_kauf: bool = False) -> pd.DataFrame:
    """Über dem volumengewichteten Durchschnittskurs des Tages gekauft, darunter auf fallende Kurse. Entscheidung am Ende jeder Kerze, gehandelt zur nächsten Eröffnung."""
    zeilen = []
    for tag, o, h, t, c, v in tage(d, ab):
        vwap = np.cumsum((h + t + c) / 3 * v) / np.maximum(np.cumsum(v), 1e-9)
        s = np.sign(c - vwap)[:-1]
        if nur_kauf:
            s = np.maximum(s, 0)
        bis = np.r_[o[2:], c[-1]]                 # gehalten von einer Eröffnung zur nächsten, zuletzt bis zum Schluss
        brutto = float(np.prod(1 + s * (bis / o[1:] - 1)) - 1)
        zeilen.append((tag, brutto, float(np.abs(np.diff(np.r_[0, s, 0])).sum()), np.nan, c[-1]))
    return pd.DataFrame(zeilen, columns=["tag", "brutto", "umsatz", "r", "schluss"]).set_index("tag")


def zeile(name: str, x: pd.DataFrame, kosten: float) -> dict:
    halten = x["schluss"].pct_change().fillna(0)
    e = it.zeile(name, (1 + x["brutto"]) * (1 - x["umsatz"] * kosten).clip(lower=0) - 1, halten, float(x["umsatz"].mean()))
    e["grenze"] = float(x["brutto"].sum() / max(x["umsatz"].sum(), 1e-9))   # bei diesen Kosten je Order bleibt nichts übrig
    return e


def tabelle(zeilen: list[dict]) -> str:
    p, z = md.pct, md.num
    kopf = "| Strategie | Tage | Umsatz je Tag | pro Jahr | Alpha (t) | Hälften | Sharpe | größter Rückgang | Kosten je Order, ab denen nichts bleibt | Urteil |\n| --- |" + " --- |" * 9
    return "\n".join([kopf] + [f"| {e['name']} | {e['tage']} | {z(e['orders'], 1)} | {p(e['jahr'])} | {p(e['alpha'])} ({z(e['t'])}) | {p(e['haelften'][0])} und {p(e['haelften'][1])} | "
                               f"{z(e['sharpe'])} | {p(e['rueckgang'])} | {p(e['grenze'], 3)} | {it.urteil(e)} |" for e in zeilen])


def bericht(qqq5: pd.DataFrame, spy5: pd.DataFrame, qqq1: pd.DataFrame) -> str:
    haupt = [("Ausbruch der ersten fünf Minuten, QQQ", ausbruch(qqq5, AB_ORB)), ("Durchschnittskurs (VWAP), QQQ", durchschnittskurs(qqq1, AB_VWAP))]
    ansicht = [("Ausbruch, SPY", ausbruch(spy5, AB_ORB)), ("Ausbruch, QQQ, nur Käufe", ausbruch(qqq5, AB_ORB, True)), ("VWAP, QQQ, nur Käufe", durchschnittskurs(qqq1, AB_VWAP, True))]
    r = haupt[0][1]["r"].dropna()
    out = [f"## Zwei Daytrading-Strategien nach dem Ende ihrer Studien, bis {qqq1.index[-1]:%d.%m.%Y}"]
    for titel, kosten in (("Entscheidet: Kosten 0,02 % je Order", 0.0002), ("Zur Ansicht: ohne Kosten", 0.0), ("Zur Ansicht: Kosten 0,05 % je Order", 0.0005)):
        out.append(f"### {titel}\n\n{tabelle([zeile(n, x, kosten) for n, x in haupt + ansicht])}")
    out.append(f"Ausbruch auf QQQ: {len(r)} Trades, {md.num((r > 0).mean() * 100, 0)} % im Plus, im Schnitt {md.num(r.mean())} mal das Risiko vor Kosten.")
    return "\n\n".join(out) + "\n"


def main() -> None:
    ordner = Path(sys.argv[1]).expanduser()
    qqq5, spy5, qqq1 = (it.lies(ordner, n) for n in ("QQQ_5min", "SPY_5min", "QQQ_1min"))
    text = bericht(it.ohne_fehlkurse(qqq5, [spy5]), it.ohne_fehlkurse(spy5, [qqq5]), qqq1)
    print(text)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text)


if __name__ == "__main__":
    main()
