"""Fault manager: latching and safe state selection."""

from __future__ import annotations

SAFE_STATE_FAULTS = {"overvoltage", "overcurrent", "short_circuit", "weld", "overtemperature"}


class FaultManager:
    """Keeps the set of latched faults. A latch should hold until a service reset."""

    def __init__(self) -> None:
        self.latched: set[str] = set()

    def update(self, active: set[str]) -> None:
        """Report the faults that are active in this cycle."""
        # SEEDED BUG: see docs/seeded_gaps.md (an empty report is treated as a reset)
        if not active:
            self.latched.clear()
        self.latched |= active

    def service_reset(self) -> None:
        """Clear all latched faults. Only a service tool may call this."""
        self.latched.clear()

    def safe_state_required(self) -> bool:
        """True if any latched fault needs the safe state."""
        return bool(self.latched & SAFE_STATE_FAULTS)
