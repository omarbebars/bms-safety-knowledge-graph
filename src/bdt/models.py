"""Pydantic models for the seed files and the derived FMEA metrics."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

Asil = Literal["QM", "A", "B", "C", "D"]


class Hazard(BaseModel):
    """HARA entry: a hazard in an operational situation, rated S/E/C."""

    id: str
    description: str
    situation: str
    severity: int = Field(ge=0, le=3)
    exposure: int = Field(ge=0, le=4)
    controllability: int = Field(ge=0, le=3)
    safety_goal: str


class SafetyGoal(BaseModel):
    """Top level safety requirement."""

    id: str
    title: str
    asil: Asil
    safe_state: str
    ftti_ms: int
    rationale: str = ""


class Component(BaseModel):
    """Hardware or software component."""

    id: str
    name: str
    kind: Literal["HW", "SW"]
    description: str = ""


class SensorSeed(BaseModel):
    """Sensor that monitors a component."""

    id: str
    quantity: Literal["voltage", "current", "temperature"]
    unit: str
    monitors: str


class CodeModuleSeed(BaseModel):
    """Source file under test."""

    path: str
    name: str


class Requirement(BaseModel):
    """A requirement at any level of the hierarchy."""

    id: str
    type: Literal["FSR", "TSR", "SWR", "HWR"]
    asil: Asil
    status: str = "draft"
    title: str
    text: str
    rationale: str = ""
    refines: list[str]
    allocated_to: list[str] = []
    implemented_in: list[str] = []
    verification: Literal["sim_test", "hw_test", "analysis"]


class Effect(BaseModel):
    """Effect of a failure mode."""

    description: str
    level: Literal["local", "system", "vehicle"]


def action_priority(severity: int, occurrence: int, detection: int) -> str:
    """Simplified Action Priority (H/M/L), a self-written approximation.

    This is NOT the AIAG-VDA table. It follows the same idea: severity dominates,
    then occurrence, then detection. Bands were chosen by hand for this demo.
    """
    if severity <= 3:
        return "L"
    if severity >= 9:
        if occurrence >= 4 or detection >= 6:
            return "H"
        return "M" if detection >= 3 or occurrence >= 2 else "L"
    if severity >= 7:
        if occurrence >= 6 and detection >= 4:
            return "H"
        if detection >= 8 or (occurrence >= 4 and detection >= 5):
            return "H"
        return "M" if occurrence >= 3 or detection >= 4 else "L"
    # severity 4 to 6
    if occurrence >= 6 and detection >= 7:
        return "H"
    return "M" if occurrence >= 4 and detection >= 4 else "L"


class FailureMode(BaseModel):
    """FMEA row with causes and effects."""

    id: str
    name: str
    component: str
    severity: int = Field(ge=1, le=10)
    occurrence: int = Field(ge=1, le=10)
    detection: int = Field(ge=1, le=10)
    violates: list[str] = []
    causes: list[str]
    effects: list[Effect]
    rpn: int = 0
    ap: str = ""

    @model_validator(mode="after")
    def _derive(self) -> FailureMode:
        self.rpn = self.severity * self.occurrence * self.detection
        self.ap = action_priority(self.severity, self.occurrence, self.detection)
        return self


class DetectionMeasure(BaseModel):
    """Diagnostic or plausibility measure that mitigates failure modes."""

    id: str
    name: str
    type: Literal["diagnostic", "plausibility", "redundancy"]
    diagnostic_coverage: float = Field(ge=0, le=1)
    mitigates: list[str]
    specified_by: list[str] = []


class Seed(BaseModel):
    """All seed content, cross-validated."""

    hazards: list[Hazard]
    safety_goals: list[SafetyGoal]
    components: list[Component]
    sensors: list[SensorSeed]
    code_modules: list[CodeModuleSeed]
    requirements: list[Requirement]
    failure_modes: list[FailureMode]
    detection_measures: list[DetectionMeasure]

    @model_validator(mode="after")
    def _check_refs(self) -> Seed:
        ids: list[str] = [x.id for x in (*self.safety_goals, *self.requirements)]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate safety goal or requirement id")
        sg = {x.id for x in self.safety_goals}
        req = {x.id for x in self.requirements}
        cmp_ = {x.id for x in self.components}
        mods = {x.path for x in self.code_modules}
        fms = {x.id for x in self.failure_modes}
        for h in self.hazards:
            _need(h.safety_goal in sg, h.id, h.safety_goal)
        for r in self.requirements:
            for p in r.refines:
                _need(p in sg | req, r.id, p)
            for c in r.allocated_to:
                _need(c in cmp_, r.id, c)
            for m in r.implemented_in:
                _need(m in mods, r.id, m)
        for f in self.failure_modes:
            _need(f.component in cmp_, f.id, f.component)
            for s in f.violates:
                _need(s in sg, f.id, s)
        for d in self.detection_measures:
            for f in d.mitigates:
                _need(f in fms, d.id, f)
            for q in d.specified_by:
                _need(q in req, d.id, q)
        for s in self.sensors:
            _need(s.monitors in cmp_, s.id, s.monitors)
        return self


def _need(ok: bool, owner: str, ref: str) -> None:
    if not ok:
        raise ValueError(f"{owner} references unknown id {ref}")
