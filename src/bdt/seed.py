"""Load and validate the YAML seed files."""

from __future__ import annotations

from pathlib import Path

import yaml

from bdt.config import SEED_DIR
from bdt.models import Seed


def load_seed(seed_dir: Path = SEED_DIR) -> Seed:
    """Read every YAML file in the seed directory and validate the union."""
    merged: dict = {}
    for f in sorted(seed_dir.glob("*.yaml")):
        data = yaml.safe_load(f.read_text()) or {}
        for k, v in data.items():
            merged.setdefault(k, []).extend(v)
    return Seed(**merged)
