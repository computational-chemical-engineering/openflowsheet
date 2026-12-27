"""The result document of a run of kind `transient` (`schemas/transient-result.schema.json`;
TX-design section 7).

The event ids with their assignments and `end` are the run's R0 facts, which a second run of the
same request repeats exactly on any platform; times and counts are not. Nothing in the document is
of the job that made it: the trajectory's files are named by their path among the job's outputs.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.registry.tokens import Coded
from openflowsheet.units import KIND_SI_UNITS

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.application.v2_time_run import TimedRun
    from openflowsheet.dynamic.found import Unlocated
    from openflowsheet.dynamic.regroup import GroupRecord
    from openflowsheet.dynamic.run_state import RunState
    from openflowsheet.dynamic.stepper import RunResult
    from openflowsheet.verify.trajectory import TrajectoryCertificate

__all__ = ["RESULT_FORMAT", "Jumps", "events_of", "notices_of", "result_document"]

RESULT_FORMAT: Final = "openflowsheet-transient-result-v1"

type Notice = tuple[float, Coded]


def result_document(
    made: TimedRun,
    result: RunResult,
    notices: Sequence[Notice],
    certificate: TrajectoryCertificate,
    trajectory: Mapping[str, Any],
    jacobians: int,
) -> dict[str, Any]:
    end = None if result.end is None else result.end.as_document()
    return {
        "result_format": RESULT_FORMAT,
        "t_reached": result.rows[-1].t,
        "end": end,
        "events": events_of(made, result.groups),
        "statistics": _statistics(made, result, jacobians),
        "trajectory": dict(trajectory),
        "ledger": result.ledger_document(),
        "certificate": certificate.as_document(),
        "checkpoints": [],
        "notices": [{"t": t, **coded.as_document()} for t, coded in notices],
    }


def events_of(made: TimedRun, groups: Sequence[GroupRecord]) -> list[dict[str, Any]]:
    """One entry per event and per discrete state that changed by itself, in the order applied.
    `seq` counts the instants, which a breakpoint of an input is too: entries with one `seq`
    happened together. `from` and `to` are the assignments, by what was assigned."""
    states = {s.id: s.initial for s in made.binding.spec.discrete_states}
    found: list[dict[str, Any]] = []
    for seq, group in enumerate(groups):
        for name, writes in group.events:
            before = {target: states.get(target) for target, _ in writes}
            states.update(writes)
            entry = {"seq": seq, "t": group.t, "id": name}
            found.append({**entry, "from": before, "to": dict(writes)})
        for coordinate, subject, old, new in group.changes:
            entry = {"seq": seq, "t": group.t, "id": f"{coordinate}:{subject}"}
            found.append({**entry, "from": {subject: old}, "to": {subject: new}})
    return found


def _statistics(made: TimedRun, result: RunResult, jacobians: int) -> dict[str, Any]:
    control = made.control
    orders = Counter(row.order for row in result.rows if row.order)
    located = sum(count for group in result.groups for _, count in group.solves)
    return {
        "steps": result.steps,
        "rejected": {"error_test": control.rejected, "no_solution": control.unsolved},
        "solves": result.solves,
        "jacobians": jacobians,
        "location_solves": located,
        "order_histogram": {str(order): orders[order] for order in sorted(orders)},
    }


# -- the notices -----------------------------------------------------------------------------------


class Jumps:
    """The `on_row` that remembers, per restart whose first step is accepted, the state at which it
    was solved and the restart state: `GroupRecord.jump` has their distance in weights only."""

    def __init__(self) -> None:
        #: By the restart's time: (as solved, as restarted).
        self._states: dict[float, tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]] = {}

    def __call__(self, state: RunState) -> None:
        if len(state.history) > 1 and state.history[1].order == 0 and state.history[1].s == 0.0:
            origin, first = state.origin.row.x, state.history[1].x
            self._states[state.t_r] = (origin, first)

    def notices(self, made: TimedRun, groups: Sequence[GroupRecord]) -> Iterator[Notice]:
        """`state_jump` of each point beyond the limit that no lag of a start step can reach
        (TX-design 2.5; ADR 0083, A1-4), with the column that moved most, in weights and in its own
        unit."""
        problem, norm = made.given.problem, made.control.settings.norm
        ids = list(problem.variable_ids)
        blocks = np.zeros(len(ids)) if norm.blocks is None else np.asarray(norm.blocks)
        for group in groups:
            if not group.jump or group.t not in self._states:
                continue
            origin, first = self._states[group.t]
            weights = norm.weights(origin)
            for point, size in group.jump:
                columns = [ids.index(v) for v in problem.compiled.points[point].spec_inputs]
                at = max(columns, key=lambda k: abs(first[k] - origin[k]) / weights[k])
                width = int(np.sum(blocks == blocks[at]))
                if size <= made.settings.start.jump_limit(width):
                    continue
                kind = problem.topology.kinds[ids[at]]
                params = {
                    "point": point,
                    "variable": ids[at],
                    "size": f"{first[at] - origin[at]:.3g}",
                    "unit": KIND_SI_UNITS[kind],
                    "weights": f"{size:.3g}",
                    "time": f"{group.t:.9g}",
                }
                yield group.t, Coded("state_jump", params)


def notices_of(made: TimedRun, result: RunResult, jumps: Jumps) -> list[Notice]:
    """What the run says besides its events, by time: of the binding at the start, of the index,
    `state_jump`, `event_not_located` and, at the end, `event_in_band`."""
    start, end = result.first.t, result.rows[-1].t
    ended = None if result.end is None else result.end.params.get("event")
    lost = [(one.after, _not_located(one)) for one in result.unlocated if _name(one) != ended]
    found = [(start, coded) for coded in made.binding.notices]
    found += [*result.limitations, *jumps.notices(made, result.groups), *lost]
    found += [(end, coded) for coded in result.notices]
    return sorted(found, key=lambda notice: notice[0])


def _name(event: Unlocated) -> str:
    """As the run's own end names it (`dynamic.search.location_failed`)."""
    kind, subject, _ = event.key
    return subject if kind == "event" else f"{kind}:{subject}"


def _not_located(event: Unlocated) -> Coded:
    times = {"after": f"{event.after:.9g}", "until": f"{event.until:.9g}"}
    return Coded("event_not_located", {"event": _name(event), **times})
