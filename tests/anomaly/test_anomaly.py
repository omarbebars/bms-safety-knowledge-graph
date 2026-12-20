import numpy as np
import pytest

from bdt.anomaly.features import cycle_features, feature_table, zscores
from bdt.anomaly.inject_faults import FAULT_TO_FM, inject
from bdt.anomaly.match import rule_match, rule_scores
from bdt.anomaly.synthetic_data import generate
from bdt.graph.db import run_query


def test_rules_pick_temperature_low() -> None:
    z = {"cap": 0.2, "tmax": -12.0, "rise": 0.5, "vmid": 0.1, "dur": 0.0, "imean": 0.3}
    assert rule_match(z)[0][0] == "FM-04"


def test_rules_pick_voltage_offset_and_current_offset() -> None:
    assert rule_match({"vmid": 20.0})[0][0] == "FM-02"
    assert rule_match({"imean": 30.0, "cap": 25.0})[0][0] == "FM-06"


def test_rule_scores_sorted_and_bounded() -> None:
    s = rule_scores({"tmax": 9.0, "rise": 9.0, "vmid": -5.0, "cap": -3.0})
    assert [x[1] for x in s] == sorted((x[1] for x in s), reverse=True)
    assert all(0 <= x[1] <= 1 for x in s)
    assert s[0][0] == "FM-16"


def test_injection_is_labeled_and_deterministic() -> None:
    cycles = generate(["P1"], n_cycles=120)
    a, t1 = inject(cycles, seed=3)
    _, t2 = inject(cycles, seed=3)
    assert t1.equals(t2)
    assert set(t1["failure_mode"]) == set(FAULT_TO_FM.values())
    assert len(t1) == 12
    gaps = np.diff(sorted(t1["cycle"]))
    assert gaps.min() >= 5


def test_z_scores_flag_injected_temperature_drop() -> None:
    cycles = generate(["P1"], n_cycles=120)
    mod, t = inject(cycles, seed=3)
    z = zscores(feature_table(mod)).set_index("cycle")
    row = t[t["fault"] == "temp_low"].iloc[0]
    assert z.loc[row["cycle"], "tmax"] < -5
    assert cycle_features(cycles[0])["cap"] > 1.5


@pytest.mark.graph
def test_anomalies_in_graph() -> None:
    n = run_query("MATCH (a:Anomaly) RETURN count(a) AS c")[0]["c"]
    if n == 0:
        pytest.skip("anomalies not ingested")
    assert run_query("MATCH (:Anomaly)-[m:MATCHES]->(:FailureMode) RETURN count(m) AS c")[0]["c"] > 0
    assert run_query("MATCH (a:Anomaly) WHERE NOT (a)-[:IN_PACK]->() RETURN count(a) AS c")[0]["c"] == 0
