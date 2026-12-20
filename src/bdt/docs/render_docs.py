"""Render the seed YAML into markdown files for the vector baseline."""

from __future__ import annotations

import logging
from pathlib import Path

from bdt.config import DOCS_DIR
from bdt.models import Requirement, Seed
from bdt.seed import load_seed

log = logging.getLogger(__name__)


def _children(seed: Seed, parent: str) -> list[Requirement]:
    return [r for r in seed.requirements if parent in r.refines]


def _req_block(seed: Seed, r: Requirement, depth: int) -> list[str]:
    pad = "#" * min(depth + 2, 6)
    lines = [
        f"{pad} {r.id} {r.title} ({r.type}, ASIL {r.asil})",
        "",
        r.text,
        "",
        f"Rationale: {r.rationale}",
        f"Allocated to: {', '.join(r.allocated_to) or 'none'}.",
        f"Implemented in: {', '.join(r.implemented_in) or 'no code module'}.",
        f"Verification: {r.verification}.",
        "",
    ]
    for c in _children(seed, r.id):
        lines += _req_block(seed, c, depth + 1)
    return lines


def render_safety_goal(seed: Seed, sg_id: str) -> str:
    """Markdown for one safety goal with hazards and the full requirement tree."""
    sg = next(s for s in seed.safety_goals if s.id == sg_id)
    out = [
        f"# {sg.id}: {sg.title}",
        "",
        f"ASIL {sg.asil}. Safe state: {sg.safe_state}. Fault tolerant time interval: {sg.ftti_ms} ms.",
        "",
        f"Rationale: {sg.rationale}",
        "",
        "## Hazards",
        "",
    ]
    for h in seed.hazards:
        if h.safety_goal == sg_id:
            out.append(
                f"- {h.id}: {h.description} Situation: {h.situation} "
                f"(S{h.severity}, E{h.exposure}, C{h.controllability})."
            )
    out += ["", "## Requirements", ""]
    for r in _children(seed, sg_id):
        out += _req_block(seed, r, 1)
    return "\n".join(out) + "\n"


def render_component(seed: Seed, cid: str) -> str:
    """Markdown FMEA for one component."""
    c = next(x for x in seed.components if x.id == cid)
    out = [f"# FMEA {c.id}: {c.name}", "", f"{c.kind} component. {c.description}", ""]
    for f in seed.failure_modes:
        if f.component != cid:
            continue
        dms = [d for d in seed.detection_measures if f.id in d.mitigates]
        out += [
            f"## {f.id} {f.name}",
            "",
            f"Severity {f.severity}, occurrence {f.occurrence}, detection {f.detection}. "
            f"RPN {f.rpn}. Action priority {f.ap}.",
            f"Violates: {', '.join(f.violates) or 'no safety goal (availability only)'}.",
            "Causes: " + "; ".join(f.causes) + ".",
            "Effects: " + "; ".join(f"{e.description} ({e.level})" for e in f.effects) + ".",
        ]
        if dms:
            out.append(
                "Detection measures: "
                + "; ".join(
                    f"{d.id} {d.name} (specified by {', '.join(d.specified_by) or 'none'})"
                    for d in dms
                )
                + "."
            )
        else:
            out.append("Detection measures: none.")
        out.append("")
    return "\n".join(out) + "\n"


def render_all(out_dir: Path = DOCS_DIR) -> list[Path]:
    """Write one file per safety goal and one FMEA file per component."""
    seed = load_seed()
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for s in seed.safety_goals:
        p = out_dir / f"safety_goal_{s.id}.md"
        p.write_text(render_safety_goal(seed, s.id))
        written.append(p)
    for c in seed.components:
        if any(f.component == c.id for f in seed.failure_modes):
            p = out_dir / f"fmea_{c.id}.md"
            p.write_text(render_component(seed, c.id))
            written.append(p)
    return written


def main() -> None:
    """CLI entry point: make docs."""
    logging.basicConfig(level=logging.INFO)
    log.info("wrote %d files", len(render_all()))


if __name__ == "__main__":
    main()
