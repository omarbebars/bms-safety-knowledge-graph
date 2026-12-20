"""Tools the agent can call. Each returns text for the LLM and records Cypher in the trace."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from bdt.graph.db import run_query
from bdt.graph.queries import BY_NAME
from bdt.llm import text2cypher
from bdt.llm.provider import LLM
from bdt.llm.vector_rag import VectorRAG

ID_RE = re.compile(r"\b(?:SG|HZ|REQ|CMP|FM|DM|SEN|ANM|MA|CA|EF)-[\w-]+\b|\bB\d{4}\b")


@dataclass
class Trace:
    """What the agent did: tools called, Cypher run, ids that appeared in tool results."""

    tools: list[dict[str, Any]] = field(default_factory=list)
    cypher: list[str] = field(default_factory=list)
    node_ids: list[str] = field(default_factory=list)

    def add_ids(self, text: str) -> None:
        """Record graph ids found in text."""
        for i in ID_RE.findall(text):
            if i not in self.node_ids:
                self.node_ids.append(i)


def query_graph(question: str, llm: LLM, trace: Trace) -> str:
    """Text-to-Cypher over the knowledge graph."""
    res = text2cypher.answer_question(question, llm)
    trace.cypher.append(res.cypher)
    if not res.ok:
        return f"Query failed: {res.error}"
    return "Cypher: " + res.cypher + "\nRows: " + json.dumps(res.rows, default=str)


def _anomaly_detail(anomaly_id: str, trace: Trace) -> dict[str, Any]:
    q = BY_NAME["anomaly_closed_loop"]
    trace.cypher.append(q.cypher.replace("$id", f"'{anomaly_id}'"))
    rows = run_query(q.cypher, id=anomaly_id)
    info = run_query(
        "MATCH (a:Anomaly {id:$id})-[:IN_PACK]->(p:BatteryPack) "
        "RETURN a.id AS id, p.id AS pack, a.cycle AS cycle, a.score AS score, "
        "a.injected AS injected", id=anomaly_id)
    fms: dict[str, float] = {}
    sgs: set[str] = set()
    reqs: dict[str, str] = {}
    for r in rows:
        fms[r["failure_mode"]] = r["confidence"]
        sgs.add(r["safety_goal"])
        st = r["status"] or ("no test" if r["verification"] == "sim_test" else r["verification"])
        prev = reqs.get(r["requirement"])
        order = ["failed", "no test", "passed", "analysis", "hw_test"]
        reqs[r["requirement"]] = min((x for x in (st, prev) if x), key=order.index)
    return {"anomaly": info[0] if info else {"id": anomaly_id}, "failure_modes": fms,
            "safety_goals": sorted(sgs), "requirement_test_status": reqs}


def lookup_anomaly(spec: dict[str, Any], trace: Trace) -> str:
    """Find anomalies by id or by pack and quantity, then trace them to safety goals and tests."""
    if "id" in spec:
        ids = [spec["id"]]
    else:
        q = ("MATCH (a:Anomaly)-[:IN_PACK]->(:BatteryPack {id:$pack}), "
             "(a)-[:OBSERVED_ON]->(:Sensor {quantity:$kind}) RETURN a.id AS id "
             "ORDER BY a.score DESC LIMIT 3")
        trace.cypher.append(q)
        ids = [r["id"] for r in run_query(q, pack=spec.get("pack"), kind=spec.get("kind", "temperature"))]
    if not ids:
        return "No matching anomaly found."
    return json.dumps([_anomaly_detail(i, trace) for i in ids], default=str)


def search_docs(query: str, rag: VectorRAG) -> str:
    """Vector search over the rendered requirement and FMEA documents."""
    return "\n\n".join(f"[{c.source}] {c.text}" for c, _ in rag.search(query, 3))
