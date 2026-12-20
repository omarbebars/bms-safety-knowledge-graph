"""Load the seed YAML into Neo4j. Idempotent: uses MERGE everywhere."""

from __future__ import annotations

import logging

from neo4j import Session

from bdt.graph.db import get_driver
from bdt.graph.schema import create_constraints
from bdt.models import Seed
from bdt.seed import load_seed

log = logging.getLogger(__name__)


def _rows(items: list) -> list[dict]:
    return [i.model_dump() for i in items]


def ingest(session: Session, seed: Seed) -> None:
    """Write all seed nodes and edges."""
    create_constraints(session)
    session.run(
        "UNWIND $rows AS r MERGE (n:SafetyGoal {id:r.id}) "
        "SET n.title=r.title, n.asil=r.asil, n.safe_state=r.safe_state, "
        "n.ftti_ms=r.ftti_ms, n.rationale=r.rationale",
        rows=_rows(seed.safety_goals),
    )
    session.run(
        "UNWIND $rows AS r MERGE (h:Hazard {id:r.id}) "
        "SET h.description=r.description, h.situation=r.situation, h.severity=r.severity, "
        "h.exposure=r.exposure, h.controllability=r.controllability "
        "WITH h, r MATCH (g:SafetyGoal {id:r.safety_goal}) MERGE (h)-[:MITIGATED_BY]->(g)",
        rows=_rows(seed.hazards),
    )
    session.run(
        "UNWIND $rows AS r MERGE (n:Component {id:r.id}) "
        "SET n.name=r.name, n.kind=r.kind, n.description=r.description",
        rows=_rows(seed.components),
    )
    session.run(
        "UNWIND $rows AS r MERGE (n:CodeModule {path:r.path}) SET n.name=r.name",
        rows=_rows(seed.code_modules),
    )
    session.run(
        "UNWIND $rows AS r MERGE (s:Sensor {id:r.id}) SET s.quantity=r.quantity, s.unit=r.unit "
        "WITH s, r MATCH (c:Component {id:r.monitors}) MERGE (s)-[:MONITORS]->(c)",
        rows=_rows(seed.sensors),
    )
    _requirements(session, seed)
    _fmea(session, seed)


def _requirements(session: Session, seed: Seed) -> None:
    rows = _rows(seed.requirements)
    session.run(
        "UNWIND $rows AS r MERGE (n:Requirement {id:r.id}) "
        "SET n.title=r.title, n.text=r.text, n.type=r.type, n.asil=r.asil, n.status=r.status, "
        "n.rationale=r.rationale, n.verification=r.verification",
        rows=rows,
    )
    session.run(
        "UNWIND $rows AS r UNWIND r.refines AS p "
        "MATCH (c:Requirement {id:r.id}) MATCH (x) WHERE (x:SafetyGoal OR x:Requirement) AND x.id=p "
        "MERGE (x)-[:REFINED_INTO]->(c)",
        rows=rows,
    )
    session.run(
        "UNWIND $rows AS r UNWIND r.allocated_to AS c "
        "MATCH (q:Requirement {id:r.id}), (k:Component {id:c}) MERGE (q)-[:ALLOCATED_TO]->(k)",
        rows=rows,
    )
    session.run(
        "UNWIND $rows AS r UNWIND r.implemented_in AS m "
        "MATCH (q:Requirement {id:r.id}), (k:CodeModule {path:m}) MERGE (q)-[:IMPLEMENTED_IN]->(k)",
        rows=rows,
    )


def _fmea(session: Session, seed: Seed) -> None:
    fms = []
    for f in seed.failure_modes:
        d = f.model_dump()
        n = f.id.split("-")[1]
        d["causes"] = [{"id": f"CA-{n}-{i + 1}", "description": c} for i, c in enumerate(f.causes)]
        d["effects"] = [
            {"id": f"EF-{n}-{i + 1}", **e.model_dump()} for i, e in enumerate(f.effects)
        ]
        fms.append(d)
    session.run(
        "UNWIND $rows AS r MERGE (f:FailureMode {id:r.id}) "
        "SET f.name=r.name, f.severity=r.severity, f.occurrence=r.occurrence, "
        "f.detection=r.detection, f.rpn=r.rpn, f.ap=r.ap "
        "WITH f, r MATCH (c:Component {id:r.component}) MERGE (c)-[:HAS_FAILURE_MODE]->(f)",
        rows=fms,
    )
    session.run(
        "UNWIND $rows AS r MATCH (f:FailureMode {id:r.id}) UNWIND r.causes AS c "
        "MERGE (x:Cause {id:c.id}) SET x.description=c.description MERGE (f)-[:CAUSED_BY]->(x)",
        rows=fms,
    )
    session.run(
        "UNWIND $rows AS r MATCH (f:FailureMode {id:r.id}) UNWIND r.effects AS e "
        "MERGE (x:Effect {id:e.id}) SET x.description=e.description, x.level=e.level "
        "MERGE (f)-[:LEADS_TO]->(x)",
        rows=fms,
    )
    session.run(
        "UNWIND $rows AS r UNWIND r.violates AS g "
        "MATCH (f:FailureMode {id:r.id}), (s:SafetyGoal {id:g}) MERGE (f)-[:VIOLATES]->(s)",
        rows=fms,
    )
    dms = _rows(seed.detection_measures)
    session.run(
        "UNWIND $rows AS r MERGE (d:DetectionMeasure {id:r.id}) "
        "SET d.name=r.name, d.type=r.type, d.diagnostic_coverage=r.diagnostic_coverage",
        rows=dms,
    )
    session.run(
        "UNWIND $rows AS r UNWIND r.mitigates AS m "
        "MATCH (d:DetectionMeasure {id:r.id}), (f:FailureMode {id:m}) MERGE (d)-[:MITIGATES]->(f)",
        rows=dms,
    )
    session.run(
        "UNWIND $rows AS r UNWIND r.specified_by AS q "
        "MATCH (d:DetectionMeasure {id:r.id}), (x:Requirement {id:q}) "
        "MERGE (d)-[:SPECIFIED_BY]->(x)",
        rows=dms,
    )


def main() -> None:
    """CLI entry point: make ingest-seed."""
    logging.basicConfig(level=logging.INFO)
    seed = load_seed()
    with get_driver() as drv, drv.session() as s:
        ingest(s, seed)
    log.info("seed ingested")


if __name__ == "__main__":
    main()
