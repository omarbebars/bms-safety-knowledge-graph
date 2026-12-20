"""Run vector_rag, text2cypher and agent on eval/questions.yaml and write a results folder."""

from __future__ import annotations

import argparse
import json
import logging
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import yaml  # noqa: E402

from bdt.config import EVAL_DIR, get_settings  # noqa: E402
from bdt.graph.db import run_query  # noqa: E402
from bdt.llm import text2cypher  # noqa: E402
from bdt.llm.agent import Agent  # noqa: E402
from bdt.llm.provider import get_llm  # noqa: E402
from bdt.llm.vector_rag import VectorRAG  # noqa: E402
from eval.metrics import consistency, flatten, rows_text, score  # noqa: E402

log = logging.getLogger(__name__)
SYSTEMS = ["vector_rag", "text2cypher", "agent"]


def graph_size() -> dict[str, int]:
    """Node and relationship counts."""
    n = run_query("MATCH (n) RETURN count(n) AS c")[0]["c"]
    r = run_query("MATCH ()-[r]->() RETURN count(r) AS c")[0]["c"]
    return {"nodes": n, "relationships": r}


def run_system(name: str, q: dict, llm, rag: VectorRAG, agent: Agent) -> dict:  # noqa: ANN001
    """Run one question on one system. Never raises."""
    t0 = time.time()
    rec: dict = {"system": name, "id": q["id"], "error": ""}
    try:
        if name == "vector_rag":
            a = rag.answer(q["question"])
            rec.update(text=a["text"], input_tokens=a["input_tokens"], output_tokens=a["output_tokens"])
        elif name == "text2cypher":
            r = text2cypher.answer_question(q["question"], llm)
            gold_rows = run_query(q["gold_cypher"])
            rec.update(text=rows_text(r.rows) if r.ok else "", cypher=r.cypher, cypher_ok=r.ok,
                       result_match=bool(r.ok and flatten(r.rows) == flatten(gold_rows)),
                       input_tokens=r.input_tokens, output_tokens=r.output_tokens, error=r.error)
        else:
            r = agent.ask(q["question"])
            rec.update(text=r.text, trace={"tools": [t["tool"] for t in r.trace.tools],
                                           "cypher": r.trace.cypher, "node_ids": r.trace.node_ids},
                       input_tokens=r.input_tokens, output_tokens=r.output_tokens)
    except Exception as exc:  # noqa: BLE001
        rec.update(text="", error=str(exc)[:300])
    rec["latency_s"] = time.time() - t0
    rec["score"] = score(q["kind"], q["gold_answer"], rec.get("text", ""))
    return rec


def mean(xs: list[float]) -> float:
    """Mean of a list, 0 if empty."""
    return sum(xs) / len(xs) if xs else 0.0


def aggregate(questions: list[dict], results: list[dict]) -> dict:
    """Tables by system, category and hops, plus cost, Cypher accuracy and consistency."""
    qmap = {q["id"]: q for q in questions}
    core = [r for r in results if qmap[r["id"]]["paraphrase_of"] is None]
    agg: dict = {"overall": {}, "by_category": {}, "by_hops": {}, "consistency": {}, "cypher": {}}
    for s in SYSTEMS:
        rs = [r for r in core if r["system"] == s]
        agg["overall"][s] = {
            "f1": mean([r["score"]["f1"] for r in rs]),
            "latency_s": mean([r["latency_s"] for r in rs]),
            "input_tokens": sum(r.get("input_tokens", 0) for r in rs),
            "output_tokens": sum(r.get("output_tokens", 0) for r in rs),
            "errors": sum(1 for r in rs if r["error"]),
        }
        for key, store in (("category", "by_category"), ("hops", "by_hops")):
            groups: dict = defaultdict(list)
            for r in rs:
                groups[qmap[r["id"]][key]].append(r["score"]["f1"])
            agg[store][s] = {str(k): mean(v) for k, v in sorted(groups.items())}
        by_id = {r["id"]: r for r in results if r["system"] == s}
        diffs = [consistency(by_id[q["id"]]["score"]["f1"], by_id[q["paraphrase_of"]]["score"]["f1"])
                 for q in questions if q["paraphrase_of"] and q["id"] in by_id
                 and q["paraphrase_of"] in by_id]
        agg["consistency"][s] = mean(diffs)
    t2c = [r for r in core if r["system"] == "text2cypher"]
    agg["cypher"] = {"valid_rate": mean([float(r.get("cypher_ok", False)) for r in t2c]),
                     "result_match_rate": mean([float(r.get("result_match", False)) for r in t2c])}
    return agg


def table(d: dict, cols: list[str]) -> str:
    """Markdown table with systems as rows."""
    lines = ["| system | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for s in SYSTEMS:
        lines.append(f"| {s} | " + " | ".join(f"{d[s].get(c, 0):.2f}" for c in cols) + " |")
    return "\n".join(lines)


def write_charts(agg: dict, out: Path) -> None:
    """Grouped bar charts of mean F1 by category and by hop count."""
    for key, name, label in (("by_category", "acc_by_category.png", "category"),
                             ("by_hops", "acc_by_hops.png", "hops")):
        keys = sorted({k for s in SYSTEMS for k in agg[key][s]})
        fig, ax = plt.subplots(figsize=(8, 3.8))
        w = 0.27
        for i, s in enumerate(SYSTEMS):
            ax.bar([j + i * w for j in range(len(keys))], [agg[key][s].get(k, 0) for k in keys],
                   w, label=s)
        ax.set_xticks([j + w for j in range(len(keys))], keys)
        ax.set_ylim(0, 1.05)
        ax.set_ylabel("mean F1")
        ax.set_xlabel(label)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(out / name, dpi=120)
        plt.close(fig)


def write_summary(agg: dict, out: Path, provider: str, size: dict, n_q: int) -> None:
    """summary.md with the tables and an honest per-category view."""
    fake = provider == "fake"
    cats = sorted(agg["by_category"]["agent"])
    hops = sorted(agg["by_hops"]["agent"])
    lines = [f"# Evaluation summary ({datetime.now():%Y-%m-%d %H:%M})", ""]
    if fake:
        lines += ["**The numbers below are NOT meaningful.** The provider was `fake`: its "
                  "text-to-Cypher copies the closest reference query and its answers echo the "
                  "tool output. The run only checks that the pipeline works end to end.", ""]
    lines += [f"Provider: {provider}. Questions: {n_q} (including paraphrases). Graph: "
              f"{size['nodes']} nodes, {size['relationships']} relationships.", "",
              "## Overall", "", table(agg["overall"], ["f1", "latency_s", "input_tokens", "output_tokens", "errors"]),
              "", "## Mean F1 by category", "", table(agg["by_category"], cats), "",
              "## Mean F1 by hop count", "", table(agg["by_hops"], hops), "",
              "## Paraphrase consistency (1 is best)", "",
              "\n".join(f"- {s}: {agg['consistency'][s]:.2f}" for s in SYSTEMS), "",
              "## Text-to-Cypher execution", "",
              f"- valid Cypher: {agg['cypher']['valid_rate']:.2f}",
              f"- result equals gold result: {agg['cypher']['result_match_rate']:.2f}", "",
              "## Notes", "",
              "- Scoring: ids use set F1 over ids found in the answer, values use containment, "
              "rationale text uses token recall. No LLM judge was used.",
              "- Rationale questions are answerable from the graph too, because the rationale "
              "is stored as a node property. Vector RAG is expected to be competitive there.",
              "- Categories where a system loses are listed in the category table above, not hidden "
              "in the overall mean.", ""]
    (out / "summary.md").write_text("\n".join(lines))


def main() -> None:
    """CLI entry point: make eval."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--systems", default=",".join(SYSTEMS))
    args = ap.parse_args()
    logging.basicConfig(level=logging.WARNING)
    questions = yaml.safe_load((EVAL_DIR / "questions.yaml").read_text())
    if args.limit:
        questions = questions[: args.limit]
    llm = get_llm()
    rag = VectorRAG(llm)
    agent = Agent(llm, rag)
    results = [run_system(s, q, llm, rag, agent) for q in questions for s in args.systems.split(",")]
    agg = aggregate(questions, results)
    out = EVAL_DIR / "results" / datetime.now().strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True)
    size = graph_size()
    (out / "raw.json").write_text(json.dumps(
        {"provider": get_settings().llm_provider, "graph": size, "aggregate": agg, "results": results},
        indent=2, default=str))
    write_summary(agg, out, get_settings().llm_provider, size, len(questions))
    write_charts(agg, out)
    print(out)


if __name__ == "__main__":
    main()
