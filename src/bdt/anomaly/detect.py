"""Isolation Forest per pack, trained on early healthy cycles."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from bdt.anomaly.features import FEATURES, TRAIN_CYCLES


def _transform(z: np.ndarray) -> np.ndarray:
    """log(1 + |z|) per feature plus the largest of them.

    Isolation Forest picks features at random, so a deviation in a single feature is easy to
    miss. The extra max column gives such deviations one strong feature to split on.
    """
    a = np.log1p(np.abs(z))
    return np.column_stack([a, a.max(axis=1)])


def detect(z: pd.DataFrame, train_cycles: int = TRAIN_CYCLES, quantile: float = 0.9,
           margin: float = 1.0, seed: int = 0) -> pd.DataFrame:
    """Add `score` (higher is more anomalous) and `flag` columns.

    The threshold is the training score quantile times a margin, per pack.
    The first training cycle is skipped because its residual is undefined.
    """
    parts = []
    for _pack, g in z.groupby("pack", sort=False):
        g = g.sort_values("cycle").copy()
        x = _transform(g[FEATURES].to_numpy(float))
        train = x[1:train_cycles]
        model = IsolationForest(n_estimators=200, random_state=seed).fit(train)
        score = -model.score_samples(x)
        thr = np.quantile(-model.score_samples(train), quantile) * margin
        g["score"] = score
        g["flag"] = (score > thr) & (g["cycle"].to_numpy() >= train_cycles)
        parts.append(g)
    return pd.concat(parts, ignore_index=True)
