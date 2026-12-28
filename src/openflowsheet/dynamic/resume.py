"""The checkpoints of a run in time (design note F7-refresh 3.4; ADR 0066 D14, Amendment 1 A-9).

`Checkpoints` decides at an accepted step whether one is due: after `every` steps, or after a group
that restarted the integrator. It then has the points opened again (`reopening`). Where one does not
open at its held value the state is near a boundary, the points stay as they were, and it tries
again after the next step. Else it writes the body, and the run goes on from exactly what the body
holds: the points as opened, the history as stored.

What a step control remembers from step to step is in it by the control's own names
(`ErrorControl.memory`). A start step needs nothing: at a step that ends in a group none is written,
and the first accepted step after it reads the start step for the last time (TX-design 2.5).

The body holds what one accepted state gives the next and nothing that can be computed from it. Not
in it: the point caches, which the opening clears; the factorizations, of which none outlives its
iteration; the watch functions' values, which are read again; and what a run has told before (its
rows, its groups), which its trajectory and its result hold. A step cut short on the way to a slot
that leaves (`StepSearch.approaching`) is no place for one, so the search has nothing to store; nor
is a state with firings in a row that a next one may follow (`RunState.slides`).

Two members are of the run so far and cannot be read from one state: the largest flow of each
outlet, which decides when a closed one has turned round, and the notices, which the certificate of
the whole run lists (F7 rulings R4, section 2).

Of a run with a co-simulated unit a checkpoint is due by the count of steps and by the restarts of
its events, not by the restart of each exchange, and is taken at the next exchange. The body then
has `child_state`, the SHA-256 of what the child exported, and in its ledger the sums `given` and
`received`, each with its correction: `history` has only what an interface received since the last
restart. The bytes themselves are the caller's to keep.

`restored` is the way back, for a new process.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.dynamic.checkpoint import CheckpointError, decoded, encoded
from openflowsheet.dynamic.events import Assigned
from openflowsheet.dynamic.location import Memory
from openflowsheet.dynamic.reopening import reopened
from openflowsheet.dynamic.run_rows import read_history, stored_history

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.dynamic.formula import Integrator
    from openflowsheet.dynamic.run_state import RunState
    from openflowsheet.dynamic.stepper import RunProblem, RunResult
    from openflowsheet.registry.tokens import Coded

__all__ = [
    "BODY_SCHEMA",
    "DEFAULT_EVERY",
    "Checkpoints",
    "interface_sums",
    "restored",
    "write_checkpoint",
]

BODY_SCHEMA: Final = "transient-checkpoint.schema.json"
#: The accepted steps from one checkpoint to the next (note 3.4). It is an input of the run: what
#: follows a checkpoint differs in its last digits from a run without it.
DEFAULT_EVERY: Final = 100
#: The ledger's sums of the interfaces.
_SUMS: Final = ("given", "received")


class Checkpoints:
    """`put(body)` closes the trajectory's chunk and writes the checkpoint; before it `put_child`
    gets the bytes that `child_state` in the body is the SHA-256 of. A run with a co-simulated unit
    needs one."""

    def __init__(
        self,
        put: Callable[[dict[str, Any]], None],
        every: int = DEFAULT_EVERY,
        notices: Callable[[RunResult], Sequence[tuple[float, Coded]]] | None = None,
        put_child: Callable[[bytes], None] | None = None,
    ) -> None:
        """`notices` gives those of the run so far, where a caller has more than the loop's
        (`RunResult.limitations`)."""
        self._put, self._every, self.put_child = put, every, put_child
        self.notices = notices or (lambda result: result.limitations)
        #: The accepted steps at the last checkpoint.
        self._last = 0
        self._restarted = False

    def follow(self, steps: int) -> None:
        """The run goes on from a checkpoint at `steps` accepted steps."""
        self._last = steps

    def restarted(self) -> None:
        """A group has started the integrator again: a checkpoint is due."""
        self._restarted = True

    def stepped(
        self,
        state: RunState,
        body: Callable[[], dict[str, Any]],
        exported: Callable[[], bytes | None] | None = None,
    ) -> str | None:
        """After an accepted step that ends in no group, or before an exchange; `body()` is
        `write_checkpoint`'s. `exported()` gives the state of the co-simulated unit: without it
        there is no checkpoint and nothing changes. The SHA-256 of that state in the checkpoint."""
        if not self._restarted and state.steps - self._last < self._every:
            return None
        child = None if exported is None else exported()
        if (exported is not None and child is None) or not _reopen(state, _rendered(state)):
            return None
        written, sha256 = body(), None
        if child is not None:
            assert self.put_child is not None  # `stepper.run` asks for it
            written["child_state"] = sha256 = hashlib.sha256(child).hexdigest()
            self.put_child(child)
        state.history = read_history(written)
        self._restarted, self._last = False, state.steps
        self._put(written)
        return sha256


def write_checkpoint(
    state: RunState,
    result: RunResult,
    integrator: Integrator,
    h_next: float,
    own: tuple[Mapping[str, int], Mapping[str, float]] | None = None,
    notices: Sequence[tuple[float, Coded]] = (),
) -> dict[str, Any]:
    """The body at an accepted state of the run that has `result` so far. `own` is what
    its control remembers, by the control's names; without one each step has the integrator's order
    and the length `h_next`."""
    ints, floats = own or ({}, {})
    ledger, start = result.ledger, result.first
    names = _SUMS if ledger.interfaces else ()
    sums = {name: encoded(getattr(ledger, name)) for name in names}
    return {
        "integrator": {
            "id": integrator.id,
            "version": integrator.version,
            "order": ints.get("order", integrator.order),
            "h_next": floats.get("h_next", h_next),
            "ints": dict(ints),
            "floats": dict(floats),
        },
        # A step reads `rows_at(order)` rows, the record of its interval order + 1 (`record`).
        **stored_history(state, integrator.order + integrator.extra_rows + 1),
        "signature": [[*key, value] for key, value in _rendered(state).items()],
        "assigned": {
            "states": dict(state.assigned.states),
            "parameters": dict(state.assigned.parameters),
        },
        "largest": dict(state.largest),
        "events": {
            "watches": [
                [*key, kept.state, kept.counted, key in state.touching]
                for key, kept in state.memory.items()
            ],
            "notices": [[t, coded.code, dict(coded.params)] for t, coded in notices],
            "groups": result.groups_before + len(result.groups),
        },
        "inputs": dict(state.segments),
        "ledger": {
            "t0": start.t,
            "start": encoded(ledger.contents(start.x)),
            "throughput": encoded(ledger.throughput),
            "closure": encoded(state.closure),
            "removals": [],
            **sums,
        },
        "counters": {
            "accepted_steps": state.steps,
            "corrector_solves": result.solves,
            **result.counts.as_document(),
        },
    }


def interface_sums(
    given: RunProblem, body: Mapping[str, Any]
) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]] | None:
    """The ledger's `given` and `received` in `body`; `None` of a run without a co-simulated unit.
    Raises `CheckpointError("body")` where one is missing or is not of the run's interfaces."""
    if not given.interfaces:
        return None
    try:
        total, received = (decoded(body["ledger"][name]).reshape(2, -1) for name in _SUMS)
    except (KeyError, ValueError):
        raise CheckpointError("body") from None
    if not total.shape == received.shape == (2, len(given.interfaces)):
        raise CheckpointError("body")
    return total, received


def restored(state: RunState, body: Mapping[str, Any]) -> None:
    """Brings `state`, made at the newest row of `body`, to the checkpoint. Raises
    `CheckpointError("signature")` where the points do not open at the stored values, and
    `CheckpointError("body")` where its outlets are not the problem's."""
    assigned, events, largest = body["assigned"], body["events"], body["largest"]
    if largest.keys() != state.outlets.keys():
        raise CheckpointError("body")
    state.largest = {name: float(largest[name]) for name in state.outlets}
    state.history = read_history(body)
    state.assigned = Assigned(dict(assigned["states"]), dict(assigned["parameters"]))
    state.segments = dict(body["inputs"])
    state.steps = body["counters"]["accepted_steps"]
    state.memory = {(c, s, n): Memory(at, counted) for c, s, n, at, counted, _ in events["watches"]}
    state.touching = {(c, s, n) for c, s, n, *_, touching in events["watches"] if touching}
    state.write_assigned()
    if not _reopen(state, {(c, s): value for c, s, value in body["signature"]}):
        raise CheckpointError("signature")


def _rendered(state: RunState) -> dict[tuple[str, str], str]:
    return {(coordinate, subject): value for coordinate, subject, value in state.rendered()}


def _reopen(state: RunState, signature: Mapping[tuple[str, str], str]) -> bool:
    """Opens the problem at the accepted state, stored as `x`, and reads the watch functions there
    again; `False`, and nothing changed, near a boundary."""
    state.write_inputs(state.t)
    x = state.x + np.float64(0.0)  # as a checkpoint stores it
    found = reopened(state.problem, x, signature, lambda held: state.reader.read(x, state.t, held))
    if found is None:
        return False
    state.held, watches = found
    state.watches = state.reader.with_totals(watches, watches)
    return True
