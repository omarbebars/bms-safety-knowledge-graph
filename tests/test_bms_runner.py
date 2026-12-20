from types import SimpleNamespace

import pytest

from scripts import run_bms


@pytest.mark.parametrize(
    ("node", "phase", "status", "expected"),
    [
        (min(run_bms.SEEDED), "call", 1, 0),
        (min(run_bms.SEEDED), "setup", 1, 1),
        ("unexpected", "call", 1, 1),
        (min(run_bms.SEEDED), "call", 2, 2),
    ],
)
def test_runner_exit_status(monkeypatch, node, phase, status, expected):
    def simulate(args, plugins):
        plugins[0].pytest_runtest_logreport(SimpleNamespace(failed=True, nodeid=node, when=phase))
        return status

    monkeypatch.setattr(pytest, "main", simulate)
    assert run_bms.main() == expected
