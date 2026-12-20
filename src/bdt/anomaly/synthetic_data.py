"""Synthetic discharge cycles with a similar structure to the NASA data (fallback)."""

from __future__ import annotations

import numpy as np

from bdt.anomaly.load_data import Cycle


def generate(packs: list[str], n_cycles: int = 140, seed: int = 0) -> list[Cycle]:
    """Constant current discharge with capacity fade, a temperature rise and noise."""
    rng = np.random.default_rng(seed)
    out: list[Cycle] = []
    for p_i, pack in enumerate(packs):
        for k in range(n_cycles):
            cap = 2.0 * (1 - 0.3 * k / n_cycles) + rng.normal(0, 0.005)
            dur = cap / 2.0 * 3600
            t = np.linspace(0, dur, 200)
            frac = t / dur
            v = 4.15 - 1.4 * frac**1.5 - 0.5 * np.exp(-12 * (1 - frac)) + rng.normal(0, 0.002, 200)
            temp = 24 + 12 * frac**1.3 + rng.normal(0, 0.1, 200)
            i = -2.0 + rng.normal(0, 0.002, 200)
            out.append(
                Cycle(pack, k, f"2010-01-{1 + (k % 28):02d}T00:00:00", t, v, i, temp,
                      re=0.05 + 0.0003 * k + 0.001 * p_i, meta={"capacity": cap, "uid": k})
            )
    return out
