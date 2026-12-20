"""Write packs, anomalies, MATCHES edges and maintenance actions to Neo4j."""

from __future__ import annotations

import json
import logging

import pandas as pd

from bdt.config import PROCESSED_DIR
from bdt.graph.db import get_driver

log = logging.getLogger(__name__)

FEATURE_SENSOR = {"tmax": "SEN-T", "rise": "SEN-T", "vmid": "SEN-V", "cap": "SEN-I",
                  "imean": "SEN-I", "dur": "SEN-I"}
ACTION_TEXT = {
    "FM-02": "Recalibrate cell voltage channel and compare with the redundant measurement.",
    "FM-04": "Replace the NTC sensor and check its thermal contact.",
    "FM-06": "Recalibrate the current sensor offset at rest.",
    "FM-11": "Inspect the coolant pump and the coolant line.",
    "FM-16": "Remove the pack from service and inspect the cell for an internal short.",
    "FM-17": "Run a capacity test and update the capacity parameter.",
}


def _rows(a: pd.DataFrame) -> list[dict]:
    rows = []
    for r in a.itertuples():
        rows.append(
            {
                "id": r.id,
                "pack": r.pack,
                "type": r.injected_label or "natural",
                "cycle": int(r.cycle),
                "score": round(float(r.score), 4),
                "detected_at": r.started,
                "injected": bool(r.injected),
                "injected_label": r.injected_label,
                "sensor": FEATURE_SENSOR[r.dominant_feature],
                "matches": [
                    {"fm": fm, "confidence": conf, "rank": i + 1}
                    for i, (fm, conf) in enumerate(r.matches)
                ],
            }
        )
    return rows


def pick_demo(a: pd.DataFrame) -> str | None:
    """Id of the B0006 injected temperature excursion used in the README demo."""
    cand = a[(a["pack"] == "B0006") & a["injected_label"].str.startswith("temp_spike")]
    return None if cand.empty else str(cand.iloc[0]["id"])


def ingest_anomalies(a: pd.DataFrame) -> None:
    """Replace all Anomaly, BatteryPack and MaintenanceAction nodes. Idempotent."""
    rows = _rows(a)
    actions = []
    for r in rows:
        if r["matches"] and r["injected"] and r["id"][-1] in "02468":
            fm = r["matches"][0]["fm"]
            actions.append({"id": f"MA-{r['id'][4:]}", "anomaly": r["id"],
                            "description": ACTION_TEXT.get(fm, "Inspect."),
                            "date": r["detected_at"][:10]})
    with get_driver() as drv, drv.session() as s:
        s.run("MATCH (n) WHERE n:Anomaly OR n:MaintenanceAction OR n:BatteryPack "
              "DETACH DELETE n").consume()
        s.run("UNWIND $p AS p MERGE (:BatteryPack {id:p})", p=sorted(a["pack"].unique().tolist())
              ).consume()
        s.run("MATCH (s:Sensor), (p:BatteryPack) MERGE (s)-[:INSTALLED_IN]->(p)").consume()
        s.run(
            "UNWIND $rows AS r CREATE (n:Anomaly {id:r.id, type:r.type, cycle:r.cycle, "
            "score:r.score, detected_at:r.detected_at, injected:r.injected, "
            "injected_label:r.injected_label}) WITH n, r "
            "MATCH (p:BatteryPack {id:r.pack}) MERGE (n)-[:IN_PACK]->(p) WITH n, r "
            "MATCH (s:Sensor {id:r.sensor}) MERGE (n)-[:OBSERVED_ON]->(s)",
            rows=rows,
        ).consume()
        s.run(
            "UNWIND $rows AS r UNWIND r.matches AS m MATCH (n:Anomaly {id:r.id}), "
            "(f:FailureMode {id:m.fm}) CREATE (n)-[:MATCHES {confidence:m.confidence, "
            "method:'rule', rank:m.rank}]->(f)",
            rows=rows,
        ).consume()
        s.run(
            "UNWIND $rows AS r MATCH (n:Anomaly {id:r.anomaly}) CREATE (m:MaintenanceAction "
            "{id:r.id, description:r.description, date:r.date}) CREATE (m)-[:RESOLVED]->(n)",
            rows=actions,
        ).consume()
    demo = pick_demo(a)
    (PROCESSED_DIR / "demo_anomaly.json").write_text(json.dumps({"anomaly_id": demo}))
    log.info("ingested %d anomalies, demo anomaly %s", len(rows), demo)
