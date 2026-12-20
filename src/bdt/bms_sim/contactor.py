"""Contactor command with actuation delay, and weld detection."""

from __future__ import annotations

ACTUATION_DELAY_MS = 60
WELD_VOLTAGE_ACROSS_V = 20.0
WELD_MIN_PACK_V = 100.0


class ContactorController:
    """Opens the main contactors a fixed delay after a confirmed fault."""

    def __init__(self) -> None:
        self.closed = True
        self._fault_at_ms: int | None = None
        self.opened_at_ms: int | None = None

    def confirm_fault(self, now_ms: int) -> None:
        """Record the time of the confirmed fault (first call wins)."""
        if self._fault_at_ms is None:
            self._fault_at_ms = now_ms

    def tick(self, now_ms: int) -> None:
        """Advance time. Opens the contactors once the actuation delay has passed."""
        if self.closed and self._fault_at_ms is not None:
            if now_ms - self._fault_at_ms >= ACTUATION_DELAY_MS:
                self.closed = False
                self.opened_at_ms = now_ms

    def time_to_open_ms(self) -> int | None:
        """Time between confirmed fault and opening, or None if not opened."""
        if self.opened_at_ms is None or self._fault_at_ms is None:
            return None
        return self.opened_at_ms - self._fault_at_ms


def weld_detected(voltage_across_v: float, pack_v: float, commanded_open: bool) -> bool:
    """After an open command, a low voltage across the contactor at high pack voltage means welded."""
    return commanded_open and pack_v > WELD_MIN_PACK_V and voltage_across_v < WELD_VOLTAGE_ACROSS_V
