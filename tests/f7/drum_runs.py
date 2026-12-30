"""The level loop of design note F7-refresh 3.7, compiled from its documents, in the step loop.

The drum starts half full at 10 bar with both valves half open and the duty that holds it: every row
is 0 there. `scenario` changes its inputs."""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

sys.path[:0] = [str(Path(__file__).parent)]

import numpy as np  # noqa: E402
from document_support import (  # type: ignore[import-not-found]  # noqa: E402,E501
    REVISION,
    SCENARIO,
    bound,
    changed,
)

from openflowsheet.application.v2_dynamic import DynamicBinding  # noqa: E402
from openflowsheet.application.v2_dynamic_run import run_problem  # noqa: E402
from openflowsheet.dynamic.opening import open_run  # noqa: E402
from openflowsheet.dynamic.resume import Checkpoints  # noqa: E402
from openflowsheet.dynamic.stepper import Along, RunResult, StepSettings, run  # noqa: E402

AMOUNT, ENERGY, INTEGRAL = "drum@mixed#cv~N[H2O]", "drum#cv~U", "lic~r[i]"
PRESSURE: Final = 1.0e6
#: What holds the state `at_rest`, W.
DUTY: Final = 1709235.6579419232
#: The documents' feed: T, K, and P, Pa.
FEED: Final = (420.0, 2.0e6)


@dataclass
class Reference:
    """`events`: (time, regime after it). `end`: P, the level, the output and r at the end."""

    events: list[tuple[float, str]] = field(default_factory=list)
    end: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)


#: What `drum_reference.Loop` gives for the run of `test_drum_level.py`'s convergence. Held here
#: because CoolProp is an extra: the convergence is judged on every platform, and the numbers are
#: computed again wherever CoolProp is installed.
IDAS: Final = Reference(
    [
        (32.663116483522565, "high"),
        (78.72686325050263, "tracking"),
        (166.97387015425767, "low"),
    ],
    (1052618.974325798, 0.23573668204395953, 0.0, 1.5318307401656897),
)


def drum(
    volume: float,
    inputs: Sequence[Mapping[str, Any]],
    t_end: float,
    state: tuple[float, float] = FEED,
) -> DynamicBinding:
    """The documents bound with the drum's `volume`, the scenario's `inputs` and the feed's `state`
    (T, P)."""
    parameters = "/instances/0/parameters"
    changes = [("/instances/1/parameters/volume/value", volume), ("/specifications/1/value", DUTY)]
    changes += [
        (f"{parameters}/{k}/value", v) for k, v in zip(("t_spec", "p_spec"), state, strict=True)
    ]
    revision = changed(REVISION, changes)
    return bound(revision, changed(SCENARIO, [("/t_end", t_end), ("/inputs", list(inputs))]))


def feed(times: Sequence[float], values: Sequence[float], kind: str = "piecewise_constant") -> Any:
    trajectory = {"kind": kind, "times": list(times), "values": list(values)}
    return {"target": {"specification": "n_feed"}, "trajectory": trajectory}


def at_rest(found: DynamicBinding) -> dict[str, float]:
    """The state by variable, with the duty that holds it."""
    problem: Any = found.problem
    (mass,) = problem.layouts["I"].substreams[0].molar_masses
    volume = problem.parameters["drum~p[volume]"]
    model = problem.model
    t_feed, p_feed = (problem.parameters[f"feed~p[{name}]"] for name in ("t_spec", "p_spec"))
    probe = "drum#contents"
    # a two-phase state at 10 bar: h between the phases', which the kernel gives
    model.open(probe, (1.0, -8.5e5, PRESSURE))
    at = model.evaluate(probe, (1.0, -8.5e5, PRESSURE))
    order = {name: k for k, name in enumerate(model.signature(probe) or ())}
    h = {name: at.phase_enthalpies[k] for name, k in order.items()}
    v = {name: at.phase_volumes[k] for name, k in order.items()}
    n = {name: 0.5 * volume / v[name] for name in order}
    held = sum(n.values())
    enthalpy = sum(n[name] * h[name] for name in order)
    model.open("feed#feed", (100.0, t_feed, p_feed))
    into = model.evaluate("feed#feed", (100.0, t_feed, p_feed)).phase_enthalpies[0]
    duty = 40.0 * h["VAPOR"] + 60.0 * h["LIQUID"] - 100.0 * into
    if (t_feed, p_feed) == FEED and problem.parameters["q_drum~p"] == DUTY:
        assert abs(duty - DUTY) <= 1e-3
    return {
        **{"I@mixed~n[H2O]": 100.0, "I~h": into / mass, "I~P": p_feed, "feed~x[feed_t]": t_feed},
        **{"V@mixed~n[H2O]": 40.0, "V~h": h["VAPOR"] / mass, "V~P": 5.0e5},
        **{"L@mixed~n[H2O]": 60.0, "L~h": h["LIQUID"] / mass, "L~P": 5.0e5},
        **{"drum~x[h]": enthalpy / (mass * held), "drum~x[p]": PRESSURE, "drum~x[level]": 0.5},
        **{"drum~x[flow_vapor]": 40.0, "drum~x[flow_liquid]": 60.0, "drum~Q[duty]": DUTY},
        **{AMOUNT: held, ENERGY: enthalpy - PRESSURE * volume, INTEGRAL: 0.0},
        **{"LV~s": 0.5, "LT~s": 0.5},
    }


def example(steps: Mapping[float, float], t_end: float, settings: StepSettings) -> Any:
    """The note's example from its documents as they are: `steady_at_t0`, then the feed's `steps`
    (time to mol/s). The steady solve starts at `at_rest`."""
    trajectory = feed(list(steps), [100.0, *steps.values()])
    found = bound(REVISION, changed(SCENARIO, [("/t_end", t_end), ("/inputs", [trajectory])]))
    given, state = run_problem(found), at_rest(found)
    x = np.array([state[v] for v in given.problem.variable_ids])
    opening = open_run(given.problem, found.spec.differential_map, found.policy.solve, x)
    return given.problem, opening, run(given, opening, settings)


def drum_run(
    found: DynamicBinding, settings: StepSettings, checkpoints: Checkpoints | None = None
) -> tuple[Any, RunResult]:
    """The run from `at_rest`; the problem beside it."""
    given = run_problem(found)
    problem, state = given.problem, at_rest(found)
    pairs = found.spec.differential_map
    held = {name: state[name] for name in (AMOUNT, ENERGY, INTEGRAL)}
    x = np.array([state[v] for v in problem.variable_ids])
    opening = open_run(problem, pairs, found.policy.solve, x, held)
    return problem, run(given, opening, settings, Along(checkpoints=checkpoints))
