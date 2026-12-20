"""Shared fixtures. Graph tests skip when Neo4j is unreachable."""

import pytest

from bdt.graph.db import neo4j_available


@pytest.fixture(scope="session")
def neo4j_up() -> bool:
    return neo4j_available()


@pytest.fixture(autouse=True)
def _skip_graph(request: pytest.FixtureRequest) -> None:
    if request.node.get_closest_marker("graph") and not request.getfixturevalue("neo4j_up"):
        pytest.skip("Neo4j not reachable")
