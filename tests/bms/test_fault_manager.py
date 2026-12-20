import pytest

from bdt.bms_sim.fault_manager import FaultManager


@pytest.mark.req("REQ-009")
def test_fault_is_latched_while_condition_persists() -> None:
    fm = FaultManager()
    fm.update({"overvoltage"})
    fm.update({"overvoltage"})
    assert fm.safe_state_required()


@pytest.mark.req("REQ-009")
def test_fault_stays_latched_after_condition_clears() -> None:
    # SEEDED BUG: see docs/seeded_gaps.md (fails on purpose, an empty report clears the latch)
    fm = FaultManager()
    fm.update({"overvoltage"})
    fm.update(set())
    assert fm.safe_state_required()


@pytest.mark.req("REQ-009")
def test_service_reset_clears_latch() -> None:
    fm = FaultManager()
    fm.update({"overvoltage"})
    fm.service_reset()
    assert not fm.safe_state_required()
