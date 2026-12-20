# FMEA CMP-COM: CAN interface

SW component. Sends BMS status to the vehicle and receives commands.

## FM-15 CAN message loss

Severity 5, occurrence 4, detection 3. RPN 60. Action priority L.
Violates: SG-4.
Causes: Bus-off; Wiring fault.
Effects: Vehicle does not receive power limits (vehicle).
Detection measures: DM-10 CAN timeout monitoring (specified by REQ-032).

## FM-20 CAN message corruption

Severity 5, occurrence 3, detection 4. RPN 60. Action priority L.
Violates: SG-4.
Causes: EMI on the bus.
Effects: Wrong status values reach the vehicle (vehicle).
Detection measures: DM-10 CAN timeout monitoring (specified by REQ-032).
