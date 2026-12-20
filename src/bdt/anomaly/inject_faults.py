"""Inject labeled synthetic faults into selected cycles (random magnitudes plus noise)."""

from __future__ import annotations

import copy
from dataclasses import dataclass

import numpy as np
import pandas as pd

from bdt.anomaly.features import TRAIN_CYCLES
from bdt.anomaly.load_data import Cycle

# fault type -> ground truth failure mode id
FAULT_TO_FM = {
    "voltage_offset": "FM-02",
    "temp_low": "FM-04",
    "temp_spike_pump": "FM-11",
    "temp_spike_short": "FM-16",
    "current_offset": "FM-06",
    "capacity_drop": "FM-17",
}
FAULTS_PER_TYPE = 2


@dataclass
class Injection:
    """Ground truth for one injected fault."""

    pack: str
    cycle: int
    fault: str
    failure_mode: str
    magnitude: float


def _apply(c: Cycle, fault: str, rng: np.random.Generator) -> float:
    """Modify the cycle in place. Returns the main magnitude used."""
    n = len(c.t)
    frac = (c.t - c.t[0]) / max(c.t[-1] - c.t[0], 1.0)
    if fault == "voltage_offset":
        mag = float(rng.uniform(0.04, 0.15) * rng.choice([-1, 1]))
        c.v += mag + rng.normal(0, 0.004, n)
    elif fault == "temp_low":
        mag = float(rng.uniform(4, 12))
        c.temp -= mag
        c.temp += rng.normal(0, 0.15, n)
    elif fault == "temp_spike_pump":
        mag = float(rng.uniform(5, 14))
        start = rng.uniform(0.3, 0.6)
        c.temp += mag * np.clip((frac - start) / (1 - start), 0, 1) + rng.normal(0, 0.15, n)
    elif fault == "temp_spike_short":
        mag = float(rng.uniform(7, 20))
        centre, width = rng.uniform(0.4, 0.9), rng.uniform(0.05, 0.15)
        bump = np.exp(-0.5 * ((frac - centre) / width) ** 2)
        c.temp += mag * bump + rng.normal(0, 0.15, n)
        c.v -= rng.uniform(0.0, 0.06) * (frac > centre - width)
    elif fault == "current_offset":
        mag = float(rng.uniform(0.05, 0.2) * rng.choice([-1, 1]))
        c.i += mag + rng.normal(0, 0.003, n)
    elif fault == "capacity_drop":
        mag = float(rng.uniform(0.75, 0.93))
        keep = max(int(n * mag), 10)
        c.t, c.v, c.i, c.temp = c.t[:keep], c.v[:keep], c.i[:keep], c.temp[:keep]
    else:
        raise ValueError(fault)
    return mag


def inject(cycles: list[Cycle], seed: int = 7) -> tuple[list[Cycle], pd.DataFrame]:
    """Return modified copies of all cycles and the ground truth table.

    Per pack, FAULTS_PER_TYPE faults of each type are placed in separated slots after the
    training window, in shuffled order.
    """
    rng = np.random.default_rng(seed)
    out = [copy.deepcopy(c) for c in cycles]
    by_pack: dict[str, list[Cycle]] = {}
    for c in out:
        by_pack.setdefault(c.pack, []).append(c)
    truth: list[Injection] = []
    for pack, cs in by_pack.items():
        types = list(FAULT_TO_FM) * FAULTS_PER_TYPE
        rng.shuffle(types)
        span = len(cs) - TRAIN_CYCLES - 2
        width = span // len(types)
        for slot, fault in enumerate(types):
            pos = TRAIN_CYCLES + slot * width + int(rng.integers(0, max(1, width - 5)))
            mag = _apply(cs[pos], fault, rng)
            truth.append(Injection(pack, cs[pos].index, fault, FAULT_TO_FM[fault], mag))
    return out, pd.DataFrame([t.__dict__ for t in truth])
