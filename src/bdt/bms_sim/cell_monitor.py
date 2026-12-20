"""Cell voltage monitoring: overvoltage with debounce, frozen channel, open wire."""

from __future__ import annotations

OVERVOLTAGE_V = 4.25
DEBOUNCE_SAMPLES = 3
SAMPLE_PERIOD_MS = 10
OPEN_LOW_V = 0.5
OPEN_HIGH_V = 5.0
FROZEN_DELTA_V = 0.0001
FROZEN_WINDOW_S = 2.0
FROZEN_MIN_CURRENT_A = 5.0


class OvervoltageDetector:
    """Flags overvoltage after DEBOUNCE_SAMPLES consecutive samples above the limit."""

    def __init__(self) -> None:
        self._count = 0
        self.samples_seen = 0

    def update(self, cell_voltages: list[float]) -> bool:
        """Feed one sample of all cell voltages. Return True once overvoltage is confirmed."""
        self.samples_seen += 1
        if max(cell_voltages) > OVERVOLTAGE_V:
            self._count += 1
        else:
            self._count = 0
        return self._count >= DEBOUNCE_SAMPLES

    @property
    def detection_time_ms(self) -> int:
        """Worst case detection time once the limit is exceeded."""
        return DEBOUNCE_SAMPLES * SAMPLE_PERIOD_MS


def is_frozen(history_v: list[float], pack_current_a: float) -> bool:
    """True if a channel changed less than 0.1 mV over the window while under load."""
    needed = int(FROZEN_WINDOW_S * 1000 / SAMPLE_PERIOD_MS)
    if abs(pack_current_a) <= FROZEN_MIN_CURRENT_A or len(history_v) < needed:
        return False
    window = history_v[-needed:]
    return (max(window) - min(window)) < FROZEN_DELTA_V


def is_open_wire(cell_v: float) -> bool:
    """True if a reading is outside the physical range of a Li-ion cell."""
    return cell_v < OPEN_LOW_V or cell_v > OPEN_HIGH_V
