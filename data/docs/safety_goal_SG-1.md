# SG-1: Prevent thermal runaway caused by cell overcharge

ASIL C. Safe state: Open main contactors. Fault tolerant time interval: 300 ms.

Rationale: Overcharge above the upper cell voltage limit can cause lithium plating and gas generation. The fault tolerant time interval is bounded by how fast a cell can move from the limit to a hazardous voltage at maximum charge current.

## Hazards

- HZ-1: Cell is overcharged during DC fast charging and vents or ignites. Situation: Vehicle parked, DC fast charging at a public station. (S3, E3, C3).
- HZ-2: Overcharged cell during regenerative braking at high SOC on a long descent. Situation: Mountain descent with full battery, regeneration active. (S3, E3, C2).

## Requirements

### REQ-001 Detect cell overvoltage (FSR, ASIL C)

The BMS shall detect any cell voltage above the upper limit and bring the pack to the safe state.

Rationale: Overvoltage is the direct precursor of the overcharge hazard, so detection must be independent of the charger.
Allocated to: CMP-FM.
Implemented in: no code module.
Verification: analysis.

#### REQ-004 Overvoltage detection with debounce (SWR, ASIL C)

The BMS shall detect any cell voltage above 4.25 V within 100 ms, using a debounce of 3 consecutive samples at a 10 ms sample period.

Rationale: 4.25 V is the upper limit of the cell datasheet plus a small margin. The 100 ms budget leaves time for the contactor action inside the 300 ms fault tolerant time. Three samples reject single-sample noise.
Allocated to: CMP-FM.
Implemented in: src/bdt/bms_sim/cell_monitor.py.
Verification: sim_test.

#### REQ-005 Cell voltage measurement accuracy (HWR, ASIL C)

The cell voltage monitor shall measure each cell with an error below 5 mV between 0 and 60 degC.

Rationale: The accuracy must be a small fraction of the margin between the normal maximum 4.20 V and the limit 4.25 V.
Allocated to: CMP-AFE.
Implemented in: no code module.
Verification: hw_test.

### REQ-002 Detect loss of cell voltage measurement (FSR, ASIL C)

The BMS shall detect a cell voltage measurement that is frozen, open or implausible.

Rationale: A frozen or open measurement hides a real overvoltage, so the loss of measurement must itself be a detected fault.
Allocated to: CMP-AFE.
Implemented in: no code module.
Verification: analysis.

#### REQ-006 Frozen cell voltage detection (SWR, ASIL C)

The BMS shall flag a cell voltage channel as frozen when its value changes by less than 0.1 mV for 2 s while the absolute pack current is above 5 A.

Rationale: Under load a live cell voltage always moves. A flat signal under load means the channel is stuck.
Allocated to: CMP-FM.
Implemented in: src/bdt/bms_sim/cell_monitor.py.
Verification: sim_test.

#### REQ-007 Open sense wire detection (SWR, ASIL C)

The BMS shall flag a cell voltage channel as open when the reading is below 0.5 V or above 5.0 V, within 100 ms.

Rationale: An open sense line reads near zero or at the rail, both far outside the physical range of a Li-ion cell.
Allocated to: CMP-FM.
Implemented in: src/bdt/bms_sim/cell_monitor.py.
Verification: sim_test.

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
