"""Temperature logic: staged reaction, plausibility, channel range, cooling request."""

from __future__ import annotations

DERATE_C = 55.0
OPEN_CONTACTORS_C = 65.0
COOLING_C = 40.0
PLAUSIBILITY_K = 10.0
VALID_MIN_C = -40.0
VALID_MAX_C = 125.0


def power_limit_factor(max_cell_temp_c: float) -> float:
    """1.0 normally, 0.5 above 55 degC."""
    return 0.5 if max_cell_temp_c > DERATE_C else 1.0


def open_contactors_requested(max_cell_temp_c: float) -> bool:
    """True above 65 degC."""
    return max_cell_temp_c > OPEN_CONTACTORS_C


def cooling_requested(max_cell_temp_c: float) -> bool:
    """True above 40 degC."""
    return max_cell_temp_c > COOLING_C


def pair_implausible(a_c: float, b_c: float) -> bool:
    """True if two adjacent sensors differ by more than 10 K."""
    # SEEDED BUG: see docs/seeded_gaps.md (missing abs, a colder second sensor is never flagged)
    return (b_c - a_c) > PLAUSIBILITY_K


def implausible_pairs(temps_c: list[float]) -> list[tuple[int, int]]:
    """Indices of adjacent sensor pairs that fail the plausibility check."""
    return [(i, i + 1) for i in range(len(temps_c) - 1) if pair_implausible(temps_c[i], temps_c[i + 1])]


def channel_fault(temp_c: float) -> bool:
    """True if the converted temperature is outside the valid range."""
    return temp_c < VALID_MIN_C or temp_c > VALID_MAX_C
