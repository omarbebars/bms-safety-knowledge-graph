"""Load NASA PCoE battery discharge cycles (cleaned CSV layout) or fall back to synthetic data.

The cleaned dataset (one CSV per cycle plus metadata.csv) can be fetched with `make data`.
The loader returns `Cycle` objects, so another source (raw .mat files) can be swapped in.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from bdt.config import RAW_DIR

log = logging.getLogger(__name__)

PACKS = ["B0005", "B0006", "B0007", "B0018"]
NASA_DIR = RAW_DIR / "nasa_kaggle" / "cleaned_dataset"


@dataclass
class Cycle:
    """One discharge cycle of one pack."""

    pack: str
    index: int  # discharge cycle number within the pack, starting at 0
    started: str  # ISO timestamp
    t: np.ndarray  # seconds
    v: np.ndarray  # measured terminal voltage, V
    i: np.ndarray  # measured current, A (negative while discharging)
    temp: np.ndarray  # measured temperature, degC
    re: float = float("nan")  # electrolyte resistance from the latest impedance cycle
    meta: dict = field(default_factory=dict)


def _parse_start(raw: str) -> str:
    nums = [float(x) for x in re.findall(r"-?\d+\.?\d*(?:e[+-]?\d+)?", raw)]
    y, mo, d, h, mi, s = nums[:6]
    return datetime(int(y), int(mo), int(d), int(h), int(mi), int(s)).isoformat()


def nasa_available() -> bool:
    """True if the cleaned NASA dataset is on disk."""
    return (NASA_DIR / "metadata.csv").exists()


def load_nasa(packs: list[str] | None = None, data_dir: Path = NASA_DIR) -> list[Cycle]:
    """Load discharge cycles at 24 degC ambient for the given packs."""
    packs = packs or PACKS
    meta = pd.read_csv(data_dir / "metadata.csv")
    for col in ("Re", "Rct", "Capacity"):
        meta[col] = pd.to_numeric(meta[col], errors="coerce")
    cycles: list[Cycle] = []
    for pack in packs:
        m = meta[(meta.battery_id == pack) & (meta.ambient_temperature == 24)].sort_values("uid")
        last_re = float("nan")
        idx = 0
        for _, row in m.iterrows():
            if row["type"] == "impedance" and not np.isnan(row["Re"]):
                last_re = float(row["Re"])
            if row["type"] != "discharge":
                continue
            df = pd.read_csv(data_dir / "data" / row["filename"])
            cycles.append(
                Cycle(
                    pack=pack,
                    index=idx,
                    started=_parse_start(str(row["start_time"])),
                    t=df["Time"].to_numpy(float),
                    v=df["Voltage_measured"].to_numpy(float),
                    i=df["Current_measured"].to_numpy(float),
                    temp=df["Temperature_measured"].to_numpy(float),
                    re=last_re,
                    meta={"capacity": float(row["Capacity"]), "uid": int(row["uid"])},
                )
            )
            idx += 1
    log.info("loaded %d discharge cycles for %s", len(cycles), packs)
    return cycles


def load_cycles(packs: list[str] | None = None) -> tuple[list[Cycle], str]:
    """Load real data if present, otherwise synthetic. Returns (cycles, source name)."""
    if nasa_available():
        return load_nasa(packs), "nasa"
    from bdt.anomaly.synthetic_data import generate

    log.warning("NASA data not found, using synthetic data (run `make data` to download)")
    return generate(packs or PACKS), "synthetic"
