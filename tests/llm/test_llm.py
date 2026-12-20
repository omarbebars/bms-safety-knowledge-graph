import json

import pytest

from bdt.llm.agent import Agent, parse_plan
from bdt.llm.provider import FakeLLM, get_llm
from bdt.llm.text2cypher import answer_question, extract_cypher, is_read_only, system_prompt
from bdt.llm.vector_rag import HashEmbedder, VectorRAG


def test_read_only_guard() -> None:
    assert is_read_only("MATCH (n:Requirement) RETURN n.id")
    for bad in ["CREATE (n)", "MATCH (n) DETACH DELETE n", "MATCH (n) SET n.a=1",
                "MERGE (n:X)", "MATCH (n) REMOVE n.a", "DROP INDEX x", "CALL db.labels()"]:
        assert not is_read_only(bad)
    assert is_read_only("MATCH (n {title:'delete set drop'}) RETURN n")


def test_extract_cypher_and_prompt() -> None:
    assert extract_cypher("text\n```cypher\nRETURN 1;\n```") == "RETURN 1"
    p = system_prompt()
    assert "FailureMode" in p and "VIOLATES" in p and "Examples" in p


def test_provider_default_is_fake() -> None:
    assert get_llm("fake").name == "fake"


def test_parse_plan() -> None:
    assert parse_plan('sure {"tool": "query_graph", "input": "x"}')["tool"] == "query_graph"
    assert parse_plan("no json here") == {"final": True}


def test_vector_rag_retrieves_overvoltage_rationale() -> None:
    rag = VectorRAG(FakeLLM(), embedder=HashEmbedder())
    hits = rag.search("why is the overvoltage threshold 4.25 V debounce 3 samples", 3)
    assert any("REQ-004" in c.heading for c, _ in hits)


@pytest.mark.graph
def test_text2cypher_with_fake_runs_read_only() -> None:
    r = answer_question("Which failure modes have no detection measure?", FakeLLM())
    assert r.ok and sorted(x["id"] for x in r.rows) == ["FM-10", "FM-16"]


@pytest.mark.graph
def test_text2cypher_retries_once_on_bad_cypher() -> None:
    llm = FakeLLM(scripted=["```cypher\nMATCH (n:Nope RETURN n\n```",
                            "```cypher\nMATCH (g:SafetyGoal) RETURN g.id AS id ORDER BY id\n```"])
    r = answer_question("list safety goals", llm)
    assert r.ok and r.attempts == 2 and len(r.rows) == 4


@pytest.mark.graph
def test_text2cypher_rejects_writes() -> None:
    llm = FakeLLM(scripted=["```cypher\nMATCH (n) DETACH DELETE n\n```"] * 2)
    r = answer_question("delete everything", llm)
    assert not r.ok and "write keyword" in r.error


@pytest.mark.graph
def test_agent_trace_with_fake_llm() -> None:
    agent = Agent(FakeLLM(), rag=VectorRAG(FakeLLM(), embedder=HashEmbedder()))
    res = agent.ask("Which failure modes have no detection measure?")
    assert [t["tool"] for t in res.trace.tools] == ["query_graph"]
    assert res.trace.cypher and "FM-10" in res.trace.node_ids and "FM-16" in res.text


@pytest.mark.graph
def test_agent_anomaly_question_closed_loop() -> None:
    from bdt.graph.db import run_query

    if not run_query("MATCH (a:Anomaly) RETURN count(a) AS c")[0]["c"]:
        pytest.skip("anomalies not ingested")
    agent = Agent(FakeLLM(), rag=VectorRAG(FakeLLM(), embedder=HashEmbedder()))
    res = agent.ask("Pack B0006 shows a temperature excursion during discharge. Which failure "
                    "modes does that match and which safety goals could be violated?")
    assert res.trace.tools[0]["tool"] == "lookup_anomaly"
    data = json.loads(res.trace.tools[0]["output"])
    assert data and data[0]["safety_goals"]
    assert any(i.startswith("FM-") for i in res.trace.node_ids)
