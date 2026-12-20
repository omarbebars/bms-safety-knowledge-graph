import pytest

from bdt.bms_sim.cell_monitor import OvervoltageDetector, is_frozen, is_open_wire


@pytest.mark.req("REQ-004")
def test_overvoltage_detected_within_100ms() -> None:
    det = OvervoltageDetector()
    flagged_at = None
    for i in range(20):
        if det.update([4.10, 4.26, 4.12]) and flagged_at is None:
            flagged_at = (i + 1) * 10
    assert flagged_at is not None and flagged_at <= 100


@pytest.mark.req("REQ-004")
def test_single_noisy_sample_is_not_overvoltage() -> None:
    det = OvervoltageDetector()
    assert not det.update([4.30])
    assert not det.update([4.10])
    assert not det.update([4.30])


@pytest.mark.req("REQ-004")
def test_exactly_at_limit_is_not_overvoltage() -> None:
    det = OvervoltageDetector()
    assert not any(det.update([4.25]) for _ in range(10))


@pytest.mark.req("REQ-006")
def test_frozen_channel_under_load_is_flagged() -> None:
    assert is_frozen([3.7] * 200, pack_current_a=20.0)


@pytest.mark.req("REQ-006")
def test_flat_signal_at_rest_is_not_frozen() -> None:
    assert not is_frozen([3.7] * 200, pack_current_a=0.5)


@pytest.mark.req("REQ-006")
def test_moving_channel_is_not_frozen() -> None:
    assert not is_frozen([3.7 + 0.001 * (i % 5) for i in range(200)], pack_current_a=20.0)


@pytest.mark.req("REQ-007")
@pytest.mark.parametrize("v", [0.0, 0.3, 5.2])
def test_open_wire_values_are_flagged(v: float) -> None:
    assert is_open_wire(v)


@pytest.mark.req("REQ-007")
def test_normal_voltage_is_not_open_wire() -> None:
    assert not is_open_wire(3.7)
