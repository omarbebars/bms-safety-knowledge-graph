"""Uniqueness constraints and indexes."""

from __future__ import annotations

from neo4j import Session

# label -> identifying property
KEYS: dict[str, str] = {
    "SafetyGoal": "id",
    "Hazard": "id",
    "Requirement": "id",
    "Component": "id",
    "FailureMode": "id",
    "Cause": "id",
    "Effect": "id",
    "DetectionMeasure": "id",
    "CodeModule": "path",
    "TestCase": "id",
    "TestRun": "id",
    "Sensor": "id",
    "BatteryPack": "id",
    "Anomaly": "id",
    "MaintenanceAction": "id",
}


def create_constraints(session: Session) -> None:
    """Create one uniqueness constraint per label (idempotent)."""
    for label, key in KEYS.items():
        session.run(
            f"CREATE CONSTRAINT {label.lower()}_{key} IF NOT EXISTS "
            f"FOR (n:{label}) REQUIRE n.{key} IS UNIQUE"
        ).consume()
