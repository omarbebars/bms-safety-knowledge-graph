# SG-3: Prevent cell damage and thermal events caused by overtemperature

ASIL B. Safe state: Derate power, then open contactors. Fault tolerant time interval: 5000 ms.

Rationale: Cell temperature changes slowly compared with electrical faults, so a staged reaction (derate first, open later) is acceptable.

## Hazards

- HZ-5: Cell overtemperature leads to accelerated aging or thermal event. Situation: High ambient temperature, fast charging, cooling loop degraded. (S3, E2, C3).
- HZ-6: Undetected hot spot because a temperature sensor reports a value that is too low. Situation: Normal driving with one failed NTC channel. (S3, E3, C2).

## Requirements

### REQ-018 Detect overtemperature and derate (FSR, ASIL B)

The BMS shall detect cell overtemperature and reduce power before opening the contactors.

Rationale: Staged reaction avoids unnecessary loss of propulsion.
Allocated to: CMP-TEMP.
Implemented in: no code module.
Verification: analysis.

#### REQ-021 Staged overtemperature reaction (SWR, ASIL B)

The BMS shall limit power to 50 % when the maximum cell temperature exceeds 55 degC and request opening the contactors above 65 degC.

Rationale: 55 degC is the start of accelerated aging. 65 degC is close to the onset of exothermic reactions.
Allocated to: CMP-FM.
Implemented in: src/bdt/bms_sim/temperature.py.
Verification: sim_test.

### REQ-019 Detect temperature sensor faults (FSR, ASIL B)

The BMS shall detect temperature measurement faults that could hide a hot spot.

Rationale: A sensor that reads too low is the most dangerous failure of the thermal protection.
Allocated to: CMP-TEMP.
Implemented in: no code module.
Verification: analysis.

#### REQ-022 Temperature plausibility check (SWR, ASIL B)

The temperature plausibility check shall flag any two adjacent sensors differing by more than 10 K.

Rationale: Adjacent sensors share a thermal path, so a large difference means one of them is wrong.
Allocated to: CMP-FM.
Implemented in: src/bdt/bms_sim/temperature.py.
Verification: sim_test.

#### REQ-023 Open circuit detection on NTC channels (SWR, ASIL B)

The BMS shall flag a temperature channel as faulty when the converted value is below -40 degC or above 125 degC.

Rationale: An open or shorted NTC gives a value outside the physical range.
Allocated to: CMP-FM.
Implemented in: src/bdt/bms_sim/temperature.py.
Verification: sim_test.

#### REQ-024 NTC chain with distinguishable faults (HWR, ASIL B)

The NTC input circuit shall give readings outside the valid range for both open and shorted sensors.

Rationale: If a fault looked like a valid temperature, the range check would not work.
Allocated to: CMP-TEMP.
Implemented in: no code module.
Verification: analysis.

### REQ-020 Limit heat sources and control cooling (FSR, ASIL B)

The BMS shall control cooling and shall limit internal heat sources such as balancing.

Rationale: Lower heat input and active cooling widen the margin to the temperature limit.
Allocated to: CMP-COOL.
Implemented in: no code module.
Verification: analysis.

#### REQ-025 Cooling request (SWR, ASIL B)

The BMS shall request the coolant pump when the maximum cell temperature exceeds 40 degC.

Rationale: Early cooling keeps the pack away from the derating threshold.
Allocated to: CMP-COOL.
Implemented in: src/bdt/bms_sim/temperature.py.
Verification: sim_test.

#### REQ-026 Balancing inhibit at high temperature (SWR, ASIL B)

The BMS shall disable passive balancing on any cell whose temperature exceeds 45 degC.

Rationale: Balancing resistors dissipate heat directly in the pack.
Allocated to: CMP-BAL.
Implemented in: src/bdt/bms_sim/balancing.py.
Verification: sim_test.
