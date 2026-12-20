import pytest

from bdt.graph.db import run_query


@pytest.mark.graph
def test_return_one() -> None:
    assert run_query("RETURN 1 AS x")[0]["x"] == 1
