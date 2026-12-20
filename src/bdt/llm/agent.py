"""LangGraph agent: plan a tool call, run it, repeat, then write the final answer."""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from bdt.llm import tools
from bdt.llm.provider import LLM
from bdt.llm.tools import Trace
from bdt.llm.vector_rag import VectorRAG

MAX_STEPS = 3

PLAN_SYSTEM = (
    "[role:plan] You decide the next step for answering a question about a BMS safety "
    "knowledge graph. Tools:\n"
    "- query_graph: input is a natural language question. Use for counts, lists, coverage, "
    "traceability and FMEA questions.\n"
    "- lookup_anomaly: input is JSON {\"id\": \"ANM-001\"} or {\"pack\": \"B0006\", \"kind\": "
    "\"temperature|voltage|current\"}. Use for anomalies detected in battery data and what they "
    "mean for failure modes, safety goals, requirements and tests.\n"
    "- search_docs: input is a search string. Use for rationale and explanation questions.\n"
    "Reply with one JSON object: {\"tool\": name, \"input\": ...} or {\"final\": true} when the "
    "observations are enough."
)
ANSWER_SYSTEM = (
    "[role:answer] Answer the question using only the observations. Be concise, list ids "
    "(REQ-..., FM-..., SG-..., test ids) explicitly, and say so if the data is insufficient."
)


class State(TypedDict):
    """Graph state."""

    question: str
    observations: list[str]
    steps: int
    done: bool
    answer: str


@dataclass
class AgentResult:
    """Final answer plus trace and cost."""

    text: str
    trace: Trace
    latency_s: float
    input_tokens: int = 0
    output_tokens: int = 0
    errors: list[str] = field(default_factory=list)


def parse_plan(text: str) -> dict[str, Any]:
    """Extract the JSON object from a planner reply. Anything unparsable means final."""
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else {"final": True}
    except json.JSONDecodeError:
        return {"final": True}


class Agent:
    """Tool-using agent over the graph, the anomaly data and the docs."""

    def __init__(self, llm: LLM, rag: VectorRAG | None = None) -> None:
        self.llm = llm
        self.rag = rag or VectorRAG(llm)
        self._tok = [0, 0]
        self._graph = self._build()

    def _complete(self, system: str, prompt: str, max_tokens: int = 700) -> str:
        r = self.llm.complete(system, prompt, max_tokens)
        self._tok[0] += r.input_tokens
        self._tok[1] += r.output_tokens
        return r.text

    def _build(self):  # noqa: ANN202
        g = StateGraph(State)
        g.add_node("plan", self._plan)
        g.add_node("act", self._act)
        g.add_node("answer", self._answer)
        g.set_entry_point("plan")
        g.add_conditional_edges("plan", lambda s: "answer" if s["done"] else "act")
        g.add_edge("act", "plan")
        g.add_edge("answer", END)
        return g.compile()

    def _plan(self, s: State) -> dict[str, Any]:
        obs = "\n".join(s["observations"]) or "(none yet)"
        text = self._complete(PLAN_SYSTEM, f"Question: {s['question']}\n\nObservations:\n{obs}", 200)
        plan = parse_plan(text)
        self._next = plan
        done = bool(plan.get("final")) or "tool" not in plan or s["steps"] >= MAX_STEPS
        return {"done": done}

    def _act(self, s: State) -> dict[str, Any]:
        plan, trace = self._next, self._trace
        name, arg = plan["tool"], plan.get("input")
        try:
            if name == "query_graph":
                out = tools.query_graph(str(arg), self.llm, trace)
            elif name == "lookup_anomaly":
                out = tools.lookup_anomaly(arg if isinstance(arg, dict) else json.loads(arg), trace)
            elif name == "search_docs":
                out = tools.search_docs(str(arg), self.rag)
            else:
                out = f"Unknown tool {name}"
        except Exception as exc:  # noqa: BLE001
            out = f"Tool error: {exc}"
        trace.tools.append({"tool": name, "input": arg, "output": out[:8000]})
        trace.add_ids(out)
        return {"observations": s["observations"] + [f"[{name}] {out}"], "steps": s["steps"] + 1}

    def _answer(self, s: State) -> dict[str, Any]:
        obs = "\n".join(s["observations"]) or "(none)"
        text = self._complete(ANSWER_SYSTEM, f"Question: {s['question']}\n\nObservations:\n{obs}")
        return {"answer": text}

    def ask(self, question: str) -> AgentResult:
        """Answer a question. The trace lists tools, Cypher and node ids."""
        self._trace = Trace()
        self._tok = [0, 0]
        t0 = time.time()
        final = self._graph.invoke(
            {"question": question, "observations": [], "steps": 0, "done": False, "answer": ""}
        )
        self._trace.add_ids(final["answer"])
        return AgentResult(final["answer"], self._trace, time.time() - t0, *self._tok)
