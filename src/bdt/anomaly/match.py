"""Match an anomaly to candidate failure modes.

The rule signature table below was written BEFORE the fault injection parameters were set
(see git history), so the injection is not tuned to the rules.

Input is a dict of robust z-scores of the cycle features relative to the pack's own recent
trend. Feature keys:
  cap   capacity estimated by integrating the measured current
  tmax  maximum temperature
  rise  temperature rise rate (K per 1000 s)
  vmid  mean voltage at fixed time points
  dur   discharge duration
  imean mean absolute current
"""

from __future__ import annotations

import logging
from collections.abc import Callable

log = logging.getLogger(__name__)

# Condition kinds: hi = |z| large, lo = |z| small, pos = z large positive, neg = z large negative.
# Each entry is (feature, kind, weight). Weight >= 2 marks a primary condition.
SIGNATURES: dict[str, list[tuple[str, str, float]]] = {
    "FM-02": [("vmid", "hi", 3), ("cap", "lo", 1), ("dur", "lo", 1), ("tmax", "lo", 1),
              ("imean", "lo", 1)],
    "FM-04": [("tmax", "neg", 3), ("vmid", "lo", 1), ("cap", "lo", 1), ("rise", "lo", 1),
              ("imean", "lo", 1)],
    "FM-11": [("tmax", "pos", 3), ("rise", "pos", 1), ("vmid", "lo", 1), ("cap", "lo", 1),
              ("imean", "lo", 1)],
    "FM-16": [("tmax", "pos", 2), ("rise", "pos", 2), ("vmid", "neg", 2), ("cap", "neg", 1)],
    "FM-06": [("imean", "hi", 3), ("cap", "hi", 2), ("vmid", "lo", 1), ("tmax", "lo", 1),
              ("dur", "lo", 1)],
    "FM-17": [("cap", "neg", 3), ("dur", "neg", 2), ("imean", "lo", 1), ("tmax", "lo", 0.5)],
}


def _clip(x: float) -> float:
    return max(0.0, min(1.0, x))


def _member(kind: str, z: float) -> float:
    if kind == "hi":
        return _clip(abs(z) / 4.0)
    if kind == "lo":
        return _clip(1.0 - abs(z) / 3.0)
    if kind == "pos":
        return _clip(z / 4.0)
    if kind == "neg":
        return _clip(-z / 4.0)
    raise ValueError(kind)


def rule_scores(z: dict[str, float]) -> list[tuple[str, float]]:
    """Return (failure mode id, confidence in 0..1) sorted by confidence, best first."""
    out: list[tuple[str, float]] = []
    for fm, conds in SIGNATURES.items():
        total = sum(w for _, _, w in conds)
        mean = sum(w * _member(k, z.get(f, 0.0)) for f, k, w in conds) / total
        primary = [_member(k, z.get(f, 0.0)) for f, k, w in conds if w >= 2]
        gate = min(primary) ** 0.5 if primary else 1.0
        out.append((fm, round(mean * gate, 4)))
    return sorted(out, key=lambda t: (-t[1], t[0]))


def rule_match(z: dict[str, float], top_k: int = 3) -> list[tuple[str, float]]:
    """Top-k rule matches with a positive score."""
    return [(fm, s) for fm, s in rule_scores(z)[:top_k] if s > 0]


def llm_match(
    z: dict[str, float],
    candidates: dict[str, str],
    complete: Callable[[str], str],
    top_k: int = 3,
) -> list[tuple[str, float]]:
    """Ask an LLM to rank candidate failure modes. Confidence is 1/rank (a rank score only).

    `candidates` maps failure mode id to its name. Unknown ids in the answer are dropped.
    """
    feats = ", ".join(f"{k}={v:+.1f}" for k, v in z.items())
    cand = "\n".join(f"{i}: {n}" for i, n in candidates.items())
    prompt = (
        "A battery discharge cycle deviates from the pack's recent trend. Feature deviations "
        f"in robust z-scores: {feats}.\nCandidate failure modes:\n{cand}\n"
        f"Reply with the {top_k} most likely failure mode ids, best first, comma separated."
    )
    ranked: list[tuple[str, float]] = []
    for token in complete(prompt).replace("\n", ",").split(","):
        fm = token.strip().split(" ")[0].strip(".:")
        if fm in candidates and fm not in [r[0] for r in ranked]:
            ranked.append((fm, round(1.0 / (len(ranked) + 1), 3)))
    return ranked[:top_k]
