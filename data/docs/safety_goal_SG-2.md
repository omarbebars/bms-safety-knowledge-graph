# SG-2: Prevent thermal runaway caused by overcurrent or external short

ASIL C. Safe state: Open main contactors. Fault tolerant time interval: 100 ms.

Rationale: A hard short can reach several times the rated current. Heating grows with the square of current, so the time to react is very short.

## Hazards

- HZ-3: External short or harness fault drives very high current through the pack. Situation: Driving after a collision or with a damaged high-voltage harness. (S3, E3, C3).
- HZ-4: Sustained overcurrent heats busbars and cells beyond limits. Situation: Repeated full-power acceleration with a degraded cooling system. (S3, E4, C2).

## Requirements

### REQ-003 Reach the safe state on confirmed fault (FSR, ASIL C)

The BMS shall open the main contactors when a confirmed fault that requires the safe state is active.

Rationale: Opening the contactors is the only action that stops current flow for both the overcharge and the overcurrent goal.
Allocated to: CMP-FM, CMP-CONT.
Implemented in: no code module.
Verification: analysis.

#### REQ-008 Contactor opening time after overvoltage (TSR, ASIL C)

The BMS shall open the main contactors within 200 ms after a confirmed overvoltage fault.

Rationale: Detection takes at most 100 ms, so the 200 ms action budget keeps the total below the 300 ms fault tolerant time.
Allocated to: CMP-CONT.
Implemented in: src/bdt/bms_sim/contactor.py.
Verification: sim_test.

#### REQ-009 Fault latching (SWR, ASIL C)

The fault manager shall latch every safety fault until a service reset, even if the fault condition disappears.

Rationale: An intermittent fault, such as a loose sense wire, must not let the vehicle return to normal operation.
Allocated to: CMP-FM.
Implemented in: src/bdt/bms_sim/fault_manager.py.
Verification: sim_test.

#### REQ-010 Dual-channel contactor drive (HWR, ASIL C)

The contactor driver shall use independent high-side and low-side switches so that a single switch failure cannot hold a contactor closed.

Rationale: Single point faults in the driver would otherwise defeat the safe state.
Allocated to: CMP-CONT.
Implemented in: no code module.
Verification: analysis.

#### REQ-011 Contactor weld detection (SWR, ASIL C)

After a commanded opening, the BMS shall flag a welded contactor if the voltage across it stays below 20 V while the pack voltage is above 100 V.

Rationale: A welded contactor cannot open. The voltage across the open contactor is the only direct evidence.
Allocated to: CMP-CONT.
Implemented in: src/bdt/bms_sim/contactor.py.
Verification: sim_test.

### REQ-012 Detect overcurrent and short circuit (FSR, ASIL C)

The BMS shall detect pack current above the permitted time-current limits and bring the pack to the safe state.

Rationale: Both a hard short and a slow overload must be covered by different thresholds.
Allocated to: CMP-CURR.
Implemented in: no code module.
Verification: analysis.

#### REQ-014 Sustained overcurrent detection (SWR, ASIL C)

The BMS shall flag an overcurrent when the absolute pack current exceeds 300 A for more than 50 ms.

Rationale: 300 A is 1.5 times the maximum continuous rating of the pack. 50 ms rejects switching noise.
Allocated to: CMP-FM.
Implemented in: src/bdt/bms_sim/current.py.
Verification: sim_test.

#### REQ-015 Short circuit detection (SWR, ASIL C)

The BMS shall flag a short circuit when the absolute pack current exceeds 600 A for more than 10 ms.

Rationale: A short circuit needs a faster reaction than a sustained overload.
Allocated to: CMP-FM.
Implemented in: src/bdt/bms_sim/current.py.
Verification: sim_test.

#### REQ-016 Current measurement range (HWR, ASIL C)

The shunt amplifier shall measure pack current from -800 A to +800 A without saturation.

Rationale: The range must exceed the 600 A short circuit threshold so that the threshold can be detected.
Allocated to: CMP-CURR.
Implemented in: no code module.
Verification: hw_test.

### REQ-013 Detect current sensor errors (FSR, ASIL C)

The BMS shall detect a current measurement error that could hide an overcurrent.

Rationale: If the current sensor is wrong, every overcurrent decision is wrong.
Allocated to: CMP-CURR.
Implemented in: no code module.
Verification: analysis.

#### REQ-017 Current offset check at rest (SWR, ASIL C)

While the main contactors are open, the BMS shall flag a current sensor offset if the absolute measured current exceeds 2 A.

Rationale: With open contactors the true current is zero, so any reading is offset error.
Allocated to: CMP-FM.
Implemented in: src/bdt/bms_sim/current.py.
Verification: sim_test.
