"""The checkpoints of a run in time (design note F7-refresh 3.4; ADR 0066 D14, Amendment 1 A-9).

`Checkpoints` decides at an accepted step whether one is due: after `every` steps, or after a group
that restarted the integrator. It then has the points opened again (`reopening`). Where one does not
open at its held value the state is near a boundary, the points stay as they were, and it tries
again after the next step. Else it writes the body, and the run goes on from exactly what the body
holds: the points as opened, the history as stored.

The body holds what one accepted state gives the next and nothing that can be computed from it. Not
in it: the point caches, which the opening clears; the factorizations, of which none outlives its
iteration; the watch functions' values, which are read again; and what a run has told before (its
rows, its groups), which its trajectory and its result hold. A step cut short on the way to a slot
that leaves (`StepSearch.approaching`) is no place for one, so the search has nothing to store.

`restored` is the way back, for a new process.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.dynamic.checkpoint import CheckpointError, encoded
from openflowsheet.dynamic.events import Assigned
from openflowsheet.dynamic.location import Memory
from openflowsheet.dynamic.reopening import rendered, reopened
from openflowsheet.dynamic.run_rows import read_history, stored_history

if TYPE_CHECKING:
    from openflowsheet.dynamic.formula import HistoryRow, Integrator
    from openflowsheet.dynamic.ledger import Ledger
    from openflowsheet.dynamic.run_state import RunState

__all__ = ["BODY_SCHEMA", "DEFAULT_EVERY", "Checkpoints", "restored", "write_checkpoint"]

BODY_SCHEMA: Final = "transient-checkpoint.schema.json"
#: The accepted steps from one checkpoint to the next (note 3.4). It is an input of the run: what
#: follows a checkpoint differs in its last digits from a run without it.
DEFAULT_EVERY: Final = 100


class Checkpoints:
    """`put(body)` closes the trajectory's chunk and writes the checkpoint."""

    def __init__(self, put: Callable[[dict[str, Any]], None], every: int = DEFAULT_EVERY) -> None:
        self._put, self._every = put, every
        #: The accepted steps at the last checkpoint.
        self._last = 0
        self._restarted = False

    def follow(self, steps: int) -> None:
        """The run goes on from a checkpoint at `steps` accepted steps."""
        self._last = steps

    def restarted(self) -> None:
        """A group has started the integrator again: a checkpoint is due."""
        self._restarted = True

    def stepped(self, state: RunState, body: Callable[[], dict[str, Any]]) -> None:
        """After an accepted step that ends in no group; `body()` is `write_checkpoint`'s."""
        if not self._restarted and state.steps - self._last < self._every:
            return
        if not _reopen(state, _rendered(state)):
            return
        written = body()
        state.history = read_history(written)
        self._restarted, self._last = False, state.steps
        self._put(written)


def write_checkpoint(
    state: RunState,
    ints: Mapping[str, int],
    floats: Mapping[str, float],
    *,
    integrator: Integrator,
    h_next: float,
    ledger: Ledger,
    start: HistoryRow,
    solves: int,
    groups: int,
) -> dict[str, Any]:
    """The body at an accepted state. `ints` and `floats` are the integrator's own numbers, by the
    names it registers. The loop's other numbers are `h_next`, the corrector's `solves` and the
    `groups` so far. `start` is the run's first row."""
    return {
        "integrator": {
            "id": integrator.id,
            "version": integrator.version,
            "order": integrator.order,
            "h_next": h_next,
            "ints": dict(ints),
            "floats": dict(floats),
        },
        **stored_history(state),
        "signature": [[*key, value] for key, value in _rendered(state).items()],
        "assigned": {
            "states": dict(state.assigned.states),
            "parameters": dict(state.assigned.parameters),
        },
        "events": {
            "watches": [
                [*key, kept.state, kept.band, kept.rearm, key in state.touching]
                for key, kept in state.memory.items()
            ],
            "slides": [[*key, *counted] for key, counted in state.slides.items()],
            "groups": groups,
        },
        "inputs": dict(state.segments),
        "ledger": {
            "t0": start.t,
            "start": encoded(ledger.contents(start.x)),
            "throughput": encoded(ledger.throughput),
            "removals": [],
        },
        "counters": {"accepted_steps": state.steps, "corrector_solves": solves},
    }


def restored(state: RunState, body: Mapping[str, Any]) -> None:
    """Brings `state`, made at the newest row of `body`, to the checkpoint. Raises
    `CheckpointError("signature")` where the points do not open at the stored values."""
    assigned, events = body["assigned"], body["events"]
    state.history = read_history(body)
    state.assigned = Assigned(dict(assigned["states"]), dict(assigned["parameters"]))
    state.segments = dict(body["inputs"])
    state.steps = body["counters"]["accepted_steps"]
    state.memory = {
        (c, s, n): Memory(at, band, rearm) for c, s, n, at, band, rearm, _ in events["watches"]
    }
    state.touching = {(c, s, n) for c, s, n, *_, touching in events["watches"] if touching}
    state.slides = {(c, s): (firings, at) for c, s, firings, at in events["slides"]}
    state.write_assigned()
    if not _reopen(state, {(c, s): value for c, s, value in body["signature"]}):
        raise CheckpointError("signature")


def _rendered(state: RunState) -> dict[tuple[str, str], str]:
    return {key: rendered(key[0], value) for key, value in state.held.items()}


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
