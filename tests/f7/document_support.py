"""The example of design note F7-refresh 3.7 as documents, and changes of it. Not collected."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests" / "f4"), str(ROOT / "tests" / "f7")]

import drum_units  # type: ignore[import-not-found]  # noqa: E402
from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_dynamic import DynamicBinding, bind_dynamic  # noqa: E402
from openflowsheet.revision_v2 import content_hash  # noqa: E402

FIXTURES: Final = ROOT / "tests" / "f7" / "fixtures"


def loaded(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))  # type: ignore[no-any-return]


REVISION: Final = loaded("level-loop-revision.json")
SCENARIO: Final = loaded("level-loop-scenario.json")


def changed(document: Any, changes: Any) -> Any:
    """`document` with each (pointer, value) written, or removed for `None`."""
    found = copy.deepcopy(document)
    for pointer, value in changes:
        *path, last = [int(p) if p.isdigit() else p for p in pointer.strip("/").split("/")]
        held = found
        for part in path:
            held = held[part]
        if value is None:
            del held[last]
        else:
            held[last] = value
    return found


def open_points(problem: Any, x: Any) -> None:
    """Every point opened by its flash at `x`, and every unit's phases assigned to its outlets."""
    for point in problem.compiled.points:
        problem.model.open(point, problem.point_inputs(point, x))
    for unit in problem.compiled.routed:
        problem.open_routing(unit, problem.phase_routing(unit, x).assignment)


def bound(revision: Any = REVISION, scenario: Any = SCENARIO, **given: Any) -> DynamicBinding:
    """The documents bound; the scenario names the revision unless it was changed to another."""
    if scenario["revision"] == SCENARIO["revision"]:
        scenario = {**scenario, "revision": content_hash(revision)}
    given.setdefault("registry", drum_units.registry())
    return bind_dynamic(revision, scenario, stack(), **given)
