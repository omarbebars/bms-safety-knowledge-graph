"""Passive balancing decision."""

from __future__ import annotations

BALANCE_THRESHOLD_V = 0.010
BALANCE_MAX_TEMP_C = 45.0


def cells_to_balance(cell_v: list[float], cell_temp_c: list[float]) -> list[int]:
    """Cells to bleed: more than 10 mV above the weakest cell and not hotter than 45 degC."""
    v_min = min(cell_v)
    return [
        i
        for i, (v, t) in enumerate(zip(cell_v, cell_temp_c, strict=True))
        if v - v_min > BALANCE_THRESHOLD_V and t <= BALANCE_MAX_TEMP_C
    ]
