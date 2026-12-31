"""Regeln bekannter Trader auf Tageskerzen, so nah an der Veröffentlichung, wie es ohne Handarbeit geht. Quellen und Abweichungen: README.md.

Jede Regel bekommt die Reihen einer Aktie und gibt Trades zurück: (Kauftag, Kaufkurs, Verkaufstag, Verkaufskurs, Anteil). Wer in Teilen kauft oder
verkauft, liefert mehrere Teile, deren Anteile zusammen höchstens 1 ergeben. Eine Entscheidung am Tag t kennt nur Kurse bis zum Schluss von t. Gehandelt
wird zur nächsten Eröffnung oder über eine Order, die schon vorher im Markt lag.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

Trade = tuple[int, float, int, float, float]


@dataclass
class Aktie:
    """Kurse um Splits und Ausschüttungen bereinigt. kauf[t]: Am Schluss von t im Index, danach darf gekauft werden."""
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray  # noqa: E741
    c: np.ndarray
    v: np.ndarray
    kauf: np.ndarray
    staerke: np.ndarray     # Rang der relativen Stärke unter den Indexaktien, 0 bis 1 (Gewichtung nach IBD)
    rang: np.ndarray        # bester Rang der Rendite über 1, 3 oder 6 Monate
    markt: np.ndarray       # S&P 500 über seinem 200-Tage-Schnitt
    markt_kurz: np.ndarray  # S&P 500: 10-Tage-Schnitt über 20-Tage-Schnitt, beide steigend
    spy: np.ndarray
    woche: np.ndarray       # True am letzten Handelstag der Woche


# ---------- Kennzahlen ----------

def sma(x, n):
    return pd.Series(x).rolling(n).mean().to_numpy()


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False, min_periods=n).mean().to_numpy()


def wilder(x, n):
    return pd.Series(x).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().to_numpy()


def hoch(x, n):
    """Höchster Wert der n Tage vor t, ohne t."""
    return pd.Series(x).rolling(n).max().shift(1).to_numpy()


def tief(x, n):
    return pd.Series(x).rolling(n).min().shift(1).to_numpy()


def vor(x, n):
    return pd.Series(x).shift(n).to_numpy()


def spanne(a: Aktie) -> np.ndarray:
    vc = vor(a.c, 1)
    return np.fmax(a.h - a.l, np.fmax(np.abs(a.h - vc), np.abs(a.l - vc)))


def atr(a: Aktie, n: int) -> np.ndarray:
    return wilder(spanne(a), n)


def rsi(c, n):
    d = np.diff(c, prepend=np.nan)
    auf, ab = wilder(np.where(d > 0, d, 0.0), n), wilder(np.where(d < 0, -d, 0.0), n)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(ab == 0, np.where(auf == 0, 50.0, 100.0), 100 - 100 / (1 + auf / ab))


def adx(a: Aktie, n: int = 14) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    auf, ab = a.h - vor(a.h, 1), vor(a.l, 1) - a.l
    plus = np.where((auf > ab) & (auf > 0), auf, 0.0)
    minus = np.where((ab > auf) & (ab > 0), ab, 0.0)
    tr = atr(a, n)
    with np.errstate(divide="ignore", invalid="ignore"):
        dp, dm = 100 * wilder(plus, n) / tr, 100 * wilder(minus, n) / tr
        dx = 100 * np.abs(dp - dm) / (dp + dm)
    return wilder(np.nan_to_num(dx), n), dp, dm


# ---------- Orders ----------

def stop_am_kauftag(a: Aktie, t: int, stop: float, zur_eroeffnung: bool) -> float | None:
    """Kauf über eine wartende Order: Ob das Tief vor oder nach dem Kauf lag, weiß die Tageskerze nicht. Sicher ist es nur, wenn zur Eröffnung
    gekauft wurde oder der Schluss unter dem Stop liegt."""
    if a.c[t] <= stop:
        return a.c[t]
    return stop if zur_eroeffnung and a.l[t] <= stop else None


def unter(a: Aktie, t: int, stop: float) -> float | None:
    """Verkauf am Stop, bei einer Kurslücke zum ersten Kurs."""
    return min(a.o[t], stop) if a.l[t] <= stop else None


def bis_signal(a: Aktie, kaufen: np.ndarray, verkaufen: np.ndarray) -> list[Trade]:
    """Kauf und Verkauf je zur Eröffnung nach dem Signal, ohne Stop."""
    out, n, t = [], len(a.c), 0
    ja, raus = np.flatnonzero(kaufen & a.kauf), np.flatnonzero(verkaufen)
    while True:
        k = np.searchsorted(ja, t)
        if k == len(ja) or ja[k] + 1 >= n:
            return out
        ein = int(ja[k]) + 1
        m = np.searchsorted(raus, ein)
        aus = int(raus[m]) + 1 if m < len(raus) else n
        if aus >= n:
            out.append((ein, a.o[ein], n - 1, a.c[-1], 1.0))
            return out
        out.append((ein, a.o[ein], aus, a.o[aus], 1.0))
        t = aus  # am Schluss des Verkaufstags darf ein neues Signal zählen


# ---------- Richard Dennis: Turtles ----------

def _turtle(a: Aktie, t: int, kanal: float, raus: np.ndarray, n_: float) -> tuple[list[Trade], int]:
    """Kauf in bis zu vier Teilen, je eine halbe Spanne höher. Stop zwei Spannen unter dem letzten Teil, Ausstieg am Gegenkanal."""
    ende, teile = len(a.c) - 1, [(t, max(a.o[t], kanal))]
    erster = teile[0][1]

    def nachkaufen(d: int) -> None:
        while len(teile) < 4 and a.h[d] >= erster + 0.5 * n_ * len(teile):
            teile.append((d, max(a.o[d], erster + 0.5 * n_ * len(teile))))

    nachkaufen(t)
    stop = teile[-1][1] - 2 * n_
    preis, d = stop_am_kauftag(a, t, stop, a.o[t] >= kanal and len(teile) == 1), t
    while preis is None and d < ende:
        d += 1
        preis = unter(a, d, max(stop, raus[d]))
        if preis is None:
            nachkaufen(d)
            stop = teile[-1][1] - 2 * n_
            if a.c[d] <= stop:
                preis = a.c[d]
    if preis is None:
        preis = a.c[ende]
    return [(ein, kurs, d, preis, 0.25) for ein, kurs in teile], d


def turtle_lang(a: Aktie) -> list[Trade]:
    """System 2: Ausbruch über das 55-Tage-Hoch, raus am 20-Tage-Tief."""
    k, raus, n_ = hoch(a.h, 55), tief(a.l, 20), vor(atr(a, 20), 1)
    out, frei = [], 0
    for t in np.flatnonzero((a.h > k) & np.isfinite(n_) & np.r_[False, a.kauf[:-1]]):
        if t >= frei:
            teile, d = _turtle(a, int(t), k[t], raus, n_[t])
            out, frei = out + teile, d + 1
    return out


def turtle_kurz(a: Aktie) -> list[Trade]:
    """System 1: 20-Tage-Hoch, raus am 10-Tage-Tief. Nach einem gewonnenen Ausbruch wird der nächste ausgelassen, außer er schafft das 55-Tage-Hoch."""
    k, k55, raus, n_ = hoch(a.h, 20), hoch(a.h, 55), tief(a.l, 10), vor(atr(a, 20), 1)
    darf = np.r_[False, a.kauf[:-1]]
    out, frei, gewonnen = [], 0, False
    for t in np.flatnonzero((a.h > k) & np.isfinite(n_)):
        t = int(t)
        if t < frei:
            continue
        teile, d = _turtle(a, t, k[t], raus, n_[t])
        if not gewonnen:
            if darf[t]:
                out += teile
        else:
            for s in range(t, d):
                if a.h[s] > k55[s] and darf[s]:
                    spaeter, d2 = _turtle(a, s, k55[s], raus, n_[s])
                    out, d = out + spaeter, max(d, d2)
                    break
        gewonnen, frei = teile[0][3] > teile[0][1], d + 1
    return out


# ---------- Nicolas Darvas: Boxen ----------

def darvas(a: Aktie) -> list[Trade]:
    """Neues Jahreshoch, drei Tage nicht überboten: Deckel. Tief danach, drei Tage nicht unterboten: Boden. Kauf über dem Deckel, Stop unter dem Boden,
    jede neue Box zieht den Stop nach."""
    jahr, n = hoch(a.h, 252), len(a.c)
    out: list[Trade] = []
    deckel = boden = None
    dt = bt = 0
    fertig, kauf = False, None  # kauf: (Tag, Kurs)
    stop = 0.0
    for t in range(253, n):
        if kauf:
            preis = unter(a, t, stop)
            if preis is not None:
                out.append((*kauf, t, preis, 1.0))
                kauf, deckel, fertig = None, None, False
                continue
        elif fertig and a.h[t] > deckel and a.kauf[t - 1]:
            ein, stop = max(a.o[t], deckel), boden * 0.999
            preis = stop_am_kauftag(a, t, stop, a.o[t] >= deckel)
            if preis is not None:
                out.append((t, ein, t, preis, 1.0))
            else:
                kauf = (t, ein)
            deckel, dt, boden, bt, fertig = a.h[t], t, a.l[t], t, False
            continue
        if deckel is None:
            if a.h[t] > jahr[t]:
                deckel, dt, boden, bt, fertig = a.h[t], t, a.l[t], t, False
            continue
        if a.h[t] > deckel:
            deckel, dt, boden, bt, fertig = a.h[t], t, a.l[t], t, False
        elif a.l[t] < boden:
            if fertig and not kauf:
                deckel, fertig = None, False  # Box nach unten verlassen
            elif not fertig:
                boden, bt = a.l[t], t
        elif not fertig and t - dt >= 3 and t - bt >= 3:
            fertig = True
            if kauf:
                stop = max(stop, boden * 0.999)
    if kauf:
        out.append((*kauf, n - 1, a.c[-1], 1.0))
    return out


# ---------- William O'Neil ----------

def oneil(a: Aktie) -> list[Trade]:
    """Ausbruch aus einer Basis von mindestens sieben Wochen, höchstens 33 % tief, mit 40 % mehr Umsatz, relative Stärke ab 80, Gesamtmarkt im
    Aufwärtstrend. Stop 8 %, Ziel 20 %. Wer das Ziel in drei Wochen schafft, bleibt mindestens acht Wochen und dann bis unter den 50-Tage-Schnitt."""
    n, k, v50, s50, out, frei = len(a.c), hoch(a.h, 250), vor(sma(a.v, 50), 1), sma(a.c, 50), [], 0
    moeglich = (a.c > k) & (a.c <= 1.05 * k) & (a.v >= 1.4 * v50) & (a.staerke >= 0.8) & a.markt & a.kauf
    for t in np.flatnonzero(moeglich):
        t = int(t)
        if t < frei or t + 1 >= n:
            continue
        gipfel = t - 250 + int(np.argmax(a.h[t - 250:t]))
        if t - gipfel < 35 or a.l[gipfel:t].min() < 0.67 * k[t]:
            continue
        ein = t + 1
        kurs, laeufer, preis, d = a.o[ein], False, None, ein
        stop, ziel = 0.92 * kurs, 1.2 * kurs
        while True:
            preis = unter(a, d, stop) if d > ein else (stop if a.l[d] <= stop else None)
            if preis is None and not laeufer and a.h[d] >= ziel:
                if d - ein <= 15:
                    laeufer = True
                else:
                    preis = max(a.o[d], ziel)
            if preis is None and laeufer and d - ein >= 40 and d + 1 < n and a.c[d] < s50[d]:
                d, preis = d + 1, a.o[d + 1]
            if preis is not None or d == n - 1:
                break
            d += 1
        out.append((ein, kurs, d, a.c[d] if preis is None else preis, 1.0))
        frei = d
    return out


# ---------- Mark Minervini ----------

def vorlage(a: Aktie) -> np.ndarray:
    """Die acht Bedingungen seiner Trendvorlage."""
    s50, s150, s200 = sma(a.c, 50), sma(a.c, 150), sma(a.c, 200)
    h52, t52 = pd.Series(a.h).rolling(252).max().to_numpy(), pd.Series(a.l).rolling(252).min().to_numpy()
    return ((a.c > s150) & (a.c > s200) & (s150 > s200) & (s200 > vor(s200, 21)) & (s50 > s150) & (a.c > s50)
            & (a.c >= 1.3 * t52) & (a.c >= 0.75 * h52) & (a.staerke >= 0.7))


def minervini_vorlage(a: Aktie) -> list[Trade]:
    """Alles halten, was die Trendvorlage erfüllt, bis der Schluss unter den 200-Tage-Schnitt fällt."""
    return bis_signal(a, vorlage(a), a.c < sma(a.c, 200))


def minervini_vcp(a: Aktie) -> list[Trade]:
    """Trendvorlage, dann eine enge Pause mit wenig Umsatz und der Ausbruch mit viel Umsatz. Stop höchstens 8 %, die Hälfte bei +20 % verkaufen,
    ab dem Dreifachen des Risikos Stop auf den Kaufkurs, Rest bis unter den 50-Tage-Schnitt."""
    n, s50 = len(a.c), sma(a.c, 50)
    h10, t10, h50, t50 = hoch(a.h, 10), tief(a.l, 10), hoch(a.h, 50), tief(a.l, 50)
    eng, weit = h10 / t10 - 1, h50 / t50 - 1
    v10, v50 = vor(sma(a.v, 10), 1), vor(sma(a.v, 50), 1)
    signal = (np.r_[False, vorlage(a)[:-1]] & (eng <= 0.10) & (eng <= 0.5 * weit) & (v10 < v50) & (a.c > h10) & (a.v >= 1.5 * v50) & a.kauf)
    out, frei = [], 0
    for t in np.flatnonzero(signal):
        t = int(t)
        if t < frei or t + 1 >= n:
            continue
        ein = d = t + 1
        kurs = a.o[ein]
        stop = max(t10[t], 0.92 * kurs)
        if stop >= kurs:
            continue
        risiko, halb, preis = kurs - stop, None, None
        while True:
            preis = unter(a, d, stop) if d > ein else (stop if a.l[d] <= stop else None)
            if preis is None and halb is None and a.h[d] >= 1.2 * kurs:
                halb = (ein, kurs, d, max(a.o[d], 1.2 * kurs) if d > ein else 1.2 * kurs, 0.5)
            if preis is None and a.c[d] >= kurs + 3 * risiko:
                stop = max(stop, kurs)
            if preis is None and d > ein and d + 1 < n and a.c[d] < s50[d]:
                d, preis = d + 1, a.o[d + 1]
            if preis is not None or d == n - 1:
                break
            d += 1
        rest = (ein, kurs, d, a.c[d] if preis is None else preis, 0.5 if halb else 1.0)
        out += [halb, rest] if halb else [rest]
        frei = d
    return out


# ---------- Stan Weinstein ----------

def weinstein(a: Aktie) -> list[Trade]:
    """Wochenkerzen: Ausbruch über das Halbjahreshoch aus einer Seitwärtsphase, 30-Wochen-Schnitt fällt nicht mehr, doppelter Umsatz, stärker als der
    Markt. Raus bei Wochenschluss unter dem 30-Wochen-Schnitt oder am Stop unter dem Tief der letzten acht Wochen."""
    n, enden = len(a.c), np.flatnonzero(a.woche)
    if len(enden) < 60:
        return []
    start = np.r_[0, enden[:-1] + 1]
    hw = np.array([a.h[s:e + 1].max() for s, e in zip(start, enden)])
    lw = np.array([a.l[s:e + 1].min() for s, e in zip(start, enden)])
    vw = np.array([a.v[s:e + 1].mean() for s, e in zip(start, enden)])  # Mittel je Tag, damit kurze Wochen zählen wie lange
    cw, spy = a.c[enden], a.spy[enden]
    m30, q = sma(cw, 30), cw / spy
    signal = ((cw > hoch(hw, 26)) & (cw > m30) & (m30 >= vor(m30, 4)) & (vor(m30, 1) <= 1.05 * vor(m30, 11)) & (vw >= 2 * vor(sma(vw, 4), 1))
              & (q > sma(q, 52)) & a.kauf[enden])
    schwach, l8 = np.zeros(n, bool), pd.Series(lw).rolling(8).min().to_numpy()
    schwach[enden] = cw < m30
    out, frei = [], 0
    for w in np.flatnonzero(signal):
        t = int(enden[w])
        if t < frei or t + 1 >= n:
            continue
        ein = d = t + 1
        kurs, stop, preis = a.o[ein], l8[w] * 0.999, None
        if stop >= kurs:
            continue
        while True:
            preis = unter(a, d, stop) if d > ein else (stop if a.l[d] <= stop else None)
            if preis is None and schwach[d] and d + 1 < n:
                d, preis = d + 1, a.o[d + 1]
            if preis is not None or d == n - 1:
                break
            d += 1
        out.append((ein, kurs, d, a.c[d] if preis is None else preis, 1.0))
        frei = d
    return out


# ---------- Kristjan Kullamägi ----------

def kullamaegi(a: Aktie) -> list[Trade]:
    """Eine der stärksten Aktien der letzten 1, 3 oder 6 Monate ist mindestens 30 % gelaufen und ruht ein bis acht Wochen mit steigenden Tiefs über dem
    20-Tage-Schnitt. Kauf über dem Hoch der Pause, Stop eine übliche Tagesspanne darunter. Nach vier Tagen im Plus die Hälfte verkaufen, Stop auf den
    Kaufkurs, Rest bis unter den 20-Tage-Schnitt."""
    n, s10, s20 = len(a.c), sma(a.c, 10), sma(a.c, 20)
    adr, k = vor(sma(a.h / a.l - 1, 20), 1), hoch(a.h, 40)
    t5, t63 = tief(a.l, 5), tief(a.l, 63)
    bereit = (a.rang >= 0.95) & (a.c > s20) & (s10 > s20) & (s10 > vor(s10, 1)) & (s20 > vor(s20, 1)) & a.markt_kurz & a.kauf
    signal = np.r_[False, bereit[:-1]] & (a.h > k) & (k >= 1.3 * t63) & np.isfinite(adr)
    out, frei = [], 0
    for t in np.flatnonzero(signal):
        t = int(t)
        if t < frei or t < 63:
            continue
        gipfel = t - 40 + int(np.argmax(a.h[t - 40:t]))
        if t - gipfel < 5 or (t - gipfel > 5 and t5[t] <= a.l[gipfel:t - 5].min()):
            continue  # Pause zu kurz oder ohne steigende Tiefs
        kurs, weite = max(a.o[t], k[t]), adr[t] * k[t]
        if kurs > k[t] + weite:
            continue  # zu weit weggelaufen
        stop, halb, d = kurs - weite, None, t
        preis = stop_am_kauftag(a, t, stop, a.o[t] >= k[t])
        while preis is None and d < n - 1:
            d += 1
            preis = unter(a, d, stop)
            if preis is None and halb is None and d - t == 4 and a.c[d] > kurs:
                halb, stop = (t, kurs, d, a.c[d], 0.5), kurs
            if preis is None and a.c[d] < s20[d] and d + 1 < n:
                d, preis = d + 1, a.o[d + 1]
        rest = (t, kurs, d, a.c[d] if preis is None else preis, 0.5 if halb else 1.0)
        out += [halb, rest] if halb else [rest]
        frei = d + 1
    return out


# ---------- Linda Raschke und Larry Connors ----------

def raschke_gral(a: Aktie) -> list[Trade]:
    """„Holy Grail“: starker Trend (ADX über 30 und steigend), Rücksetzer an den 20-Tage-Schnitt, Kauf über dem Hoch dieser Kerze (drei Tage gültig),
    Stop am Tief des Rücksetzers, Ziel am letzten Hoch."""
    n, e20 = len(a.c), ema(a.c, 20)
    x, dp, dm = adx(a)
    stark = (x > 30) & (dp > dm)
    vorher = pd.Series(stark & (x > vor(x, 1))).rolling(5).max().shift(1).to_numpy() == 1  # vor dem Rücksetzer
    unberuehrt = pd.Series(a.l <= e20).rolling(5).max().shift(1).to_numpy() == 0
    out, frei = [], 0
    for t in np.flatnonzero(vorher & (x > 30) & (a.l <= e20) & unberuehrt & a.kauf):
        t = int(t)
        if t < max(frei, 20):
            continue
        order, stop, ziel = a.h[t], a.l[t], a.h[t - 20:t + 1].max()
        for ein in range(t + 1, min(t + 4, n)):
            if a.h[ein] > order:
                kurs = max(a.o[ein], order)
                stop = min(stop, a.l[t + 1:ein].min(initial=np.inf)) * 0.999
                if ziel <= kurs:
                    break
                preis, d = stop_am_kauftag(a, ein, stop, a.o[ein] >= order), ein
                while preis is None and d < n - 1:
                    d += 1
                    preis = unter(a, d, stop)
                    if preis is None and a.h[d] >= ziel:
                        preis = max(a.o[d], ziel)
                out.append((ein, kurs, d, a.c[d] if preis is None else preis, 1.0))
                frei = d + 1
                break
    return out


def raschke_suppe(a: Aktie) -> list[Trade]:
    """„Turtle Soup Plus One“: neues 20-Tage-Tief, das alte ist mindestens drei Tage her, Schluss darunter. Am nächsten Tag Kauf über dem alten Tief,
    Stop unter dem neuen, spätestens nach sechs Tagen raus."""
    n, k, out, frei = len(a.c), tief(a.l, 20), [], 0
    for t in np.flatnonzero((a.l < k) & (a.c <= k) & a.kauf):
        t = int(t)
        if t < max(frei, 20) or t + 1 >= n:
            continue
        altes = t - 20 + int(np.argmin(a.l[t - 20:t]))
        ein = t + 1
        if t - altes < 3 or a.h[ein] <= k[t]:
            continue
        kurs, stop = max(a.o[ein], k[t]), a.l[t] * 0.999
        preis, d = stop_am_kauftag(a, ein, stop, a.o[ein] >= k[t]), ein
        while preis is None and d < min(ein + 6, n - 1):
            d += 1
            preis = unter(a, d, stop)
        out.append((ein, kurs, d, a.c[d] if preis is None else preis, 1.0))
        frei = d + 1
    return out


def connors_rsi2(a: Aktie) -> list[Trade]:
    """Über dem 200-Tage-Schnitt, RSI(2) unter 5. Raus beim Schluss über dem 5-Tage-Schnitt. Kein Stop."""
    return bis_signal(a, (a.c > sma(a.c, 200)) & (rsi(a.c, 2) < 5), a.c > sma(a.c, 5))


# ---------- Cole Wilcox und Eric Crittenden ----------

def wilcox(a: Aktie) -> list[Trade]:
    """Schluss auf dem höchsten Stand der ganzen Kursreihe (mindestens ein Jahr). Nachgezogener Stop zehn Tagesspannen unter dem Schluss."""
    n, m = len(a.c), atr(a, 42)
    neu = (a.c >= np.maximum.accumulate(a.c)) & (np.arange(n) >= 250) & a.kauf & np.isfinite(m)
    out, frei = [], 0
    for t in np.flatnonzero(neu):
        t = int(t)
        if t < frei or t + 1 >= n:
            continue
        ein, stop, d = t + 1, a.c[t] - 10 * m[t], t + 1
        while d < n - 1 and a.c[d] >= stop:
            stop, d = max(stop, a.c[d] - 10 * m[d]), d + 1
        verkauft = a.c[d] < stop and d + 1 < n  # Schluss unter dem Stop: Verkauf zur nächsten Eröffnung
        out.append((ein, a.o[ein], d + 1, a.o[d + 1], 1.0) if verkauft else (ein, a.o[ein], d, a.c[d], 1.0))
        frei = d + 1
    return out


# ---------- Larry Connors und Larry Williams auf Indexfonds ----------

def cum_rsi(a):
    r = rsi(a.c, 2)
    return bis_signal(a, (a.c > sma(a.c, 200)) & (r + vor(r, 1) < 35), r > 65)


def doppel_sieben(a):
    return bis_signal(a, (a.c > sma(a.c, 200)) & (a.c <= tief(a.c, 6)), a.c >= hoch(a.c, 6))


def mehrere_tage_runter(a):
    runter = pd.Series(np.diff(a.c, prepend=np.nan) < 0).rolling(5).sum().to_numpy()
    s5 = sma(a.c, 5)
    return bis_signal(a, (a.c > sma(a.c, 200)) & (a.c < s5) & (runter >= 4), a.c > s5)


def r3(a):
    r = rsi(a.c, 2)
    r1, r2, r_3 = vor(r, 1), vor(r, 2), vor(r, 3)
    return bis_signal(a, (a.c > sma(a.c, 200)) & (r < r1) & (r1 < r2) & (r2 < r_3) & (r_3 < 60) & (r < 10), r > 70)


def drei_tiefere(a):
    tiefer = (a.h < vor(a.h, 1)) & (a.l < vor(a.l, 1))
    s5 = sma(a.c, 5)
    return bis_signal(a, (a.c > sma(a.c, 200)) & (a.c < s5) & (pd.Series(tiefer).rolling(3).sum().to_numpy() == 3), a.c > s5)


def _williams(a: Aktie, order: np.ndarray, erlaubt: np.ndarray) -> list[Trade]:
    """Kauf über eine Order in den Markt, raus zur ersten Eröffnung im Plus, Stop eine Vortagesspanne unter dem Kauf."""
    n, weite, out, frei = len(a.c), vor(a.h - a.l, 1), [], 0
    for t in np.flatnonzero(erlaubt & (a.h >= order) & np.r_[False, a.kauf[:-1]] & (weite > 0)):
        t = int(t)
        if t < frei:
            continue
        kurs = max(a.o[t], order[t])
        stop = kurs - weite[t]
        preis, d = stop_am_kauftag(a, t, stop, a.o[t] >= order[t]), t
        while preis is None and d < n - 1:
            d += 1
            preis = a.o[d] if a.o[d] > kurs else unter(a, d, stop)
        out.append((t, kurs, d, a.c[d] if preis is None else preis, 1.0))
        frei = d + 1
    return out


def williams_ausbruch(a):
    """Eröffnung plus die halbe Spanne des Vortags."""
    order = a.o + 0.5 * vor(a.h - a.l, 1)
    return _williams(a, order, np.isfinite(order))


def williams_oops(a):
    """Eröffnung unter dem Tief des Vortags, Kauf, sobald der Kurs dieses Tief zurückerobert."""
    order = vor(a.l, 1)
    return _williams(a, order, a.o < order)


AKTIEN = {f.__name__: f for f in (turtle_kurz, turtle_lang, darvas, oneil, weinstein, minervini_vorlage, minervini_vcp, kullamaegi, raschke_gral,
                                  raschke_suppe, connors_rsi2, wilcox)}  # dazu trader.DEPOTS
FONDS = {f.__name__: f for f in (connors_rsi2, cum_rsi, doppel_sieben, mehrere_tage_runter, r3, drei_tiefere, williams_ausbruch, williams_oops)}
