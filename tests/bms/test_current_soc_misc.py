import pytest

from bdt.bms_sim.balancing import cells_to_balance
from bdt.bms_sim.contactor import ContactorController
from bdt.bms_sim.current import ThresholdTimer, offset_fault, overcurrent_detector
from bdt.bms_sim.soc import CoulombCounter, soc_unreliable, updated_capacity


@pytest.mark.req("REQ-014")
def test_overcurrent_flagged_after_50ms() -> None:
    det = overcurrent_detector(dt_ms=1)
    flags = [det.update(350.0) for _ in range(60)]
    assert not flags[49] and flags[50]


@pytest.mark.req("REQ-014")
def test_short_spike_is_ignored() -> None:
    det = ThresholdTimer(300.0, 50, dt_ms=1)
    assert not any(det.update(400.0 if i < 20 else 100.0) for i in range(100))


@pytest.mark.req("REQ-017")
def test_offset_flagged_at_rest() -> None:
    assert offset_fault(2.5, contactors_open=True)
    assert not offset_fault(2.5, contactors_open=False)
    assert not offset_fault(1.0, contactors_open=True)


@pytest.mark.req("REQ-008")
def test_contactor_opens_within_200ms() -> None:
    c = ContactorController()
    c.confirm_fault(now_ms=1000)
    for ms in range(1000, 1300, 10):
        c.tick(ms)
    assert c.time_to_open_ms() is not None and c.time_to_open_ms() <= 200


@pytest.mark.req("REQ-026")
def test_hot_cell_is_not_balanced() -> None:
    assert cells_to_balance([4.00, 4.05, 4.05], [30.0, 30.0, 50.0]) == [1]


@pytest.mark.req("REQ-029")
def test_soc_error_below_5pct_over_discharge() -> None:
    cc = CoulombCounter(capacity_ah=2.0)
    true_soc = 100.0
    worst = 0.0
    for _ in range(3600):  # 1 C discharge for one hour, 1 s steps
        cc.update(2.0 * 1.003, 1.0)  # 0.3 % current sensor gain error
        true_soc -= 100.0 / 3600.0 * 1.0
        worst = max(worst, abs(cc.soc_pct - max(true_soc, 0.0)))
    assert worst < 5.0


@pytest.mark.req("REQ-030")
def test_capacity_updates_only_beyond_3pct() -> None:
    assert updated_capacity(2.0, 1.9) == 1.9
    assert updated_capacity(2.0, 1.97) == 2.0


@pytest.mark.req("REQ-031")
def test_soc_ocv_plausibility() -> None:
    assert soc_unreliable(80.0, 60.0, at_rest=True)
    assert not soc_unreliable(80.0, 60.0, at_rest=False)
    assert not soc_unreliable(80.0, 70.0, at_rest=True)
