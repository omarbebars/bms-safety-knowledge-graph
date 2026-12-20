# FMEA CMP-AFE: Cell voltage monitor (analog front end)

HW component. Measures every cell voltage and reports it to the BMS controller.

## FM-01 Cell voltage reading stuck at last value

Severity 9, occurrence 3, detection 4. RPN 108. Action priority M.
Violates: SG-1.
Causes: ADC freeze; Communication stall between AFE and controller.
Effects: Overvoltage is not seen by the BMS (system); Cell is overcharged without a protective reaction (vehicle).
Detection measures: DM-01 Redundant voltage measurement (specified by REQ-002); DM-03 Frozen value monitor (specified by REQ-006).

## FM-02 Cell voltage offset drift

Severity 8, occurrence 4, detection 5. RPN 160. Action priority H.
Violates: SG-1.
Causes: Reference voltage drift; Component aging.
Effects: Measured voltage is lower than the true cell voltage (local); Charge is not stopped at the true limit (system).
Detection measures: DM-01 Redundant voltage measurement (specified by REQ-002).

## FM-03 Open wire on cell sense line

Severity 8, occurrence 3, detection 3. RPN 72. Action priority M.
Violates: SG-1.
Causes: Connector fatigue; Vibration crack in harness.
Effects: Channel reads zero or rail value (local); Neighbour cell voltage is misreported (system).
Detection measures: DM-02 Open-wire diagnostic (specified by REQ-007).

## FM-18 Voltage reference fault in AFE

Severity 8, occurrence 2, detection 4. RPN 64. Action priority M.
Violates: SG-1.
Causes: Reference IC failure.
Effects: All cell readings are scaled wrongly (system).
Detection measures: DM-01 Redundant voltage measurement (specified by REQ-002).
