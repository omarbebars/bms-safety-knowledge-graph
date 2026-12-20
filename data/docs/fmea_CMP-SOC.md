# FMEA CMP-SOC: SOC estimator

SW component. Coulomb counting with capacity update and OCV plausibility.

## FM-12 SOC drift from coulomb counting error

Severity 5, occurrence 6, detection 5. RPN 150. Action priority M.
Violates: SG-4.
Causes: Integration error; Current sensor offset.
Effects: Displayed range is wrong (vehicle).
Detection measures: DM-06 Current offset calibration at rest (specified by REQ-017); DM-12 SOC versus open-circuit voltage check (specified by REQ-031).

## FM-13 Capacity fade not reflected in SOC

Severity 5, occurrence 6, detection 4. RPN 120. Action priority M.
Violates: SG-4.
Causes: Stale capacity parameter.
Effects: SOC is too high late in life (vehicle).
Detection measures: DM-11 Capacity re-estimation (specified by REQ-030).
