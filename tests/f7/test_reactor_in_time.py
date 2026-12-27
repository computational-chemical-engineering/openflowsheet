"""A steady reactor of X13 before a dynamic drum of F7: one document, bound by F7's binder."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests" / d) for d in ("x13", "f4", "f7")]

import document_support  # type: ignore[import-not-found]  # noqa: E402
import drum_units  # type: ignore[import-not-found]  # noqa: E402
import test_x13_cstr as reactor  # type: ignore[import-not-found]  # noqa: E402
import unit_support  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_dynamic import bind_dynamic  # noqa: E402
from openflowsheet.dynamic.opening import no_derivatives  # noqa: E402
from openflowsheet.revision_v2 import content_hash  # noqa: E402


def _with_drum(revision: dict[str, Any]) -> dict[str, Any]:
    """`revision`, whose reactor's outlet S feeds the drum of the level loop, without its loop."""
    loop, found = document_support.REVISION, copy.deepcopy(revision)
    definition = found["connections"][0]["definition"]
    found["instances"] = [i for i in found["instances"] if i["id"] != "product"]
    found["instances"] += [i for i in loop["instances"] if i["id"] in ("drum", "sv", "sl")]
    for connection in found["connections"]:
        if connection["id"] == "S":
            connection["to"] = {"instance": "drum", "port": "inlet"}
    outlets = [c for c in loop["connections"] if c["id"] in ("V", "L")]
    found["connections"] += [{**c, "definition": definition} for c in outlets]
    own = ("q_drum", "p_vap", "p_liq")
    found["specifications"] += [s for s in loop["specifications"] if s["id"] in own]
    return found


def test_a_steady_cstr_before_a_dynamic_drum(monkeypatch: pytest.MonkeyPatch) -> None:
    """ADR 0066 A-3 with ADR 0082 D6: the reactor stays steady with its rate, the notice names it,
    and its rows hold at the state of its own steady run."""
    monkeypatch.setattr(unit_support, "SUBSTREAM", "mixed")  # the substream of the tests' drum
    case = reactor.CASES["KC1"]
    alone = reactor.cstr(case, case["V_m3"], {"CO": 1})
    state = unit_support.run(alone).state()
    # a document of its own members: the helper shares objects between its parts
    revision = json.loads(json.dumps(_with_drum(alone)))
    scenario = {**document_support.SCENARIO, "inputs": [], "revision": content_hash(revision)}
    store = unit_support.StoreStack(
        unit_support.RecordStore.in_memory(),
        unit_support.LegacyStore(unit_support.available_records),
    )
    bound = bind_dynamic(revision, scenario, store, registry=drum_units.registry())
    assert [(n.code, dict(n.params)) for n in bound.notices] == [
        ("quasi_steady_unit", {"instance": reactor.UNIT})
    ]
    problem = bound.problem
    held = {"drum~x[p]": 1.5e5, "drum~x[h]": state["S~h"] - 5e5, "drum~x[level]": 0.3}
    x = np.array([state.get(v, held.get(v, 1.0)) for v in problem.variable_ids])
    document_support.open_points(problem, x)
    rows = dict(zip(problem.row_ids, problem.residual(x), strict=True))
    own = {name: value for name, value in rows.items() if name.startswith(f"{reactor.UNIT}.")}
    assert f"{reactor.UNIT}.rate[r1]" in own
    assert max(map(abs, own.values())) < 1e-6
    assert no_derivatives(problem, x) == ()
