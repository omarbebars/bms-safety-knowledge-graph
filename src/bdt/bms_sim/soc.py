"""State of charge: coulomb counting, capacity re-estimation, OCV plausibility."""

from __future__ import annotations

CAPACITY_UPDATE_THRESHOLD = 0.03
OCV_PLAUSIBILITY_PCT = 15.0


class CoulombCounter:
    """SOC in percent from integrated current. Discharge current is positive."""

    def __init__(self, capacity_ah: float, soc_pct: float = 100.0) -> None:
        self.capacity_ah = capacity_ah
        self.soc_pct = soc_pct

    def update(self, current_a: float, dt_s: float) -> float:
        """Integrate one step and return the new SOC."""
        self.soc_pct -= 100.0 * current_a * dt_s / 3600.0 / self.capacity_ah
        self.soc_pct = min(100.0, max(0.0, self.soc_pct))
        return self.soc_pct


def updated_capacity(stored_ah: float, measured_ah: float) -> float:
    """Return the measured capacity if it differs by more than 3 % from the stored one."""
    if abs(measured_ah - stored_ah) / stored_ah > CAPACITY_UPDATE_THRESHOLD:
        return measured_ah
    return stored_ah


def soc_unreliable(soc_pct: float, soc_ocv_pct: float, at_rest: bool) -> bool:
    """At rest, flag the SOC if it differs by more than 15 points from the OCV based SOC."""
    return at_rest and abs(soc_pct - soc_ocv_pct) > OCV_PLAUSIBILITY_PCT
