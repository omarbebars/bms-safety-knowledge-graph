# FMEA CMP-CELL: Battery cells

HW component. The cells themselves. Used for cell-level failure modes.

## FM-16 Internal cell short (latent)

Severity 10, occurrence 2, detection 9. RPN 180. Action priority H.
Violates: SG-2, SG-3.
Causes: Manufacturing defect; Lithium dendrites.
Effects: Local self-heating inside the cell (local); Thermal event with propagation to neighbour cells (vehicle).
Detection measures: none.

## FM-17 Accelerated cell degradation

Severity 6, occurrence 5, detection 5. RPN 150. Action priority M.
Violates: SG-3, SG-4.
Causes: High temperature cycling; Deep discharge.
Effects: Capacity and power drop faster than planned (system).
Detection measures: DM-11 Capacity re-estimation (specified by REQ-030).
