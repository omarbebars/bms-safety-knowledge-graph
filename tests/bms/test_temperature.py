import pytest

from bdt.bms_sim import temperature as t


@pytest.mark.req("REQ-021")
def test_derate_above_55c() -> None:
    assert t.power_limit_factor(56.0) == 0.5
    assert t.power_limit_factor(55.0) == 1.0


@pytest.mark.req("REQ-021")
def test_open_contactors_above_65c() -> None:
    assert t.open_contactors_requested(65.1)
    assert not t.open_contactors_requested(60.0)


@pytest.mark.req("REQ-022")
def test_adjacent_sensor_much_warmer_is_flagged() -> None:
    assert t.implausible_pairs([25.0, 40.0, 41.0]) == [(0, 1)]


@pytest.mark.req("REQ-022")
def test_adjacent_sensor_much_colder_is_flagged() -> None:
    # SEEDED BUG: see docs/seeded_gaps.md (fails on purpose, the sim misses negative differences)
    assert t.implausible_pairs([40.0, 25.0, 25.5]) == [(0, 1)]


@pytest.mark.req("REQ-022")
def test_small_difference_is_plausible() -> None:
    assert t.implausible_pairs([25.0, 30.0, 33.0]) == []


@pytest.mark.req("REQ-025")
def test_cooling_requested_above_40c() -> None:
    assert t.cooling_requested(40.5)
    assert not t.cooling_requested(35.0)
