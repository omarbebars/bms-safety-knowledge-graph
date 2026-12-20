# SG-4: Prevent unexpected loss of propulsion due to wrong state-of-charge reporting

ASIL A. Safe state: Warn driver and limit power. Fault tolerant time interval: 10000 ms.

Rationale: A wrong SOC is a nuisance and a mild safety risk. The driver can still react, so the safe state is a warning plus a power limit.

## Hazards

- HZ-7: Driver is told there is more range than is available and the vehicle loses propulsion. Situation: Highway driving with a wrong state-of-charge display. (S2, E4, C2).
- HZ-8: Sudden power limit without warning because SOC jumps after a sensor fault. Situation: Overtaking on a rural road. (S2, E3, C2).

## Requirements

### REQ-027 Accurate SOC estimation (FSR, ASIL A)

The SOC estimator shall report a state of charge close to the true value.

Rationale: The driver relies on the SOC to plan the trip.
Allocated to: CMP-SOC.
Implemented in: no code module.
Verification: analysis.

#### REQ-029 SOC accuracy over a discharge (SWR, ASIL A)

SOC estimation error shall stay below 5 % over a full discharge cycle.

Rationale: 5 % is a common target for coulomb counting with periodic correction.
Allocated to: CMP-SOC.
Implemented in: src/bdt/bms_sim/soc.py.
Verification: sim_test.

#### REQ-030 Capacity re-estimation (SWR, ASIL A)

The SOC estimator shall update its capacity parameter after a full discharge when the measured capacity differs by more than 3 % from the stored value.

Rationale: Cells lose capacity with age. A stale capacity makes the SOC drift.
Allocated to: CMP-SOC.
Implemented in: src/bdt/bms_sim/soc.py.
Verification: sim_test.

### REQ-028 Warn and limit power when SOC is unreliable (FSR, ASIL A)

The BMS shall warn the driver and limit power when the SOC cannot be trusted.

Rationale: This is the safe state of the goal.
Allocated to: CMP-FM.
Implemented in: no code module.
Verification: analysis.

#### REQ-031 SOC versus open-circuit voltage plausibility (SWR, ASIL A)

At rest, the BMS shall flag the SOC as unreliable when it differs by more than 15 % from the SOC derived from open-circuit voltage.

Rationale: At rest the open-circuit voltage gives an independent SOC estimate.
Allocated to: CMP-SOC.
Implemented in: src/bdt/bms_sim/soc.py.
Verification: sim_test.

#### REQ-032 CAN status message timeout (SWR, ASIL A)

The CAN interface shall flag loss of the vehicle status message after 3 missed frames at a 20 ms period.

Rationale: A silent bus means power limits sent by the BMS may not reach the vehicle.
Allocated to: CMP-COM.
Implemented in: no code module.
Verification: sim_test.
