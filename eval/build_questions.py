"""Build eval/questions.yaml. Gold answers are computed by running gold_cypher on the graph."""

from __future__ import annotations

import yaml

from bdt.config import EVAL_DIR
from bdt.graph.db import run_query

TEST_REQ = "(q:Requirement)-[:VERIFIED_BY]->(t:TestCase)"
SPECS: list[tuple] = []  # (category, hops, kind, question, cypher)


def add(cat: str, hops: int, kind: str, question: str, cypher: str) -> None:
    """Register a question. kind is ids, value or text."""
    SPECS.append((cat, hops, kind, question, cypher))


# lookup
for rid in ["REQ-004", "REQ-014", "REQ-022", "REQ-029"]:
    add("lookup", 0, "text", f"What does requirement {rid} say?",
        f"MATCH (q:Requirement {{id:'{rid}'}}) RETURN q.text AS value")
for sg in ["SG-1", "SG-3"]:
    add("lookup", 0, "value", f"What is the ASIL of safety goal {sg}?",
        f"MATCH (g:SafetyGoal {{id:'{sg}'}}) RETURN g.asil AS value")
add("lookup", 0, "value", "What is the safe state of SG-4?",
    "MATCH (g:SafetyGoal {id:'SG-4'}) RETURN g.safe_state AS value")
for fm in ["FM-08", "FM-16"]:
    add("lookup", 0, "value", f"What is the RPN of failure mode {fm}?",
        f"MATCH (f:FailureMode {{id:'{fm}'}}) RETURN f.rpn AS value")
add("lookup", 0, "value", "How many requirements are in the graph?",
    "MATCH (q:Requirement) RETURN count(q) AS value")
add("lookup", 0, "value", "How many failure modes are in the FMEA?",
    "MATCH (f:FailureMode) RETURN count(f) AS value")
add("lookup", 1, "value", "What is the fault tolerant time interval of the safety goal violated by FM-07?",
    "MATCH (:FailureMode {id:'FM-07'})-[:VIOLATES]->(g:SafetyGoal) RETURN g.ftti_ms AS value")

# coverage
add("coverage", 1, "ids", "Which failure modes have no detection measure?",
    "MATCH (f:FailureMode) WHERE NOT EXISTS { (:DetectionMeasure)-[:MITIGATES]->(f) } RETURN f.id AS id")
add("coverage", 1, "ids", "Which ASIL B or higher requirements that need simulation tests have no test case?",
    "MATCH (q:Requirement) WHERE q.asil IN ['B','C','D'] AND q.verification='sim_test' "
    "AND NOT EXISTS { (q)-[:VERIFIED_BY]->(:TestCase) } RETURN q.id AS id")
add("coverage", 2, "ids", "Which ASIL B or higher requirements have no passing test on the latest run?",
    "MATCH (q:Requirement) WHERE q.asil IN ['B','C','D'] AND q.verification='sim_test' AND "
    "NOT EXISTS { (q)-[:VERIFIED_BY]->(:TestCase)-[:HAS_RUN]->"
    "(:TestRun {latest:true, status:'passed'}) } RETURN q.id AS id")
add("coverage", 2, "ids", "Which test cases fail on their latest run?",
    "MATCH (t:TestCase)-[:HAS_RUN]->(r:TestRun {latest:true, status:'failed'}) RETURN t.id AS id")
add("coverage", 2, "ids", "Which requirements are verified by a test that fails on the latest run?",
    "MATCH (q:Requirement)-[:VERIFIED_BY]->(:TestCase)-[:HAS_RUN]->(r:TestRun {latest:true, status:'failed'}) "
    "RETURN DISTINCT q.id AS id")
add("coverage", 1, "ids", "Which software requirements are not implemented in any code module?",
    "MATCH (q:Requirement) WHERE q.type IN ['SWR','TSR'] AND NOT EXISTS { (q)-[:IMPLEMENTED_IN]->(:CodeModule) } "
    "RETURN q.id AS id")
add("coverage", 1, "ids", "Which failure modes with severity 9 or higher have no detection measure?",
    "MATCH (f:FailureMode) WHERE f.severity>=9 AND NOT EXISTS { (:DetectionMeasure)-[:MITIGATES]->(f) } RETURN f.id AS id")
add("coverage", 2, "ids", "Which tests verify requirement REQ-009?",
    "MATCH (:Requirement {id:'REQ-009'})-[:VERIFIED_BY]->(t:TestCase) RETURN t.id AS id")
add("coverage", 2, "ids", "Which requirements are implemented in the code module cell_monitor?",
    "MATCH (q:Requirement)-[:IMPLEMENTED_IN]->(:CodeModule {name:'cell_monitor'}) RETURN q.id AS id")
add("coverage", 2, "ids", "Which tests exercise the code module temperature?",
    "MATCH (t:TestCase)-[:TESTS]->(:CodeModule {name:'temperature'}) RETURN t.id AS id")
add("coverage", 1, "ids", "Which ASIL C requirements have no test case and need simulation tests?",
    "MATCH (q:Requirement {asil:'C', verification:'sim_test'}) WHERE NOT EXISTS { (q)-[:VERIFIED_BY]->(:TestCase) } RETURN q.id AS id")
add("coverage", 1, "value", "How many requirements need simulation tests but have no test case?",
    "MATCH (q:Requirement {verification:'sim_test'}) WHERE NOT EXISTS { (q)-[:VERIFIED_BY]->(:TestCase) } RETURN count(q) AS value")

# impact
for cmp_ in ["CMP-AFE", "CMP-CURR", "CMP-CONT", "CMP-CELL"]:
    add("impact", 2, "ids", f"Which safety goals can be violated by failure modes of component {cmp_}?",
        f"MATCH (:Component {{id:'{cmp_}'}})-[:HAS_FAILURE_MODE]->(:FailureMode)-[:VIOLATES]->(g:SafetyGoal) RETURN DISTINCT g.id AS id")
for sg in ["SG-1", "SG-2", "SG-3", "SG-4"]:
    add("impact", 2, "ids", f"Which failure modes violate safety goal {sg}?",
        f"MATCH (f:FailureMode)-[:VIOLATES]->(:SafetyGoal {{id:'{sg}'}}) RETURN f.id AS id")
for sg in ["SG-1", "SG-3"]:
    add("impact", 4, "ids", f"Which test cases verify requirements that trace back to safety goal {sg}?",
        f"MATCH (:SafetyGoal {{id:'{sg}'}})-[:REFINED_INTO*1..4]->(q:Requirement)-[:VERIFIED_BY]->(t:TestCase) RETURN DISTINCT t.id AS id")
add("impact", 3, "ids", "Which requirements trace to the safety goals violated by failure mode FM-04?",
    "MATCH (:FailureMode {id:'FM-04'})-[:VIOLATES]->(:SafetyGoal)-[:REFINED_INTO*1..4]->(q:Requirement) RETURN DISTINCT q.id AS id")
add("impact", 3, "ids", "Which components have failure modes that violate safety goal SG-4?",
    "MATCH (c:Component)-[:HAS_FAILURE_MODE]->(:FailureMode)-[:VIOLATES]->(:SafetyGoal {id:'SG-4'}) RETURN DISTINCT c.id AS id")
add("impact", 3, "ids", "Which detection measures mitigate failure modes that violate safety goal SG-2?",
    "MATCH (d:DetectionMeasure)-[:MITIGATES]->(:FailureMode)-[:VIOLATES]->(:SafetyGoal {id:'SG-2'}) RETURN DISTINCT d.id AS id")
add("impact", 2, "ids", "Which hazards are mitigated by safety goal SG-3?",
    "MATCH (h:Hazard)-[:MITIGATED_BY]->(:SafetyGoal {id:'SG-3'}) RETURN h.id AS id")
add("impact", 4, "ids", "Which tests verify requirements specifying detection measures for failure mode FM-01?",
    "MATCH (d:DetectionMeasure)-[:MITIGATES]->(:FailureMode {id:'FM-01'}), (d)-[:SPECIFIED_BY]->(:Requirement)-[:VERIFIED_BY]->(t:TestCase) "
    "RETURN DISTINCT t.id AS id")

# fmea
add("fmea", 1, "ids", "What are the 5 failure modes with the highest RPN?",
    "MATCH (f:FailureMode) RETURN f.id AS id ORDER BY f.rpn DESC, f.id LIMIT 5")
add("fmea", 1, "ids", "Which failure modes have Action Priority H?",
    "MATCH (f:FailureMode {ap:'H'}) RETURN f.id AS id")
add("fmea", 1, "ids", "Which failure modes belong to component CMP-AFE?",
    "MATCH (:Component {id:'CMP-AFE'})-[:HAS_FAILURE_MODE]->(f:FailureMode) RETURN f.id AS id")
add("fmea", 1, "ids", "What are the causes of failure mode FM-08?",
    "MATCH (:FailureMode {id:'FM-08'})-[:CAUSED_BY]->(c:Cause) RETURN c.id AS id")
add("fmea", 1, "ids", "Which effects at vehicle level does failure mode FM-14 lead to?",
    "MATCH (:FailureMode {id:'FM-14'})-[:LEADS_TO]->(e:Effect {level:'vehicle'}) RETURN e.id AS id")
add("fmea", 1, "ids", "Which failure modes have severity 10?",
    "MATCH (f:FailureMode {severity:10}) RETURN f.id AS id")
add("fmea", 1, "ids", "Which detection measures have a diagnostic coverage below 0.8?",
    "MATCH (d:DetectionMeasure) WHERE d.diagnostic_coverage<0.8 RETURN d.id AS id")
add("fmea", 1, "ids", "Which failure modes do not violate any safety goal?",
    "MATCH (f:FailureMode) WHERE NOT EXISTS { (f)-[:VIOLATES]->(:SafetyGoal) } RETURN f.id AS id")
add("fmea", 2, "ids", "Which failure modes have Action Priority H and no detection measure?",
    "MATCH (f:FailureMode {ap:'H'}) WHERE NOT EXISTS { (:DetectionMeasure)-[:MITIGATES]->(f) } RETURN f.id AS id")
add("fmea", 2, "ids", "Which detection measures mitigate failure mode FM-01 and which requirements specify them?",
    "MATCH (d:DetectionMeasure)-[:MITIGATES]->(:FailureMode {id:'FM-01'}) OPTIONAL MATCH (d)-[:SPECIFIED_BY]->(q:Requirement) "
    "RETURN d.id AS id UNION MATCH (d:DetectionMeasure)-[:MITIGATES]->(:FailureMode {id:'FM-01'}), (d)-[:SPECIFIED_BY]->(q:Requirement) RETURN q.id AS id")
add("fmea", 2, "ids", "Which failure modes violate more than one safety goal?",
    "MATCH (f:FailureMode)-[:VIOLATES]->(g:SafetyGoal) WITH f, count(g) AS n WHERE n>1 RETURN f.id AS id")
add("fmea", 1, "value", "How many failure modes have Action Priority H?",
    "MATCH (f:FailureMode {ap:'H'}) RETURN count(f) AS value")

# closed loop (anomalies)
add("closed_loop", 1, "value", "How many anomalies were detected in pack B0006?",
    "MATCH (a:Anomaly)-[:IN_PACK]->(:BatteryPack {id:'B0006'}) RETURN count(a) AS value")
add("closed_loop", 2, "ids", "Which anomalies in pack B0006 match failure mode FM-11 as their best match?",
    "MATCH (a:Anomaly)-[m:MATCHES {rank:1}]->(:FailureMode {id:'FM-11'}), (a)-[:IN_PACK]->(:BatteryPack {id:'B0006'}) RETURN a.id AS id")
add("closed_loop", 3, "ids", "Which safety goals are at risk from the best-matching failure modes of anomalies in pack B0005?",
    "MATCH (a:Anomaly)-[:IN_PACK]->(:BatteryPack {id:'B0005'}), (a)-[:MATCHES {rank:1}]->(:FailureMode)-[:VIOLATES]->(g:SafetyGoal) RETURN DISTINCT g.id AS id")
add("closed_loop", 2, "ids", "Which anomalies were observed on the current sensor?",
    "MATCH (a:Anomaly)-[:OBSERVED_ON]->(:Sensor {id:'SEN-I'}) RETURN a.id AS id")
add("closed_loop", 2, "ids", "Which maintenance actions resolved anomalies whose best match is FM-04?",
    "MATCH (m:MaintenanceAction)-[:RESOLVED]->(a:Anomaly)-[:MATCHES {rank:1}]->(:FailureMode {id:'FM-04'}) RETURN m.id AS id")
add("closed_loop", 4, "ids", "Which requirements cover the safety goals at risk from the best-matching failure mode of anomalies in pack B0006 observed on the temperature sensor?",
    "MATCH (a:Anomaly)-[:IN_PACK]->(:BatteryPack {id:'B0006'}), (a)-[:OBSERVED_ON]->(:Sensor {id:'SEN-T'}), "
    "(a)-[:MATCHES {rank:1}]->(:FailureMode)-[:VIOLATES]->(:SafetyGoal)-[:REFINED_INTO*1..4]->(q:Requirement) RETURN DISTINCT q.id AS id")
add("closed_loop", 4, "ids", "Which test cases verify requirements covering the safety goals at risk from the best match of anomalies in pack B0007?",
    "MATCH (a:Anomaly)-[:IN_PACK]->(:BatteryPack {id:'B0007'}), (a)-[:MATCHES {rank:1}]->(:FailureMode)-[:VIOLATES]->(:SafetyGoal)"
    "-[:REFINED_INTO*1..4]->(:Requirement)-[:VERIFIED_BY]->(t:TestCase) RETURN DISTINCT t.id AS id")
add("closed_loop", 3, "ids", "Which failure modes are the best match of at least 3 anomalies?",
    "MATCH (:Anomaly)-[m:MATCHES {rank:1}]->(f:FailureMode) WITH f, count(*) AS n WHERE n>=3 RETURN f.id AS id")
add("closed_loop", 3, "ids", "Which packs have an anomaly whose best match is the failure mode FM-16?",
    "MATCH (a:Anomaly)-[:MATCHES {rank:1}]->(:FailureMode {id:'FM-16'}), (a)-[:IN_PACK]->(p:BatteryPack) RETURN DISTINCT p.id AS id")
add("closed_loop", 2, "ids", "Which anomalies have a maintenance action?",
    "MATCH (:MaintenanceAction)-[:RESOLVED]->(a:Anomaly) RETURN a.id AS id")

# rationale (free text). The graph stores the rationale as a property too, so text2cypher can answer.
RATIONALE = [
    ("REQ-004", "Why is the overvoltage limit 4.25 V and why does detection use a debounce of 3 samples?"),
    ("REQ-009", "Why must the fault manager latch safety faults until a service reset?"),
    ("REQ-014", "Why is the sustained overcurrent threshold 300 A?"),
    ("REQ-017", "Why does the BMS check the current sensor offset while the contactors are open?"),
    ("REQ-022", "Why is a 10 K difference between adjacent temperature sensors treated as implausible?"),
    ("REQ-026", "Why is balancing disabled above 45 degC?"),
    ("REQ-029", "Why is the SOC error limit 5 percent?"),
    ("REQ-011", "Why does the BMS check the voltage across a contactor after opening it?"),
    ("REQ-008", "Why must the contactors open within 200 ms after an overvoltage fault?"),
    ("REQ-031", "Why is the SOC compared with the open-circuit voltage at rest?"),
]
for rid, qn in RATIONALE:
    add("rationale", 1, "text", qn, f"MATCH (q:Requirement {{id:'{rid}'}}) RETURN q.rationale AS value")

PARAPHRASES = {
    "Which failure modes have no detection measure?": "List the failure modes that are not covered by any detection measure.",
    "Which test cases fail on their latest run?": "What tests are red in the most recent run?",
    "What are the 5 failure modes with the highest RPN?": "Show me the five riskiest failure modes ranked by risk priority number.",
    "Which failure modes violate safety goal SG-2?": "Which FMEA entries can lead to a violation of SG-2?",
    "Which safety goals can be violated by failure modes of component CMP-CURR?": "If the current sensor fails, which safety goals are in danger?",
    "Which software requirements are not implemented in any code module?": "Which software requirements have no code behind them?",
    "What does requirement REQ-004 say?": "Give me the text of REQ-004.",
    "Which failure modes have Action Priority H?": "Which failure modes need high priority action?",
    "Which tests verify requirement REQ-009?": "What test cases are linked to REQ-009?",
    "Which failure modes belong to component CMP-AFE?": "What can go wrong in the analog front end CMP-AFE?",
    "Which test cases verify requirements that trace back to safety goal SG-1?": "What tests protect safety goal SG-1 through its requirements?",
    "Why is balancing disabled above 45 degC?": "What is the reason for inhibiting balancing on hot cells?",
    "How many anomalies were detected in pack B0006?": "How many anomalies does pack B0006 have?",
    "Which ASIL B or higher requirements that need simulation tests have no test case?": "Which important requirements (ASIL B and above) are missing a test case?",
    "Which anomalies were observed on the current sensor?": "List anomalies that showed up on the current sensor.",
}


def gold(kind: str, rows: list[dict]):  # noqa: ANN201
    """Reduce query rows to the gold answer."""
    if kind == "ids":
        return sorted({str(v) for r in rows for v in r.values()})
    return rows[0]["value"] if rows else None


def main() -> None:
    """Write eval/questions.yaml."""
    out = []
    by_q: dict[str, str] = {}
    for n, (cat, hops, kind, question, cypher) in enumerate(SPECS, 1):
        rows = run_query(cypher)
        qid = f"Q{n:02d}"
        by_q[question] = qid
        out.append({"id": qid, "category": cat, "hops": hops, "kind": kind, "question": question,
                    "gold_cypher": cypher, "gold_answer": gold(kind, rows), "paraphrase_of": None})
    base = {q["id"]: q for q in out}
    for k, (orig, para) in enumerate(PARAPHRASES.items(), 1):
        o = base[by_q[orig]]
        out.append({**o, "id": f"P{k:02d}", "question": para, "paraphrase_of": o["id"]})
    (EVAL_DIR / "questions.yaml").write_text(yaml.safe_dump(out, sort_keys=False, width=200))
    print(len(out), "questions")


if __name__ == "__main__":
    main()
