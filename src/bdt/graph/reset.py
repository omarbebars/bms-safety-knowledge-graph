"""Wipe all nodes in the configured Neo4j database (this project's instance)."""

from __future__ import annotations

from bdt.graph.db import get_driver


def main() -> None:
    """Delete every node and relationship."""
    with get_driver() as drv, drv.session() as s:
        s.run("MATCH (n) DETACH DELETE n").consume()


if __name__ == "__main__":
    main()
