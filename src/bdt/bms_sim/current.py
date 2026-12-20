"""Current monitoring: sustained overcurrent, short circuit, offset at rest."""

from __future__ import annotations

OVERCURRENT_A = 300.0
OVERCURRENT_HOLD_MS = 50
SHORT_CIRCUIT_A = 600.0
SHORT_CIRCUIT_HOLD_MS = 10
OFFSET_LIMIT_A = 2.0


class ThresholdTimer:
    """Flags when |current| stays above a threshold for longer than hold_ms."""

    def __init__(self, threshold_a: float, hold_ms: int, dt_ms: int = 1) -> None:
        self.threshold_a = threshold_a
        self.hold_ms = hold_ms
        self.dt_ms = dt_ms
        self._above_ms = 0

    def update(self, current_a: float) -> bool:
        """Feed one sample. Return True when the hold time is exceeded."""
        if abs(current_a) > self.threshold_a:
            self._above_ms += self.dt_ms
        else:
            self._above_ms = 0
        return self._above_ms > self.hold_ms


def overcurrent_detector(dt_ms: int = 1) -> ThresholdTimer:
    """Detector for REQ-014 (300 A, 50 ms)."""
    return ThresholdTimer(OVERCURRENT_A, OVERCURRENT_HOLD_MS, dt_ms)


def short_circuit_detector(dt_ms: int = 1) -> ThresholdTimer:
    """Detector for REQ-015 (600 A, 10 ms)."""
    return ThresholdTimer(SHORT_CIRCUIT_A, SHORT_CIRCUIT_HOLD_MS, dt_ms)


def offset_fault(measured_a: float, contactors_open: bool) -> bool:
    """With open contactors the true current is zero, so |I| above 2 A is an offset error."""
    return contactors_open and abs(measured_a) > OFFSET_LIMIT_A
