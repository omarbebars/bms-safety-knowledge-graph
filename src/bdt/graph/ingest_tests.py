"""Ingest pytest results (JUnit XML) and the req marker map into Neo4j."""

from __future__ import annotations

import json
import logging
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from bdt.config import PROCESSED_DIR, ROOT
from bdt.graph.db import get_driver

log = logging.getLogger(__name__)


def git_commit() -> str:
    """Current HEAD commit hash, or 'unknown' outside a git repo."""
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


def parse_junit(path: Path) -> list[dict]:
    """Return one dict per test case: nodeid, name, status, duration_s, timestamp."""
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root)
    out: list[dict] = []
    for suite in suites:
        ts = suite.get("timestamp", "")
        for case in suite.iter("testcase"):
            cls = case.get("classname", "")
            name = case.get("name", "")
            nodeid = cls.replace(".", "/") + ".py::" + name
            if case.find("failure") is not None or case.find("error") is not None:
                status = "failed"
            elif case.find("skipped") is not None:
                status = "skipped"
            else:
                status = "passed"
            out.append(
                {
                    "nodeid": nodeid,
                    "name": name,
                    "status": status,
                    "duration_s": float(case.get("time", 0)),
                    "timestamp": ts,
                }
            )
    return out


def ingest_tests(junit: Path, req_map: Path, commit: str, *, full_suite: bool = False) -> int:
    """Write TestCase, TestRun and edges. Returns the number of test cases."""
    cases = parse_junit(junit)
    reqs = json.loads(req_map.read_text())
    ids = {case["nodeid"] for case in cases}
    if not ids or not ids <= reqs.keys() or (full_suite and ids != reqs.keys()):
        raise ValueError("JUnit and requirement map do not match. Run the BMS suite again.")
    rows = []
    for c in cases:
        c["run_id"] = f"{commit[:8]}:{c['timestamp']}:{c['nodeid']}"
        c["reqs"] = reqs[c["nodeid"]]
        c["commit"] = commit
        rows.append(c)
    with get_driver() as drv, drv.session() as session, session.begin_transaction() as s:
        # Replace current links atomically, retaining historical test cases and runs.
        s.run(
            "MATCH (t:TestCase) WHERE t.id IN $ids OR ($full AND t.id STARTS WITH 'tests/bms/') "
            "OPTIONAL MATCH (:Requirement)-[v:VERIFIED_BY]->(t) "
            "DELETE v WITH DISTINCT t OPTIONAL MATCH (t)-[m:TESTS]->(:CodeModule) DELETE m",
            ids=list(ids),
            full=full_suite,
        ).consume()
        s.run(
            "UNWIND $rows AS r MERGE (t:TestCase {id:r.nodeid}) SET t.name=r.name "
            "MERGE (x:TestRun {id:r.run_id}) SET x.status=r.status, x.commit=r.commit, "
            "x.timestamp=r.timestamp, x.duration_s=r.duration_s MERGE (t)-[:HAS_RUN]->(x)",
            rows=rows,
        ).consume()
        s.run(
            "UNWIND $rows AS r UNWIND r.reqs AS q MATCH (t:TestCase {id:r.nodeid}), "
            "(x:Requirement {id:q}) MERGE (x)-[:VERIFIED_BY]->(t)",
            rows=rows,
        ).consume()
        s.run(
            "UNWIND $rows AS row MATCH (q:Requirement)-[:VERIFIED_BY]->(t:TestCase {id:row.nodeid}), "
            "(q)-[:IMPLEMENTED_IN]->(m:CodeModule) MERGE (t)-[:TESTS]->(m)",
            rows=rows,
        ).consume()
        s.run(
            "UNWIND $rows AS row MATCH (t:TestCase {id:row.nodeid})-[:HAS_RUN]->(r:TestRun) "
            "WITH t, r ORDER BY r.timestamp DESC "
            "WITH t, collect(r) AS rs FOREACH (x IN rs | SET x.latest=false) "
            "FOREACH (x IN rs[0..1] | SET x.latest=true)",
            rows=rows,
        ).consume()
        s.commit()
    return len(rows)


def main() -> None:
    """CLI entry point: make ingest-tests."""
    logging.basicConfig(level=logging.INFO)
    n = ingest_tests(
        PROCESSED_DIR / "junit.xml",
        PROCESSED_DIR / "test_req_map.json",
        git_commit(),
        full_suite=True,
    )
    log.info("ingested %d test cases", n)


if __name__ == "__main__":
    main()
