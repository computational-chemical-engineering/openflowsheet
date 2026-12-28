"""The result document of a run of kind `transient` (`schemas/transient-result.schema.json`;
TX-design section 7).

The event ids with their assignments and `end` are the run's R0 facts, which a second run of the
same request repeats exactly on any platform; times and counts are not. The document has nothing of
the job that made it, so that the same request gives the same bytes again: the trajectory's files
and the checkpoints are named by their path among the job's outputs, whose list has the reference
that another job resumes from. `program` is the version that made and certified the run, every part
of a resumed one (ADR 0066 Amendment 4 D-2).
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet import __version__
from openflowsheet.dynamic.exchange_record import HOLD
from openflowsheet.registry.tokens import Coded
from openflowsheet.runs.time_files import EXCHANGES
from openflowsheet.units import KIND_SI_UNITS

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.application.v2_time_run import TimedRun
    from openflowsheet.dynamic.exchange import Exchange
    from openflowsheet.dynamic.found import Unlocated
    from openflowsheet.dynamic.regroup import GroupRecord
    from openflowsheet.dynamic.run_state import RunState
    from openflowsheet.dynamic.stepper import RunResult
    from openflowsheet.runs.time_files import TimeFiles
    from openflowsheet.verify.trajectory import TrajectoryCertificate

__all__ = ["RESULT_FORMAT", "Jumps", "not_exported", "notices_of", "result_document", "run_notices"]

RESULT_FORMAT: Final = "openflowsheet-transient-result-v1"

type Notice = tuple[float, Coded]


def result_document(
    made: TimedRun,
    result: RunResult,
    notices: Sequence[Notice],
    certificate: TrajectoryCertificate,
    files: TimeFiles,
) -> dict[str, Any]:
    end = None if result.end is None else result.end.as_document()
    document = {
        "result_format": RESULT_FORMAT,
        "program": {"version": __version__, "sha256": files.program},
        "t_reached": result.rows[-1].t,
        "end": end,
        "events": files.events(),
        "statistics": _statistics(made, result),
        "trajectory": files.described(),
        "ledger": result.ledger_document(),
        "certificate": certificate.as_document(),
        "checkpoints": [dict(one) for one in files.written],
        "notices": [{"t": t, **coded.as_document()} for t, coded in notices],
    }
    exchange = made.binding.exchange
    if exchange is not None:
        document["cosimulation"] = _cosimulation(exchange, result)
    return document


def _cosimulation(exchange: Exchange, result: RunResult) -> dict[str, Any]:
    made = result.exchanges
    return {
        "unit": exchange.instance,
        "step": exchange.step,
        "hold": HOLD,
        "exchanges": len(made),
        "child_at": made[-1].until if made else result.first.t,
        "record": EXCHANGES,
        "reproducibility_class": "R3",
    }


def _statistics(made: TimedRun, result: RunResult) -> dict[str, Any]:
    control, counts = made.control, result.counts
    return {
        "steps": result.steps,
        "rejected": {"error_test": control.rejected, "no_solution": control.unsolved},
        "solves": result.solves,
        "jacobians": counts.jacobians,
        "location_solves": counts.location_solves,
        "order_histogram": counts.as_document()["orders"],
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


def run_notices(made: TimedRun, result: RunResult, jumps: Jumps) -> list[Notice]:
    """What the run has said so far besides its events, by time, that before a checkpoint included:
    of the index, `state_jump` and `event_not_located`."""
    ended = None if result.end is None else result.end.params.get("event")
    lost = [(one.after, _not_located(one)) for one in result.unlocated if _name(one) != ended]
    found = [*result.limitations, *jumps.notices(made, result.groups), *lost]
    return sorted(found, key=lambda notice: notice[0])


def notices_of(made: TimedRun, result: RunResult, jumps: Jumps) -> list[Notice]:
    """All that the run says: of the binding at the start, `run_notices` and, at the end,
    `event_in_band`."""
    start, end = result.first.t, result.rows[-1].t
    found = [(start, coded) for coded in made.binding.notices]
    exchange = made.binding.exchange
    if exchange is not None:
        bypassed = Coded("cache_bypassed", {"unit": exchange.instance})
        found += [(start, bypassed), (start, not_exported(exchange))]
    found += run_notices(made, result, jumps)
    found += [(end, coded) for coded in result.notices]
    return sorted(found, key=lambda notice: notice[0])


def not_exported(exchange: Exchange) -> Coded:
    """That a run with `exchange` has no checkpoints: they would lack the state of the unit."""
    return Coded("cosimulation_state_not_exported", {"unit": exchange.instance})


def _name(event: Unlocated) -> str:
    """As the run's own end names it (`dynamic.search.location_failed`)."""
    kind, subject, _ = event.key
    return subject if kind == "event" else f"{kind}:{subject}"


def _not_located(event: Unlocated) -> Coded:
    times = {"after": f"{event.after:.9g}", "until": f"{event.until:.9g}"}
    return Coded("event_not_located", {"event": _name(event), **times})
