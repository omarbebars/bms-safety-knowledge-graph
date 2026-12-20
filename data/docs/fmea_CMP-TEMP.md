# FMEA CMP-TEMP: Temperature sensing (NTC chain)

HW component. NTC thermistors on modules

## FM-04 Temperature sensor reads too low

Severity 8, occurrence 4, detection 6. RPN 192. Action priority H.
Violates: SG-3.
Causes: NTC drift; Poor thermal contact.
Effects: Hot spot is not detected (system); Derating starts too late (vehicle).
Detection measures: DM-04 Temperature plausibility check (specified by REQ-022).

## FM-05 Temperature sensor open circuit

Severity 7, occurrence 3, detection 3. RPN 63. Action priority M.
Violates: SG-3.
Causes: Broken wire; Connector corrosion.
Effects: Channel reads an out-of-range value (local); Thermal protection loses one measurement point (system).
Detection measures: DM-05 NTC range check (specified by REQ-023).
