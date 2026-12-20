# FMEA CMP-FM: Fault manager

SW component. Collects diagnostics

## FM-14 Fault not latched

Severity 9, occurrence 3, detection 5. RPN 135. Action priority M.
Violates: SG-1, SG-2, SG-3.
Causes: Software defect in latch logic.
Effects: Intermittent fault is forgotten and contactors close again (vehicle).
Detection measures: DM-09 Fault manager watchdog (specified by REQ-009).
