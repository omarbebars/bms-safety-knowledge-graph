"""Scoring functions for the evaluation."""

from __future__ import annotations

import json
import re
from typing import Any

ID_RE = re.compile(
    r"tests/bms/[\w/]+\.py::\w+(?:\[[^\]\s]*\])?"
    r"|\b(?:SG|HZ|REQ|CMP|FM|DM|SEN|ANM|MA|CA|EF)-[\d]+(?:-\d+)?\b|\bSEN-[VTI]\b|\bCMP-[A-Z]+\b|\bB\d{4}\b"
)
WORD = re.compile(r"[a-z0-9]+")


def extract_ids(text: str) -> set[str]:
    """Graph ids and test ids mentioned in a text."""
    return set(ID_RE.findall(text))


def prf(gold: set[str], pred: set[str]) -> dict[str, float]:
    """Set precision, recall and F1."""
    if not gold and not pred:
        return {"precision": 1.0, "recall": 1.0, "f1": 1.0}
    tp = len(gold & pred)
    p = tp / len(pred) if pred else 0.0
    r = tp / len(gold) if gold else 0.0
    return {"precision": p, "recall": r, "f1": 2 * p * r / (p + r) if p + r else 0.0}


def score(kind: str, gold: Any, text: str) -> dict[str, float]:
    """Score one answer. ids: set F1. value: contained in answer. text: token recall."""
    if kind == "ids":
        return prf({str(g) for g in gold}, extract_ids(text))
    if kind == "value":
        g = str(gold).lower()
        hit = re.search(rf"(?<![\w.]){re.escape(g)}(?![\w])", text.lower()) is not None
        return {"precision": float(hit), "recall": float(hit), "f1": float(hit)}
    gw = set(WORD.findall(str(gold).lower()))
    aw = set(WORD.findall(text.lower()))
    rec = len(gw & aw) / len(gw) if gw else 0.0
    return {"precision": rec, "recall": rec, "f1": rec}


def flatten(rows: list[dict[str, Any]]) -> set[str]:
    """All scalar values of a result set as strings."""
    out: set[str] = set()
    for r in rows:
        for v in r.values():
            if isinstance(v, list):
                out.update(str(x) for x in v)
            else:
                out.add(str(v))
    return out


def rows_text(rows: list[dict[str, Any]]) -> str:
    """Render rows the way text2cypher answers are shown to the scorer."""
    return json.dumps(rows, default=str)


def consistency(f1_a: float, f1_b: float) -> float:
    """1 minus the score difference between a question and its paraphrase."""
    return 1.0 - abs(f1_a - f1_b)
