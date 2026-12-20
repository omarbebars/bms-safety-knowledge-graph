import pytest

from bdt.graph.db import get_driver, run_query
from bdt.graph.ingest_seed import ingest
from bdt.graph.queries import BY_NAME
from bdt.seed import load_seed


def _ids(name: str) -> list[str]:
    q = BY_NAME[name]
    return [r["id"] for r in run_query(q.cypher, **q.params)]


def test_seed_validates() -> None:
    seed = load_seed()
    assert len(seed.safety_goals) == 4
    assert len(seed.components) == 10
    assert all(f.rpn == f.severity * f.occurrence * f.detection for f in seed.failure_modes)
    assert {f.ap for f in seed.failure_modes} <= {"H", "M", "L"}


@pytest.mark.graph
def test_ingest_is_idempotent() -> None:
    def counts() -> tuple:
        n = run_query("MATCH (n) WHERE NOT n:Anomaly AND NOT n:TestCase AND NOT n:TestRun "
                      "AND NOT n:BatteryPack AND NOT n:MaintenanceAction RETURN count(n) AS c")[0]["c"]
        r = run_query("MATCH ()-[r]->() WHERE type(r) IN ['REFINED_INTO','ALLOCATED_TO','VIOLATES',"
                      "'MITIGATES','HAS_FAILURE_MODE','IMPLEMENTED_IN'] RETURN count(r) AS c")[0]["c"]
        return n, r

    seed = load_seed()
    with get_driver() as drv, drv.session() as s:
        ingest(s, seed)
    first = counts()
    with get_driver() as drv, drv.session() as s:
        ingest(s, seed)
    assert counts() == first


@pytest.mark.graph
def test_node_counts() -> None:
    rows = {r["l"]: r["c"] for r in run_query(
        "MATCH (n) UNWIND labels(n) AS l RETURN l, count(*) AS c")}
    assert rows["SafetyGoal"] == 4
    assert rows["Requirement"] == 32
    assert rows["FailureMode"] == 20
    assert rows["DetectionMeasure"] == 14
    assert rows["Hazard"] == 8


@pytest.mark.graph
def test_gap_fm_without_detection() -> None:
    assert _ids("fm_without_detection") == ["FM-10", "FM-16"]


@pytest.mark.graph
def test_gap_requirement_not_implemented() -> None:
    assert _ids("req_not_implemented") == ["REQ-032"]


@pytest.mark.graph
def test_rpn_ranking_is_sorted() -> None:
    rows = run_query(BY_NAME["rpn_ranking"].cypher)
    rpns = [r["rpn"] for r in rows]
    assert rpns == sorted(rpns, reverse=True) and len(rows) == 5


@pytest.mark.graph
def test_impact_and_trace() -> None:
    assert _ids("component_impact") == ["SG-2", "SG-4"]
    assert _ids("fm_for_sg")  # non-empty
    assert "REQ-022" in _ids("fm_requirements")


@pytest.mark.graph
def test_all_reference_queries_run() -> None:
    from bdt.graph.queries import QUERIES

    for q in QUERIES:
        run_query(q.cypher, **q.params)


@pytest.mark.graph
def test_gaps_after_test_ingest() -> None:
    """Needs `make ingest-seed ingest-tests` first. Skips if tests were not ingested."""
    if not run_query("MATCH (t:TestCase) RETURN count(t) AS c")[0]["c"]:
        pytest.skip("tests not ingested")
    assert _ids("req_without_test") == ["REQ-011", "REQ-015", "REQ-023"]
    assert _ids("req_without_passing_test") == ["REQ-011", "REQ-015", "REQ-023"]
    assert _ids("req_incomplete_verification") == [
        "REQ-009", "REQ-011", "REQ-015", "REQ-022", "REQ-023"]
    failing = run_query(BY_NAME["failing_tests"].cypher)
    assert sorted(r["id"] for r in failing) == ["REQ-009", "REQ-022"]
    assert _ids("sg_to_tests")
