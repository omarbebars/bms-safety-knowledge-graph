"""Neo4j connection helpers."""

from __future__ import annotations

import logging
from typing import Any

from neo4j import Driver, GraphDatabase

from bdt.config import get_settings

log = logging.getLogger(__name__)
logging.getLogger("neo4j.notifications").setLevel(logging.WARNING)


def get_driver() -> Driver:
    """Create a driver from settings."""
    s = get_settings()
    return GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password))


def neo4j_available() -> bool:
    """Return True if Neo4j answers RETURN 1."""
    try:
        with get_driver() as drv:
            drv.verify_connectivity()
            with drv.session() as s:
                return s.run("RETURN 1 AS x").single()["x"] == 1
    except Exception as exc:  # noqa: BLE001
        log.debug("neo4j unavailable: %s", exc)
        return False


def run_query(cypher: str, **params: Any) -> list[dict[str, Any]]:
    """Run a read query and return rows as dicts."""
    with get_driver() as drv, drv.session() as s:
        return [r.data() for r in s.run(cypher, **params)]
