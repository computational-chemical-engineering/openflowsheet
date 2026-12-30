"""F7's vessels and drums (`tests/f7`) under `bdf.variable`: their problems, with this integrator in
place of their fixed steps. The norm is over the policy's nominals."""

from __future__ import annotations

import dataclasses
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import numpy as np

sys.path[:0] = [str(Path(__file__).parents[1] / name) for name in ("f5", "f6", "f7")]

from cases import (  # type: ignore[import-not-found]  # noqa: E402
    Chosen,
    control_settings,
    corrector_settings,
    finished,
)
from cubic_drum import (  # type: ignore[import-not-found]  # noqa: E402
    DRUM,
    P_OUT,
    documents,
    duty,
    filled,
    molar_volume,
    opened,
    outlet_pressures,
)
from method_runs import MethodRun  # type: ignore[import-not-found]  # noqa: E402
from tank_support import composed  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.dynamic.control import ErrorControl  # noqa: E402
from openflowsheet.dynamic.events import Event  # noqa: E402
from openflowsheet.dynamic.functional import FunctionalOutput  # noqa: E402
from openflowsheet.dynamic.spec import Horizon  # noqa: E402
from openflowsheet.dynamic.stepper import Along, RunProblem, StepSettings  # noqa: E402
from openflowsheet.dynamic.weights import WeightedNorm, blocks_of  # noqa: E402
from openflowsheet.units_v2.binding import owner_of  # noqa: E402
from openflowsheet.units_v2.types import DiscreteState, EventAction  # noqa: E402

#: A declared event for a test: its id, its function of the columns, its kind and direction, and the
#: value that it writes, if any, to a parameter.
type Declared = tuple[str, Callable[[Any], Any], str, str, tuple[str, float] | None]


def with_events(given: RunProblem, declared: Sequence[Declared]) -> RunProblem:
    outputs, events, states = [], [], {}
    for name, build, kind, direction, write in declared:
        outputs.append(
            FunctionalOutput(name, "event", kind, lambda x, o, p, a, build=build: build(x))
        )
        actions: tuple[EventAction, ...] = ()
        if write is not None:
            target, value = write
            initial = float(given.problem.parameters[target])
            states[target] = DiscreteState(id=target, owner="drum", initial=initial, values=None)
            actions = (EventAction(kind="assign", target=target, value=value),)
        events.append(Event(f"{name}_event", name, direction, 0, actions))  # type: ignore[arg-type]
    spec = dataclasses.replace(
        given.spec,
        functionals=tuple(outputs),
        events=tuple(events),
        discrete_states=(*given.spec.discrete_states, *states.values()),
    )
    return dataclasses.replace(given, spec=spec)


def numbers(given: RunProblem, rtol: float, blocks: Any = None, **options: Any) -> tuple[Any, Any]:
    """The corrector's settings and a new control."""
    problem = given.problem
    atol = rtol * np.array([problem.scaling.column[v] for v in problem.variable_ids])
    norm = WeightedNorm(rtol, atol, blocks)
    return corrector_settings(norm), ErrorControl(control_settings(norm, **options))


def controlled(
    given: RunProblem, opening: Any, rtol: float, blocks: Any = None, **options: Any
) -> Chosen:
    corrector, control = numbers(given, rtol, blocks, **options)
    loop = finished(given, opening, corrector, control)
    case: Any = given  # `Chosen` reads its problem only
    return Chosen(case, loop.result, control, loop.state)


def as_controlled(monkeypatch: Any, module: Any, rtol: float) -> list[Chosen]:
    """The runs that the helpers of `module` make from now on have error control; they are kept
    here."""
    made: list[Chosen] = []

    def run(
        given: RunProblem, opening: Any, settings: StepSettings, along: Along | None = None
    ) -> Any:
        assert (
            along is None or along.checkpoints is None
        )  # a control's memory is in no checkpoint yet (TX-WO7)
        made.append(controlled(given, opening, rtol))
        return made[-1].result

    monkeypatch.setattr(module, "run", run)
    return made


def gas_into_liquid(
    feed: float, heat: float, rtol: float = 1e-6, declared: Sequence[Declared] = (), **options: Any
) -> Chosen:
    """1 m3 of liquid NH3 at 300 K and 30 bar, 1 mol/s through it, which `feed` mol/s of N2 enter
    and the duty `heat`, W, from t = 0 on; 5 s."""
    medium = composed("composed.pr-c1-v1")
    amounts = [float(name == "NH3") for name in medium.components]
    vessel = MethodRun(medium, amounts, 300.0, 3e6)
    vessel.feed[medium.components.index("N2")] = feed
    _, given, opening = vessel.given(((), (heat,)), 5.0)
    return controlled(with_events(given, declared), opening, rtol, **options)


def cubic(
    rtol: float,
    changes: Sequence[tuple[str, Any]] = (),
    declared: Sequence[Declared] = (),
    t_end: float | None = None,
    duties: tuple[float, float] = (-1.4e4, 1.0e4),
) -> Chosen:
    """F7's prototype on `cubic.pr-v1`: a drum cooled to 40 s, then heated, 80 s; with `t_end` it is
    cooled up to there."""
    given, opening, blocks = cubic_given(changes, declared, t_end, duties)
    return controlled(given, opening, rtol, blocks)


def cubic_given(
    changes: Sequence[tuple[str, Any]] = (),
    declared: Sequence[Declared] = (),
    t_end: float | None = None,
    duties: tuple[float, float] = (-1.4e4, 1.0e4),
) -> tuple[RunProblem, Any, Any]:
    """The problem of `cubic`, its opening and the blocks of its norm."""
    volume = (f"{DRUM}/volume/value", 100.0 * molar_volume())
    revision = outlet_pressures(documents([volume, *changes]), P_OUT)
    given, opening = opened(filled(revision, [duty([40.0], list(duties))], 80.0))
    if t_end is not None:
        spec = dataclasses.replace(given.spec, time_inputs=(), horizon=Horizon(0.0, t_end))
        given = dataclasses.replace(given, spec=spec)
    leaves = {c["id"]: c["from"]["instance"] for c in revision["connections"]}
    blocks = blocks_of(given.problem.variable_ids, owner_of, leaves)
    return with_events(given, declared), opening, blocks
