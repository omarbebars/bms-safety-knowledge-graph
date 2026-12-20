import yaml
from eval.metrics import consistency, extract_ids, prf, score

from bdt.config import EVAL_DIR


def test_extract_ids_and_prf() -> None:
    t = "FM-10 and FM-16, also tests/bms/test_a.py::test_x[1.0] and CMP-AFE, SEN-T, B0006."
    ids = extract_ids(t)
    assert {"FM-10", "FM-16", "tests/bms/test_a.py::test_x[1.0]", "CMP-AFE", "SEN-T", "B0006"} <= ids
    assert prf({"FM-10", "FM-16"}, {"FM-10"})["f1"] == 2 / 3


def test_score_kinds() -> None:
    assert score("value", 4, "There are 4 safety goals")["f1"] == 1.0
    assert score("value", 4, "There are 14 safety goals")["f1"] == 0.0
    assert score("text", "alpha beta gamma delta", "alpha beta")["f1"] == 0.5
    assert score("ids", ["REQ-001"], "REQ-001")["f1"] == 1.0
    assert consistency(1.0, 0.25) == 0.25


def test_questions_file_shape() -> None:
    qs = yaml.safe_load((EVAL_DIR / "questions.yaml").read_text())
    assert len(qs) >= 75
    cats = {q["category"] for q in qs}
    assert {"coverage", "impact", "fmea", "closed_loop", "lookup", "rationale"} <= cats
    assert sum(1 for q in qs if q["paraphrase_of"]) >= 15
    assert all(q["gold_answer"] not in (None, []) for q in qs)
    assert {q["hops"] for q in qs} <= {0, 1, 2, 3, 4}
