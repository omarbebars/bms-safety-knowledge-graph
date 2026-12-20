"""Hand-written reference Cypher queries.

Each entry has a name, a natural language question, the Cypher, and default parameters.
They serve three purposes: documentation, tests of the seeded gaps, and few-shot examples
for text-to-Cypher.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

ASIL_BPLUS = "['B','C','D']"


@dataclass(frozen=True)
class RefQuery:
    """A named reference query."""

    name: str
    question: str
    cypher: str
    params: dict[str, Any] = field(default_factory=dict)


QUERIES: list[RefQuery] = [
    RefQuery(
        "fm_without_detection",
        "Which failure modes have no detection measure?",
        "MATCH (f:FailureMode) WHERE NOT EXISTS { (:DetectionMeasure)-[:MITIGATES]->(f) } "
        "RETURN f.id AS id, f.name AS name ORDER BY id",
    ),
    RefQuery(
        "req_without_test",
        "Which ASIL B or higher requirements that need simulation tests have no test case?",
        "MATCH (q:Requirement) WHERE q.asil IN " + ASIL_BPLUS + " AND q.verification='sim_test' "
        "AND NOT EXISTS { (q)-[:VERIFIED_BY]->(:TestCase) } RETURN q.id AS id ORDER BY id",
    ),
    RefQuery(
        "failing_tests",
        "Which test cases fail on their latest run, and which requirements do they verify?",
        "MATCH (q:Requirement)-[:VERIFIED_BY]->(t:TestCase)-[:HAS_RUN]->(r:TestRun {latest:true}) "
        "WHERE r.status='failed' RETURN t.id AS test, q.id AS id ORDER BY id",
    ),
    RefQuery(
        "req_without_passing_test",
        "Which ASIL B or higher requirements have no passing test on the latest run?",
        "MATCH (q:Requirement) WHERE q.asil IN " + ASIL_BPLUS + " AND q.verification='sim_test' "
        "AND NOT EXISTS { (q)-[:VERIFIED_BY]->(:TestCase)-[:HAS_RUN]->"
        "(:TestRun {latest:true, status:'passed'}) } RETURN q.id AS id ORDER BY id",
    ),
    RefQuery(
        "req_incomplete_verification",
        "Which ASIL B or higher requirements are untested or have any test without a latest pass?",
        "MATCH (q:Requirement) WHERE q.asil IN " + ASIL_BPLUS + " AND q.verification='sim_test' "
        "AND (NOT EXISTS { (q)-[:VERIFIED_BY]->(:TestCase) } "
        "OR EXISTS { MATCH (q)-[:VERIFIED_BY]->(t:TestCase) WHERE NOT EXISTS { "
        "(t)-[:HAS_RUN]->(:TestRun {latest:true, status:'passed'}) } }) RETURN q.id AS id ORDER BY id",
    ),
    RefQuery(
        "req_not_implemented",
        "Which software requirements are allocated to a component but not implemented in any code module?",
        "MATCH (q:Requirement)-[:ALLOCATED_TO]->(c:Component) WHERE q.type IN ['SWR','TSR'] "
        "AND NOT EXISTS { (q)-[:IMPLEMENTED_IN]->(:CodeModule) } "
        "RETURN DISTINCT q.id AS id, c.id AS component ORDER BY id",
    ),
    RefQuery(
        "rpn_ranking",
        "What are the 5 failure modes with the highest RPN?",
        "MATCH (f:FailureMode) RETURN f.id AS id, f.name AS name, f.rpn AS rpn "
        "ORDER BY rpn DESC, id LIMIT 5",
    ),
    RefQuery(
        "high_ap",
        "Which failure modes have Action Priority H?",
        "MATCH (f:FailureMode {ap:'H'}) RETURN f.id AS id ORDER BY id",
    ),
    RefQuery(
        "sg_to_tests",
        "Which test cases verify requirements that trace back to safety goal SG-1?",
        "MATCH (:SafetyGoal {id:$sg})-[:REFINED_INTO*1..4]->(q:Requirement)-[:VERIFIED_BY]->(t:TestCase) "
        "RETURN DISTINCT t.id AS id ORDER BY id",
        {"sg": "SG-1"},
    ),
    RefQuery(
        "component_impact",
        "Which safety goals can be violated by failure modes of component CMP-CURR?",
        "MATCH (:Component {id:$cmp})-[:HAS_FAILURE_MODE]->(:FailureMode)-[:VIOLATES]->(g:SafetyGoal) "
        "RETURN DISTINCT g.id AS id ORDER BY id",
        {"cmp": "CMP-CURR"},
    ),
    RefQuery(
        "fm_requirements",
        "Which requirements cover the safety goals violated by failure mode FM-04?",
        "MATCH (:FailureMode {id:$fm})-[:VIOLATES]->(:SafetyGoal)-[:REFINED_INTO*1..4]->(q:Requirement) "
        "RETURN DISTINCT q.id AS id ORDER BY id",
        {"fm": "FM-04"},
    ),
    RefQuery(
        "reqs_per_sg",
        "How many requirements trace to each safety goal?",
        "MATCH (g:SafetyGoal)-[:REFINED_INTO*1..4]->(q:Requirement) "
        "RETURN g.id AS id, count(DISTINCT q) AS requirements ORDER BY id",
    ),
    RefQuery(
        "unmitigated_severe",
        "Which failure modes with severity 9 or 10 have no detection measure?",
        "MATCH (f:FailureMode) WHERE f.severity>=9 AND NOT EXISTS { (:DetectionMeasure)-[:MITIGATES]->(f) } "
        "RETURN f.id AS id ORDER BY id",
    ),
    RefQuery(
        "fm_for_sg",
        "Which failure modes violate safety goal SG-3?",
        "MATCH (f:FailureMode)-[:VIOLATES]->(:SafetyGoal {id:$sg}) RETURN f.id AS id ORDER BY id",
        {"sg": "SG-3"},
    ),
    RefQuery(
        "detection_for_fm",
        "Which detection measures mitigate failure mode FM-01 and which requirements specify them?",
        "MATCH (d:DetectionMeasure)-[:MITIGATES]->(:FailureMode {id:$fm}) "
        "OPTIONAL MATCH (d)-[:SPECIFIED_BY]->(q:Requirement) "
        "RETURN d.id AS id, collect(q.id) AS requirements ORDER BY id",
        {"fm": "FM-01"},
    ),
    RefQuery(
        "requirement_lookup",
        "What does requirement REQ-004 say?",
        "MATCH (q:Requirement {id:$id}) RETURN q.text AS text",
        {"id": "REQ-004"},
    ),
    RefQuery(
        "anomaly_closed_loop",
        "For anomaly ANM-001, which failure modes match, which safety goals could be violated, "
        "which requirements cover them and what is the status of their latest test runs? "
        "(only the top match or matches with confidence of at least 0.5)",
        "MATCH (a:Anomaly {id:$id})-[m:MATCHES]->(f:FailureMode)-[:VIOLATES]->(g:SafetyGoal) "
        "WHERE m.rank=1 OR m.confidence>=0.5 "
        "MATCH (g)-[:REFINED_INTO*1..4]->(q:Requirement) "
        "OPTIONAL MATCH (q)-[:VERIFIED_BY]->(t:TestCase)-[:HAS_RUN]->(r:TestRun {latest:true}) "
        "RETURN f.id AS failure_mode, m.confidence AS confidence, g.id AS safety_goal, "
        "q.id AS requirement, q.verification AS verification, t.id AS test, r.status AS status "
        "ORDER BY confidence DESC, failure_mode, requirement",
        {"id": "ANM-001"},
    ),
    RefQuery(
        "anomalies_per_pack",
        "How many anomalies were detected per battery pack?",
        "MATCH (a:Anomaly)-[:IN_PACK]->(p:BatteryPack) RETURN p.id AS id, count(a) AS anomalies "
        "ORDER BY id",
    ),
]

BY_NAME: dict[str, RefQuery] = {q.name: q for q in QUERIES}
