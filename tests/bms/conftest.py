"""Pytest plugin: write data/processed/test_req_map.json from @pytest.mark.req markers."""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "data" / "processed" / "test_req_map.json"


def pytest_collection_modifyitems(config, items) -> None:  # noqa: ANN001
    mapping: dict[str, list[str]] = {}
    for item in items:
        reqs = [a for m in item.iter_markers("req") for a in m.args]
        mapping[item.nodeid] = reqs
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(mapping, indent=2, sort_keys=True))
