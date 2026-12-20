"""LLM provider interface with Anthropic, OpenAI, Ollama and Fake implementations."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import dataclass
from typing import Protocol

from bdt.config import get_settings


@dataclass
class LLMResponse:
    """Text plus token usage."""

    text: str
    input_tokens: int = 0
    output_tokens: int = 0


class LLM(Protocol):
    """Minimal interface. Roles are passed as a tag at the start of the system prompt."""

    name: str

    def complete(self, system: str, prompt: str, max_tokens: int = 1024) -> LLMResponse:
        """Return a completion."""
        ...


class AnthropicLLM:
    """Anthropic Messages API."""

    name = "anthropic"

    def __init__(self) -> None:
        import anthropic

        self.client = anthropic.Anthropic()
        self.model = os.getenv("ANTHROPIC_MODEL") or "claude-sonnet-5-5"

    def complete(self, system: str, prompt: str, max_tokens: int = 1024) -> LLMResponse:
        r = self.client.messages.create(
            model=self.model, max_tokens=max_tokens, system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(b.text for b in r.content if getattr(b, "type", "") == "text")
        return LLMResponse(text, r.usage.input_tokens, r.usage.output_tokens)


class OpenAILLM:
    """OpenAI chat completions."""

    name = "openai"

    def __init__(self) -> None:
        import openai

        self.client = openai.OpenAI()
        self.model = os.getenv("OPENAI_MODEL") or "gpt-4o-mini"

    def complete(self, system: str, prompt: str, max_tokens: int = 1024) -> LLMResponse:
        r = self.client.chat.completions.create(
            model=self.model, max_tokens=max_tokens,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        )
        u = r.usage
        return LLMResponse(r.choices[0].message.content or "", u.prompt_tokens, u.completion_tokens)


class OllamaLLM:
    """Local Ollama server."""

    name = "ollama"

    def __init__(self) -> None:
        self.host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.model = os.getenv("OLLAMA_MODEL") or "llama3.1:8b"

    def complete(self, system: str, prompt: str, max_tokens: int = 1024) -> LLMResponse:
        body = json.dumps({
            "model": self.model, "stream": False, "options": {"num_predict": max_tokens},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        }).encode()
        req = urllib.request.Request(f"{self.host}/api/chat", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as resp:  # noqa: S310
            d = json.load(resp)
        return LLMResponse(d["message"]["content"], d.get("prompt_eval_count", 0), d.get("eval_count", 0))


_ID = re.compile(r"\b(?:ANM-\d+|B\d{4})\b")


class FakeLLM:
    """Deterministic stand-in for tests and offline runs. Its numbers are not meaningful.

    Behaviour by role tag at the start of the system prompt:
      [role:cypher]  returns the Cypher of the reference query whose question overlaps most
      [role:plan]    routes with simple keyword rules
      [role:answer]  returns the tool output text
      [role:rank]    returns an empty ranking
    """

    name = "fake"

    def __init__(self, scripted: list[str] | None = None) -> None:
        self.scripted = list(scripted or [])
        self.calls: list[tuple[str, str]] = []

    def complete(self, system: str, prompt: str, max_tokens: int = 1024) -> LLMResponse:
        self.calls.append((system, prompt))
        if self.scripted:
            return LLMResponse(self.scripted.pop(0), len(prompt) // 4, 20)
        role = re.match(r"\[role:(\w+)\]", system)
        kind = role.group(1) if role else ""
        text = {"cypher": self._cypher, "plan": self._plan, "answer": self._answer}.get(
            kind, lambda p: ""
        )(prompt)
        return LLMResponse(text, len(prompt) // 4, len(text) // 4)

    @staticmethod
    def _question(prompt: str) -> str:
        m = re.search(r"Question:\s*(.*?)(?:\n\n|\nObservations:|\Z)", prompt, re.S)
        return (m.group(1) if m else prompt).strip()

    def _cypher(self, prompt: str) -> str:
        from bdt.graph.queries import QUERIES
        from bdt.llm.text2cypher import inline

        q = self._question(prompt).lower()
        words = set(re.findall(r"[a-z0-9\-]+", q))

        def overlap(ref) -> float:  # noqa: ANN001
            r = set(re.findall(r"[a-z0-9\-]+", ref.question.lower()))
            return len(words & r) / max(len(r), 1)

        best = max(QUERIES, key=overlap)
        cypher = inline(best.cypher, best.params)
        # re-bind the single parameter to an id mentioned in the question, if any
        for pid in re.findall(r"\b(?:SG-\d|CMP-[A-Z]+|FM-\d+|REQ-\d+|ANM-\d+)\b", self._question(prompt)):
            for v in best.params.values():
                if isinstance(v, str) and pid.split("-")[0] == v.split("-")[0]:
                    cypher = cypher.replace(f"'{v}'", f"'{pid}'")
        return "```cypher\n" + cypher + "\n```"

    def _plan(self, prompt: str) -> str:
        q = self._question(prompt)
        if "Observations:" in prompt and "(none yet)" not in prompt.split("Observations:")[1][:30]:
            return json.dumps({"final": True})
        ql = q.lower()
        if _ID.search(q) and ("anomal" in ql or "pack" in ql or "excursion" in ql):
            m = re.search(r"ANM-\d+", q)
            if m:
                return json.dumps({"tool": "lookup_anomaly", "input": {"id": m.group(0)}})
            pack = re.search(r"B\d{4}", q).group(0)  # type: ignore[union-attr]
            kind = "temperature" if "temperature" in ql else "voltage" if "voltage" in ql else "current"
            return json.dumps({"tool": "lookup_anomaly", "input": {"pack": pack, "kind": kind}})
        if ql.startswith(("why", "what is the rationale", "explain")):
            return json.dumps({"tool": "search_docs", "input": q})
        return json.dumps({"tool": "query_graph", "input": q})

    def _answer(self, prompt: str) -> str:
        m = re.search(r"Observations:\s*(.*)", prompt, re.S)
        return (m.group(1) if m else "").strip()[:8000]


def get_llm(provider: str | None = None) -> LLM:
    """Build the configured provider. Falls back to the fake LLM."""
    p = (provider or get_settings().llm_provider).lower()
    if p == "anthropic":
        return AnthropicLLM()
    if p == "openai":
        return OpenAILLM()
    if p == "ollama":
        return OllamaLLM()
    return FakeLLM()
