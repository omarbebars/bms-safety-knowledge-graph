"""Schema-aware text-to-Cypher with EXPLAIN validation, one retry, read-only guard."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

from bdt.config import ROOT
from bdt.graph.db import get_driver
from bdt.graph.queries import QUERIES
from bdt.llm.provider import LLM

log = logging.getLogger(__name__)

FORBIDDEN = re.compile(
    r"\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP|LOAD|FOREACH)\b|\bCALL\b", re.I
)
MAX_ROWS = 100
FEWSHOT = [
    "fm_without_detection", "req_without_test", "req_without_passing_test",
    "rpn_ranking", "sg_to_tests", "component_impact", "fm_requirements",
    "detection_for_fm", "requirement_lookup", "anomaly_closed_loop",
]


def inline(cypher: str, params: dict[str, Any]) -> str:
    """Replace $name parameters by string literals so the query is self-contained."""
    for k, v in params.items():
        cypher = cypher.replace(f"${k}", repr(v) if isinstance(v, str) else str(v))
    return cypher


def is_read_only(cypher: str) -> bool:
    """False if the query contains a write keyword outside string literals."""
    stripped = re.sub(r"'[^']*'|\"[^\"]*\"", "''", cypher)
    return not FORBIDDEN.search(stripped)


def extract_cypher(text: str) -> str:
    """Take the content of a code fence if present, else the whole text."""
    m = re.search(r"```(?:cypher)?\s*(.*?)```", text, re.S | re.I)
    return (m.group(1) if m else text).strip().rstrip(";")


def schema_text() -> str:
    """Schema section of docs/schema.md (nodes table and relationship list)."""
    md = (ROOT / "docs" / "schema.md").read_text()
    rels = re.findall(r"^\s+(\w+) -->\|(\w+)\| (\w+)$", md, re.M)
    rel_lines = "\n".join(f"(:{a})-[:{r}]->(:{b})" for a, r, b in rels)
    nodes = md.split("## Nodes")[1].split("## Notes")[0].strip()
    return f"Nodes:\n{nodes}\n\nRelationships:\n{rel_lines}\n"


def system_prompt() -> str:
    """System prompt with schema and few-shot examples."""
    shots = []
    for q in QUERIES:
        if q.name in FEWSHOT:
            shots.append(f"Question: {q.question}\n```cypher\n{inline(q.cypher, q.params)}\n```")
    return (
        "[role:cypher] You translate questions about a BMS safety knowledge graph into one "
        "read-only Neo4j Cypher query. Return only the query in a ```cypher fence. "
        "Never write data. Use only labels, properties and relationships from the schema. "
        "Return ids as `id` when the answer is a list of entities. RPN and AP are stored on "
        "FailureMode. Requirement.asil is 'A','B','C' or 'D'. Latest test results are TestRun "
        "nodes with latest=true.\n\n" + schema_text() + "\nExamples:\n\n" + "\n\n".join(shots)
    )


@dataclass
class Text2CypherResult:
    """Outcome of one question."""

    question: str
    cypher: str = ""
    rows: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""
    attempts: int = 0
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def ok(self) -> bool:
        """True if a query ran without error."""
        return not self.error


def _validate_and_run(cypher: str) -> list[dict[str, Any]]:
    if not is_read_only(cypher):
        raise ValueError("query contains a write keyword")
    with get_driver() as drv, drv.session() as s:
        s.run("EXPLAIN " + cypher).consume()
        return [r.data() for r in s.execute_read(lambda tx: list(tx.run(cypher)))][:MAX_ROWS]


def answer_question(question: str, llm: LLM) -> Text2CypherResult:
    """Generate Cypher, validate with EXPLAIN, retry once with the error, run read-only."""
    res = Text2CypherResult(question)
    system = system_prompt()
    prompt = f"Question: {question}"
    for attempt in (1, 2):
        out = llm.complete(system, prompt, 600)
        res.attempts = attempt
        res.input_tokens += out.input_tokens
        res.output_tokens += out.output_tokens
        res.cypher = extract_cypher(out.text)
        try:
            res.rows = _validate_and_run(res.cypher)
            res.error = ""
            return res
        except Exception as exc:  # noqa: BLE001
            res.error = str(exc)[:500]
            log.info("cypher attempt %d failed: %s", attempt, res.error)
            prompt = (f"Question: {question}\n\nYour previous query failed.\nQuery: {res.cypher}\n"
                      f"Error: {res.error}\nReturn a corrected query.")
    return res
