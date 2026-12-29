"""Selbsttest: Auf Zufallskursen darf keine Regel einen Vorsprung finden, ein eingebauter Vorteil muss gefunden werden."""

import numpy as np

from auswahl import COST, market, monthly_t, stock
from trbstfa.strategies import candidate_grid


def prices(seed: int, rebound: float, n: int = 3000, steps: int = 40):
    """Kurse mit 40 Schritten je Tag, damit Hoch, Tief und Stops zueinander passen. rebound: So viel steigt der Kurs an jedem
    der acht Tage, nachdem er in drei Tagen über 3 % verloren hat."""
    rng = np.random.default_rng(seed)
    path = rng.normal(0.0003 / steps, 0.012 / np.sqrt(steps), (n, steps))
    push = 0
    for i in range(3, n):
        if push:
            path[i] += rebound / steps
            push -= 1
        elif path[i - 3:i].sum() < -0.03:
            push = 8
    log = np.cumsum(path.ravel()).reshape(n, steps)
    c = 100 * np.exp(log[:, -1])
    o = np.concatenate(([100.0], c[:-1]))
    h, l = np.maximum(o, 100 * np.exp(log.max(axis=1))), np.minimum(o, 100 * np.exp(log.min(axis=1)))
    return np.array(["2010-01-01"] * n), o, h, l, c, np.ones(n, bool), np.arange(n)


def edge_of(rebound: float):
    data = [prices(seed, rebound) for seed in range(120)]
    done, level = [stock(d) for d in data], market(data, 3000)
    rsi = {k for k, s in enumerate(candidate_grid()) if s.family == "rsi_reversion" and s.params[:2] == (2, 10)}
    picked = [(d // 21, r + COST - (level[x] / level[d] - 1)) for rows in done for k, _, d, x, r in rows if k in rsi]
    return monthly_t([p[0] for p in picked], [p[1] for p in picked])


if __name__ == "__main__":
    for rebound, ok in ((0.0, lambda t: abs(t) < 2.5), (0.006, lambda t: t > 4)):
        mean, t, n = edge_of(rebound)
        print(f"Erholung {rebound:.1%} je Tag: {mean:+.2%} je Trade vor Kosten, t {t:.1f}, {n} Trades")
        assert ok(t)
