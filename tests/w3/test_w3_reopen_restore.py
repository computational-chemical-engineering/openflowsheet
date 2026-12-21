"""W3-RV-1 (W3 review M1, rulings D2-Q5): a restart whose opening refuses part way leaves the frozen
openings in the model. The case is X08-WO4-B finding F-B1's reproducer
(`tests/f5/test_boundary_diagnostics._f_b1`: PR-LB, the decanter `drum#drum`): attempt 0 ends
`BOUND_BLOCKED` and its `vanishing_slot` restart reopens the drum FLUID+FLUID.2 -> FLUID. Here that
opening is refused after `_reopen` has opened every point and every routing (a `DomainError` naming
the drum, raised where HR φ 0.01's reopen refuses, at the end of `_open_routing`): the run ends
terminal `CHECKPOINT_INCOMPATIBLE`, and every point's set, the routings, the near-threshold
characters and D8's `labelled` set are the frozen ones again, `certify` completes, and
`state_points` carry the frozen sets. Mutations (W3-RV-1 log): without the restore, or without its
model or routing part, the test fails; the near-threshold and `labelled` parts are not exercised
here (the drum's routing restarts with a new value, and the case has no form), nor is the
`amount:` observation check (the conversion carries that key).

D5 item 3 (W3-RV-1-F1): the same restart with the drum's `model.open` refusing as a degenerate
point does (`StatePointRefusedError`) is the restart's refusal alike: terminal
`CHECKPOINT_INCOMPATIBLE` naming the drum, the frozen openings restored, `certify` completes.
Mutation (W3-D5-1 log): without the widened catch in `_restart_opening`, the run raises
`V2RunRefusedError`."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import numpy.typing as npt

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("tests/w3", "tests/f5")]

from test_boundary_diagnostics import (  # type: ignore[import-not-found]  # noqa: E402
    DRUM,
    RUN_POLICY,
    _document,
    _duty,
    _f_b1,
    _feed_start,
    _route,
    path,
)

from openflowsheet.application.v2_compiled_run import run_v2_compiled  # noqa: E402
from openflowsheet.compile.spec import DomainError  # noqa: E402
from openflowsheet.material.model import StatePointRefusedError  # noqa: E402
from openflowsheet.phase import contract  # noqa: E402
from openflowsheet.phase.contract import PHASE_SET  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402

REFUSAL: Final = f"{DRUM}: the restart opening refused (W3-RV-1)"


def _refused() -> tuple[Any, dict[str, Any]]:
    """F-B1 (`_f_b1`'s case) with the restart's opening refused after it opened everything, and
    what the contract held at the frozen openings and at the refusal."""
    seen: dict[str, Any] = {}
    reopen, open_routing = contract._reopen, contract._open_routing  # noqa: SLF001

    def held(run: Any, signature: Any, x: npt.NDArray[np.float64]) -> Any:
        seen["frozen"] = run.frozen
        seen["assignments"] = dict(run.problem._assignments)  # noqa: SLF001
        seen["near_threshold"] = dict(run.near_threshold)
        seen["labelled"] = run.problem.labelled
        return reopen(run, signature, x)

    def refusing(run: Any, signature: Any, x: npt.NDArray[np.float64], frozen: Any) -> Any:
        found = open_routing(run, signature, x, frozen)
        if frozen is not None:  # the restart's opening, every point and routing opened
            seen["reopened"] = {s: run.model.signature(s) for c, s in run.problem.coordinates}
            seen["routed"] = dict(run.problem._assignments)  # noqa: SLF001
            raise DomainError(REFUSAL)
        return found

    at = path("PR-LB")
    t_feed = at.boundary - 1.0
    q = _duty("PR-LB", t_feed, at.one)
    with _route(at) as mp:
        _feed_start(mp)
        mp.setattr(contract, "_reopen", held)
        mp.setattr(contract, "_open_routing", refusing)
        found = run_v2_compiled(_document(at, t_feed, q), None, RUN_POLICY)  # type: ignore[arg-type]
    return found, seen


def test_a_refused_reopen_leaves_the_frozen_openings() -> None:
    found, seen = _refused()
    result = found.result
    assert result.outcome == "CHECKPOINT_INCOMPATIBLE", result.render()
    (record,) = result.attempts
    assert (record.core_outcome, record.decision, record.message) == (
        "BOUND_BLOCKED",
        "terminal",
        f"checkpoint_incompatible(active_set, {DRUM})",
    ), result.render()
    frozen = {
        slot.subject: tuple(phase.render() for phase in slot.value)
        for slot in seen["frozen"]
        if slot.coordinate == PHASE_SET
    }
    # the refusal came after a point had been reopened to another set
    assert frozen[DRUM] == ("FLUID", "FLUID.2")
    assert seen["reopened"][DRUM] == ("FLUID",)
    # every point's opening is the frozen signature's again
    model = found.problem.model
    assert {pid: model.signature(pid) for pid in frozen} == frozen
    assert {s: v for c, s, v in result.signature if c == PHASE_SET} == {
        pid: "+".join(signature) for pid, signature in frozen.items()
    }
    # the routings, their characters and D8's labelled set are the frozen ones
    assert seen["routed"] != seen["assignments"]  # the reopen had routed the drum anew
    assert found.problem._assignments == seen["assignments"]  # noqa: SLF001
    assert result.near_threshold == seen["near_threshold"]
    assert found.problem.labelled == seen["labelled"]
    # certify completed (no exception left the run); state_points carry the frozen sets
    assert found.certified.certificate is not None
    state = found.artifacts["solution-state.json"]
    state_points = {e["point"]: e["signature"] for e in state["state_points"]}
    assert state_points == {s: v for c, s, v in result.signature if c == PHASE_SET}
    # the terminal record's amounts: F-B1's attempt 0 where it never reopens
    (unopened,) = _f_b1(1).result.attempts
    amounts = {k: v for k, v in record.observations.items() if k.startswith("amount:")}
    assert amounts == {k: v for k, v in unopened.observations.items() if k.startswith("amount:")}


DEGENERATE: Final = Coded("specification_degenerate", {"specification": DRUM})


def _refused_open() -> tuple[Any, dict[str, Any]]:
    """F-B1's case with the drum's `model.open` refusing (`StatePointRefusedError`) during the
    restart's `_reopen` only, and the frozen openings seen as it starts."""
    seen: dict[str, Any] = {"refused": 0}
    reopen = contract._reopen  # noqa: SLF001

    def held(run: Any, signature: Any, x: npt.NDArray[np.float64]) -> Any:
        seen["frozen"] = run.frozen
        model = run.model
        opener = model.open

        def refusing(point: str, inputs: Any) -> Any:
            if point == DRUM:
                seen["refused"] += 1
                raise StatePointRefusedError(DEGENERATE)
            return opener(point, inputs)

        model.open = refusing
        try:
            return reopen(run, signature, x)
        finally:
            del model.open

    at = path("PR-LB")
    t_feed = at.boundary - 1.0
    q = _duty("PR-LB", t_feed, at.one)
    with _route(at) as mp:
        _feed_start(mp)
        mp.setattr(contract, "_reopen", held)
        found = run_v2_compiled(_document(at, t_feed, q), None, RUN_POLICY)  # type: ignore[arg-type]
    return found, seen


def test_a_restart_open_refusal_is_the_restarts_refusal() -> None:
    found, seen = _refused_open()
    assert seen["refused"] == 1
    result = found.result
    assert result.outcome == "CHECKPOINT_INCOMPATIBLE", result.render()
    (record,) = result.attempts
    assert (record.core_outcome, record.decision, record.message) == (
        "BOUND_BLOCKED",
        "terminal",
        f"checkpoint_incompatible(active_set, {DRUM})",
    ), result.render()
    frozen = {
        slot.subject: tuple(phase.render() for phase in slot.value)
        for slot in seen["frozen"]
        if slot.coordinate == PHASE_SET
    }
    assert frozen[DRUM] == ("FLUID", "FLUID.2")
    model = found.problem.model
    assert {pid: model.signature(pid) for pid in frozen} == frozen
    assert found.certified.certificate is not None
    state = found.artifacts["solution-state.json"]
    state_points = {e["point"]: e["signature"] for e in state["state_points"]}
    assert state_points == {s: v for c, s, v in result.signature if c == PHASE_SET}
