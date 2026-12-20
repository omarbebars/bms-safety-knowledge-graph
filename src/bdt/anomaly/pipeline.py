"""Anomaly pipeline: load -> features -> inject -> detect -> match -> evaluate -> ingest."""

from __future__ import annotations

import json
import logging
import sys

import pandas as pd

from bdt.anomaly.detect import detect
from bdt.anomaly.features import FEATURES, feature_table, zscores
from bdt.anomaly.inject_faults import FAULT_TO_FM, inject
from bdt.anomaly.load_data import load_cycles
from bdt.anomaly.match import rule_match
from bdt.config import EVAL_DIR, PROCESSED_DIR

log = logging.getLogger(__name__)
TEST_SEED = 2024
CANDIDATES = sorted(set(FAULT_TO_FM.values()))


def build_anomalies(seed: int = 7) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Run everything up to matching. Returns (anomaly table, injected labels, data source)."""
    cycles, source = load_cycles()
    mod, truth = inject(cycles, seed=seed)
    z = zscores(feature_table(mod))
    det = detect(z)
    flagged = det[det["flag"]].copy()
    truth_key = {(r.pack, r.cycle): r for r in truth.itertuples()}
    rows = []
    for r in flagged.itertuples():
        zdict = {f: float(getattr(r, f)) for f in FEATURES}
        matches = rule_match(zdict, 3)
        t = truth_key.get((r.pack, r.cycle))
        dominant = max(FEATURES, key=lambda f: abs(zdict[f]))
        rows.append(
            {
                "pack": r.pack,
                "cycle": int(r.cycle),
                "score": float(r.score),
                "injected": t is not None,
                "injected_label": t.fault if t is not None else "",
                "truth_fm": t.failure_mode if t is not None else "",
                "dominant_feature": dominant,
                "matches": matches,
                "z": zdict,
                "started": next(
                    c.started for c in mod if c.pack == r.pack and c.index == r.cycle
                ),
            }
        )
    a = pd.DataFrame(rows).sort_values(["pack", "cycle"]).reset_index(drop=True)
    a.insert(0, "id", [f"ANM-{i + 1:03d}" for i in range(len(a))])
    return a, truth, source


def evaluate(a: pd.DataFrame, truth: pd.DataFrame, source: str) -> dict:
    """Detection recall and rule matching precision against the injected labels."""
    inj = a[a["injected"]]
    top1 = [m[0][0] if m else "" for m in inj["matches"]]
    p1 = sum(t == p for t, p in zip(inj["truth_fm"], top1, strict=True))
    p3 = sum(t in [x[0] for x in m] for t, m in zip(inj["truth_fm"], inj["matches"], strict=True))
    n = max(len(inj), 1)
    conf = pd.crosstab(
        pd.Series(inj["truth_fm"].tolist(), name="truth"),
        pd.Series(top1, name="predicted_top1"),
    )
    per_type = {}
    for fault, g in inj.groupby("injected_label"):
        hit = sum(t == (m[0][0] if m else "") for t, m in zip(g["truth_fm"], g["matches"], strict=True))
        per_type[fault] = {"n": len(g), "top1_correct": hit}
    return {
        "data_source": source,
        "n_cycles_injected": len(truth),
        "n_flagged": len(a),
        "n_flagged_injected": len(inj),
        "n_flagged_natural": int((~a["injected"]).sum()),
        "detection_recall": len(inj) / max(len(truth), 1),
        "detection_precision_vs_injected": len(inj) / max(len(a), 1),
        "rule_precision_at_1": p1 / n,
        "rule_precision_at_3": p3 / n,
        "llm_precision_at_1": None,
        "llm_precision_at_3": None,
        "llm_note": "not run: LLM_PROVIDER is fake",
        "confusion_matrix_top1": json.loads(conf.to_json(orient="index")),
        "per_fault_type": per_type,
        "note": "Faults are injected into real cycles by a script. Matching is evaluated on those.",
    }


def llm_eval(a: pd.DataFrame, result: dict) -> None:
    """Fill the llm_* metrics with an LLM ranking, only if a real provider is configured."""
    from bdt.anomaly.match import llm_match
    from bdt.config import get_settings
    from bdt.llm.provider import get_llm

    if get_settings().llm_provider == "fake":
        return
    llm = get_llm()
    names = {"FM-02": "Cell voltage offset drift", "FM-04": "Temperature sensor reads too low",
             "FM-06": "Current sensor offset", "FM-11": "Coolant pump failure",
             "FM-16": "Internal cell short (latent)", "FM-17": "Accelerated cell degradation"}
    inj = a[a["injected"]]
    ranks = [llm_match(z, names, lambda p: llm.complete("[role:rank] Rank failure modes.", p, 100).text)
             for z in inj["z"]]
    n = max(len(inj), 1)
    result["llm_precision_at_1"] = sum(
        t == (r[0][0] if r else "") for t, r in zip(inj["truth_fm"], ranks, strict=True)) / n
    result["llm_precision_at_3"] = sum(
        t in [x[0] for x in r] for t, r in zip(inj["truth_fm"], ranks, strict=True)) / n
    result["llm_note"] = f"provider {llm.name}"


def main() -> None:
    """CLI entry point: make anomalies."""
    logging.basicConfig(level=logging.INFO)
    a, truth, source = build_anomalies()
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    (EVAL_DIR / "results").mkdir(parents=True, exist_ok=True)
    truth.to_csv(PROCESSED_DIR / "injected_labels.csv", index=False)
    a.drop(columns=["matches", "z"]).to_csv(PROCESSED_DIR / "anomalies.csv", index=False)
    result = evaluate(a, truth, source)
    # Held-out run: different seed, detector and rules frozen, never ingested or tuned on.
    a_t, truth_t, _ = build_anomalies(seed=TEST_SEED)
    result["dev_note"] = "Top-level keys are the dev run (seed 7), used to choose the detector variant."
    result["test"] = evaluate(a_t, truth_t, source)
    result["test"]["note"] = f"Held-out run, seed {TEST_SEED}. Not used for tuning."
    llm_eval(a, result)
    (EVAL_DIR / "results" / "anomaly_matching.json").write_text(json.dumps(result, indent=2))
    log.info("flagged %d, recall %.2f, p@1 %.2f, p@3 %.2f", len(a),
             result["detection_recall"], result["rule_precision_at_1"], result["rule_precision_at_3"])
    if "--no-ingest" not in sys.argv:
        from bdt.graph.db import neo4j_available
        from bdt.graph.ingest_anomalies import ingest_anomalies

        if neo4j_available():
            ingest_anomalies(a)
        else:
            log.warning("Neo4j not reachable, skipped graph ingestion")


if __name__ == "__main__":
    main()
