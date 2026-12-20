"""Per-cycle features and robust trend-relative z-scores."""

from __future__ import annotations

import numpy as np
import pandas as pd

from bdt.anomaly.load_data import Cycle

V_POINTS_S = [250.0, 500.0, 1000.0, 1500.0]
FEATURES = ["cap", "tmax", "rise", "vmid", "dur", "imean"]
BASELINE_WINDOW = 5
TRAIN_CYCLES = 40


SCALE_WINDOW = 20


def _mad(x: np.ndarray) -> float:
    """Robust standard deviation estimate (0 for fewer than 5 values)."""
    if len(x) < 5:
        return 0.0
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def cycle_features(c: Cycle) -> dict[str, float]:
    """Compute the feature vector of one cycle."""
    dur = float(c.t[-1] - c.t[0])
    cap = float(np.trapezoid(np.abs(c.i), c.t) / 3600.0)
    tmax = float(c.temp.max())
    return {
        "cap": cap,
        "tmax": tmax,
        "rise": (tmax - float(c.temp[0])) / max(dur, 1.0) * 1000.0,
        "vmid": float(np.mean(np.interp(V_POINTS_S, c.t, c.v))),
        "dur": dur,
        "imean": float(np.mean(np.abs(c.i))),
        "re": c.re,
    }


def feature_table(cycles: list[Cycle]) -> pd.DataFrame:
    """One row per cycle with pack, index and features."""
    rows = [{"pack": c.pack, "cycle": c.index, **cycle_features(c)} for c in cycles]
    return pd.DataFrame(rows)


def zscores(table: pd.DataFrame, train_cycles: int = TRAIN_CYCLES) -> pd.DataFrame:
    """Residual of each feature against the median of the previous cycles, in robust z units.

    Removing the local trend means normal aging is not flagged, only sudden departures.
    The scale is the larger of the MAD of residuals over the first `train_cycles` cycles and
    the MAD over the previous 20 cycles, so slowly growing noise is not flagged.
    """
    out = []
    for _pack, g in table.groupby("pack", sort=False):
        g = g.sort_values("cycle").reset_index(drop=True)
        z = g[["pack", "cycle"]].copy()
        for f in FEATURES:
            x = g[f].to_numpy(float)
            base = np.array(
                [np.median(x[max(0, k - BASELINE_WINDOW) : k]) if k > 0 else x[0]
                 for k in range(len(x))]
            )
            res = x - base
            head = res[1:train_cycles]
            scale = 1.4826 * np.median(np.abs(head - np.median(head)))
            scale = max(scale, 1e-3 * abs(float(np.median(x))), 1e-9)
            local = np.array(
                [_mad(res[max(1, k - SCALE_WINDOW) : k]) for k in range(len(x))]
            )
            z[f] = res / np.maximum(scale, local)
        out.append(z)
    return pd.concat(out, ignore_index=True)
