# Graph schema

All content is synthetic. The structure follows the general ISO 26262 and FMEA ideas. No text is copied from a standard.

```mermaid
graph LR
  Hazard -->|MITIGATED_BY| SafetyGoal
  SafetyGoal -->|REFINED_INTO| Requirement
  Requirement -->|REFINED_INTO| Requirement
  Requirement -->|ALLOCATED_TO| Component
  Requirement -->|IMPLEMENTED_IN| CodeModule
  Requirement -->|VERIFIED_BY| TestCase
  TestCase -->|HAS_RUN| TestRun
  TestCase -->|TESTS| CodeModule
  Component -->|HAS_FAILURE_MODE| FailureMode
  FailureMode -->|CAUSED_BY| Cause
  FailureMode -->|LEADS_TO| Effect
  FailureMode -->|VIOLATES| SafetyGoal
  DetectionMeasure -->|MITIGATES| FailureMode
  DetectionMeasure -->|SPECIFIED_BY| Requirement
  Sensor -->|MONITORS| Component
  Sensor -->|INSTALLED_IN| BatteryPack
  Anomaly -->|OBSERVED_ON| Sensor
  Anomaly -->|IN_PACK| BatteryPack
  Anomaly -->|MATCHES| FailureMode
  MaintenanceAction -->|RESOLVED| Anomaly
```

## Nodes

| Label | Key | Properties |
|---|---|---|
| SafetyGoal | id (SG-1) | title, asil, safe_state, ftti_ms, rationale |
| Hazard | id (HZ-1) | description, situation, severity, exposure, controllability |
| Requirement | id (REQ-001) | title, text, type (FSR, TSR, SWR, HWR), asil, status, rationale, verification (sim_test, hw_test, analysis) |
| Component | id (CMP-AFE) | name, kind (HW, SW), description |
| FailureMode | id (FM-01) | name, severity, occurrence, detection, rpn, ap (H, M, L) |
| Cause | id (CA-01-1) | description |
| Effect | id (EF-01-1) | description, level (local, system, vehicle) |
| DetectionMeasure | id (DM-01) | name, type (diagnostic, plausibility, redundancy), diagnostic_coverage |
| CodeModule | path | name |
| TestCase | id (pytest node id) | name |
| TestRun | id | status, commit, timestamp, duration_s, latest (true for the newest run of a test) |
| Sensor | id (SEN-V) | quantity, unit |
| BatteryPack | id (B0005) | none |
| Anomaly | id (ANM-001) | type, cycle, score, detected_at, injected, injected_label |
| MaintenanceAction | id | description, date |

`MATCHES` carries `confidence` and `method` (rule or llm) and, for the LLM method, `rank`.

## Notes

- `rpn` is severity x occurrence x detection. `ap` is a simplified Action Priority, a self-written approximation of the AIAG-VDA idea (severity first, then occurrence, then detection). It is not the handbook table.
- `Requirement.verification` says how a requirement can be verified. Only `sim_test` requirements are expected to have pytest test cases. Coverage queries only look at those.
- A requirement can refine more than one parent (REQ-003 refines SG-1 and SG-2).
- A failure mode with no `VIOLATES` edge is an availability issue only.
