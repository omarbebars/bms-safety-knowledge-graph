# FMEA CMP-CURR: Current sensor (shunt)

HW component. Shunt resistor with amplifier measuring pack current.

## FM-06 Current sensor offset

Severity 7, occurrence 5, detection 5. RPN 175. Action priority H.
Violates: SG-2, SG-4.
Causes: Shunt amplifier drift; Temperature dependent offset.
Effects: Overcurrent threshold is applied to a wrong value (system); Coulomb counting integrates the offset (system).
Detection measures: DM-06 Current offset calibration at rest (specified by REQ-017).

## FM-07 Current sensor saturation

Severity 9, occurrence 2, detection 4. RPN 72. Action priority M.
Violates: SG-2.
Causes: Current above measurement range.
Effects: Short circuit current is under-reported (system).
Detection measures: DM-07 Overcurrent threshold monitor (specified by REQ-014).

## FM-19 Current sensor reads zero

Severity 9, occurrence 2, detection 4. RPN 72. Action priority M.
Violates: SG-2.
Causes: Amplifier supply loss; Open shunt sense line.
Effects: Overcurrent is not seen (vehicle).
Detection measures: DM-07 Overcurrent threshold monitor (specified by REQ-014).
