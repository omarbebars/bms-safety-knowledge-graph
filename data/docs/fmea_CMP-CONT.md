# FMEA CMP-CONT: Contactor driver

HW component. Drives the main positive and negative contactors and reads their feedback.

## FM-08 Contactor welded closed

Severity 10, occurrence 2, detection 4. RPN 80. Action priority M.
Violates: SG-1, SG-2.
Causes: Arcing during opening under load; Contact wear.
Effects: Pack cannot be disconnected (vehicle); Safe state is not reachable (vehicle).
Detection measures: DM-08 Contactor weld check (specified by REQ-011).

## FM-09 Contactor fails to close

Severity 4, occurrence 4, detection 3. RPN 48. Action priority L.
Violates: no safety goal (availability only).
Causes: Coil failure; Driver supply loss.
Effects: Vehicle cannot start (vehicle).
Detection measures: DM-14 Contactor coil feedback (specified by REQ-010).
