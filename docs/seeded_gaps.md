# Seeded gaps

These gaps are planted on purpose so that the reference queries and the evaluation have real findings.

| Gap | Items | Query |
|---|---|---|
| Failure modes with no detection measure | FM-10 balancing switch stuck on, FM-16 internal cell short (latent) | `fm_without_detection` |
| ASIL B or higher requirements (sim_test) with no test case | REQ-011 contactor weld detection, REQ-015 short circuit detection, REQ-023 open circuit detection on NTC channels | `req_without_test` |
| Test cases that fail on the latest run | `test_fault_stays_latched_after_condition_clears` (REQ-009), `test_adjacent_sensor_much_colder_is_flagged` (REQ-022) | `failing_tests` |
| Software requirement allocated but not implemented in code | REQ-032 CAN status message timeout | `req_not_implemented` |

`req_without_passing_test` returns REQ-011, REQ-015 and REQ-023. Both failing requirements also have passing tests.

`req_incomplete_verification` returns the union of the 3 untested and the 2 failing requirements: REQ-009, REQ-011, REQ-015, REQ-022, REQ-023.

## Seeded bugs

- `fault_manager.py`: the latch is cleared when the fault condition is absent on the next update. Violates REQ-009.
- `temperature.py`: the plausibility check compares `b - a` without an absolute value, so a sensor that is much colder than its neighbour is not flagged. Violates REQ-022.

Both bugs are marked in the code with `# SEEDED BUG: see docs/seeded_gaps.md`. Tests are not marked xfail.
