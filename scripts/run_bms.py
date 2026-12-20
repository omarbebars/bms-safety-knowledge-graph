"""Run from the repository root. Allow only the documented demo failures."""

import pytest

SEEDED = {
    "tests/bms/test_fault_manager.py::test_fault_stays_latched_after_condition_clears",
    "tests/bms/test_temperature.py::test_adjacent_sensor_much_colder_is_flagged",
}


class Failures:
    def __init__(self):
        self.failed = set()

    def pytest_runtest_logreport(self, report):
        if report.failed:
            self.failed.add((report.nodeid, report.when))


def main() -> int:
    reports = Failures()
    status = pytest.main(
        ["--confcutdir=tests/bms", "tests/bms", "--junitxml=data/processed/junit.xml", "-q"],
        plugins=[reports],
    )
    if status == pytest.ExitCode.TESTS_FAILED and reports.failed and reports.failed <= {
        (node, "call") for node in SEEDED
    }:
        print("Only documented demo tests failed. Results are ready for ingestion.")
        return 0
    return int(status)


if __name__ == "__main__":
    raise SystemExit(main())
